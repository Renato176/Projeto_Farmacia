const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const c=vm.createContext({AbortSignal,fetch});
vm.runInContext(fs.readFileSync('xano/logic/reconciliation.js','utf8'),c);
const order={id:35,forma_pagamento:'debito',asaas_checkout_id:'pay_0_test',total_centavos:860,status:'paid',venda_id:1};
const payment={id:'pay_0_test',externalReference:'farmacia-fatura-35',value:8.6,status:'CONFIRMED'};
test('admin defaults to deny and rejects malformed allowlists',()=>{
  for(const list of [null,'','0','50,','50,abc','50,9007199254740992'])assert.equal(c.isPaymentsAdmin(50,list),false);
  assert.equal(c.isPaymentsAdmin(50,' 50,51 '),true);
  assert.equal(c.isPaymentsAdmin(5,'50,51'),false);
  assert.equal(c.isPaymentsAdmin('50','50'),false);
});
test('deployed sources contain the tested reconciliation logic and server permissions',()=>{
  const logic=fs.readFileSync('xano/logic/reconciliation.js','utf8').trim();
  for(const file of ['payments_admin_get.xs','payments_reconcile_get.xs','payments_audit_get.xs']){
    const source=fs.readFileSync('xano/api/'+file,'utf8');
    const blocks=[...source.matchAll(/code = ("(?:\\.|[^"\\])*")/g)].map(m=>JSON.parse(m[1]));
    assert.ok(blocks.every(b=>b.startsWith(logic+'\n')));
    assert.ok(blocks.some(b=>b.endsWith('return isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);')));
    assert.match(source,/auth = "user"/);
  }
});
test('association and amount required before financial assessment',()=>{
  assert.equal(c.assessPayment(order,payment).result,'matched');
  for(const p of [{...payment,id:'pay_wrong'},{...payment,externalReference:'farmacia-fatura-36'},{...payment,value:8.61}])
    assert.equal(c.assessPayment(order,p).result,'manual_review');
});
test('checkout payments must match checkoutSession',()=>{
  const o={...order,forma_pagamento:'pix',asaas_checkout_id:'checkout-uuid'};
  const p={...payment,externalReference:'farmacia-checkout-35',checkoutSession:'checkout-uuid'};
  assert.equal(c.assessPayment(o,p).result,'matched');
  assert.equal(c.assessPayment(o,{...p,checkoutSession:'other'}).result,'manual_review');
});
test('only DONE refunds count and pending is tracked separately',()=>{
  const r=c.assessPayment(order,{...payment,refunds:[{id:'rf_done_2',value:2,status:'DONE'},{id:'rf_pending_1',value:1,status:'PENDING'},{id:'rf_cancelled_5',value:5,status:'CANCELLED'}]});
  assert.equal(r.estornado_centavos,200);assert.equal(r.estorno_pendente_centavos,100);
  assert.equal(r.saldo_apos_estorno_centavos,660);assert.equal(r.financial_status,'refund_pending');
});
test('multiple partial refunds accumulate; full refund needs complete evidence',()=>{
  assert.equal(c.assessPayment(order,{...payment,refunds:[{id:'rf_done_2',value:2,status:'DONE'},{id:'rf_done_1',value:1,status:'DONE'}]}).estornado_centavos,300);
  assert.equal(c.assessPayment(order,{...payment,status:'REFUNDED',refunds:[{id:'rf_done_full',value:8.6,status:'DONE'}]}).financial_status,'refunded');
  assert.equal(c.assessPayment(order,{...payment,status:'REFUNDED'}).reason,'refund_evidence_missing');
  assert.equal(c.assessPayment(order,{...payment,refunds:[{id:'rf_done_excess',value:9,status:'DONE'}]}).reason,'refund_exceeds_payment');
});
test('disputes remain financial follow-up without treating as refund',()=>{
  for(const status of ['CHARGEBACK_REQUESTED','CHARGEBACK_DISPUTE','AWAITING_CHARGEBACK_REVERSAL']){
    const r=c.assessPayment(order,{...payment,status});assert.equal(r.financial_status,'disputed');assert.equal(r.estornado_centavos,0);
  }
});

test('nested chargeback cannot be masked by CONFIRMED, including reversed or future statuses',()=>{
  for(const status of ['REQUESTED','IN_DISPUTE','DISPUTE_LOST','DONE','REVERSED','FUTURE_STATE']) {
    const r=c.assessPayment(order,{...payment,chargeback:{status,reason:'COMMERCIAL_DISAGREEMENT'}});
    assert.equal(r.result,'manual_review');
    assert.equal(r.financial_status,status==='REVERSED'?'chargeback_reversed':'disputed');
    assert.equal(r.estornado_centavos,0);
    assert.equal(r.chargeback_status,status);
    assert.equal(r.chargeback_reason,'COMMERCIAL_DISAGREEMENT');
  }
  for(const chargeback of [[],{},'invalid',{status:'private free text'}])
    assert.equal(c.assessPayment(order,{...payment,chargeback}).reason,'invalid_chargeback');
});
test('paid provider without local sale requires manual review',()=>{
  assert.equal(c.assessPayment({...order,status:'pending',venda_id:null},payment).reason,'state_mismatch');
  assert.equal(c.assessPayment({...order,status:'canceled',venda_id:null},{...payment,deleted:true,status:'PENDING'}).result,'matched');
});
test('known invoice lookup includes deleted resources and remains read-only',async()=>{
  const r=await c.reconcilePayment({...order,status:'canceled',venda_id:null},'secret',async(url,options)=>{
    assert.match(url,/\/payments\/pay_0_test$/);assert.equal(options.method,undefined);
    return {ok:true,json:async()=>({...payment,deleted:true,status:'PENDING'})};
  });assert.equal(r.result,'matched');
});
test('lookup is read-only, refuses ambiguous/paginated results, redacts errors',async()=>{
  const checkout={...order,forma_pagamento:'pix',asaas_checkout_id:'checkout-uuid'};
  const checkoutPayment={...payment,externalReference:'farmacia-checkout-35',checkoutSession:'checkout-uuid'};
  let count=0;
  const result=await c.reconcilePayment(checkout,'secret',async(url,options)=>{
    count++;assert.equal(options.method,undefined);assert.match(url,/externalReference=farmacia-checkout-35&limit=2$/);
    return {ok:true,json:async()=>({data:[checkoutPayment]})};
  });assert.equal(result.result,'matched');assert.equal(count,1);
  assert.equal((await c.reconcilePayment(checkout,'secret',async()=>({ok:true,json:async()=>({hasMore:true,data:[checkoutPayment]})}))).result,'manual_review');
  const failed=await c.reconcilePayment(order,'secret',async()=>{throw Error('secret card data');});
  assert.equal(failed.result,'unavailable');assert.equal(JSON.stringify(failed).includes('secret'),false);
});
