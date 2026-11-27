const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const c=vm.createContext({AbortSignal,fetch});vm.runInContext(fs.readFileSync('xano/logic/refund_payment.js','utf8'),c);
const key='b36e603c-f15d-4246-acad-868a22db7e0d';
const order={id:38,forma_pagamento:'debito',asaas_checkout_id:'pay_0_test',status:'paid',venda_id:1,total_centavos:860};
const payment={id:'pay_0_test',externalReference:'farmacia-fatura-38',status:'CONFIRMED',billingType:'CREDIT_CARD',value:8.6};
const ok=data=>({ok:true,status:200,json:async()=>data});
test('reject unpaid, invalid amount or key without contacting provider',async()=>{
  for(const [o,a,k] of [[{...order,status:'pending'},100,key],[order,0,key],[order,861,key],[order,100,'bad']]){
    const r=await c.requestRefund(o,a,k,'secret',()=>{throw Error('must not call');});assert.equal(r.operation_status,'failed');
  }
});
test('send exactly one refund request, exact cents and correlation description',async()=>{
  const calls=[];const r=await c.requestRefund(order,200,key,'secret',async(url,options)=>{calls.push({url,options});return ok(calls.length===1?payment:{...payment,refunds:[{value:2,status:'PENDING',dateCreated:'2026-11-16 00:00:31',description:null}]});});
  assert.equal(calls.length,2);assert.equal(calls[1].options.method,'POST');
  assert.deepEqual(JSON.parse(calls[1].options.body),{value:2,description:'farmacia-estorno-'+key});
  assert.equal(r.operation_status,'pending');
  assert.equal(r.refund_anchor,'date:2026-11-16:200');
});
test('refuse mismatched association, excess cumulative refunds, dispute and existing pending refund',async()=>{
  const fixtures=[{...payment,id:'pay_other'},{...payment,value:9},{...payment,status:'CHARGEBACK_DISPUTE'},
    {...payment,refunds:[{value:8,status:'DONE'}]},{...payment,refunds:[{value:1,status:'PENDING'}]}];
  for(const p of fixtures){let calls=0;const r=await c.requestRefund(order,200,key,'secret',async()=>{calls++;return ok(p);});assert.notEqual(r.operation_status,'pending');assert.equal(calls,1);}
});
test('POST timeout and 5xx remain uncertain, explicit rejection fails, never retry',async()=>{
  for(const failure of ['throw',400,408,500]){
    let calls=0;const r=await c.requestRefund(order,200,key,'secret',async()=>{if(++calls===1)return ok(payment);if(failure==='throw')throw Error('secret');return {ok:false,status:failure};});
    assert.equal(calls,2);assert.equal(r.operation_status,failure===400?'failed':'uncertain');assert.equal(JSON.stringify(r).includes('secret'),false);
  }
});

test('nested chargeback prevents another refund even when payment says CONFIRMED',async()=>{
  let calls=0;
  const result=await c.requestRefund(order,200,key,'secret',async(url,options)=>{
    calls++;assert.equal(options.method,undefined);
    return ok({...payment,chargeback:{status:'IN_DISPUTE',reason:'COMMERCIAL_DISAGREEMENT'}});
  });
  assert.equal(calls,1);assert.equal(result.operation_status,'failed');
  assert.equal(result.reason,'provider_state');
});
test('confirm only exact operation DONE and value, reconciliation never POSTs',async()=>{
  const op={operation_key:key,valor_centavos:200};
  for(const [status,expected] of [['DONE','done'],['PENDING','pending'],['CANCELLED','failed'],['OTHER','uncertain']]){
    const r=await c.reconcileRefund(order,op,'secret',async(url,options)=>{assert.equal(options.method,undefined);return ok({...payment,refunds:[{id:'rf_operation',description:'farmacia-estorno-'+key,value:2,status}]});});assert.equal(r.operation_status,expected);
  }
  for(const refunds of [[],[{description:'other',value:2,status:'DONE'}],[{description:'farmacia-estorno-'+key,value:3,status:'DONE'}]])
    assert.equal((await c.reconcileRefund(order,op,'secret',async()=>ok({...payment,refunds}))).operation_status,'uncertain');
});
test('correlate provider response without description, refuse ambiguous identity or missing POST evidence',async()=>{
  const op={operation_key:key,valor_centavos:200,refund_anchor:'date:2026-11-16:200'};
  const refund={value:2,status:'DONE',dateCreated:'2026-11-16 00:00:32',description:null};
  assert.equal((await c.reconcileRefund(order,op,'secret',async()=>ok({...payment,refunds:[refund]}))).operation_status,'done');
  assert.equal((await c.reconcileRefund(order,op,'secret',async()=>ok({...payment,refunds:[refund,refund]}))).operation_status,'uncertain');
  assert.equal((await c.reconcileRefund(order,op,'secret',async()=>ok({...payment,refunds:[{...refund,dateCreated:'2026-11-16'}]}))).operation_status,'done');
  for(const response of [{...payment,refunds:[]},{...payment,refunds:[refund,refund]}]){
    let calls=0;const result=await c.requestRefund(order,200,key,'secret',async()=>ok(++calls===1?payment:response));
    assert.equal(result.operation_status,'uncertain');assert.equal(calls,2);
  }
});
test('deployment embeds tested refund functions without card data or stock writes',()=>{
  const logic=fs.readFileSync('xano/logic/refund_payment.js','utf8').trim();
  for(const file of ['refund_post.xs','refund_reconcile_post.xs']){
    const s=fs.readFileSync('xano/api/'+file,'utf8');const blocks=[...s.matchAll(/code = ("(?:\\.|[^"\\])*")/g)].map(m=>JSON.parse(m[1]));
    assert.ok(blocks.some(b=>b.startsWith(logic+'\n')));assert.match(s,/db.transaction/);assert.match(s,/INTERNAL_REFUND_REQUEST/);assert.doesNotMatch(s,/db.edit produto/);
  }
});
