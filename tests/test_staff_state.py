import json
import subprocess
import unittest
from unittest.mock import AsyncMock, patch

from farmacia import administration as api
from farmacia.admin_state import AdministrationState, DIRTY_GUARD

USER = {'id': 50, 'name': 'Responsável', 'email': 'admin@example.invalid',
        'perfil': 'administrador', 'status_funcionario': 'ativo', 'versao': 1}


async def consume(generator):
    async for _ in generator:
        pass


class StaffStateTests(unittest.IsolatedAsyncioTestCase):
    def state(self):
        state = AdministrationState(_reflex_internal_init=True)
        state.can_admin = True
        state.rows = [USER.copy()]
        return state

    async def test_network_failure_preserves_draft_and_idempotency_key(self):
        import httpx
        state = self.state()
        state.create_employee()
        state.employee_name, state.employee_email = 'Nova pessoa', 'new@example.invalid'
        key = state._create_key
        with patch.object(AdministrationState, '_context', AsyncMock(return_value='private-token')), \
                patch.object(api, 'call', AsyncMock(side_effect=httpx.ConnectError('offline'))):
            await consume(state.save_employee())
        self.assertTrue(state.show_editor)
        self.assertEqual(state.employee_name, 'Nova pessoa')
        self.assertEqual(state._create_key, key)
        self.assertFalse(state.busy)
        self.assertFalse(state.notice)

    async def test_conflict_preserves_draft_until_explicit_reload(self):
        state = self.state()
        state.edit_employee(50)
        state.employee_name = 'Minha edição'
        state.show_confirmation = True
        with patch.object(AdministrationState, '_context', AsyncMock(return_value='private-token')), \
                patch.object(api, 'call', AsyncMock(side_effect=api.AdministrationError('Conflito', 409))):
            await consume(state.save_employee())
        self.assertEqual(state.employee_name, 'Minha edição')
        self.assertEqual(state.editing_version, 1)
        self.assertTrue(state.employee_conflict)
        self.assertFalse(state.show_confirmation)
        page = {'items': [{**USER, 'name': 'Edição remota', 'versao': 2}],
                'page': 1, 'next_page': None, 'total': 1}
        with patch.object(AdministrationState, '_context', AsyncMock(return_value='private-token')), \
                patch.object(api, 'call', AsyncMock(return_value=page)):
            await consume(state.reload_employee())
        self.assertEqual((state.employee_name, state.editing_version), ('Edição remota', 2))
        self.assertFalse(state.employee_conflict)

    async def test_revoked_access_hides_list_and_dialogs(self):
        state = self.state()
        state.edit_employee(50)
        with patch.object(AdministrationState, '_context', AsyncMock(
                side_effect=api.AdministrationError('Acesso negado', 403))):
            await consume(state.save_employee())
        self.assertFalse(state.can_admin)
        self.assertFalse(state.show_editor)
        self.assertEqual(state.rows, [])

    async def test_failed_pagination_restores_last_loaded_page(self):
        state = self.state()
        state.page = 2
        with patch.object(AdministrationState, '_context', AsyncMock(return_value='private-token')), \
                patch.object(api, 'call', AsyncMock(side_effect=api.AdministrationError('Falha'))):
            await consume(state.load_employees())
        self.assertEqual(state.page, 1)
        self.assertEqual(state.rows, [USER])

    def test_busy_filters_cannot_change_an_inflight_request(self):
        state = self.state()
        state.busy = True
        state.change_role_filter('operador')
        state.change_status_filter('inativo')
        state.search()
        state.change_page(1)
        self.assertEqual((state.role_filter, state.status_filter, state.page),
                         ('Todos os perfis', 'Todos os estados', 1))

    def test_dirty_logout_is_cancelled_before_reflex_receives_the_click(self):
        script = r'''
const assert = require('node:assert/strict');
const vm = require('node:vm');
const source = GUARD_SOURCE;
function click({dirty=true, accept=false, label='Sair', anchor=false}={}) {
    let capture, prompts=0, logoutEvents=0, stopped=false, prevented=false;
    const context = {
        window: {addEventListener(){}},
        document: {addEventListener(type, callback, useCapture) {
            assert.equal(type, 'click'); assert.equal(useCapture, true); capture=callback;
        }},
        location: {href:'http://localhost/configuracoes'},
        confirm() {prompts++; return accept;}
    };
    vm.runInNewContext(source, context);
    context.window.__pharmacySettingsDirty=dirty;
    const button={textContent:label, getAttribute(){return null;}};
    capture({target:{closest(selector){
        return selector==='a[href]' ? (anchor ? {href:'http://localhost/estoque'} : null) : button;
    }}, preventDefault(){prevented=true;}, stopImmediatePropagation(){stopped=true;}});
    // React's delegated root handler receives only clicks that pass document capture.
    if (!stopped && label==='Sair') logoutEvents++;
    return {prompts,logoutEvents,stopped,prevented,dirty:context.window.__pharmacySettingsDirty};
}
assert.deepEqual(click(), {prompts:1,logoutEvents:0,stopped:true,prevented:true,dirty:true});
assert.deepEqual(click({accept:true}), {prompts:1,logoutEvents:1,stopped:false,prevented:false,dirty:false});
assert.deepEqual(click({dirty:false}), {prompts:0,logoutEvents:1,stopped:false,prevented:false,dirty:false});
assert.equal(click({label:'Salvar'}).prompts, 0);
assert.equal(click({label:'Estoque',anchor:true}).stopped, true);
'''.replace('GUARD_SOURCE', json.dumps(DIRTY_GUARD))
        result = subprocess.run(['node', '-'], input=script, text=True,
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
