const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');

function load(name,fn){
  const context=vm.createContext({});
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../xano/logic',name),'utf8'),context);
  return context[fn];
}
const quote=load('quote.js','calculateQuote');
const event=load('checkout_event.js','normalizeCheckoutEvent');
test('tested JavaScript is exactly the code embedded in the Xano endpoints',()=>{
  for (const [logic,endpoint] of [['quote.js','checkout_post.xs'],['checkout_event.js','asaas_webhook_post.xs']]) {
    const source=fs.readFileSync(path.join(__dirname,'../xano/logic',logic),'utf8').trim();
    const xs=fs.readFileSync(path.join(__dirname,'../xano/api',endpoint),'utf8');
    const blocks=Array.from(xs.matchAll(/code = ("(?:\\.|[^"\\])*")/g),m=>JSON.parse(m[1]));
    assert.ok(blocks.some(code=>code.startsWith(source)),`${endpoint} must embed ${logic}`);
  }
});
const products=[{id:1,nome:'Produto teste',preco:'10.25',estoque_quantidade:4}];
const input={itens:[{produto_id:1,quantidade:2}],forma_pagamento:'pix',cliente_id:null};

test('prices come from backend catalog and amounts use integer cents',()=>{
  const result=quote({...input,total:0.01,itens:[{produto_id:1,quantidade:2,preco:0.01}]},products,null);
  assert.equal(result.ok,true);
  assert.equal(result.total_centavos,2050);
});
test('registered customer receives the existing 14 percent discount',()=>{
  const result=quote({...input,cliente_id:8},products,{id:8,esta_registrado:true});
  assert.equal(result.desconto_centavos,287);
  assert.equal(result.total_centavos,1763);
});
test('client eligibility must be a real boolean',()=>{
  assert.equal(quote({...input,cliente_id:8},products,{id:8,esta_registrado:'true'}).desconto_centavos,0);
});
test('reject stale stock, fractional quantities and duplicate product IDs',()=>{
  for(const itens of [[{produto_id:1,quantidade:5}],[{produto_id:1,quantidade:1.1}],
                     [{produto_id:1,quantidade:1},{produto_id:1,quantidade:1}]])
    assert.equal(quote({...input,itens},products,null).ok,false);
});
test('reject missing customer and malformed catalog prices',()=>{
  assert.equal(quote({...input,cliente_id:8},products,null).ok,false);
  for(const preco of ['-1','NaN','10.001','1e3'])
    assert.equal(quote(input,[{...products[0],preco}],null).ok,false);
});
const secret='independent-webhook-token-for-unit-tests';
const checkoutId='c7b1c696-b27b-4d3d-80b9-d1c018e387f8';
const paid={id:'evt-1',event:'CHECKOUT_PAID',checkout:{id:checkoutId,items:[{value:17.63,quantity:1}]}};
test('authenticate header without accepting duplicate or missing secrets',()=>{
  assert.equal(event([],secret,paid).authorized,false);
  assert.equal(event(['asaas-access-token: wrong'],secret,paid).authorized,false);
  assert.equal(event([`asaas-access-token: ${secret}`,`Asaas-Access-Token: ${secret}`],secret,paid).authorized,false);
  assert.equal(event([`Asaas-Access-Token: ${secret}`],secret,paid).authorized,true);
  assert.equal(event({'asaas-access-token':secret},'',paid).authorized,false);
});
test('paid event carries exact total and deduplication IDs',()=>{
  const result=event({'asaas-access-token':secret},secret,paid);
  assert.equal(result.status,'paid');
  assert.equal(result.total_centavos,1763);
  assert.equal(result.event_id,'evt-1');
  assert.equal(result.checkout_id,checkoutId);
});
test('created and canceled checkouts do not confirm payment',()=>{
  assert.equal(event({'asaas-access-token':secret},secret,{...paid,event:'CHECKOUT_CREATED'}).status,'pending');
  assert.equal(event({'asaas-access-token':secret},secret,{...paid,event:'CHECKOUT_CANCELED'}).status,'canceled');
});
test('reject malformed IDs and flag unverified financial totals',()=>{
  assert.equal(event({'asaas-access-token':secret},secret,{...paid,checkout:{id:'invalid'}}).valid,false);
  const result=event({'asaas-access-token':secret},secret,{...paid,checkout:{id:checkoutId,items:[]}});
  assert.equal(result.total_centavos,null);
});
