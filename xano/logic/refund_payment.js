async function resolveRefundPayment(order, apiKey, fetcher=fetch) {
  const headers={access_token:apiKey,'User-Agent':'DROGA-NONIMO/1.0'};
  const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;
  const direct=order.forma_pagamento==='debito' && /^pay_[A-Za-z0-9_]+$/.test(order.asaas_checkout_id??'');
  const url='https://api-sandbox.asaas.com/v3/payments'+(direct?'/'+encodeURIComponent(order.asaas_checkout_id):'?externalReference='+encodeURIComponent(reference)+'&limit=2');
  const response=await fetcher(url,{headers,signal:AbortSignal.timeout(15000)});
  if (!response.ok) throw Error('provider_lookup');
  const body=await response.json();
  if (!direct && (body.hasMore || !Array.isArray(body.data) || body.data.length!==1)) throw Error('association');
  const payment=direct?body:body.data[0];
  if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference ||
      (direct?payment.id!==order.asaas_checkout_id:payment.checkoutSession!==order.asaas_checkout_id)) throw Error('association');
  return payment;
}

function refundCents(value) {
  if (!['number','string'].includes(typeof value) || String(value).trim()==='') return null;
  const n=Number(value),c=Math.round(n*100);
  return Number.isSafeInteger(c) && c>=0 && Math.abs(n*100-c)<0.00001?c:null;
}

function refundIdentity(refund) {
  if (!refund || typeof refund!=='object' || Array.isArray(refund)) return null;
  const value=refundCents(refund.value);
  if (value===null || value<=0) return null;
  if (typeof refund.id==='string' && /^[A-Za-z0-9_-]{1,150}$/.test(refund.id)) return 'id:'+refund.id;
  if (typeof refund.dateCreated!=='string' || !/^\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2})?$/.test(refund.dateCreated)) return null;
  // POST and GET may differ by seconds. With no provider refund ID, a date/value
  // pair is usable only while unique within the exact payment's refund list.
  return 'date:'+refund.dateCreated.slice(0,10)+':'+value;
}

function inspectRefundLedger(refunds, gross) {
  const invalid=reason=>({valid:false,reason});
  if (!Array.isArray(refunds)) return invalid('invalid_refunds');
  let done=0,pending=0;
  const identities=new Set();
  for (const refund of refunds) {
    if (!refund || typeof refund!=='object' || Array.isArray(refund)) return invalid('invalid_refunds');
    const value=refundCents(refund.value);
    if (value===null || value<=0 || !['DONE','PENDING','CANCELLED'].includes(refund.status))
      return invalid('invalid_refunds');
    const identity=refundIdentity(refund);
    if (!identity || identities.has(identity)) return invalid('ambiguous_refunds');
    identities.add(identity);
    if (refund.status==='DONE') done+=value;
    if (refund.status==='PENDING') pending+=value;
    if (!Number.isSafeInteger(done+pending) || done+pending>gross) return invalid('refund_exceeds_payment');
  }
  return {valid:true,done,pending,identities};
}

async function requestRefund(order, amount, key, apiKey, fetcher=fetch) {
  const failed=reason=>({operation_status:'failed',reason});
  if (order.status!=='paid' || !Number.isSafeInteger(order.venda_id) || order.venda_id<1 ||
      !Number.isSafeInteger(amount) || amount<=0 || amount>order.total_centavos ||
      !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(key)) return failed('invalid_request');
  let payment;
  try {payment=await resolveRefundPayment(order,apiKey,fetcher);} catch {return {operation_status:'uncertain',reason:'provider_lookup'};}
  const gross=refundCents(payment.originalValue??payment.value);
  if (gross!==order.total_centavos || payment.deleted || payment.chargeback!=null || !['CONFIRMED','RECEIVED'].includes(payment.status) ||
      !['PIX','CREDIT_CARD'].includes(payment.billingType)) return failed('provider_state');
  const ledger=inspectRefundLedger(payment.refunds??[],gross);
  if (!ledger.valid) return failed(ledger.reason);
  const {done,identities:baseline}=ledger;
  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const part=type=>parts.find(p=>p.type===type).value;
  const today=part('year')+'-'+part('month')+'-'+part('day');
  const description='farmacia-estorno-'+key;
  for (const refund of payment.refunds??[]) {
    const identity=refundIdentity(refund);
    if (identity==='date:'+today+':'+amount) return failed('ambiguous_refunds');
    if (refund.description===description || refund.status==='PENDING') return {operation_status:'uncertain',reason:'existing_refund'};
  }
  if (!Number.isSafeInteger(done) || done+amount>gross) return failed('refund_exceeds_payment');
  try {
    const response=await fetcher('https://api-sandbox.asaas.com/v3/payments/'+encodeURIComponent(payment.id)+'/refund',
      {method:'POST',headers:{access_token:apiKey,'Content-Type':'application/json','User-Agent':'DROGA-NONIMO/1.0'},
       body:JSON.stringify({value:amount/100,description}),signal:AbortSignal.timeout(15000)});
    if (!response.ok) return response.status>=400 && response.status<500 && response.status!==408 ?
      failed('provider_rejected'):{operation_status:'uncertain',reason:'provider_response'};
    // Asaas may omit description. Correlate a unique new refund in this POST's response.
    const data=await response.json();
    const responseLedger=inspectRefundLedger(data?.refunds,gross);
    const fresh=responseLedger.valid?data.refunds.filter(r=>!baseline.has(refundIdentity(r))):[];
    if (data.id!==payment.id || fresh.length!==1 || refundCents(fresh[0].value)!==amount ||
        !['DONE','PENDING'].includes(fresh[0].status))
      return {operation_status:'uncertain',payment_id:payment.id,reason:'provider_evidence'};
    // Only a subsequent read with DONE confirms completion, even if the POST already says DONE.
    return {operation_status:'pending',payment_id:payment.id,refund_anchor:refundIdentity(fresh[0]),reason:null};
  } catch {return {operation_status:'uncertain',payment_id:payment.id,reason:'provider_network'};}
}

async function reconcileRefund(order, operation, apiKey, fetcher=fetch) {
  try {
    const payment=await resolveRefundPayment(order,apiKey,fetcher);
    if (refundCents(payment.originalValue??payment.value)!==order.total_centavos || !Array.isArray(payment.refunds))
      return {operation_status:'uncertain',reason:'provider_evidence'};
    const ledger=inspectRefundLedger(payment.refunds,order.total_centavos);
    if (!ledger.valid) return {operation_status:'uncertain',reason:ledger.reason};
    const matches=payment.refunds.filter(r=>operation.refund_anchor?
      refundIdentity(r)===operation.refund_anchor:r.description==='farmacia-estorno-'+operation.operation_key);
    if (matches.length!==1 || refundCents(matches[0].value)!==operation.valor_centavos)
      return {operation_status:'uncertain',reason:'provider_evidence'};
    const status={DONE:'done',PENDING:'pending',CANCELLED:'failed'}[matches[0].status];
    return status?{operation_status:status,payment_id:payment.id,reason:null}:{operation_status:'uncertain',reason:'provider_evidence'};
  } catch {return {operation_status:'uncertain',reason:'provider_lookup'};}
}
