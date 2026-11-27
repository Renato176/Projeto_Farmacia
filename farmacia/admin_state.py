"""Reflex handlers for staff and settings. All writes use authenticated Xano APIs."""
from uuid import uuid4

import httpx
import reflex as rx

from farmacia import administration as api


DIRTY_GUARD = """(()=>{window.__pharmacySettingsDirty=true;if(window.__pharmacySettingsGuard)return;
window.__pharmacySettingsGuard=true;window.addEventListener('beforeunload',e=>{if(window.__pharmacySettingsDirty){e.preventDefault();e.returnValue='';}});
document.addEventListener('click',e=>{if(!window.__pharmacySettingsDirty)return;
const a=e.target.closest?.('a[href]'),button=e.target.closest?.('button,[role="button"]');
const logout=button&&(button.getAttribute('aria-label')||button.textContent||'').trim().toLocaleLowerCase('pt-BR')==='sair';
if(!logout&&(!a||a.href===location.href))return;
if(!confirm('Descartar as alterações não salvas e sair?')){e.preventDefault();e.stopImmediatePropagation();}else window.__pharmacySettingsDirty=false;},true);})()"""


class AdministrationState(rx.State):
    profile: dict = {}
    can_admin: bool = False
    ready: bool = False
    busy: bool = False
    error: str = ""
    notice: str = ""
    rows: list[dict] = []
    page: int = 1
    next_page: int = 0
    total: int = 0
    query: str = ""
    role_filter: str = "Todos os perfis"
    status_filter: str = "Todos os estados"
    show_editor: bool = False
    show_confirmation: bool = False
    editing_id: int = 0
    editing_version: int = 0
    employee_name: str = ""
    employee_email: str = ""
    employee_role: str = "operador"
    employee_status: str = "pendente"
    employee_conflict: bool = False
    _loaded_page: int = 1
    _create_key: str = ""
    own_name: str = ""
    shop_name: str = ""
    shop_phone: str = ""
    shop_address: str = ""
    shop_version: int = 0
    shop_configured: bool = False
    _shop_original: dict = {}
    show_discard: bool = False
    integration_status: dict = {}

    @rx.event
    def clear_session(self):
        self.reset()
        return rx.call_script('window.__pharmacySettingsDirty=false')

    @rx.event
    def set_employee_name(self, value: str):
        self.employee_name = value

    @rx.event
    def set_employee_email(self, value: str):
        self.employee_email = value

    @rx.event
    def set_employee_role(self, value: str):
        self.employee_role = value

    @rx.event
    def set_employee_status(self, value: str):
        self.employee_status = value

    @rx.event
    def set_show_editor(self, value: bool):
        if not self.busy:
            self.show_editor = value

    @rx.event
    def set_show_confirmation(self, value: bool):
        if not self.busy:
            self.show_confirmation = value

    async def _context(self, admin=False):
        from farmacia.farmacia import LoginState
        login = await self.get_state(LoginState)
        login._restore_browser_session()
        if not login._auth_token:
            raise api.AdministrationError('Entre na sua conta para continuar.', 401)
        identity = await api.identity(login._auth_token)
        if identity['status_funcionario'] != 'ativo':
            raise api.AdministrationError('Seu acesso aguarda aprovação ou foi inativado.', 403)
        self.profile = identity
        self.can_admin = identity['perfil'] == 'administrador'
        login.staff_role = identity['perfil']
        login.staff_name = identity['name']
        login.shop_display_name = identity.get('loja_nome', '')
        if admin and not self.can_admin:
            raise api.AdministrationError('Somente administradores podem acessar esta seção.', 403)
        return login._auth_token

    def _failed(self, error):
        self.error = str(error) if isinstance(error, api.AdministrationError) else 'Não foi possível conectar ao servidor. Seus dados foram preservados.'
        if isinstance(error, api.AdministrationError) and error.status in (401, 403):
            self.ready = False
            self.can_admin = False
            self.rows = []
            self.profile = {}
            self.integration_status = {}
            self.show_editor = self.show_confirmation = False
        if isinstance(error, api.AdministrationError) and error.status == 409 and self.show_editor:
            self.employee_conflict = bool(self.editing_id) and str(error) != 'Mantenha pelo menos um administrador ativo.'
            self.show_confirmation = False

    async def _employees(self, token):
        data = await api.call(token, 'GET', '/admin/funcionarios', params={
            'page': self.page, 'q': self.query.strip(),
            'perfil': '' if self.role_filter == 'Todos os perfis' else self.role_filter,
            'status': '' if self.status_filter == 'Todos os estados' else self.status_filter,
        })
        self.rows, self.total, self.next_page = api.staff_page(data, self.page)
        self._loaded_page = self.page
        self.ready = True

    @rx.event
    async def load_employees(self):
        if self.busy:
            return
        self.busy, self.error, self.notice = True, '', ''
        self.ready = False
        yield
        try:
            token = await self._context(admin=True)
            await self._employees(token)
        except (httpx.RequestError, ValueError) as error:
            self.page = self._loaded_page
            self._failed(error)
        finally:
            self.busy = False

    @rx.event
    def change_query(self, value: str):
        self.query = value[:120]

    @rx.event
    def change_role_filter(self, value: str):
        if self.busy:
            return
        self.role_filter = value
        self.page = 1
        return AdministrationState.load_employees

    @rx.event
    def change_status_filter(self, value: str):
        if self.busy:
            return
        self.status_filter = value
        self.page = 1
        return AdministrationState.load_employees

    @rx.event
    def search(self):
        if self.busy:
            return
        self.page = 1
        return AdministrationState.load_employees

    @rx.event
    def clear_filters(self):
        if self.busy:
            return
        self.query, self.role_filter, self.status_filter = '', 'Todos os perfis', 'Todos os estados'
        self.page = 1
        return AdministrationState.load_employees

    @rx.event
    def change_page(self, direction: int):
        if self.busy:
            return
        self.page = self.next_page if direction > 0 and self.next_page else max(1, self.page - 1)
        return AdministrationState.load_employees

    @rx.event
    def create_employee(self):
        if not self.can_admin or self.busy:
            return
        self.editing_id, self.editing_version = 0, 0
        self.employee_name = self.employee_email = ''
        self.employee_role, self.employee_status = 'operador', 'pendente'
        self._create_key = str(uuid4())
        self.employee_conflict = False
        self.error, self.notice, self.show_editor = '', '', True

    @rx.event
    def edit_employee(self, identifier: int):
        if self.busy or not self.can_admin:
            return
        row = next((row for row in self.rows if row['id'] == identifier), None)
        if row is None:
            return
        self.editing_id, self.editing_version = row['id'], row['versao']
        self.employee_name, self.employee_email = row['name'], row['email']
        self.employee_role, self.employee_status = row['perfil'], row['status_funcionario']
        self.employee_conflict = False
        self.error, self.notice, self.show_editor = '', '', True

    @rx.event
    def close_editor(self):
        if not self.busy:
            self.show_editor = False
            self.show_confirmation = False

    @rx.event
    def request_save_employee(self):
        if self.busy or not self.can_admin or self.employee_conflict:
            return
        if not self.employee_name.strip() or len(self.employee_name.strip()) > 120:
            self.error = 'Informe o nome com até 120 caracteres.'
            return
        if not self.editing_id and ('@' not in self.employee_email or not self.employee_email.strip()):
            self.error = 'Informe um e-mail válido.'
            return
        if self.editing_id:
            self.show_confirmation = True
        else:
            return AdministrationState.save_employee

    @rx.event
    async def reload_employee(self):
        """Explicitly discard the conflicted draft, then reopen the current record."""
        if self.busy or not self.editing_id:
            return
        identifier = self.editing_id
        self.busy, self.error = True, ''
        yield
        try:
            token = await self._context(admin=True)
            # The current record may have moved outside the active search or page.
            data = await api.call(token, 'GET', '/admin/funcionarios', params={
                'page': 1, 'q': self.employee_email, 'perfil': '', 'status': ''})
            rows, _, _ = api.staff_page(data, 1)
            row = next((row for row in rows if row['id'] == identifier), None)
            if row is None:
                raise api.AdministrationError('Funcionário não encontrado. Feche a edição e atualize a lista.')
            self.employee_name, self.employee_role = row['name'], row['perfil']
            self.employee_status, self.editing_version = row['status_funcionario'], row['versao']
            self.employee_conflict = False
            self.notice = 'Versão atual carregada. Confira os dados antes de salvar.'
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False

    @rx.event
    async def save_employee(self):
        if self.busy or self.employee_conflict or not self.show_editor:
            return
        self.busy, self.error, self.notice = True, '', ''
        yield
        try:
            token = await self._context(admin=True)
            payload = {'name': self.employee_name.strip(), 'perfil': self.employee_role}
            if self.editing_id:
                payload.update(versao=self.editing_version, status_funcionario=self.employee_status)
                endpoint, method = f'/admin/funcionarios/{self.editing_id}', 'PATCH'
            else:
                payload.update(email=self.employee_email.strip().lower(), operation_key=self._create_key)
                endpoint, method = '/admin/funcionarios', 'POST'
            saved = api.staff(await api.call(token, method, endpoint, payload=payload))
            if self.editing_id and saved['id'] != self.editing_id:
                raise api.AdministrationError('A resposta não corresponde ao funcionário editado.')
            self.show_editor = self.show_confirmation = False
            self.notice = 'Funcionário atualizado.' if self.editing_id else 'Cadastro pendente criado. O funcionário deve usar Recuperar senha para definir sua senha; a aprovação de acesso é separada.'
            self._create_key = ''
            # Recheck permissions after self-inactivation or role change.
            token = await self._context(admin=True)
            await self._employees(token)
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False

    @rx.event
    async def load_settings(self):
        if self.busy:
            return
        self.busy, self.error, self.notice, self.ready = True, '', '', False
        yield
        try:
            token = await self._context()
            self.own_name = self.profile['name']
            if self.can_admin:
                shop = api.store(await api.call(token, 'GET', '/admin/configuracoes/loja'))
                self._apply_shop(shop)
            self.ready = True
            yield rx.call_script('window.__pharmacySettingsDirty=false')
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False

    def _apply_shop(self, shop):
        self._shop_original = shop
        self.shop_name, self.shop_phone, self.shop_address = shop['nome_exibicao'], shop['telefone'], shop['endereco']
        self.shop_version = shop['versao']
        self.shop_configured = shop.get('status') != 'nao_configurada'

    @rx.var
    def profile_dirty(self) -> bool:
        return bool(self.profile) and self.own_name != self.profile.get('name', '')

    @rx.var
    def shop_dirty(self) -> bool:
        return bool(self._shop_original) and any((self.shop_name != self._shop_original.get('nome_exibicao', ''),
            self.shop_phone != self._shop_original.get('telefone', ''), self.shop_address != self._shop_original.get('endereco', '')))

    @rx.event
    def change_own_name(self, value: str):
        self.own_name = value
        return rx.call_script(DIRTY_GUARD)

    @rx.event
    def change_shop_name(self, value: str):
        self.shop_name = value
        return rx.call_script(DIRTY_GUARD)

    @rx.event
    def change_shop_phone(self, value: str):
        self.shop_phone = value
        return rx.call_script(DIRTY_GUARD)

    @rx.event
    def change_shop_address(self, value: str):
        self.shop_address = value
        return rx.call_script(DIRTY_GUARD)

    @rx.event
    def request_discard(self):
        self.show_discard = True

    @rx.event
    def cancel_discard(self):
        self.show_discard = False

    @rx.event
    def discard(self):
        self.own_name = self.profile.get('name', '')
        if self._shop_original:
            self._apply_shop(self._shop_original)
        self.show_discard = False
        return rx.call_script('window.__pharmacySettingsDirty=false')

    @rx.event
    async def save_profile(self):
        if self.busy or not self.profile_dirty:
            return
        if not self.own_name.strip() or len(self.own_name.strip()) > 120:
            self.error = 'Informe o nome com até 120 caracteres.'
            return
        self.busy, self.error, self.notice = True, '', ''
        # Capture original version before rechecking authorization.
        version, name = self.profile['versao'], self.own_name.strip()
        yield
        try:
            token = await self._context()
            saved = api.staff(await api.call(token, 'PATCH', '/me', payload={'name': name, 'versao': version}))
            if saved['id'] != self.profile['id']:
                raise api.AdministrationError('A resposta não corresponde à sua conta.')
            self.profile, self.own_name = saved, saved['name']
            from farmacia.farmacia import LoginState
            login = await self.get_state(LoginState)
            login.staff_name = saved['name']
            self.notice = 'Seu nome foi atualizado.'
            if not self.shop_dirty:
                yield rx.call_script('window.__pharmacySettingsDirty=false')
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False

    @rx.event
    async def save_shop(self):
        if self.busy or not self.shop_dirty:
            return
        self.busy, self.error, self.notice = True, '', ''
        payload = {'nome_exibicao': self.shop_name.strip(), 'telefone': self.shop_phone.strip(),
                   'endereco': self.shop_address.strip(), 'versao': self.shop_version}
        yield
        try:
            token = await self._context(admin=True)
            self._apply_shop(api.store(await api.call(token, 'PATCH', '/admin/configuracoes/loja', payload=payload)))
            from farmacia.farmacia import LoginState
            login = await self.get_state(LoginState)
            login.shop_display_name = self.shop_name
            self.notice = 'Dados da loja atualizados.'
            if not self.profile_dirty:
                yield rx.call_script('window.__pharmacySettingsDirty=false')
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False

    @rx.event
    async def check_integrations(self):
        if self.busy:
            return
        self.busy, self.error, self.notice = True, '', ''
        yield
        try:
            token = await self._context(admin=True)
            result = await api.call(token, 'GET', '/admin/configuracoes/integracoes')
            allowed = {'xano', 'asaas', 'ambiente', 'verificado_em', 'desconto_percentual', 'desconto_regra', 'producao_liberada', 'observacao'}
            if set(result) - allowed or result.get('producao_liberada') is not False or result.get('desconto_percentual') != 14:
                raise api.AdministrationError('Diagnóstico inválido. Nenhuma configuração foi alterada.')
            self.integration_status = result
        except (httpx.RequestError, ValueError) as error:
            self._failed(error)
        finally:
            self.busy = False
