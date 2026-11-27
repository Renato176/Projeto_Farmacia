import unittest
import os
from pathlib import Path
import tempfile
from unittest.mock import AsyncMock, patch
import httpx

from farmacia import administration, xano
from farmacia.farmacia import LoginState
from farmacia.admin_state import AdministrationState

USER = {'id': 50, 'name': 'Responsável', 'email': 'admin@example.invalid',
        'perfil': 'administrador', 'status_funcionario': 'ativo', 'versao': 1}


class StaffAuthenticationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        environment = patch.dict(os.environ, {'PHARMACY_SESSION_DB': str(Path(temporary.name) / 'sessions.sqlite3')})
        environment.start()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(environment.stop)

    async def test_administration_context_refreshes_shop_name_for_other_sessions(self):
        login = self.state()
        login._auth_token = 'fixture-token'
        state = AdministrationState(_reflex_internal_init=True)
        with patch.object(AdministrationState, 'get_state', AsyncMock(return_value=login)), \
                patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'loja_nome': 'Nome atualizado'})):
            token = await state._context(admin=True)
        self.assertEqual(token, 'fixture-token')
        self.assertEqual(login.shop_display_name, 'Nome atualizado')

    async def test_login_and_refresh_update_shop_name_and_legacy_identity_clears_it(self):
        state = self.state()
        with patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(200, json={'authToken': 'fixture-token'}))), \
                patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'loja_nome': 'Farmacia Central'})):
            await state.handle_login()
        self.assertEqual(state.shop_display_name, 'Farmacia Central')
        with patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'loja_nome': 'Novo nome'})):
            await state.require_login()
        self.assertEqual(state.shop_display_name, 'Novo nome')
        with patch.object(administration, 'identity', AsyncMock(return_value=USER)):
            await state.require_login()
        self.assertEqual(state.shop_display_name, '')

    def state(self):
        state = LoginState(_reflex_internal_init=True)
        state.email, state._password = USER['email'], 'Fixture123'
        return state

    async def test_only_active_identity_opens_a_session(self):
        for status in ('ativo', 'pendente', 'inativo'):
            state = self.state()
            with self.subTest(status=status), \
                    patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(200, json={'authToken': 'fixture-token'}))), \
                    patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'status_funcionario': status})):
                await state.handle_login()
                self.assertEqual(bool(state._auth_token), status == 'ativo')
                if status != 'ativo':
                    self.assertTrue(state.error_message)

    async def test_public_signup_does_not_use_returned_token(self):
        state = self.state()
        state.register_name, state.register_email, state._register_password = USER['name'], USER['email'], 'Fixture123'
        with patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(200, json={'authToken': 'legacy-token'}))):
            result = await state.handle_register()
        self.assertIsNone(result)
        self.assertFalse(state._auth_token)
        self.assertFalse(state._register_password)
        self.assertIn('aprovação', state.register_notice)

    async def test_old_session_is_removed_when_backend_revokes_access(self):
        state = self.state()
        state._auth_token, state.staff_role = 'old-token', 'administrador'
        state.shop_display_name = 'Nome antigo'
        with patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'status_funcionario': 'inativo'})):
            await state.require_login()
        self.assertFalse(state._auth_token)
        self.assertFalse(state.staff_role)
        self.assertFalse(state.shop_display_name)

    async def test_unavailable_identity_never_reuses_an_existing_session(self):
        state = self.state()
        state._auth_token, state.staff_role = 'previous-token', 'administrador'
        with patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(200, json={'authToken': 'new-token'}))), \
                patch.object(administration, 'identity', AsyncMock(side_effect=httpx.ConnectError('offline'))):
            await state.handle_login()
        self.assertFalse(state._auth_token)
        self.assertFalse(state.staff_role)
