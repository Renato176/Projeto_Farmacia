import unittest
import httpx

from farmacia.reconcile import collect


class ReconciliationRunnerTests(unittest.IsolatedAsyncioTestCase):
    async def test_rate_limit_retries_only_reads_after_backoff(self):
        delays, calls = [], []

        async def sleep(delay):
            delays.append(delay)

        async def request(method, path, **kwargs):
            calls.append(method)
            return httpx.Response(429) if len(calls) == 1 else httpx.Response(
                200, json={"page": 1, "next_page": None, "pedidos": []})

        result = await collect("token", request=request, sleep=sleep)
        self.assertTrue(result["complete"])
        self.assertEqual(delays, [5.0, 30.0])
        self.assertEqual(calls, ["GET", "GET"])

    async def test_paginated_scan_read_only_redacts_extra_data(self):
        calls = []

        async def request(method, path, **kwargs):
            self.assertEqual(method, "GET")
            calls.append(path)
            if path == "/admin/pagamentos":
                page = kwargs["params"]["page"]
                return httpx.Response(200, json={"page": page, "next_page": 2 if page == 1 else None,
                    "pedidos": [{"id": page, "ambiente": "sandbox", "status": "paid", "venda_id": page}]})
            return httpx.Response(200, json={"pedido_id": kwargs["params"]["pedido_id"],
                "result": "matched", "creditCard": "secret", "customer": "private"})

        result = await collect("token", request=request, interval=0)
        self.assertTrue(result["complete"])
        self.assertEqual(result["pages"], 2)
        self.assertEqual(result["needs_review"], 0)
        self.assertNotIn("secret", str(result))
        self.assertEqual(len(calls), 4)

    async def test_network_loss_preserves_partial_audit_without_leaking_token(self):
        async def request(method, path, **kwargs):
            if path == "/admin/pagamentos":
                return httpx.Response(200, json={"page": 1, "next_page": None,
                    "pedidos": [{"id": 40, "ambiente": "sandbox"}]})
            raise RuntimeError("Authorization: secret")

        result = await collect("secret", request=request, interval=0)
        self.assertFalse(result["complete"])
        self.assertEqual(result["orders"][0]["pedido_id"], 40)
        self.assertEqual(result["needs_review"], 1)
        self.assertNotIn("secret", str(result))

    async def test_bad_pagination_or_duplicate_never_succeeds(self):
        for next_page in [1, True, "2", 10001]:
            async def request(method, path, **kwargs):
                return httpx.Response(200, json={"page": 1, "pedidos": [], "next_page": next_page})
            self.assertFalse((await collect("token", request=request, interval=0))["complete"])

    async def test_unauthorized_and_environment_mismatch_stop_scan(self):
        for body in [None, {"page": 1, "pedidos": [{"id": 1, "ambiente": "production"}]}]:
            async def request(method, path, **kwargs):
                return httpx.Response(403 if body is None else 200, json=body)
            self.assertFalse((await collect("token", request=request, interval=0))["complete"])

    async def test_repeated_order_across_pages_and_boolean_page_are_rejected(self):
        for invalid_page in [False, True]:
            async def request(method, path, **kwargs):
                if path == "/admin/pagamentos":
                    page = kwargs["params"]["page"]
                    return httpx.Response(200, json={"page": True if invalid_page else page,
                        "next_page": 2 if page == 1 else None,
                        "pedidos": [{"id": 40, "ambiente": "sandbox"}]})
                return httpx.Response(200, json={"pedido_id": 40, "result": "matched"})
            result = await collect("token", request=request, interval=0)
            self.assertFalse(result["complete"])
            self.assertEqual(result["error"], "invalid_page" if invalid_page else "invalid_or_duplicate_order")

    async def test_manual_review_is_not_success_and_other_order_rejected(self):
        for comparison in [{"pedido_id": 40, "result": "manual_review"},
                           {"pedido_id": 41, "result": "matched"}]:
            async def request(method, path, **kwargs):
                if path == "/admin/pagamentos":
                    return httpx.Response(200, json={"page": 1, "next_page": None,
                        "pedidos": [{"id": 40, "ambiente": "sandbox"}]})
                return httpx.Response(200, json=comparison)
            result = await collect("token", request=request, interval=0)
            self.assertEqual(result["needs_review"], 1)
            self.assertEqual(result["complete"], comparison["pedido_id"] == 40)
