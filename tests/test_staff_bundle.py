"""Regression checks on the generated deployment, without remote mutations."""
import json
from pathlib import Path
import re
import unittest
import tempfile

from xano.build_staff_bundle import build, RETIRED_SALES_WRITES

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'xano/staff-deployment'


class StaffDeploymentTests(unittest.TestCase):
    def test_legacy_sales_routes_cannot_write_even_for_active_staff(self):
        manifest = json.loads((BUNDLE / 'manifest.json').read_text(encoding='utf-8'))
        retired = [endpoint for endpoint in manifest['guarded'] if endpoint.get('retired')]
        self.assertEqual({(endpoint['route'], endpoint['verb']) for endpoint in retired}, RETIRED_SALES_WRITES)
        for endpoint in retired:
            source = (BUNDLE / endpoint['file']).read_text(encoding='utf-8')
            with self.subTest(route=endpoint['route']):
                self.assertIn('HTTP/1.1 410 Gone', source)
                self.assertIn('auth = "user"', source)
                self.assertNotIn('dblink', source)
                self.assertNotIn('$input.', source)
                self.assertNotRegex(source, r'\bdb\.(add|edit|delete|add_or_edit)\b')
                self.assertEqual(source.count('function.run'), 1)

    def test_rebuilding_retires_legacy_writes_and_keeps_remote_identities(self):
        with tempfile.TemporaryDirectory() as temporary:
            baseline, output = Path(temporary) / 'baseline', Path(temporary) / 'output'
            (baseline / 'table').mkdir(parents=True)
            (baseline / 'table/user.xs').write_text('table user {\n  schema {\n    int id\n  }\n  index = []\n}', encoding='utf-8')
            for index, (route, verb) in enumerate(sorted(RETIRED_SALES_WRITES)):
                destination = baseline / 'api/farmacia' / (route + '_POST.xs')
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(f'query "{route}" verb={verb} {{\n  auth = "user"\n  stack {{\n    db.add venda {{ data = $input }} as $sale\n  }}\n  response = $sale\n  guid = "legacy-{index}"\n}}', encoding='utf-8')
            manifest = build(baseline, output)
            self.assertEqual(len(manifest['guarded']), 3)
            for index, (route, _) in enumerate(sorted(RETIRED_SALES_WRITES)):
                source = (output / 'api/farmacia' / (route + '_POST.xs')).read_text(encoding='utf-8')
                self.assertIn(f'guid = "legacy-{index}"', source)
                self.assertIn('HTTP/1.1 410 Gone', source)
                self.assertNotIn('db.add venda', source)

    def test_every_manifest_endpoint_has_a_guard(self):
        manifest = json.loads((BUNDLE / 'manifest.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(manifest['guarded']), 27)
        for endpoint in manifest['guarded']:
            source = (BUNDLE / endpoint['file']).read_text(encoding='utf-8')
            with self.subTest(route=endpoint['route'], verb=endpoint['verb']):
                self.assertIn('function.run "Staff/authorize"', source)
                self.assertIn('admin: ' + str(endpoint['admin']).lower(), source)

    def test_authentication_audits_do_not_contain_user_records(self):
        for path in (BUNDLE / 'api/authentication').rglob('*.xs'):
            source = path.read_text(encoding='utf-8')
            with self.subTest(path=path.name):
                self.assertNotRegex(source, r'metadata\s*:\s*\$user\w*\b')
                self.assertNotRegex(source, r'\{user_id: \$user\.id\}\d')
        reset = (BUNDLE / 'api/authentication/reset/magic_link_login_POST.xs').read_text(encoding='utf-8')
        self.assertIn('metadata: {user_id: $user1.id}', reset)

    def test_signup_is_pending_without_operational_token(self):
        source = (BUNDLE / 'api/authentication/auth/signup_POST.xs').read_text(encoding='utf-8')
        self.assertNotIn('security.create_auth_token', source)
        self.assertIn('status_funcionario: "pendente"', source)
        self.assertIn('email     : $checked.value.email', source)
        self.assertIn('valid_signup', source)

    def test_writes_serialize_and_audit_in_the_transaction(self):
        for relative in ('api/farmacia/admin/funcionarios_POST.xs',
                         'api/farmacia/admin/funcionarios/funcionario_id_PATCH.xs'):
            source = (BUNDLE / relative).read_text(encoding='utf-8')
            with self.subTest(endpoint=relative):
                self.assertLess(source.index('db.transaction'), source.index('db.add_or_edit staff_lock'))
                self.assertLess(source.index('db.add_or_edit staff_lock'), source.index('db.add event_log'))
                self.assertEqual(source.count('function.run "Staff/authorize"'), 2)

    def test_staff_updates_use_explicit_xanoscript_data_objects(self):
        for relative in ('api/farmacia/me_PATCH.xs',
                         'api/farmacia/admin/funcionarios/funcionario_id_PATCH.xs'):
            source = (BUNDLE / relative).read_text(encoding='utf-8')
            with self.subTest(endpoint=relative):
                self.assertNotRegex(source, r'data\s*=\s*\$plan\.data')
                self.assertIn('name: $plan.data.name', source)
                self.assertIn('versao: $plan.data.versao', source)
        own_profile = (BUNDLE / 'api/farmacia/me_PATCH.xs').read_text(encoding='utf-8')
        self.assertNotIn('perfil: $plan.data.perfil', own_profile)

    def test_migration_is_explicit_and_not_a_public_endpoint(self):
        source = (BUNDLE / 'function/staff/bootstrap.xs').read_text(encoding='utf-8')
        self.assertNotIn('approved_admin_id == 50', source)
        self.assertIn('($admins|count) == 0', source)
        self.assertIn('$env.ASAAS_ENVIRONMENT == "sandbox"', source)
        self.assertIn('db.add event_log', source)

    def test_legacy_audit_history_does_not_expose_credential_metadata(self):
        source = (BUNDLE / 'api/event_logs/logs/user/my_events_GET.xs').read_text(encoding='utf-8')
        self.assertIn('function.run "Staff/authorize"', source)
        self.assertIn('["id", "created_at", "user_id", "action"]', source)

    def test_webhook_is_unchanged_and_financial_allowlist_is_preserved(self):
        self.assertFalse((BUNDLE / 'api/farmacia/webhooks/asaas_POST.xs').exists())
        source = (BUNDLE / 'api/farmacia/admin/pagamentos_GET.xs').read_text(encoding='utf-8')
        self.assertIn('PAYMENTS_ADMIN_USER_IDS', source)

    def test_all_embedded_javascript_is_syntactically_valid(self):
        import subprocess
        blocks = []
        for path in BUNDLE.rglob('*.xs'):
            source = path.read_text(encoding='utf-8')
            blocks.extend(json.loads(code) for code in re.findall(r'code\s*=\s*("(?:\\.|[^"\\])*")', source))
        script = 'const blocks = ' + json.dumps(blocks) + '; for (const code of blocks) new (Object.getPrototypeOf(async function(){}).constructor)(code);'
        result = subprocess.run(['node', '-'], input=script, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
