import unittest
from datetime import datetime
from unittest.mock import AsyncMock, patch

import httpx

from farmacia.overview import BUSINESS_TZ, load_summary, summarize
from farmacia import overview


class OverviewTests(unittest.TestCase):
    def test_periods_currency_and_business_timezone(self):
        now = datetime(2026, 11, 15, 10, tzinfo=BUSINESS_TZ)
        sales = [
            {"id": 1, "valor_total": "9.99", "criado_em": "2026-11-15T02:00:00Z"},
            {"id": 2, "valor_total": "20.10", "criado_em": "2026-11-15T12:00:00Z"},
            {"id": 3, "valor_total": "30.00", "criado_em": "2026-11-01T12:00:00Z"},
            {"id": 4, "valor_total": "100", "criado_em": "2026-10-31T12:00:00Z"},
        ]
        result = summarize(sales, [{"estoque_quantidade": 7}], [], now)
        self.assertEqual(result["today"], "R$ 20,10")
        self.assertEqual(result["week"], "R$ 30,09")
        self.assertEqual(result["month"], "R$ 60,09")
        self.assertEqual(result["stock"], "7")
        self.assertEqual(result["count"], "1 vendas realizadas")

    def test_only_persisted_sales_with_paid_order_details(self):
        sale = {"id": 10, "valor_total": "9.99", "criado_em": 1794754800000}
        orders = [
            {"status": "pending", "venda_id": 11, "itens": [{"nome": "Pendente", "quantidade": 1}]},
            {"status": "paid", "venda_id": 10, "itens": [{"nome": "Torsilax", "quantidade": 2}]},
        ]
        result = summarize([sale, sale], [], orders)
        self.assertEqual(len(result["rows"]), 1)
        self.assertEqual(result["rows"][0]["items"], "2 × Torsilax")
        self.assertEqual(result["rows"][0]["total"], "R$ 9,99")

    def test_invalid_dates_do_not_count_as_today(self):
        result = summarize([{"id": 1, "valor_total": "4.00", "criado_em": "bad"}], [], [])
        self.assertEqual(result["today"], "R$ 0,00")
        self.assertEqual(result["rows"][0]["date"], "Data indisponível")


class DashboardLoadingTests(unittest.IsolatedAsyncioTestCase):
    async def test_loads_sales_and_stock_once_and_uses_confirmed_sale_method(self):
        sale = {"id": 4, "valor_total": "16.33", "forma_pagamento": "credito"}
        order = {"id": 41, "venda_id": 4, "status": "paid", "forma_pagamento": "debito",
                 "itens": [{"nome": "Shampoo", "quantidade": 1}]}
        request = AsyncMock(side_effect=[httpx.Response(200, json=[sale]),
                                         httpx.Response(200, json=[{"estoque_quantidade": 39}])])
        orders = AsyncMock(return_value=[order])
        with patch.object(overview.xano, "request", request), patch.object(overview.payments, "get_checkouts", orders):
            summary, warning = await load_summary("token")
        self.assertEqual([call.args[1] for call in request.call_args_list], ["/venda", "/produto"])
        self.assertTrue(all(call.kwargs["auth_token"] == "token" for call in request.call_args_list))
        orders.assert_awaited_once_with("token", all_pages=True)
        self.assertEqual(summary["rows"][0]["total"], "R$ 16,33")
        self.assertEqual(summary["rows"][0]["method"], "Crédito")
        self.assertEqual(summary["rows"][0]["items"], "1 × Shampoo")
        self.assertEqual(summary["stock"], "39")
        self.assertEqual(warning, "")

    async def test_checkout_failure_keeps_totals_with_explicit_partial_warning(self):
        request = AsyncMock(side_effect=[httpx.Response(200, json=[{"id": 1, "valor_total": 10}]),
                                         httpx.Response(200, json=[])])
        with patch.object(overview.xano, "request", request), patch.object(
            overview.payments, "get_checkouts", AsyncMock(side_effect=httpx.ConnectError("offline"))
        ):
            summary, warning = await load_summary("token")
        self.assertEqual(len(summary["rows"]), 1)
        self.assertIn("indisponíveis", warning)

    async def test_failed_or_malformed_sales_cannot_be_shown_as_zero_sales(self):
        for response in [httpx.Response(429), httpx.Response(200, json={"items": []})]:
            with self.subTest(status=response.status_code), patch.object(overview.xano, "request", AsyncMock(
                side_effect=[response, httpx.Response(200, json=[])]
            )), self.assertRaises(ValueError):
                await load_summary("token")

    async def test_no_token_makes_no_requests(self):
        with patch.object(overview.xano, "request", AsyncMock()) as request, self.assertRaises(ValueError):
            await load_summary("")
        request.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
