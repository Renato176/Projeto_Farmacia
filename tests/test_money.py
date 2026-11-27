import json
from pathlib import Path
import subprocess
import unittest

from farmacia.money import cart_amounts, price_to_cents


class MoneyTests(unittest.TestCase):
    def test_price_accepts_brazilian_decimal_without_binary_rounding(self):
        for price, expected in [('0,75', 75), ('12.30', 1230), ('0', 0), (0.29, 29)]:
            self.assertEqual(price_to_cents(price), expected)

    def test_invalid_prices_are_rejected(self):
        for price in ['NaN', 'Infinity', '-Infinity', float('nan'), float('inf'),
                      '1.001', '1.000', '-0.01', '1e3', '', True, '9' * 5000]:
            with self.subTest(price=str(price)[:30]), self.assertRaises(ValueError):
                price_to_cents(price)

    def test_discount_half_cent_rounds_up(self):
        self.assertEqual(cart_amounts([{'preco': .75, 'quantidade': 1}], True), (75, 11, 64))
        self.assertEqual(cart_amounts([{'preco': .75, 'quantidade': 1}], False), (75, 0, 75))

    def test_python_matches_actual_backend_quote_for_every_cent(self):
        source = Path('xano/logic/quote.js').read_text(encoding='utf-8')
        script = source + '''
const result = [];
for(let cents=1; cents<=1000; cents++) {
 const q=calculateQuote({itens:[{produto_id:1,quantidade:3}],forma_pagamento:'pix'},
 [{id:1,nome:'Teste',preco:(cents/100).toFixed(2),estoque_quantidade:3}],{esta_registrado:true});
 result.push([q.subtotal_centavos,q.desconto_centavos,q.total_centavos]);
}
process.stdout.write(JSON.stringify(result));
'''
        result = subprocess.run(['node', '-'], input=script, text=True,
                                capture_output=True, timeout=15, check=True)
        for cents, quote in enumerate(json.loads(result.stdout), 1):
            self.assertEqual(cart_amounts([{'preco': f'{cents/100:.2f}', 'quantidade': 3}], True), tuple(quote))
