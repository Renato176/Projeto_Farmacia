"""Local integration of real state handlers; HTTP transport is mocked, never Xano E2E."""
import copy
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from farmacia import medicine, payments, xano
from farmacia.farmacia import LoginState


class SalesStateTests(unittest.IsolatedAsyncioTestCase):
    def state(self):
        state = LoginState(_reflex_internal_init=True)
        state._auth_token = 'local-test-token'
        state.product_name = 'Produto ficticio'
        state.product_barcode = 'TEST-14'
        state.product_stock = '1'
        return state

    async def test_bad_product_price_never_reaches_http(self):
        for price in ['NaN', 'Infinity', '-Infinity', '1.001', '-0.01']:
            state = self.state()
            state.product_price = price
            with patch.object(xano, 'request', AsyncMock()) as request:
                await state.save_product()
            request.assert_not_called()
            self.assertTrue(state.stock_error)
            self.assertFalse(state.is_saving_product)

    async def test_inventory_customer_cart_pending_and_paid_flow_with_local_transport(self):
        state = self.state()
        state.product_price = '0,75'
        product = {}
        customer = {}
        requests = []

        async def transport(method, endpoint, **kwargs):
            requests.append((method, endpoint, kwargs.get('payload')))
            if endpoint == '/produto' and method == 'POST':
                product.update(kwargs['payload'], id=1)
                return httpx.Response(201, json=product)
            if endpoint == '/produto':
                return httpx.Response(200, json=[product])
            if endpoint == '/cliente' and method == 'POST':
                customer.update(kwargs['payload'], id=2)
                return httpx.Response(201, json=customer)
            if endpoint == '/cliente':
                return httpx.Response(200, json=[customer])
            if endpoint == '/venda/checkout':
                if method == 'GET':
                    return httpx.Response(200, json={'pedidos': [], 'next_page': None})
                return httpx.Response(201, json={'id': 3, 'status': 'pending', 'total_centavos': 64})
            raise AssertionError((method, endpoint))

        with patch.object(xano, 'request', side_effect=transport):
            await state.save_product()
            self.assertEqual(state.stock_error, '')
            self.assertEqual(state.products[0]['preco'], .75)
            state.add_to_cart(1)
            state.add_to_cart(1)
            self.assertEqual(state.cart[0]['quantidade'], 1)
            self.assertTrue(state.sales_error)
            state.customer_name = 'Cliente ficticio'
            state.customer_cpf = '00000000000'
            state.customer_phone = '00000000000'
            await state.save_customer()
            self.assertEqual(state.customer_form_error, '')
            self.assertEqual(state.cart_discount, .11)
            self.assertEqual(state.cart_final_total, .64)
            await state._load_checkouts()
            self.assertTrue(state.checkout_recovery_ready)
            await state.finalize_sale()
        self.assertEqual(state.checkout_status, 'pending')
        self.assertTrue(state.checkout_locked)
        self.assertEqual(len(state.cart), 1)
        payload = next(payload for method, path, payload in requests
                       if path == '/venda/checkout' and method == 'POST')
        self.assertEqual(payload['cliente_id'], 2)
        self.assertEqual(payload['itens'], [{'produto_id': 1, 'quantidade': 1}])
        self.assertNotIn('total_centavos', payload)
        paid = payments.validated_checkout({'id': 3, 'status': 'paid', 'total_centavos': 64, 'venda_id': 4})
        with patch.object(payments, 'get_checkouts', AsyncMock(return_value=[paid])), \
                patch.object(LoginState, 'load_sales', AsyncMock()) as reload:
            await state.check_payment()
        self.assertEqual(state.cart, [])
        self.assertFalse(state.checkout_locked)
        reload.assert_awaited_once()

    async def test_failed_checkout_preserves_cart(self):
        state = self.state()
        state.cart = [{'produto_id': 1, 'preco': .75, 'quantidade': 1}]
        original = copy.deepcopy(state.cart)
        with patch.object(payments, 'get_checkouts', AsyncMock(return_value=[])):
            await state._load_checkouts()
        self.assertTrue(state.checkout_recovery_ready)
        with patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(409, json={'message': 'Estoque insuficiente'}))) as request:
            await state.finalize_sale()
        request.assert_awaited_once()
        self.assertEqual(state.cart, original)
        self.assertTrue(state.sales_error)
        self.assertFalse(state.checkout_locked)
