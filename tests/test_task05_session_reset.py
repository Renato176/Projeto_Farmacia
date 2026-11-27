"""Actual Reflex state regressions; every external dependency is mocked."""
import unittest
from unittest.mock import AsyncMock, Mock, patch

from farmacia import payments, sessions
from farmacia.farmacia import LoginState


class RecoverySessionTests(unittest.IsolatedAsyncioTestCase):
    def state(self):
        state = LoginState(_reflex_internal_init=True)
        state._auth_token = 'local-placeholder'
        state._browser_session_id = 'local-session-placeholder'
        state.checkout_recovery_ready = True
        state.is_loading_checkouts = True
        state.checkout_recovery_error = 'previous recovery error'
        state.sales_error = state.checkout_recovery_error
        return state

    def assert_reset(self, state):
        self.assertFalse(state.checkout_recovery_ready)
        self.assertFalse(state.is_loading_checkouts)
        self.assertEqual(state.checkout_recovery_error, '')
        self.assertEqual(state.sales_error, '')

    async def test_new_login_requires_new_discovery_even_with_missing_credentials(self):
        state = self.state()
        with patch.object(sessions, 'store', return_value=Mock()):
            await state.handle_login()
        self.assert_reset(state)

    async def test_logout_clears_recovery_flags(self):
        state = self.state()
        with patch.object(sessions, 'store', return_value=Mock()):
            state.logout()
        self.assert_reset(state)

    async def test_failed_cookie_exchange_clears_recovery_flags(self):
        state = self.state()
        with patch.object(sessions, 'store', return_value=Mock()):
            state.session_ready(False)
        self.assert_reset(state)

    async def test_revoked_session_clears_recovery_flags(self):
        state = self.state()
        with patch.object(sessions, 'store', return_value=Mock(token=Mock(return_value=''))):
            state._restore_browser_session()
        self.assert_reset(state)

    async def test_actual_state_retry_failure_and_success_never_create_charge(self):
        state = self.state()
        state.is_loading_checkouts = False
        state.cart = [{'produto_id': 601, 'quantidade': 1}]
        with patch.object(payments, 'get_checkouts', AsyncMock(side_effect=ValueError('invalid page'))), \
                patch('farmacia.farmacia.xano.request', AsyncMock()) as request:
            await state.retry_checkout_recovery()
            await state.finalize_sale()
        self.assertFalse(state.checkout_recovery_ready)
        self.assertFalse(state.is_loading_checkouts)
        self.assertTrue(state.sales_error)
        request.assert_not_awaited()
        with patch.object(payments, 'get_checkouts', AsyncMock(return_value=[])) as read:
            await state.retry_checkout_recovery()
        read.assert_awaited_once_with('local-placeholder', all_pages=True)
        self.assertTrue(state.checkout_recovery_ready)
        self.assertEqual(state.checkout_recovery_error, '')
        self.assertEqual(state.sales_error, '')
        self.assertEqual(state.cart, [{'produto_id': 601, 'quantidade': 1}])

    async def test_paid_during_resume_reloads_and_restores_notice_without_clearing_new_cart(self):
        state = self.state()
        state.is_loading_checkouts = False
        paid = payments.validated_checkout(dict(id=501, status='paid', total_centavos=64, venda_id=701))

        async def read(*args, **kwargs):
            state.cart = [{'produto_id': 602, 'quantidade': 2}]
            return [paid]

        async def reload():
            state.sales_notice = ''

        with patch.object(payments, 'get_checkouts', AsyncMock(side_effect=read)), \
                patch.object(LoginState, 'load_sales', AsyncMock(side_effect=reload)) as refresh:
            await state.resume_checkout(501)
        refresh.assert_awaited_once()
        self.assertIn('501', state.sales_notice)
        self.assertIn('701', state.sales_notice)
        self.assertIn('0,64', state.sales_notice)
        self.assertEqual(state.cart, [{'produto_id': 602, 'quantidade': 2}])
