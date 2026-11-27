// Offline contract tests. Real embedded JavaScript and real guard expressions;
// in-memory orchestration is a model, NOT an interpreter of the Xano runtime.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '../../..');
const source = fs.readFileSync(path.join(root, 'xano/api/asaas_webhook_post.xs'), 'utf8');
const codes = [...source.matchAll(/code = ("(?:\\.|[^"\\])*")/g)].map(m => JSON.parse(m[1]));
const normalize = codes.find(c => c.includes('function normalizeCheckoutEvent'));
const release = codes.find(c => c.includes('const result=[];for(const item of $var.checkout.itens)'));
assert.ok(normalize && release, 'expected embedded lambdas must exist');
const guards = [...source.matchAll(/\b(?:if|elseif|precondition) \(([^\n]+)\) \{/g)].map(m => m[1]);
function guard(prefix, context) {
  const matches = guards.filter(g => prefix === '$checkout.estoque_reservado' ? g === prefix : g.startsWith(prefix));
  assert.equal(matches.length, 1, 'guard must be uniquely extracted: ' + prefix);
  return vm.runInNewContext(matches[0], context, {timeout: 1000});
}
function run(code, context) {
  return JSON.parse(JSON.stringify(vm.runInNewContext('(function(){' + code + '})()', context, {timeout: 1000})));
}
const secret = 'offline-only-fake-webhook-token-123456789';
const fixture = () => ({id: 'local-expiration-1', event: 'CHECKOUT_EXPIRED', checkout: {
  id: '00000000-0000-4000-8000-000000000042', status: 'EXPIRED', items: [{value: 10, quantity: 1}]
}});
const notification = (body = fixture(), headers = {'asaas-access-token': secret}) =>
  run(normalize, {$input: body, $env: {$http_headers: headers, ASAAS_WEBHOOK_TOKEN: secret}});
const state = () => ({checkout: {id: 42, status: 'pending', estoque_reservado: true,
  itens: [{produto_id: 21, quantidade: 1}], venda_id: null},
  products: [{id: 21, estoque_quantidade: 4}], events: {}, sales: [], saleItems: []});
// Models only storage/branch orchestration around the extracted code. All guards
// deciding duplicate identity, terminal state, and reservation are source-derived.
function deliver(s, body = fixture(), headers) {
  const n = notification(body, headers);
  assert.equal(n.authorized, true, 'unauthorized');
  assert.equal(n.valid, true, 'invalid');
  const stored = s.events[n.event_id] || null;
  const context = {$notification: n, $stored_event: stored, $checkout: s.checkout};
  if (stored) {
    assert.ok(guard('$stored_event.checkout_id ==', context), 'event identity conflict');
    if (guard('$stored_event.status ==', context)) return 'duplicate';
  }
  if (guard('($notification.status == "canceled"', context) && guard('$checkout.estoque_reservado', context)) {
    const r = run(release, {$var: {checkout: s.checkout, products: s.products}});
    if (r.ok) {
      for (const p of r.products) s.products.find(item => item.id === p.id).estoque_quantidade = p.estoque;
      s.checkout.status = n.status;
      s.checkout.estoque_reservado = false;
    } else s.checkout.status = 'manual_review';
  }
  s.events[n.event_id] = {event_id: n.event_id, checkout_id: n.checkout_id, event_type: n.event_type, status: 'processed'};
  return 'processed';
}
test('embedded normalizer equals canonical logic, authenticates and maps expiration IDs', () => {
  assert.ok(normalize.startsWith(fs.readFileSync(path.join(root, 'xano/logic/checkout_event.js'), 'utf8').trim()));
  const n = notification();
  assert.equal(n.authorized, true); assert.equal(n.valid, true);
  assert.equal(n.status, 'expired'); assert.equal(n.event_id, fixture().id);
  assert.equal(n.checkout_id, fixture().checkout.id);
});
test('missing, incorrect and duplicated authentication cannot reach release model', () => {
  for (const headers of [{}, {'asaas-access-token': 'incorrect'},
    ['asaas-access-token: ' + secret, 'Asaas-Access-Token: ' + secret]]) {
    const s = state(), before = structuredClone(s);
    assert.throws(() => deliver(s, fixture(), headers), /unauthorized/);
    assert.deepEqual(s, before);
  }
});
test('malformed checkout/event IDs are rejected by actual normalizer', () => {
  assert.equal(notification({...fixture(), id: ''}).valid, false);
  assert.equal(notification({...fixture(), checkout: {id: '42'}}).valid, false);
});
test('first expiration then repeated same event returns stock once and preserves sale/items', () => {
  const s = state();
  assert.equal(deliver(s), 'processed'); assert.equal(s.products[0].estoque_quantidade, 5);
  assert.equal(s.checkout.status, 'expired'); assert.equal(s.checkout.estoque_reservado, false);
  const before = structuredClone(s);
  for (let i = 0; i < 20; i++) assert.equal(deliver(s), 'duplicate');
  assert.deepEqual(s, before); assert.equal(s.checkout.venda_id, null);
});
test('already processed historical-shaped fixture is a no-op (synthetic, not remote body)', () => {
  const s = state(); deliver(s);
  const before = structuredClone(s); assert.equal(deliver(s), 'duplicate'); assert.deepEqual(s, before);
});
test('new event ID after expiration does not release again', () => {
  const s = state(); deliver(s); const before = structuredClone(s);
  deliver(s, {...fixture(), id: 'local-expiration-2'});
  assert.deepEqual(s.products, before.products); assert.deepEqual(s.checkout, before.checkout);
  assert.deepEqual(s.sales, before.sales); assert.deepEqual(s.saleItems, before.saleItems);
  assert.equal(Object.keys(s.events).length, 2);
});
test('received event can finish then retry without second release', () => {
  const s = state(), n = notification();
  s.events[n.event_id] = {checkout_id: n.checkout_id, event_type: n.event_type, status: 'received'};
  deliver(s); const before = structuredClone(s); deliver(s);
  assert.deepEqual(s, before); assert.equal(s.products[0].estoque_quantidade, 5);
});
test('same ID with different checkout or event type fails before stock mutation', () => {
  for (const body of [{...fixture(), event: 'CHECKOUT_CANCELED'},
    {...fixture(), checkout: {...fixture().checkout, id: '00000000-0000-4000-8000-000000000099'}}]) {
    const s = state(); deliver(s); const before = structuredClone(s);
    assert.throws(() => deliver(s, body), /event identity conflict/); assert.deepEqual(s, before);
  }
});
test('paid and manual_review checkouts cannot release even with reserved flag', () => {
  for (const status of ['paid', 'manual_review']) {
    const s = state(); s.checkout.status = status; const before = structuredClone(s);
    deliver(s); assert.deepEqual(s.checkout, before.checkout); assert.deepEqual(s.products, before.products);
    assert.deepEqual(s.sales, before.sales); assert.deepEqual(s.saleItems, before.saleItems);
  }
});
test('unreserved expiration does not release', () => {
  const s = state(); s.checkout.estoque_reservado = false; const before = structuredClone(s);
  deliver(s); assert.deepEqual(s.checkout, before.checkout); assert.deepEqual(s.products, before.products);
});
test('actual release lambda rejects missing product, fractional stock and overflow', () => {
  for (const products of [[], [{id: 21, estoque_quantidade: 4.5}], [{id: 21, estoque_quantidade: Number.MAX_SAFE_INTEGER}]]) {
    const s = state(); s.products = products; const before = structuredClone(products);
    deliver(s); assert.deepEqual(s.products, before); assert.equal(s.checkout.status, 'manual_review');
    assert.equal(s.checkout.estoque_reservado, true);
  }
});
test('source contract: transaction/lock precede dedup, processed return precedes checkout and release', () => {
  const ordered = ['db.transaction {', 'db.add_or_edit pagamento_lock {', 'db.get pagamento_evento {',
    'precondition ($stored_event.checkout_id ==', 'if ($stored_event.status == "processed")',
    'return { value = {received: true} }', 'db.get pagamento_checkout {',
    'elseif (($notification.status == "canceled"', 'if ($checkout.estoque_reservado)',
    'db.edit produto {', 'data = {status: $notification.status, estoque_reservado: false', 'db.edit pagamento_evento {'];
  let cursor = 0;
  for (const token of ordered) {const index = source.indexOf(token, cursor); assert.ok(index >= cursor, token); cursor = index + token.length;}
  assert.match(fs.readFileSync(path.join(root, 'xano/table/pagamento_evento.xs'), 'utf8'), /btree\|unique.*event_id/);
  assert.match(fs.readFileSync(path.join(root, 'xano/table/pagamento_lock.xs'), 'utf8'), /btree\|unique.*escopo/);
});
