import unittest
from unittest.mock import AsyncMock, patch
import httpx
from farmacia import administration as api

USER = {'id': 50, 'name':'Responsável','email':'admin@example.invalid',
        'perfil':'administrador','status_funcionario':'ativo','versao':1}


class AdministrationClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_identity_preserves_only_a_safe_optional_shop_name(self):
        for raw, expected in [('  Farmacia\n Central\x00  ', 'Farmacia Central'),
                              ('L' * 150, 'L' * 120), (None, ''), ({'secret': 'private'}, ''), ('  ', '')]:
            with self.subTest(raw=raw), patch.object(api.xano, 'request', AsyncMock(
                    return_value=httpx.Response(200, json={**USER, 'loja_nome': raw, 'secret': 'private'}))):
                result = await api.identity('fixture-token')
            self.assertEqual(result['loja_nome'], expected)
            self.assertNotIn('secret', result)
            self.assertNotIn('loja_nome', api.staff({**USER, 'loja_nome': raw}))

    async def test_identity_is_authenticated_and_strips_credentials(self):
        with patch.object(api.xano,'request',AsyncMock(return_value=httpx.Response(200,json={
            **USER,'password':'HASH','password_reset':{'token':'SECRET'},'authToken':'SECRET'
        }))) as request:
            result = await api.identity('private-token')
        self.assertNotIn('password',result)
        self.assertNotIn('password_reset',result)
        self.assertNotIn('authToken',result)
        self.assertEqual(request.call_args.args,('GET','/me'))
        self.assertEqual(request.call_args.kwargs['auth_token'],'private-token')

    async def test_http_conflict_and_access_denied_are_not_success(self):
        for status in (401,403,404,409,429,500):
            with self.subTest(status=status), patch.object(api.xano,'request',AsyncMock(
                return_value=httpx.Response(status,json={'message':'PRIVATE_PROVIDER_DATA'})
            )), self.assertRaises(api.AdministrationError) as context:
                await api.call('token','PATCH','/me',payload={'name':'Outro','versao':0})
            self.assertEqual(context.exception.status,status)
            self.assertNotIn('PRIVATE_PROVIDER_DATA',str(context.exception))

    async def test_missing_token_never_calls_backend(self):
        with patch.object(api.xano,'request',AsyncMock()) as request, self.assertRaises(api.AdministrationError):
            await api.call('','GET','/admin/funcionarios')
        request.assert_not_awaited()

    async def test_last_administrator_conflict_has_an_actionable_safe_message(self):
        message = 'Mantenha pelo menos um administrador ativo.'
        with patch.object(api.xano, 'request', AsyncMock(return_value=httpx.Response(409, json={'message': message}))), \
                self.assertRaises(api.AdministrationError) as context:
            await api.call('fixture-token', 'PATCH', '/admin/funcionarios/50')
        self.assertEqual(str(context.exception), message)

    async def test_transport_failure_is_not_converted_to_success(self):
        with patch.object(api.xano,'request',AsyncMock(side_effect=httpx.ConnectError('offline'))), self.assertRaises(httpx.RequestError):
            await api.identity('token')

    def test_unknown_permissions_and_bad_version_are_rejected(self):
        for extra in ({'versao':True},{'perfil':'owner'},{'status_funcionario':'approved'},{'id':True}):
            with self.subTest(extra=extra),self.assertRaises(api.AdministrationError):
                api.staff({**USER,**extra})

    def test_store_projection_and_version_validation(self):
        result=api.store({'nome_exibicao':'Loja','telefone':'','endereco':'','versao':0,'status':'nao_configurada','secret':'S'})
        self.assertNotIn('secret',result)
        for extra in ({'versao':True},{'versao':-1},{'telefone':None}):
            with self.subTest(extra=extra),self.assertRaises(api.AdministrationError):
                api.store({**result,**extra})

    def test_staff_requires_usable_name_and_email(self):
        for extra in ({'name': None}, {'name': ' '}, {'email': []}, {'email': ''}):
            with self.subTest(extra=extra), self.assertRaises(api.AdministrationError):
                api.staff({**USER, **extra})

    def test_staff_page_is_validated_before_consumption(self):
        page = {'items': [USER], 'page': 1, 'next_page': None, 'total': 1}
        rows, total, following = api.staff_page(page, 1)
        self.assertEqual((rows[0]['id'], total, following), (50, 1, 0))
        for extra in ({'page': True}, {'page': 2}, {'total': -1}, {'total': True},
                      {'next_page': True}, {'next_page': 3}, {'items': [USER, USER]},
                      {'items': [USER] * 21, 'total': 21}, {'total': 0},
                      {'items': [{**USER, 'password': 'HASH', 'name': None}]}):
            with self.subTest(extra=extra), self.assertRaises(api.AdministrationError):
                api.staff_page({**page, **extra}, 1)
