"""Patch only reviewed refund lambdas in a fresh, records-free Xano export."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import textwrap

ROOT = Path(__file__).resolve().parent
BLOCK = re.compile(r'\bcode\s*=\s*("""[\s\S]*?"""|"(?:\\.|[^"\\])*")')
ROUTES = {
    'admin/pagamentos': 'GET',
    'admin/pagamentos/auditoria': 'GET',
    'admin/pagamentos/conciliar': 'GET',
    'admin/pagamentos/estornar': 'POST',
    'admin/pagamentos/estornos/conciliar': 'POST',
}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def build(snapshot, output):
    source = Path(snapshot).read_text(encoding='utf-8')
    docs = re.split(r'\n---\s*\n', source)
    reconciliation = (ROOT / 'logic/reconciliation.js').read_text(encoding='utf-8').strip()
    refunds = (ROOT / 'logic/refund_payment.js').read_text(encoding='utf-8').strip()
    replacements = {
        'return isPaymentsAdmin(': reconciliation + '\nreturn isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);',
        'return await reconcilePayment(': reconciliation + '\nreturn await reconcilePayment($var.checkout,$env.ASAAS_API_KEY);',
        'return await requestRefund(': refunds + '\nreturn await requestRefund($var.checkout,$input.valor_centavos,$input.operation_key,$env.ASAAS_API_KEY);',
        'return await reconcileRefund(': refunds + '\nreturn await reconcileRefund($var.checkout,$var.operation.payload,$env.ASAAS_API_KEY);',
    }
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {'files': [], 'changes': [], 'records_imported': False, 'environment_imported': False}
    for route, verb in ROUTES.items():
        matches = [doc for doc in docs if re.search(r'query\s+"' + re.escape(route) + r'"\s+verb=' + verb + r'\b', doc)]
        if len(matches) != 1:
            raise ValueError(f'Expected one current endpoint: {verb} {route}')
        before = matches[0]
        if 'function.run "Staff/authorize"' not in before or 'admin: true' not in before:
            raise ValueError(f'Current staff guard missing: {route}')
        seen = []

        def patch(match):
            literal = match[1]
            code = textwrap.dedent(literal[3:-3]).strip() if literal.startswith('"""') else json.loads(literal)
            keys = [key for key in replacements if key in code]
            if not keys:
                return match[0]
            if len(keys) != 1 or keys[0] in seen:
                raise ValueError(f'Ambiguous lambda: {route}')
            seen.append(keys[0])
            return 'code = ' + json.dumps(replacements[keys[0]], ensure_ascii=False)

        after = BLOCK.sub(patch, before)
        expected = ['return isPaymentsAdmin(']
        if route.endswith('/estornar'):
            expected.append('return await requestRefund(')
        elif route.endswith('/estornos/conciliar'):
            expected.append('return await reconcileRefund(')
        elif route == 'admin/pagamentos/conciliar':
            expected.append('return await reconcilePayment(')
        if sorted(seen) != sorted(expected):
            raise ValueError(f'Unexpected lambda set: {route}: {seen}')
        if BLOCK.sub('code = __LAMBDA__', before) != BLOCK.sub('code = __LAMBDA__', after):
            raise ValueError('Modification outside lambda')
        relative = route.replace('/', '_') + '_' + verb + '.xs'
        (out / relative).write_text(after, encoding='utf-8')
        manifest['files'].append(relative)
        manifest['changes'].append({'route': route, 'verb': verb, 'lambdas': len(seen),
                                    'before_sha256': digest(before), 'after_sha256': digest(after),
                                    'outside_lambdas_unchanged': True})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('output')
    args = parser.parse_args()
    result = build(args.snapshot, args.output)
    print(json.dumps({'definitions': len(result['files']), 'lambdas': sum(c['lambdas'] for c in result['changes']),
                      'outside_lambdas_unchanged': True}))
