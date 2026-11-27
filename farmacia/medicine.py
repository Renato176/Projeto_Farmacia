"""Independent catalog attributes; classification is entered after verification."""
import json
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name('medicine_catalog.json').read_text(encoding='utf-8'))
FIELDS = tuple(CATALOG)
CONTROLLED = frozenset(CATALOG['lista_controle']['values']) - {'nao_informado', 'nao_controlado'}
SPECIAL_RECIPES = frozenset({'controle_especial', 'notificacao_a', 'notificacao_b', 'notificacao_b2', 'retinoides', 'talidomida', 'especial_outro'})
NOTES = 'observacoes_farmaceuticas'


def code_for(field, label):
    return next((code for code, text in CATALOG[field]['values'].items() if text == label), '')


def label_for(field, code):
    definition = CATALOG[field]
    return definition['values'].get(code, definition['values'][definition['default']])


def validate(values, existing=None):
    existing = existing or {}
    result = {}
    for field, definition in CATALOG.items():
        value = values.get(field)
        if value is None:
            value = existing.get(field) or definition['default']
        if not isinstance(value, str) or value not in definition['values']:
            raise ValueError(f'Confira o campo {field.replace("_", " ")}.')
        result[field] = value
    notes = values.get(NOTES)
    if notes is None:
        notes = existing.get(NOTES) or ''
    if not isinstance(notes, str) or len(notes.strip().encode('utf-16-le')) // 2 > 500:
        raise ValueError('As observações farmacêuticas devem ter até 500 caracteres.')
    result[NOTES] = notes.strip()
    controlled = result['lista_controle'] in CONTROLLED
    if controlled and result['tipo_receita'] in {'nao_se_aplica', 'isento', 'simples', 'retencao'}:
        raise ValueError('Confira o receituário especial deste medicamento controlado.')
    if result['lista_controle'] == 'nao_controlado' and result['tipo_receita'] in SPECIAL_RECIPES:
        raise ValueError('Um receituário de controle especial exige conferir a lista de controle.')
    if result['tipo_medicamento'] == 'nao_medicamento' and (controlled or result['tipo_receita'] not in {'nao_informado', 'nao_se_aplica'}):
        raise ValueError('Confira o tipo do produto antes de informar uma receita de medicamento.')
    return result


def details(product):
    values = {field: product.get(field) if isinstance(product.get(field), str) and product.get(field) in definition['values'] else definition['default']
              for field, definition in CATALOG.items()}
    labels = {field + '_label': label_for(field, value) for field, value in values.items()}
    return {**values, **labels, NOTES: str(product.get(NOTES) or ''),
            'controlado': values['lista_controle'] in CONTROLLED,
            'classificacao_pendente': any(values[field] == definition['default'] for field, definition in CATALOG.items())}


def matches(product, filters):
    values = details(product)
    for field, selection in filters.items():
        if selection == CATALOG[field]['filter']:
            continue
        if field == 'lista_controle' and selection == 'Todos os controlados':
            if not values['controlado']:
                return False
        elif values[field] != code_for(field, selection):
            return False
    return True
