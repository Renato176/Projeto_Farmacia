// Administrator audit of persisted sale and line items, without customer documents.
query "admin/pagamentos/auditoria" verb=GET {
  api_group = "Farmacia"
  auth = "user"
  input { int pedido_id }
  stack {
    var $admin_user_id { value = $auth.id }
    api.lambda {
      code = "function refundCents(value) {\n  if (!['number','string'].includes(typeof value) || String(value).trim()==='') return null;\n  const n=Number(value),c=Math.round(n*100);\n  return Number.isSafeInteger(c) && c>=0 && Math.abs(n*100-c)<0.00001?c:null;\n}\n\nfunction refundIdentity(refund) {\n  if (!refund || typeof refund!=='object' || Array.isArray(refund)) return null;\n  const value=refundCents(refund.value);\n  if (value===null || value<=0) return null;\n  if (typeof refund.id==='string' && /^[A-Za-z0-9_-]{1,150}$/.test(refund.id)) return 'id:'+refund.id;\n  if (typeof refund.dateCreated!=='string' || !/^\\d{4}-\\d{2}-\\d{2}(?:[ T]\\d{2}:\\d{2}:\\d{2})?$/.test(refund.dateCreated)) return null;\n  // POST and GET may differ by seconds. With no provider refund ID, a date/value\n  // pair is usable only while unique within the exact payment's refund list.\n  return 'date:'+refund.dateCreated.slice(0,10)+':'+value;\n}\n\nfunction inspectRefundLedger(refunds, gross) {\n  const invalid=reason=>({valid:false,reason});\n  if (!Array.isArray(refunds)) return invalid('invalid_refunds');\n  let done=0,pending=0;\n  const identities=new Set();\n  for (const refund of refunds) {\n    if (!refund || typeof refund!=='object' || Array.isArray(refund)) return invalid('invalid_refunds');\n    const value=refundCents(refund.value);\n    if (value===null || value<=0 || !['DONE','PENDING','CANCELLED'].includes(refund.status))\n      return invalid('invalid_refunds');\n    const identity=refundIdentity(refund);\n    if (!identity || identities.has(identity)) return invalid('ambiguous_refunds');\n    identities.add(identity);\n    if (refund.status==='DONE') done+=value;\n    if (refund.status==='PENDING') pending+=value;\n    if (!Number.isSafeInteger(done+pending) || done+pending>gross) return invalid('refund_exceeds_payment');\n  }\n  return {valid:true,done,pending,identities};\n}\n\nfunction isPaymentsAdmin(userId, configuredIds) {\n  if (!Number.isSafeInteger(userId) || userId < 1 || typeof configuredIds !== 'string') return false;\n  const ids=configuredIds.split(',').map(s=>s.trim());\n  return ids.length>0 && ids.every(s=>/^[1-9]\\d*$/.test(s) && Number.isSafeInteger(Number(s))) && ids.includes(String(userId));\n}\n\nfunction assessPayment(order, payment) {\n  const manual=reason=>({pedido_id:order.id,result:'manual_review',reason});\n  const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;\n  if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference)\n    return manual('provider_association');\n  const expectedId=order.asaas_checkout_id;\n  if (order.forma_pagamento==='debito' ? payment.id!==expectedId : payment.checkoutSession!==expectedId)\n    return manual('provider_association');\n  const gross=refundCents(payment.originalValue??payment.value);\n  if (gross!==order.total_centavos) return manual('amount_mismatch');\n  const ledger=inspectRefundLedger(payment.refunds??[],gross);\n  if (!ledger.valid) return manual(ledger.reason);\n  const {done,pending}=ledger;\n  const disputes=['CHARGEBACK_REQUESTED','CHARGEBACK_DISPUTE','AWAITING_CHARGEBACK_REVERSAL'];\n  const chargeback=payment.chargeback;\n  if (chargeback!=null && (typeof chargeback!=='object' || Array.isArray(chargeback) ||\n      typeof chargeback.status!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.status) ||\n      (chargeback.reason!=null && (typeof chargeback.reason!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.reason)))))\n    return manual('invalid_chargeback');\n  // A nested chargeback must not be hidden by a CONFIRMED payment status.\n  // Even REVERSED needs financial follow-up; it does not itself prove settlement.\n  let financial=chargeback!=null?(chargeback.status==='REVERSED'?'chargeback_reversed':'disputed'):\n    disputes.includes(payment.status)?'disputed':pending>0?'refund_pending':done===gross?'refunded':done>0?'partially_refunded':'none';\n  if (payment.status==='REFUNDED' && done!==gross) return manual('refund_evidence_missing');\n  const paid=['CONFIRMED','RECEIVED'].includes(payment.status);\n  const localPaid=order.status==='paid' && Number.isSafeInteger(order.venda_id) && order.venda_id>0;\n  const canceled=payment.deleted===true || payment.status==='DELETED';\n  const consistent=financial==='none' && ((paid && localPaid) ||\n    (canceled && ['canceled','failed','expired'].includes(order.status)) ||\n    (!canceled && ['PENDING','OVERDUE'].includes(payment.status) && order.status==='pending'));\n  return {pedido_id:order.id,payment_id:payment.id,provider_status:payment.status,\n    result:consistent?'matched':'manual_review',financial_status:financial,\n    chargeback_status:chargeback?.status??null,chargeback_reason:chargeback?.reason??null,\n    total_centavos:gross,estornado_centavos:done,estorno_pendente_centavos:pending,\n    saldo_apos_estorno_centavos:gross-done,reason:consistent?null:financial==='none'?'state_mismatch':'financial_follow_up'};\n}\n\nasync function reconcilePayment(order, apiKey, fetcher=fetch) {\n  try {\n    const headers={access_token:apiKey,'User-Agent':'DROGA-NONIMO/1.0'};\n    if (order.forma_pagamento==='debito' && /^pay_[A-Za-z0-9_]+$/.test(order.asaas_checkout_id??'')) {\n      // Direct lookup includes deleted invoices, omitted from the default list.\n      const direct=await fetcher('https://api-sandbox.asaas.com/v3/payments/'+encodeURIComponent(order.asaas_checkout_id),\n        {headers,signal:AbortSignal.timeout(15000)});\n      if (!direct.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:direct.status};\n      return assessPayment(order,await direct.json());\n    }\n    const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;\n    const response=await fetcher('https://api-sandbox.asaas.com/v3/payments?externalReference='+encodeURIComponent(reference)+'&limit=2',\n      {headers,signal:AbortSignal.timeout(15000)});\n    if (!response.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:response.status};\n    const list=await response.json();\n    if (list.hasMore || !Array.isArray(list.data) || list.data.length!==1)\n      return {pedido_id:order.id,result:'manual_review',reason:'provider_lookup_not_unique'};\n    return assessPayment(order,list.data[0]);\n  } catch {return {pedido_id:order.id,result:'unavailable',reason:'provider_network'};}\n}\nreturn isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);"
      timeout = 5
    } as $allowed
    precondition ($allowed) {
      error_type = "accessdenied"
      error = "Acesso financeiro administrativo necessário."
    }
    db.get pagamento_checkout {
      field_name = "id"
      field_value = $input.pedido_id
    } as $checkout
    precondition ($checkout != null) {
      error_type = "inputerror"
      error = "Pedido indisponível."
    }
    var $sales { value = [] }
    var $sale_items { value = [] }
    conditional {
      if ($checkout.venda_id != null && $checkout.venda_id > 0) {
        db.query venda {
          where = $db.venda.id == $checkout.venda_id
          return = {type: "list"}
          output = ["id", "usuario_id", "valor_total", "desconto_aplicado", "forma_pagamento", "criado_em"]
        } as $sales
        db.query item_venda {
          where = $db.item_venda.venda_id == $checkout.venda_id
          return = {type: "list"}
          output = ["id", "venda_id", "produto_id", "quantidade", "preco_unitario"]
        } as $sale_items
      }
    }
  }
  response = {
    pedido: {id: $checkout.id, usuario_id: $checkout.usuario_id, ambiente: $checkout.ambiente, status: $checkout.status, forma_solicitada: $checkout.forma_pagamento, subtotal_centavos: $checkout.subtotal_centavos, desconto_centavos: $checkout.desconto_centavos, total_centavos: $checkout.total_centavos, estoque_reservado: $checkout.estoque_reservado, venda_id: $checkout.venda_id, itens: $checkout.itens}
    vendas: $sales
    itens_venda: $sale_items
  }
}
