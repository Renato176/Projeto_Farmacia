import unittest
from unittest.mock import AsyncMock, patch
import httpx

from farmacia import medicine, xano
from farmacia.farmacia import LoginState


class MedicineTests(unittest.TestCase):
    def test_existing_products_remain_unclassified_without_guessing_from_names(self):
        for name in ('Medicamento genérico', 'Produto B2 geladeira', 'Cosmético'):
            value = medicine.details({'nome': name})
            self.assertTrue(value['classificacao_pendente'])
            self.assertFalse(value['controlado'])
            self.assertEqual(value['lista_controle_label'], 'Controle a conferir')

    def test_generic_refrigerated_and_controlled_are_independent(self):
        value = medicine.validate({'tipo_medicamento': 'generico', 'armazenamento': 'refrigerado',
                                   'lista_controle': 'B2', 'tipo_receita': 'notificacao_b2'})
        self.assertTrue(medicine.matches(value, {'tipo_medicamento': 'Genérico', 'armazenamento': 'Geladeira',
                                              'lista_controle': 'Todos os controlados', 'tipo_receita': 'Notificação B2 · azul'}))
        self.assertFalse(medicine.matches(value, {'lista_controle': 'B1'}))

    def test_retained_prescriptions_are_not_automatically_special_control(self):
        value = medicine.validate({'lista_controle': 'nao_controlado', 'tipo_receita': 'retencao'})
        self.assertFalse(medicine.details(value)['controlado'])

    def test_list_does_not_force_recipe_ignoring_regulatory_exceptions(self):
        value = medicine.validate({'lista_controle': 'A1', 'tipo_receita': 'controle_especial'})
        self.assertEqual(value['tipo_receita'], 'controle_especial')

    def test_invalid_and_inconsistent_classifications_are_rejected(self):
        for values in ({'lista_controle': 'B2', 'tipo_receita': 'isento'},
                       {'lista_controle': 'nao_controlado', 'tipo_receita': 'notificacao_a'},
                       {'tipo_medicamento': 'nao_medicamento', 'lista_controle': 'C1'},
                       {'armazenamento': 'Geladeira'}, {'tipo_receita': []},
                       {medicine.NOTES: 'x' * 501}, {medicine.NOTES: '\U0001f600' * 300}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                medicine.validate(values)

    def test_partial_update_preserves_other_dimensions_and_allows_notes_to_clear(self):
        existing = {'tipo_medicamento': 'similar', 'armazenamento': 'refrigerado', 'lista_controle': 'C1',
                    'tipo_receita': 'controle_especial', medicine.NOTES: 'Conferido'}
        value = medicine.validate({medicine.NOTES: ''}, existing)
        self.assertEqual(value['armazenamento'], 'refrigerado')
        self.assertEqual(value[medicine.NOTES], '')

    def test_edit_restores_classification_and_new_product_clears_it(self):
        state = LoginState(_reflex_internal_init=True)
        state.products = LoginState._normalize_products([{'id': 2, 'nome': 'Apresentação conferida',
            'tipo_medicamento': 'similar', 'armazenamento': 'refrigerado', 'lista_controle': 'B2',
            'tipo_receita': 'notificacao_b2', medicine.NOTES: 'Conferir bula'}])
        state.start_product_edit(2, 'Apresentação conferida', '123', 10, 2, '')
        self.assertEqual(state.product_medicine_type, 'Similar')
        self.assertEqual(state.product_prescription, 'Notificação B2 · azul')
        state.start_new_product()
        self.assertEqual(state.product_prescription, 'Receita a conferir')
        self.assertEqual(state.product_pharmacy_notes, '')

    def test_unknown_backend_values_are_shown_as_pending(self):
        value = medicine.details({'tipo_receita': [], 'armazenamento': 'desconhecido'})
        self.assertEqual(value['armazenamento_label'], 'Conservação a conferir')
        self.assertTrue(value['classificacao_pendente'])


class MedicineSaveTests(unittest.IsolatedAsyncioTestCase):
    async def test_does_not_report_success_if_backend_drops_classification(self):
        state = LoginState(_reflex_internal_init=True)
        state._auth_token = 'fixture-token'
        state.product_name, state.product_barcode = 'Produto de teste', '123'
        state.product_price, state.product_stock = '10', '2'
        state.product_medicine_type, state.product_storage = 'Genérico', 'Geladeira'
        state.show_product_form = True
        state.products = LoginState._normalize_products([{'id': 1, 'nome': 'Produto de teste', 'codigo_barras': '123', 'preco': 10}])
        with patch.object(xano, 'request', AsyncMock(return_value=httpx.Response(201, json={'id': 1}))) as request, \
                patch.object(LoginState, '_load_products', AsyncMock(return_value=True)):
            await state.save_product()
        self.assertEqual(request.await_args.kwargs['payload']['armazenamento'], 'refrigerado')
        self.assertIn('não foi confirmada', state.stock_error)
        self.assertTrue(state.show_product_form)
        self.assertEqual(state.product_medicine_type, 'Genérico')
