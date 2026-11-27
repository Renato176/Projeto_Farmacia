"""Prepare product classification changes from fresh Xano definitions, without publishing."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT.parent / 'farmacia/medicine_catalog.json').read_text(encoding='utf-8'))
NOTES = 'observacoes_farmaceuticas'
FIELDS = [*CATALOG, NOTES]
LOGIC = (ROOT / 'logic/medicine.js').read_text(encoding='utf-8').split("if (typeof module")[0]


def check(input_value, existing):
    code = 'const catalog = ' + json.dumps(CATALOG, ensure_ascii=False) + ';\n' + LOGIC
    code += f'\nreturn validateMedicineClassification({input_value},{existing},catalog);'
    return '''api.lambda {
  code = ''' + json.dumps(code, ensure_ascii=False) + '''
  timeout = 5
} as $classification
precondition ($classification.ok) {
  error_type = "inputerror"
  error = $classification.message
}
'''


def build(baseline, output):
    baseline, output = Path(baseline).resolve(), Path(output).resolve()
    if baseline == output or baseline in output.parents:
        raise ValueError('Use um destino separado da base.')
    written = []

    def write(relative, content):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding='utf-8')
        written.append(relative)

    schema = (baseline / 'table/produto.xs').read_text(encoding='utf-8')
    if any(re.search(r'\b' + field + r'\??\s*(?:\{|filters|\n)', schema) for field in FIELDS):
        raise ValueError('Schema já contém campos farmacêuticos; revise a migração antes de regenerar.')
    declarations = '\n'.join('    enum ' + field + '? {\n      values = ' + json.dumps(list(definition['values']), ensure_ascii=False) + '\n    }'
                             for field, definition in CATALOG.items())
    declarations += '\n    text? ' + NOTES + '? filters=trim|max:500\n'
    schema, count = re.subn(r'(?m)^    int id\b', declarations + '    int id', schema, count=1)
    if count != 1:
        raise ValueError('Schema de produto inesperado.')
    write('table/produto.xs', schema)

    relative = 'api/farmacia/produto_POST.xs'
    source = (baseline / relative).read_text(encoding='utf-8')
    if 'Staff/authorize' not in source or 'admin: true' not in source:
        raise ValueError('Guarda administrativa ausente; preserve a migração de acesso.')
    source, count = re.subn(r'(?m)^    db.add produto \{', lambda _: check('$input', '{}') + '\n    db.add produto {', source, count=1)
    if count != 1:
        raise ValueError('Criação de produto inesperada.')
    anchor = '        categoria_id      : $input.categoria_id'
    if anchor not in source:
        raise ValueError('Campos de criação inesperados.')
    source = source.replace(anchor, anchor + '\n' + '\n'.join('        ' + field + ': $classification.data.' + field for field in FIELDS), 1)
    write(relative, source)

    for verb in ('PATCH', 'PUT'):
        relative = f'api/farmacia/produto/produto_id_{verb}.xs'
        source = (baseline / relative).read_text(encoding='utf-8')
        if 'Staff/authorize' not in source or 'admin: true' not in source or 'db.transaction' not in source:
            raise ValueError('Guarda administrativa/transação ausente.')
        source = source.replace('  input {', '  input {\n' + '\n'.join('    text? ' + field + '?' for field in FIELDS), 1)
        source, count = re.subn(r'(?m)^        db.patch produto \{', lambda _: check('$var.raw_input', '$var.product') + '\n        db.patch produto {', source, count=1)
        if count != 1:
            raise ValueError('Edição de produto inesperada.')
        anchor = 'data = {atualizado_em: "now"}'
        if anchor not in source:
            raise ValueError('Atualização de timestamp inesperada.')
        source = source.replace(anchor, 'data = {atualizado_em: "now", ' + ', '.join(field + ': $classification.data.' + field for field in FIELDS) + '}', 1)
        write(relative, source)

    manifest = {'baseline': str(baseline), 'files': written, 'records_imported': False, 'environment_imported': False,
                'existing_products': 'Campos novos permanecem sem classificação até conferência; não há inferência pelo nome.'}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('output')
    args = parser.parse_args()
    result = build(args.baseline, args.output)
    print(f"Prepared {len(result['files'])} definitions. No remote writes.")
