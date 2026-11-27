import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import AsyncMock, patch
from concurrent.futures import ThreadPoolExecutor

import httpx
from starlette.applications import Starlette

from farmacia import sessions, administration, xano
from farmacia.farmacia import LoginState
from reflex.istate.data import HeaderData, RouterData

USER = dict(id=50, name='Teste', email='test@example.invalid', perfil='administrador',
            status_funcionario='ativo', versao=1, loja_nome='Loja de teste')


class SessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'PHARMACY_SESSION_DB': str(Path(self.temp.name) / 'sessions.sqlite3')})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.temp.cleanup)
        self.store = sessions.store()

    async def test_session_survives_store_restart_but_not_expiry_or_tampering(self):
        with patch.object(sessions.time, 'time', return_value=100):
            sid, ticket = self.store.issue('private-xano-token', True)
            self.assertEqual(sessions.SessionStore(self.store.path).token(sid), 'private-xano-token')
            self.assertFalse(self.store.token(sid + 'x'))
            self.assertFalse(self.store.token('x' * 43))
        with patch.object(sessions.time, 'time', return_value=100 + sessions.LIFETIME):
            self.assertFalse(self.store.token(sid))
            self.assertIsNone(self.store.exchange(ticket))

    async def test_ticket_is_short_lived_and_single_use(self):
        sid, ticket = self.store.issue('credential', False)
        self.assertEqual(self.store.exchange(ticket)[0], sid)
        self.assertIsNone(self.store.exchange(ticket))
        _, expired = self.store.issue('credential2', True)
        with patch.object(sessions.time, 'time', return_value=time.time() + sessions.TICKET_LIFETIME + 1):
            self.assertIsNone(self.store.exchange(expired))

    async def test_concurrent_exchange_accepts_exactly_one_request(self):
        _, ticket = self.store.issue('server-only', True)
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _: sessions.SessionStore(self.store.path).exchange(ticket), [1, 2]))
        self.assertEqual(sum(result is not None for result in results), 1)

    async def test_unavailable_session_store_never_restores_credentials(self):
        state = LoginState(_reflex_internal_init=True)
        state.router = RouterData(headers=HeaderData(cookie=f'{sessions.COOKIE}=' + 'x' * 43))
        with patch.object(sessions.SessionStore, 'token', side_effect=OSError('unavailable')):
            state._restore_browser_session()
        self.assertFalse(state._auth_token)
        self.assertTrue(state.error_message)

    async def test_store_failure_does_not_leave_login_spinning_or_claim_logout(self):
        state = LoginState(_reflex_internal_init=True)
        state.email, state._password = USER['email'], 'fixture'
        with patch.object(sessions.SessionStore, 'revoke', side_effect=OSError('unavailable')):
            await state.handle_login()
            self.assertFalse(state.is_loading)
            self.assertFalse(state._auth_token)
            self.assertFalse(state._password)
            self.assertTrue(state.error_message)
            state._auth_token = 'existing'
            result = state.logout()
            self.assertEqual(state._auth_token, 'existing')
            self.assertIsNotNone(result)

    async def test_http_cookie_flags_and_origin_rejection(self):
        app = sessions.api_transformer(Starlette())
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='https://pharmacy.example') as client:
            for remember in (True, False):
                _, ticket = self.store.issue('secret-auth', remember)
                denied = await client.post('/auth/session/exchange', json={'ticket': ticket}, headers={'Origin': 'https://attacker.example'})
                self.assertEqual(denied.status_code, 403)
                response = await client.post('/auth/session/exchange', json={'ticket': ticket}, headers={'Origin': 'https://pharmacy.example'})
                self.assertEqual(response.status_code, 200)
                cookie = response.headers['set-cookie']
                for flag in ('HttpOnly', 'Secure', 'SameSite=lax', 'Path=/'):
                    self.assertIn(flag, cookie)
                self.assertEqual('Max-Age=' in cookie, remember)
                self.assertNotIn('secret-auth', cookie + response.text)
                repeated = await client.post('/auth/session/exchange', json={'ticket': ticket}, headers={'Origin': 'https://pharmacy.example'})
                self.assertEqual(repeated.status_code, 401)
            logged_out = await client.post('/auth/session/logout', headers={'Origin': 'https://pharmacy.example'})
            self.assertEqual(logged_out.status_code, 200)
            self.assertIn('Max-Age=0', logged_out.headers['set-cookie'])

    async def test_remote_http_never_receives_a_reusable_cookie(self):
        _, ticket = self.store.issue('secret', True)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=sessions.api_transformer(Starlette())), base_url='http://pharmacy.example') as client:
            response = await client.post('/auth/session/exchange', json={'ticket': ticket}, headers={'Origin': 'http://pharmacy.example'})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn('set-cookie', response.headers)

    async def test_revocation_blocks_stale_tokens_before_any_xano_request(self):
        sid, _ = self.store.issue('do-not-forward', True)
        self.store.revoke(sid)
        self.assertFalse(self.store.token(sid))
        with patch.object(httpx.AsyncClient, 'request', AsyncMock()) as network:
            response = await xano.request('POST', '/produto', auth_token='do-not-forward')
        self.assertEqual(response.status_code, 401)
        network.assert_not_awaited()

    async def test_fresh_state_restores_private_credential_and_checks_active_identity(self):
        for status in ('ativo', 'inativo'):
            sid, _ = self.store.issue('token-' + status, True)
            state = LoginState(_reflex_internal_init=True)
            state.router = RouterData(headers=HeaderData(cookie=f'{sessions.COOKIE}={sid}'))
            with patch.object(administration, 'identity', AsyncMock(return_value={**USER, 'status_funcionario': status})) as identity:
                await state.require_login()
            identity.assert_awaited_once_with('token-' + status)
            self.assertEqual(bool(state._auth_token), status == 'ativo')
            public = str(state.dict())
            self.assertNotIn('token-' + status, public)
            self.assertNotIn(sid, public)
            if status != 'ativo':
                self.assertFalse(self.store.token(sid))

    async def test_failed_browser_exchange_revokes_session(self):
        sid, _ = self.store.issue('token', True)
        state = LoginState(_reflex_internal_init=True)
        state._auth_token, state._browser_session_id = 'token', sid
        state.session_ready(False)
        self.assertFalse(state._auth_token)
        self.assertFalse(self.store.token(sid))
        self.assertTrue(state.error_message)

    async def test_denied_identity_clears_state_even_when_revocation_store_fails(self):
        state = LoginState(_reflex_internal_init=True)
        state._auth_token, state._browser_session_id = 'fixture-token', 'x' * 43
        state.staff_role, state.staff_name, state.shop_display_name = 'administrador', 'Teste', 'Loja de teste'
        with patch.object(sessions.SessionStore, 'token', return_value='fixture-token'), \
                patch.object(administration, 'identity', AsyncMock(side_effect=administration.AdministrationError('inativo', 403))), \
                patch.object(sessions.SessionStore, 'revoke', side_effect=OSError('unavailable')):
            result = await state.require_login()
        self.assertIsNotNone(result)
        self.assertFalse(state._auth_token)
        self.assertFalse(state._browser_session_id)
        self.assertFalse(state.staff_role)
        self.assertFalse(state.staff_name)
        self.assertFalse(state.shop_display_name)
        self.assertTrue(state.error_message)

    async def test_expired_current_session_clears_identity(self):
        sid, _ = self.store.issue('fixture-token', True)
        state = LoginState(_reflex_internal_init=True)
        state._auth_token, state._browser_session_id = 'fixture-token', sid
        state.staff_role, state.staff_name, state.shop_display_name = 'administrador', 'Teste', 'Loja de teste'
        with patch.object(sessions.time, 'time', return_value=time.time() + sessions.LIFETIME + 1):
            state._restore_browser_session()
        self.assertFalse(state._auth_token)
        self.assertFalse(state._browser_session_id)
        self.assertFalse(state.staff_role)
        self.assertFalse(state.staff_name)
        self.assertFalse(state.shop_display_name)
