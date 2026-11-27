// Local contract tests only: no provider/Xano calls or payment homologation.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.join(__dirname, '..');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');
const blocks = file => Array.from(read(file).matchAll(/code = ("(?:\\.|[^"\\])*")/g), m => JSON.parse(m[1]));
const context = vm.createContext({AbortSignal, Date, fetch: () => {throw Error('Network forbidden in task 03');}});
vm.runInContext(read('xano/logic/checkout_event.js'), context);
vm.runInContext(read('xano/logic/debit_invoice.js'), context);
const secret = 'local-placeholder-for-task03-webhook-only';
const headers = {'asaas-access-token': secret};
const payment = {id: 'pay_task03_fixture', externalReference: 'farmacia-fatura-9003',
  billingType: 'DEBIT_CARD', value: '8.60', status: 'CONFIRMED'};
const normalize = (event, overrides = {}) => context.normalizeCheckoutEvent(headers, secret,
  {id: 'evt_task03_fixture', event, payment: {...payment, ...overrides}});
const reply = body => ({ok: true, status: 200, json: async () => body});

test('both paid invoice events preserve effective debit; credit never becomes debit', () => {
  for (const type of ['PAYMENT_CONFIRMED', 'PAYMENT_RECEIVED']) {
    const debit = normalize(type);
    assert.equal(debit.status, 'paid');
    assert.equal(debit.forma_pagamento, 'debito');
    assert.equal(debit.total_centavos, 860);
    assert.equal(debit.checkout_id, payment.id);
    assert.equal(debit.external_reference, payment.externalReference);
    assert.equal(normalize(type, {billingType: 'CREDIT_CARD'}).forma_pagamento, 'credito');
  }
});

test('authorization, viewing, risk analysis and failed challenge cannot signal paid', () => {
  for (const type of ['PAYMENT_AUTHORIZED', 'PAYMENT_CHECKOUT_VIEWED',
    'PAYMENT_AWAITING_RISK_ANALYSIS', 'PAYMENT_CREDIT_CARD_CAPTURE_REFUSED',
    'PAYMENT_CREDIT_CARD_THREE_D_SECURE_CHALLENGE_FAILED']) {
    const result = normalize(type);
    assert.equal(result.ignored, true);
    assert.notEqual(result.status, 'paid');
  }
  assert.equal(normalize('PAYMENT_CREATED').status, 'pending');
});

test('paid debit with invalid cents cannot provide a settlement amount; card data is omitted', () => {
  for (const value of [0, -1, '', null, 'NaN', '8.601'])
    assert.equal(normalize('PAYMENT_RECEIVED', {value}).total_centavos, null);
  const result = normalize('PAYMENT_RECEIVED', {creditCard: {creditCardToken: 'private-fixture'},
    creditCardHolderInfo: {name: 'private-holder'}});
  assert.equal(JSON.stringify(result).includes('private-'), false);
});

test('actual checkout provider branch emits hosted invoice and does not call card payment API', async () => {
  const provider = blocks('xano/api/checkout_post.xs').filter(code => code.includes('// CHECKOUT_PROVIDER'));
  assert.equal(provider.length, 1);
  const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
  const run = new AsyncFunction('$var', '$env', 'fetch', 'AbortSignal', provider[0]);
  const calls = [];
  const result = await run({checkout: {id: 9003, total_centavos: 860, forma_pagamento: 'debito'},
    customer: {id: 9003, nome: 'Local fixture', cpf: '00000000000'}},
  {ASAAS_API_KEY: 'local-placeholder'}, async (url, options) => {
    calls.push({url, options});
    return calls.length === 1 ? reply({data: [{id: 'cus_task03_fixture'}], hasMore: false}) :
      reply({id: payment.id, invoiceUrl: 'https://sandbox.asaas.com/i/task03_fixture'});
  }, AbortSignal);
  assert.equal(result.status, 'pending');
  assert.equal(result.checkout_id, payment.id);
  assert.equal(result.url, 'https://sandbox.asaas.com/i/task03_fixture');
  assert.equal(calls.length, 2);
  assert.equal(calls[1].url, 'https://api-sandbox.asaas.com/v3/payments');
  const body = JSON.parse(calls[1].options.body);
  assert.equal(body.billingType, 'CREDIT_CARD'); // Official hosted debit entry point.
  assert.equal(body.value, 8.6);
  assert.equal(body.externalReference, payment.externalReference);
  for (const key of ['creditCard', 'creditCardHolderInfo', 'creditCardToken', 'callback', 'email'])
    assert.equal(Object.hasOwn(body, key), false);
});

test('debit invoice recovery uses one GET and rejects ambiguous or mismatched evidence', async () => {
  const order = {id: 9003, total_centavos: 860};
  const invoice = {...payment, invoiceUrl: 'https://sandbox.asaas.com/i/task03_fixture'};
  const cases = [
    [{data: [invoice], hasMore: false}, true],
    [{data: [invoice], hasMore: true}, false],
    [{data: [invoice, invoice]}, false],
    [{data: [{...invoice, deleted: true}]}, false],
    [{data: [{...invoice, value: 8.61}]}, false],
    [{data: [{...invoice, externalReference: 'farmacia-fatura-9004'}]}, false],
    [{data: [{...invoice, invoiceUrl: 'https://evil.example/i/task03_fixture'}]}, false],
  ];
  for (const [body, expected] of cases) {
    let count = 0;
    const result = await context.findDebitInvoice(order, 'local-placeholder', async (url, options) => {
      count++;
      assert.equal(url, 'https://api-sandbox.asaas.com/v3/payments?externalReference=farmacia-fatura-9003&limit=2');
      assert.equal(options.method ?? 'GET', 'GET');
      assert.equal(options.body, undefined);
      return reply(body);
    });
    assert.equal(result.found, expected);
    assert.equal(count, 1);
    assert.equal(result.status, undefined); // Association recovery never confirms sale.
  }
});
