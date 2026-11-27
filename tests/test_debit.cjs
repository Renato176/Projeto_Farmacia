const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
function load(file,fn){const c=vm.createContext({AbortSignal,Date,fetch});vm.runInContext(fs.readFileSync('xano/logic/'+file,'utf8'),c);return c[fn];}
const invoice=load('debit_invoice.js','createDebitInvoice');
const findInvoice=load('debit_invoice.js','findDebitInvoice');
const cancel=load('cancel_payment.js','cancelProviderCheckout');
const event=load('checkout_event.js','normalizeCheckoutEvent');
const quote=load('quote.js','calculateQuote');
const ok=data=>({ok:true,status:200,json:async()=>data});
const order={id:30,total_centavos:860,forma_pagamento:'debito',status:'pending',asaas_checkout_id:'pay_0_test123'};
const customer={id:8,nome:'Cliente ficticio',cpf:'249.715.637-92',esta_registrado:true};
const url='https://sandbox.asaas.com/i/123456789012';

test('refund and dispute events are audited without confirming sales or exposing card data',()=>{
  const secret='a'.repeat(40),headers={'asaas-access-token':secret};
  for(const type of ['PAYMENT_REFUNDED','PAYMENT_PARTIALLY_REFUNDED','PAYMENT_REFUND_IN_PROGRESS','PAYMENT_REFUND_DENIED',
    'PAYMENT_CHARGEBACK_REQUESTED','PAYMENT_CHARGEBACK_DISPUTE','PAYMENT_AWAITING_CHARGEBACK_REVERSAL']){
    const p={id:'pay_0_test',externalReference:'farmacia-fatura-35',value:8.6,status:'REFUNDED',
      creditCard:{creditCardToken:'must-not-leak'},refunds:[{value:2,status:'DONE',description:'private text'}]};
    const r=event(headers,secret,{id:'evt-'+type,event:type,payment:p});
    assert.equal(r.status,'financial');assert.equal(r.financial_kind,true);assert.equal(r.checkout_id,p.id);
    assert.equal(JSON.stringify(r).includes('must-not-leak'),false);assert.equal(JSON.stringify(r).includes('private text'),false);
    const session='c7b1c696-b27b-4d3d-80b9-d1c018e387f8';
    const checkoutEvent=event(headers,secret,{id:'evt-'+type,event:type,payment:{...p,externalReference:'farmacia-checkout-35',checkoutSession:session}});
    assert.equal(checkoutEvent.checkout_id,session);assert.equal(checkoutEvent.payment_kind,false);
    assert.equal(event({},secret,{id:'evt',event:type,payment:p}).authorized,false);
  }
});

test('invoice requires identified customer and preserves 14 percent discount',()=>{
  const input={itens:[{produto_id:1,quantidade:1}],forma_pagamento:'debito',cliente_id:8};
  const products=[{id:1,nome:'Teste',preco:10,estoque_quantidade:1}];
  assert.equal(quote(input,products,customer).total_centavos,860);
  assert.equal(quote({...input,cliente_id:null},products,null).ok,false);
});
test('create invoice once with server amount, existing customer and no card data',async()=>{
  const calls=[];
  const result=await invoice(order,customer,'test-secret',async(url,options)=>{calls.push({url,options});return calls.length===1?ok({data:[{id:'cus_test123'}]}):ok({id:'pay_0_test123',invoiceUrl:url.includes('/payments')?'https://sandbox.asaas.com/i/123456789012':null});});
  assert.equal(result.status,'pending');
  const body=JSON.parse(calls[1].options.body);
  assert.equal(body.value,8.6);assert.equal(body.billingType,'CREDIT_CARD');
  assert.equal(body.externalReference,'farmacia-fatura-30');
  assert.equal(body.creditCard,undefined);assert.equal(calls.length,2);
  assert.equal(body.callback,undefined);
});
test('customer notifications disabled and creation errors are not retried',async()=>{
  const calls=[];
  const result=await invoice(order,customer,'secret',async(url,options)=>{calls.push({url,options});if(calls.length===1)return ok({data:[]});if(calls.length===2)return ok({id:'cus_test'});throw Error('response lost');});
  assert.equal(result.status,'uncertain');assert.equal(calls.length,3);
  assert.equal(JSON.parse(calls[1].options.body).notificationDisabled,true);
});
test('ambiguous customer lookup or untrusted invoice URL keeps reservation uncertain',async()=>{
  const multiple=await invoice(order,customer,'secret',async()=>ok({data:[{id:'cus_1'},{id:'cus_2'}]}));
  assert.equal(multiple.status,'uncertain');
  let calls=0;
  const badUrl=await invoice(order,customer,'secret',async()=>++calls===1?ok({data:[{id:'cus_1'}]}):ok({id:'pay_1',invoiceUrl:'https://evil.example/i/123456789'}));
  assert.equal(badUrl.status,'uncertain');
});
test('provider rejection releases attempt, timeout or 5xx remains uncertain',async()=>{
  for(const status of [400,408,500]) {
    let calls=0;const result=await invoice(order,customer,'secret',async()=>++calls===1?ok({data:[{id:'cus_test'}]}):({ok:false,status}));
    assert.equal(result.status,status===400?'failed':'uncertain');assert.equal(calls,2);
  }
});
const secret='independent-secret-for-webhook-testing';
const headers={'asaas-access-token':secret};
const payload={id:'evt_debit_test',event:'PAYMENT_CONFIRMED',payment:{id:'pay_0_test123',value:8.6,billingType:'DEBIT_CARD',externalReference:'farmacia-fatura-30'}};
test('invoice event carries exact amount, provider ID and actual method',()=>{
  const result=event(headers,secret,payload);assert.equal(result.total_centavos,860);assert.equal(result.forma_pagamento,'debito');assert.equal(result.checkout_id,'pay_0_test123');
  assert.equal(event(headers,secret,{...payload,payment:{...payload.payment,billingType:'CREDIT_CARD'}}).forma_pagamento,'credito');
  assert.equal(event(headers,secret,{...payload,payment:{...payload.payment,billingType:'UNKNOWN'}}).total_centavos,null);
  assert.equal(event({},secret,payload).authorized,false);
});
test('ignore unrelated invoices; created or deleted does not confirm sale',()=>{
  assert.equal(event(headers,secret,{...payload,payment:{...payload.payment,externalReference:'other'}}).ignored,true);
  assert.equal(event(headers,secret,{...payload,event:'PAYMENT_CREATED'}).status,'pending');
  assert.equal(event(headers,secret,{...payload,event:'PAYMENT_DELETED'}).status,'canceled');
});
test('invoice cancellation refuses paid state and deletes only unpaid provider invoice',async()=>{
  for(const status of ['CONFIRMED','RECEIVED']) {
    let calls=0;assert.equal((await cancel(order,'secret',async()=>{calls++;return ok({id:order.asaas_checkout_id,status});})).ok,false);assert.equal(calls,1);
  }
  const calls=[];assert.equal((await cancel(order,'secret',async(url,opts)=>{calls.push(opts.method??'GET');return ok({id:order.asaas_checkout_id,status:'PENDING'});})).ok,true);
  assert.deepEqual(calls,['GET','DELETE']);
});
test('deployment sources embed tested invoice and cancellation functions',()=>{
  for(const [logic,endpoint] of [['debit_invoice.js','checkout_post.xs'],['cancel_payment.js','checkout_cancel_post.xs']]) {
    const source=fs.readFileSync('xano/logic/'+logic,'utf8').trim();
    const blocks=Array.from(fs.readFileSync('xano/api/'+endpoint,'utf8').matchAll(/code = ("(?:\\.|[^"\\])*")/g),m=>JSON.parse(m[1]));
    assert.ok(blocks.some(s=>s.startsWith(source)));
  }
});

test('reconcile by exact reference and amount without creating another invoice',async()=>{
  const payment={id:'pay_0_test123',invoiceUrl:url,value:8.6,status:'PENDING',billingType:'CREDIT_CARD',externalReference:'farmacia-fatura-30'};
  const calls=[];
  assert.equal((await findInvoice(order,'secret',async(u,options)=>{calls.push(options);return ok({data:[payment],hasMore:false});})).found,true);
  assert.equal(calls.length,1);assert.equal(calls[0].method,undefined);
  for(const data of [{data:[]},{data:[payment,payment]}, {data:[{...payment,value:9}]},{data:[{...payment,externalReference:'farmacia-fatura-31'}]},{data:[{...payment,status:'REFUNDED'}]}])
    assert.equal((await findInvoice(order,'secret',async()=>ok(data))).found,false);
});
