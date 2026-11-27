// Offline only. Synthetic order/payment IDs; never installs a real fetch.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const networkDenied=()=>{throw Error('task07 forbids network');};
const c=vm.createContext({AbortSignal,fetch:networkDenied});
vm.runInContext(read('xano/logic/refund_payment.js'),c);
vm.runInContext(read('xano/logic/reconciliation.js'),c);
const key='07000000-0000-4000-8000-000000000001';
const order=Object.freeze({id:700001,forma_pagamento:'pix',asaas_checkout_id:'07000000-0000-4000-8000-000000000002',status:'paid',venda_id:700001,total_centavos:1000});
const payment={id:'pay_task07_local',externalReference:'farmacia-checkout-700001',checkoutSession:order.asaas_checkout_id,status:'CONFIRMED',billingType:'PIX',value:10,refunds:[]};
const refund=(id,value,status='DONE')=>({id,value,status,dateCreated:'2026-11-20 12:00:00'});
const ok=data=>({ok:true,status:200,json:async()=>structuredClone(data)});
const lookup=p=>async(_url,options)=>{assert.equal(options.method,undefined);return ok({hasMore:false,data:[p]});};
const operation=(amount=1000,anchor='id:rf_total')=>({operation_key:key,valor_centavos:amount,refund_anchor:anchor,payment_id:payment.id});

test('task07 full POST remains pending even when response says DONE; separate GET confirms',async()=>{
  const calls=[];
  const full={...payment,status:'REFUNDED',refunds:[refund('rf_total',10)]};
  const result=await c.requestRefund(order,1000,key,'local-placeholder',async(url,options)=>{
    calls.push({url,options});return ok(options.method==='POST'?full:{data:[payment]});
  });
  assert.equal(calls.length,2);
  assert.equal(calls[1].options.method,'POST');
  assert.deepEqual(JSON.parse(calls[1].options.body),{value:10,description:'farmacia-estorno-'+key});
  assert.equal(result.operation_status,'pending');
  assert.equal(result.refund_anchor,'id:rf_total');
  const reconciled=await c.reconcileRefund(order,operation(),'local-placeholder',lookup(full));
  assert.equal(reconciled.operation_status,'done');
  const assessed=c.assessPayment(order,full);
  assert.equal(assessed.estornado_centavos,1000);
  assert.equal(assessed.estorno_pendente_centavos,0);
  assert.equal(assessed.saldo_apos_estorno_centavos,0);
  assert.equal(assessed.financial_status,'refunded');
  assert.equal(assessed.result,'manual_review'); // Financial follow-up remains explicit.
});

test('task07 cumulative DONE partials plus remaining amount reach total; CANCELLED excluded',async()=>{
  const partials=[refund('rf_a',2),refund('rf_b',3),refund('rf_cancelled',4,'CANCELLED')];
  let posts=0;
  const result=await c.requestRefund(order,500,key,'local-placeholder',async(_url,options)=>{
    if(options.method==='POST'){
      posts++;assert.equal(JSON.parse(options.body).value,5);
      return ok({...payment,refunds:[...partials,refund('rf_remaining',5,'PENDING')]});
    }
    return ok({data:[{...payment,refunds:partials}]});
  });
  assert.equal(posts,1);assert.equal(result.operation_status,'pending');
  const full={...payment,status:'REFUNDED',refunds:[...partials,refund('rf_remaining',5)]};
  assert.equal((await c.reconcileRefund(order,operation(500,'id:rf_remaining'),'local-placeholder',lookup(full))).operation_status,'done');
  assert.equal(c.assessPayment(order,full).estornado_centavos,1000);
  assert.equal(c.assessPayment(order,full).saldo_apos_estorno_centavos,0);
});

test('task07 any pending refund blocks another POST; excess cumulative amount rejected',async()=>{
  for(const [refunds,amount,reason] of [
    [[refund('rf_pending',1,'PENDING')],900,'existing_refund'],
    [[refund('rf_done',2)],1000,'refund_exceeds_payment']
  ]){
    let calls=0;
    const r=await c.requestRefund(order,amount,key,'local-placeholder',async(_url,options)=>{
      calls++;assert.equal(options.method,undefined);return ok({data:[{...payment,refunds}]});
    });
    assert.equal(calls,1);assert.equal(r.reason,reason);
  }
});

test('task07 REFUNDED with PENDING or missing DONE total is never full evidence',()=>{
  for(const refunds of [[],[refund('rf_a',5)],[refund('rf_a',10,'PENDING')]]){
    const r=c.assessPayment(order,{...payment,status:'REFUNDED',refunds});
    assert.equal(r.reason,'refund_evidence_missing');
    assert.notEqual(r.financial_status,'refunded');
  }
});

test('task07 lost POST response is uncertain and never automatically retried',async()=>{
  let calls=0;
  const r=await c.requestRefund(order,1000,key,'local-placeholder',async(_url,options)=>{
    calls++;if(options.method==='POST')throw Error('simulated timeout');return ok({data:[payment]});
  });
  assert.equal(calls,2);assert.equal(r.operation_status,'uncertain');
});

test('task07 canonical refund logic equals both local endpoint embeddings; no business table writes',()=>{
  const logic=read('xano/logic/refund_payment.js').trim();
  for(const name of ['refund_post.xs','refund_reconcile_post.xs']){
    const source=read('xano/api/'+name);
    const blocks=[...source.matchAll(/code = ("(?:\\.|[^"\\])*")/g)].map(m=>JSON.parse(m[1]));
    assert.ok(blocks.some(b=>b.startsWith(logic+'\n')));
    assert.doesNotMatch(source,/db\.(?:add|add_or_edit|edit|del)\s+(?:produto|venda|item_venda|pagamento_checkout)\s*\{/);
  }
  // Source inspection only: does not execute a Xano transaction or prove live stock.
  const source=read('xano/api/refund_reconcile_post.xs');
  assert.match(source,/if \(\$operation.status == "processed"\) \{ return/);
});

test('task07 financial webhook normalizes to financial, never paid/canceled/expired',()=>{
  vm.runInContext(read('xano/logic/checkout_event.js'),c);
  const localToken='task07-local-only-placeholder-token-0000';
  for(const event of ['PAYMENT_REFUNDED','PAYMENT_PARTIALLY_REFUNDED','PAYMENT_REFUND_IN_PROGRESS']){
    const r=c.normalizeCheckoutEvent({'asaas-access-token':localToken},localToken,{
      id:'evt_task07_'+event,event,payment:{...payment,status:'REFUNDED',refunds:[refund('rf_total',10)]}
    });
    assert.equal(r.valid,true);assert.equal(r.financial_kind,true);assert.equal(r.status,'financial');
  }
});

// Mandatory regressions for previously reproduced ledger defects.
test('task07 DEFECT-01 duplicate refund ID must not fabricate full cumulative refund',()=>{
  const duplicate=refund('rf_duplicate',5);
  const r=c.assessPayment(order,{...payment,status:'REFUNDED',refunds:[duplicate,duplicate]});
  assert.notEqual(r.financial_status,'refunded');
});

test('task07 DEFECT-02 operation cannot complete when total refunds exceed gross',async()=>{
  const p={...payment,status:'REFUNDED',refunds:[refund('rf_total',10),refund('rf_extra',1)]};
  assert.equal(c.assessPayment(order,p).reason,'refund_exceeds_payment');
  const r=await c.reconcileRefund(order,operation(),'local-placeholder',lookup(p));
  assert.equal(r.operation_status,'uncertain');
});

test('task07 DEFECT-03 malformed refund entry must return a safe result without throwing',async()=>{
  const r=await c.requestRefund(order,1000,key,'local-placeholder',lookup({...payment,refunds:[null]}));
  assert.ok(['failed','uncertain'].includes(r.operation_status));
});

test('task07 invalid ledgers never POST, complete an operation or expose fabricated totals',async()=>{
  const dateOnly={value:1,status:'DONE',dateCreated:'2026-11-20 10:00:00'};
  const fixtures=[
    [null],[[]],[true],[refund('rf_invalid',0)],
    [refund('rf_invalid',1.001)],[refund('rf_invalid',Infinity)],
    [refund('rf_invalid',1,'FUTURE')],[{value:1,status:'DONE'}],
    [dateOnly,{...dateOnly,dateCreated:'2026-11-20 15:00:00'}],
    [refund('rf_total',10),refund('rf_pending',1,'PENDING')],
    [refund('rf_total',5),refund('rf_total',5,'CANCELLED')]
  ];
  for(const refunds of fixtures){
    let reads=0;
    const p={...payment,refunds};
    const fetcher=async(_url,options)=>{
      assert.equal(options.method,undefined);reads++;return ok({data:[p]});
    };
    const requested=await c.requestRefund(order,100,key,'local-placeholder',fetcher);
    assert.equal(requested.operation_status,'failed');assert.equal(reads,1);
    const reconciled=await c.reconcileRefund(order,operation(),'local-placeholder',fetcher);
    assert.equal(reconciled.operation_status,'uncertain');assert.equal(reads,2);
    const assessed=c.assessPayment(order,p);
    assert.equal(assessed.result,'manual_review');
    assert.equal(assessed.estornado_centavos,undefined);
    assert.equal(assessed.financial_status,undefined);
  }
});

test('task07 identical standalone ledger validators guard request and financial assessment',()=>{
  const refundLogic=read('xano/logic/refund_payment.js');
  const assessmentLogic=read('xano/logic/reconciliation.js');
  // Xano lambdas are standalone; keep their shared safety contract identical.
  const extract=s=>s.slice(s.indexOf('function refundCents('),s.indexOf('\nasync function ',s.indexOf('function inspectRefundLedger('))).trim();
  assert.equal(extract(refundLogic),extract(assessmentLogic).split('\nfunction isPaymentsAdmin(')[0].trim());
});
