"""Lightweight execution of actual checkout handlers, without importing Reflex.

AST extraction preserves handler bodies; only decorators and dependencies are
replaced. These tests prove local control flow, not Xano transactions or restart
E2E. Recovery defects are ordinary regressions and must all pass.
"""
import ast
import logging
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "farmacia" / "farmacia.py"
NAMES = {"finalize_sale", "_apply_checkout", "_complete_paid_checkout",
         "_load_checkouts", "retry_checkout_recovery", "check_payment", "resume_checkout"}


class TransportError(Exception):
    pass


def handlers(dependencies):
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    state = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "LoginState")
    selected = [n for n in state.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and n.name in NAMES]
    assert {n.name for n in selected} == NAMES
    for node in selected:
        node.decorator_list = []
    namespace = dict(dependencies, Any=object, uuid4=uuid4,
                     logger=logging.getLogger("task05-null"),
                     httpx=SimpleNamespace(RequestError=TransportError),
                     rx=SimpleNamespace(redirect=lambda path: path),
                     _reference_id=lambda value: value if type(value) is int else None)
    namespace["logger"].addHandler(logging.NullHandler())
    module = ast.Module(body=selected, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(SOURCE), "exec"), namespace)
    return type("RecoveryHandlers", (), {name: namespace[name] for name in NAMES})


def order(status="pending"):
    return dict(id=501, status=status, total_centavos=1000, venda_id=701 if status == "paid" else None,
                checkout_url="", idempotency_key="fixture-key", forma_pagamento="pix", cliente_id=None,
                itens=[dict(produto_id=601, nome="Fixture local", quantidade=1, preco_unitario_centavos=1000)])


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.payments = SimpleNamespace(
            OPEN_STATUSES={"creating", "pending", "uncertain", "manual_review"},
            get_checkouts=AsyncMock(return_value=[order()]), validated_checkout=lambda data: data)
        self.xano = SimpleNamespace(request=AsyncMock(return_value=SimpleNamespace(
            status_code=201, data=order())), response_data=lambda response: response.data,
            XANO_PHARMACY_API_URL="local-stub")
        state_type = handlers(dict(payments=self.payments, xano=self.xano))
        self.state = state_type()
        self.state.__dict__.update(
            _auth_token="in-memory-local-placeholder", _checkout_key="", checkout_id=0,
            checkout_locked=False, checkout_status="", checkout_url="", checkout_total="",
            checkout_message="", pending_checkouts=[], cart=[], customers=[],
            checkout_recovery_ready=False, checkout_recovery_error="", is_loading_checkouts=False,
            is_finalizing_sale=False, is_checking_payment=False, sales_error="", sales_notice="",
            payment_method="PIX", show_cart_panel=False,
            _format_currency=lambda value: f"{value:.2f}",
            _is_selected_customer_registered=lambda: False, load_sales=AsyncMock())

    async def test_fresh_state_resumes_same_order_and_checks_without_create(self):
        await self.state._load_checkouts()
        await self.state.resume_checkout(501)
        self.assertEqual(self.state.checkout_id, 501)
        self.assertTrue(self.state.checkout_locked)
        self.assertEqual(self.state.cart[0]["quantidade"], 1)
        await self.state.finalize_sale()
        self.payments.get_checkouts.assert_awaited_with(
            "in-memory-local-placeholder", pedido_id=501, idempotency_key="")
        self.xano.request.assert_not_awaited()

    async def test_resume_never_overwrites_another_cart(self):
        self.state.cart = [{"produto_id": 602, "quantidade": 2}]
        await self.state.resume_checkout(501)
        self.assertEqual(self.state.cart, [{"produto_id": 602, "quantidade": 2}])
        self.payments.get_checkouts.assert_not_awaited()

    async def test_paid_check_completes_once_without_creating_payment(self):
        self.state.checkout_id = 501
        self.state.checkout_locked = True
        self.payments.get_checkouts.return_value = [order("paid")]
        await self.state.check_payment()
        await self.state.check_payment()
        self.assertEqual(self.state.cart, [])
        self.assertEqual(self.state.checkout_id, 0)
        self.state.load_sales.assert_awaited_once()
        self.xano.request.assert_not_awaited()

    async def test_recovery_query_failure_must_be_visible_to_operator(self):
        self.payments.get_checkouts.side_effect = TransportError("offline")
        await self.state._load_checkouts()
        self.assertTrue(self.state.sales_error or self.state.checkout_message)
        self.assertFalse(self.state.checkout_recovery_ready)
        self.assertTrue(self.state.checkout_recovery_error)

    async def test_unknown_remote_orders_must_block_fresh_charge_after_restart(self):
        # The previous process lost its creation response and in-memory key.
        # The existing remote order cannot be discovered while GET is offline.
        self.payments.get_checkouts.side_effect = TransportError("offline")
        await self.state._load_checkouts()
        self.state.cart = [{"produto_id": 601, "quantidade": 1}]
        await self.state.finalize_sale()
        self.xano.request.assert_not_awaited()
        self.assertEqual(self.state._checkout_key, "")

    async def test_payment_confirmed_between_list_and_resume_must_show_confirmation(self):
        await self.state._load_checkouts()
        self.payments.get_checkouts.return_value = [order("paid")]
        await self.state.resume_checkout(501)
        self.assertIn("501", self.state.sales_notice)
        self.assertIn("confirmado", self.state.sales_notice.lower())
        self.assertIn("701", self.state.sales_notice)
        self.assertEqual(self.state.pending_checkouts, [])
        self.state.load_sales.assert_awaited_once()
        self.xano.request.assert_not_awaited()

    async def test_initial_unknown_state_cannot_emit_before_discovery(self):
        self.state.cart = [{"produto_id": 601, "quantidade": 1}]
        await self.state.finalize_sale()
        self.xano.request.assert_not_awaited()
        self.assertFalse(self.state.checkout_recovery_ready)

    async def test_explicit_retry_remains_blocked_until_complete_success(self):
        for failure in [TransportError("offline"), ValueError("invalid later page")]:
            self.payments.get_checkouts.side_effect = failure
            await self.state.retry_checkout_recovery()
            self.assertFalse(self.state.checkout_recovery_ready)
            self.assertFalse(self.state.is_loading_checkouts)
        self.payments.get_checkouts.side_effect = None
        self.payments.get_checkouts.return_value = []
        await self.state.retry_checkout_recovery()
        self.assertTrue(self.state.checkout_recovery_ready)
        self.assertEqual(self.state.checkout_recovery_error, "")
        self.assertEqual(self.state.sales_error, "")
        self.payments.get_checkouts.assert_awaited_with("in-memory-local-placeholder", all_pages=True)
        self.xano.request.assert_not_awaited()
        self.state.cart = [{"produto_id": 601, "quantidade": 1}]
        await self.state.finalize_sale()
        self.xano.request.assert_awaited_once()

    async def test_retry_preserves_current_key_order_and_cart(self):
        self.state.checkout_id = 501
        self.state._checkout_key = "existing-key"
        self.state.checkout_locked = True
        self.state.cart = [{"produto_id": 601, "quantidade": 1}]
        await self.state.retry_checkout_recovery()
        self.assertEqual(self.state.checkout_id, 501)
        self.assertEqual(self.state._checkout_key, "existing-key")
        self.assertTrue(self.state.checkout_locked)
        self.assertEqual(len(self.state.cart), 1)
        self.xano.request.assert_not_awaited()

    async def test_discovery_in_progress_blocks_new_finalization(self):
        self.state.checkout_recovery_ready = True
        self.state.cart = [{"produto_id": 601, "quantidade": 1}]

        async def query(*args, **kwargs):
            self.assertTrue(self.state.is_loading_checkouts)
            self.assertFalse(self.state.checkout_recovery_ready)
            await self.state.finalize_sale()
            return []

        self.payments.get_checkouts.side_effect = query
        await self.state.retry_checkout_recovery()
        self.xano.request.assert_not_awaited()
        self.assertTrue(self.state.checkout_recovery_ready)
        self.assertEqual(self.state.sales_error, "")

    async def test_paid_resume_preserves_cart_added_during_query(self):
        async def paid_response(*args, **kwargs):
            self.state.cart = [{"produto_id": 602, "quantidade": 2}]
            return [order("paid")]
        self.payments.get_checkouts.side_effect = paid_response
        await self.state.resume_checkout(501)
        self.assertIn("701", self.state.sales_notice)
        self.assertEqual(self.state.cart, [{"produto_id": 602, "quantidade": 2}])
        self.state.load_sales.assert_awaited_once()
        self.xano.request.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
