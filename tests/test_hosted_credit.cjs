const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

// Execute the actual provider block deployed in checkout_post, not the unused
// Python adapter. Only the provider transport is replaced with a local fake.
const blocks = Array.from(
  fs.readFileSync('xano/api/checkout_post.xs', 'utf8').matchAll(/code = ("(?:\\.|[^"\\])*")/g),
  match => JSON.parse(match[1]),
);
const provider = blocks.filter(code => code.includes('// CHECKOUT_PROVIDER'));
assert.equal(provider.length, 1);
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const run = new AsyncFunction('$var', '$env', 'fetch', 'AbortSignal', provider[0]);
const id = '0c7dfd2c-65f7-4ede-8705-da669bbd752a';
const order = {id: 9001, forma_pagamento: 'credito', total_centavos: 860};
const env = {ASAAS_API_KEY: 'test-only-placeholder', ASAAS_RETURN_URL: 'https://store.example/vendas'};
const reply = (status, body) => ({status, ok: status >= 200 && status < 300, json: async () => body});

test('hosted credit uses the persisted cents and collects payer/card only at Asaas', async () => {
  const calls = [];
  const result = await run({checkout: order, customer: {nome: 'Private fixture'}}, env,
    async (url, options) => {calls.push({url, options}); return reply(200, {id});}, AbortSignal);
  assert.equal(result.status, 'pending');
  assert.equal(result.url, `https://sandbox.asaas.com/checkoutSession/show?id=${id}`);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, 'https://api-sandbox.asaas.com/v3/checkouts');
  const payload = JSON.parse(calls[0].options.body);
  assert.deepEqual(payload.billingTypes, ['CREDIT_CARD']);
  assert.deepEqual(payload.chargeTypes, ['DETACHED']);
  assert.equal(payload.externalReference, 'farmacia-checkout-9001');
  assert.equal(payload.items[0].value, 8.6);
  assert.equal(payload.items[0].quantity, 1);
  assert.equal(payload.minutesToExpire, 30);
  assert.deepEqual(payload.callback, {successUrl: env.ASAAS_RETURN_URL,
    cancelUrl: env.ASAAS_RETURN_URL, expiredUrl: env.ASAAS_RETURN_URL});
  for (const field of ['customer', 'customerData', 'creditCard', 'creditCardHolderInfo'])
    assert.equal(Object.hasOwn(payload, field), false);
});

test('credit creation rejection fails, but ambiguous provider replies preserve reservation', async () => {
  for (const [status, expected] of [[400, 'failed'], [401, 'failed'], [408, 'uncertain'], [500, 'uncertain']]) {
    let calls = 0;
    const result = await run({checkout: order}, env,
      async () => {calls++; return reply(status, {message: 'private-provider-response'});}, AbortSignal);
    assert.equal(result.status, expected);
    assert.equal(result.url, null);
    assert.equal(calls, 1);
    assert.equal(JSON.stringify(result).includes('private-provider-response'), false);
  }
});

test('lost credit creation response or malformed success is uncertain and never retried', async () => {
  for (const handler of [async () => {throw Error('lost response');},
    async () => reply(200, {id: 'bad-provider-id'}),
    async () => ({status: 200, ok: true, json: async () => {throw Error('invalid json');}})]) {
    let calls = 0;
    const result = await run({checkout: order}, env,
      async (...args) => {calls++; return handler(...args);}, AbortSignal);
    assert.equal(result.status, 'uncertain');
    assert.equal(result.checkout_id, null);
    assert.equal(calls, 1);
  }
});
