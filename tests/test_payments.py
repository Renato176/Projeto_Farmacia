import unittest
from unittest.mock import AsyncMock, patch

import httpx

from farmacia import payments


CHECKOUT_ID = "c7b1c696-b27b-4d3d-80b9-d1c018e387f8"
URL = f"https://sandbox.asaas.com/checkoutSession/show?id={CHECKOUT_ID}"


class CheckoutValidationTests(unittest.TestCase):
    def test_invoice_url_is_sandbox_only_without_redirect_parameters(self):
        url = "https://sandbox.asaas.com/i/123456789012"
        row = {"id": 1, "total_centavos": 100, "status": "pending", "checkout_url": url}
        self.assertEqual(payments.validated_checkout(row)["checkout_url"], url)
        for unsafe in [url.replace("sandbox.asaas.com", "asaas.com"), url+"?next=evil", url+"#fragment", url.replace("/i/", "/other/")]:
            with self.subTest(unsafe=unsafe), self.assertRaises(ValueError):
                payments.validated_checkout({**row, "checkout_url": unsafe})

    def test_pending_is_not_paid(self):
        result = payments.validated_checkout({"pedido_id": 1, "total_centavos": 100, "status": "pending", "checkout_url": URL})
        self.assertEqual(result["status"], "pending")
        self.assertNotIn("venda_id", result)

    def test_paid_requires_persisted_sale_id(self):
        for sale in [None, True, 0, "1"]:
            with self.subTest(sale=sale), self.assertRaises(ValueError):
                payments.validated_checkout({"id": 1, "total_centavos": 100, "status": "paid", "venda_id": sale})
        self.assertEqual(payments.validated_checkout({"id": 1, "total_centavos": 100, "status": "paid", "venda_id": 8})["venda_id"], 8)

    def test_reject_invalid_states_and_amounts(self):
        for overrides in [{"id": True}, {"status": []}, {"total_centavos": True}, {"total_centavos": 0}]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                payments.validated_checkout({"id": 1, "total_centavos": 100, "status": "pending", **overrides})

    def test_reject_foreign_or_production_urls(self):
        for url in [URL.replace("sandbox.asaas.com", "example.com"),
                    URL.replace("sandbox.asaas.com", "asaas.com"),
                    URL.replace("https:", "http:"), URL + "&next=https://example.com", URL + "#wrong"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                payments.validated_checkout({"id": 1, "status": "pending", "total_centavos": 100, "checkout_url": url})


class CheckoutClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_pages_deduplicates_orders(self):
        row = {"id": 1, "status": "pending", "total_centavos": 100}
        request = AsyncMock(side_effect=[
            httpx.Response(200, json={"pedidos": [row], "next_page": 2}),
            httpx.Response(200, json={"pedidos": [row, {**row, "id": 2}], "next_page": None}),
        ])
        with patch.object(payments.xano, "request", request):
            records = await payments.get_checkouts("token", all_pages=True)
        self.assertEqual([r["id"] for r in records], [1, 2])
        self.assertEqual(request.call_args.kwargs["params"], {"page": 2})

    async def test_invalid_pagination_or_later_network_failure_is_not_partial_success(self):
        for next_page in [True, 1, 101, "2"]:
            with patch.object(payments.xano, "request", AsyncMock(return_value=httpx.Response(200, json={"pedidos": [], "next_page": next_page}))):
                with self.assertRaises(ValueError):
                    await payments.get_checkouts("token", all_pages=True)
        request = AsyncMock(side_effect=[httpx.Response(200, json={"pedidos": [], "next_page": 2}), httpx.ConnectError("offline")])
        with patch.object(payments.xano, "request", request), self.assertRaises(httpx.ConnectError):
            await payments.get_checkouts("token", all_pages=True)

    async def test_auth_and_idempotency_filter_are_sent_to_xano(self):
        key = "12345678-1234-1234-1234-123456789012"
        record = {"id": 1, "status": "pending", "total_centavos": 100, "idempotency_key": key}
        request = AsyncMock(return_value=httpx.Response(200, json={"pedidos": [record]}))
        with patch.object(payments.xano, "request", request):
            await payments.get_checkouts("private-token", idempotency_key=key)
        self.assertEqual(request.call_args.kwargs["auth_token"], "private-token")
        self.assertEqual(request.call_args.kwargs["params"], {"idempotency_key": key})

    async def test_wrong_order_or_key_cannot_confirm_another_cart(self):
        record = {"id": 2, "status": "paid", "total_centavos": 100, "venda_id": 1}
        with patch.object(payments.xano, "request", AsyncMock(return_value=httpx.Response(200, json={"pedidos": [record]}))):
            with self.assertRaises(ValueError):
                await payments.get_checkouts("token", pedido_id=1)
            with self.assertRaises(ValueError):
                await payments.get_checkouts("token", idempotency_key="other")


if __name__ == "__main__":
    unittest.main()
