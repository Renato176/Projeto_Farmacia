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

function isPaymentsAdmin(userId, configuredIds) {
  if (!Number.isSafeInteger(userId) || userId < 1 || typeof configuredIds !== 'string') return false;
  const ids=configuredIds.split(',').map(s=>s.trim());
  return ids.length>0 && ids.every(s=>/^[1-9]\d*$/.test(s) && Number.isSafeInteger(Number(s))) && ids.includes(String(userId));
}

function assessPayment(order, payment) {
  const manual=reason=>({pedido_id:order.id,result:'manual_review',reason});
  const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;
  if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference)
    return manual('provider_association');
  const expectedId=order.asaas_checkout_id;
  if (order.forma_pagamento==='debito' ? payment.id!==expectedId : payment.checkoutSession!==expectedId)
    return manual('provider_association');
  const gross=refundCents(payment.originalValue??payment.value);
  if (gross!==order.total_centavos) return manual('amount_mismatch');
  const ledger=inspectRefundLedger(payment.refunds??[],gross);
  if (!ledger.valid) return manual(ledger.reason);
  const {done,pending}=ledger;
  const disputes=['CHARGEBACK_REQUESTED','CHARGEBACK_DISPUTE','AWAITING_CHARGEBACK_REVERSAL'];
  const chargeback=payment.chargeback;
  if (chargeback!=null && (typeof chargeback!=='object' || Array.isArray(chargeback) ||
      typeof chargeback.status!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.status) ||
      (chargeback.reason!=null && (typeof chargeback.reason!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.reason)))))
    return manual('invalid_chargeback');
  // A nested chargeback must not be hidden by a CONFIRMED payment status.
  // Even REVERSED needs financial follow-up; it does not itself prove settlement.
  let financial=chargeback!=null?(chargeback.status==='REVERSED'?'chargeback_reversed':'disputed'):
    disputes.includes(payment.status)?'disputed':pending>0?'refund_pending':done===gross?'refunded':done>0?'partially_refunded':'none';
  if (payment.status==='REFUNDED' && done!==gross) return manual('refund_evidence_missing');
  const paid=['CONFIRMED','RECEIVED'].includes(payment.status);
  const localPaid=order.status==='paid' && Number.isSafeInteger(order.venda_id) && order.venda_id>0;
  const canceled=payment.deleted===true || payment.status==='DELETED';
  const consistent=financial==='none' && ((paid && localPaid) ||
    (canceled && ['canceled','failed','expired'].includes(order.status)) ||
    (!canceled && ['PENDING','OVERDUE'].includes(payment.status) && order.status==='pending'));
  return {pedido_id:order.id,payment_id:payment.id,provider_status:payment.status,
    result:consistent?'matched':'manual_review',financial_status:financial,
    chargeback_status:chargeback?.status??null,chargeback_reason:chargeback?.reason??null,
    total_centavos:gross,estornado_centavos:done,estorno_pendente_centavos:pending,
    saldo_apos_estorno_centavos:gross-done,reason:consistent?null:financial==='none'?'state_mismatch':'financial_follow_up'};
}

async function reconcilePayment(order, apiKey, fetcher=fetch) {
  try {
    const headers={access_token:apiKey,'User-Agent':'DROGA-NONIMO/1.0'};
    if (order.forma_pagamento==='debito' && /^pay_[A-Za-z0-9_]+$/.test(order.asaas_checkout_id??'')) {
      // Direct lookup includes deleted invoices, omitted from the default list.
      const direct=await fetcher('https://api-sandbox.asaas.com/v3/payments/'+encodeURIComponent(order.asaas_checkout_id),
        {headers,signal:AbortSignal.timeout(15000)});
      if (!direct.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:direct.status};
      return assessPayment(order,await direct.json());
    }
    const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;
    const response=await fetcher('https://api-sandbox.asaas.com/v3/payments?externalReference='+encodeURIComponent(reference)+'&limit=2',
      {headers,signal:AbortSignal.timeout(15000)});
    if (!response.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:response.status};
    const list=await response.json();
    if (list.hasMore || !Array.isArray(list.data) || list.data.length!==1)
      return {pedido_id:order.id,result:'manual_review',reason:'provider_lookup_not_unique'};
    return assessPayment(order,list.data[0]);
  } catch {return {pedido_id:order.id,result:'unavailable',reason:'provider_network'};}
}
