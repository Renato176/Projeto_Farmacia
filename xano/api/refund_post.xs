// Durable, administrator-only Sandbox refund request. Never restores inventory.
query "admin/pagamentos/estornar" verb=POST {
  api_group = "Farmacia"
  auth = "user"
  input {
    int pedido_id
    int valor_centavos filters=min:1
    uuid operation_key
  }
  stack {
    var $admin_user_id { value = $auth.id }
    api.lambda {
      code = "function refundCents(value) {\n  if (!['number','string'].includes(typeof value) || String(value).trim()==='') return null;\n  const n=Number(value),c=Math.round(n*100);\n  return Number.isSafeInteger(c) && c>=0 && Math.abs(n*100-c)<0.00001?c:null;\n}\n\nfunction refundIdentity(refund) {\n  if (!refund || typeof refund!=='object' || Array.isArray(refund)) return null;\n  const value=refundCents(refund.value);\n  if (value===null || value<=0) return null;\n  if (typeof refund.id==='string' && /^[A-Za-z0-9_-]{1,150}$/.test(refund.id)) return 'id:'+refund.id;\n  if (typeof refund.dateCreated!=='string' || !/^\\d{4}-\\d{2}-\\d{2}(?:[ T]\\d{2}:\\d{2}:\\d{2})?$/.test(refund.dateCreated)) return null;\n  // POST and GET may differ by seconds. With no provider refund ID, a date/value\n  // pair is usable only while unique within the exact payment's refund list.\n  return 'date:'+refund.dateCreated.slice(0,10)+':'+value;\n}\n\nfunction inspectRefundLedger(refunds, gross) {\n  const invalid=reason=>({valid:false,reason});\n  if (!Array.isArray(refunds)) return invalid('invalid_refunds');\n  let done=0,pending=0;\n  const identities=new Set();\n  for (const refund of refunds) {\n    if (!refund || typeof refund!=='object' || Array.isArray(refund)) return invalid('invalid_refunds');\n    const value=refundCents(refund.value);\n    if (value===null || value<=0 || !['DONE','PENDING','CANCELLED'].includes(refund.status))\n      return invalid('invalid_refunds');\n    const identity=refundIdentity(refund);\n    if (!identity || identities.has(identity)) return invalid('ambiguous_refunds');\n    identities.add(identity);\n    if (refund.status==='DONE') done+=value;\n    if (refund.status==='PENDING') pending+=value;\n    if (!Number.isSafeInteger(done+pending) || done+pending>gross) return invalid('refund_exceeds_payment');\n  }\n  return {valid:true,done,pending,identities};\n}\n\nfunction isPaymentsAdmin(userId, configuredIds) {\n  if (!Number.isSafeInteger(userId) || userId < 1 || typeof configuredIds !== 'string') return false;\n  const ids=configuredIds.split(',').map(s=>s.trim());\n  return ids.length>0 && ids.every(s=>/^[1-9]\\d*$/.test(s) && Number.isSafeInteger(Number(s))) && ids.includes(String(userId));\n}\n\nfunction assessPayment(order, payment) {\n  const manual=reason=>({pedido_id:order.id,result:'manual_review',reason});\n  const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;\n  if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference)\n    return manual('provider_association');\n  const expectedId=order.asaas_checkout_id;\n  if (order.forma_pagamento==='debito' ? payment.id!==expectedId : payment.checkoutSession!==expectedId)\n    return manual('provider_association');\n  const gross=refundCents(payment.originalValue??payment.value);\n  if (gross!==order.total_centavos) return manual('amount_mismatch');\n  const ledger=inspectRefundLedger(payment.refunds??[],gross);\n  if (!ledger.valid) return manual(ledger.reason);\n  const {done,pending}=ledger;\n  const disputes=['CHARGEBACK_REQUESTED','CHARGEBACK_DISPUTE','AWAITING_CHARGEBACK_REVERSAL'];\n  const chargeback=payment.chargeback;\n  if (chargeback!=null && (typeof chargeback!=='object' || Array.isArray(chargeback) ||\n      typeof chargeback.status!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.status) ||\n      (chargeback.reason!=null && (typeof chargeback.reason!=='string' || !/^[A-Z_]{1,100}$/.test(chargeback.reason)))))\n    return manual('invalid_chargeback');\n  // A nested chargeback must not be hidden by a CONFIRMED payment status.\n  // Even REVERSED needs financial follow-up; it does not itself prove settlement.\n  let financial=chargeback!=null?(chargeback.status==='REVERSED'?'chargeback_reversed':'disputed'):\n    disputes.includes(payment.status)?'disputed':pending>0?'refund_pending':done===gross?'refunded':done>0?'partially_refunded':'none';\n  if (payment.status==='REFUNDED' && done!==gross) return manual('refund_evidence_missing');\n  const paid=['CONFIRMED','RECEIVED'].includes(payment.status);\n  const localPaid=order.status==='paid' && Number.isSafeInteger(order.venda_id) && order.venda_id>0;\n  const canceled=payment.deleted===true || payment.status==='DELETED';\n  const consistent=financial==='none' && ((paid && localPaid) ||\n    (canceled && ['canceled','failed','expired'].includes(order.status)) ||\n    (!canceled && ['PENDING','OVERDUE'].includes(payment.status) && order.status==='pending'));\n  return {pedido_id:order.id,payment_id:payment.id,provider_status:payment.status,\n    result:consistent?'matched':'manual_review',financial_status:financial,\n    chargeback_status:chargeback?.status??null,chargeback_reason:chargeback?.reason??null,\n    total_centavos:gross,estornado_centavos:done,estorno_pendente_centavos:pending,\n    saldo_apos_estorno_centavos:gross-done,reason:consistent?null:financial==='none'?'state_mismatch':'financial_follow_up'};\n}\n\nasync function reconcilePayment(order, apiKey, fetcher=fetch) {\n  try {\n    const headers={access_token:apiKey,'User-Agent':'DROGA-NONIMO/1.0'};\n    if (order.forma_pagamento==='debito' && /^pay_[A-Za-z0-9_]+$/.test(order.asaas_checkout_id??'')) {\n      // Direct lookup includes deleted invoices, omitted from the default list.\n      const direct=await fetcher('https://api-sandbox.asaas.com/v3/payments/'+encodeURIComponent(order.asaas_checkout_id),\n        {headers,signal:AbortSignal.timeout(15000)});\n      if (!direct.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:direct.status};\n      return assessPayment(order,await direct.json());\n    }\n    const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;\n    const response=await fetcher('https://api-sandbox.asaas.com/v3/payments?externalReference='+encodeURIComponent(reference)+'&limit=2',\n      {headers,signal:AbortSignal.timeout(15000)});\n    if (!response.ok) return {pedido_id:order.id,result:'unavailable',reason:'provider_http',http:response.status};\n    const list=await response.json();\n    if (list.hasMore || !Array.isArray(list.data) || list.data.length!==1)\n      return {pedido_id:order.id,result:'manual_review',reason:'provider_lookup_not_unique'};\n    return assessPayment(order,list.data[0]);\n  } catch {return {pedido_id:order.id,result:'unavailable',reason:'provider_network'};}\n}\nreturn isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);"
      timeout = 5
    } as $allowed
    precondition ($allowed && $env.ASAAS_ENVIRONMENT == "sandbox") {
      error_type = "accessdenied"
      error = "Estorno administrativo Sandbox necessário."
    }
    var $send_request { value = false }
    var $event_key { value = "refund:"|concat:$input.operation_key }
    db.transaction {
      stack {
        db.add_or_edit pagamento_lock {
          field_name = "escopo"
          field_value = "estoque"
          data = {escopo: "estoque", updated_at: "now"}
        } as $lock
        db.get pagamento_checkout {
          field_name = "id"
          field_value = $input.pedido_id
        } as $checkout
        precondition ($checkout != null && $checkout.ambiente == "sandbox" && $checkout.status == "paid" && $checkout.venda_id != null && $checkout.asaas_checkout_id != null && $input.valor_centavos <= $checkout.total_centavos) {
          error_type = "inputerror"
          error = "Pedido e valor indisponíveis para estorno."
        }
        db.get pagamento_evento {
          field_name = "event_id"
          field_value = $event_key
        } as $operation
        conditional {
          if ($operation != null) {
            precondition ($operation.event_type == "INTERNAL_REFUND_REQUEST" && $operation.payload.pedido_id == $checkout.id && $operation.payload.valor_centavos == $input.valor_centavos) {
              error_type = "inputerror"
              error = "Chave de estorno já utilizada com outros dados."
            }
          }
          else {
            db.query pagamento_evento {
              where = $db.pagamento_evento.checkout_id == $checkout.asaas_checkout_id && $db.pagamento_evento.event_type == "INTERNAL_REFUND_REQUEST" && $db.pagamento_evento.status == "received"
              return = {type: "list"}
            } as $open_operations
            precondition (($open_operations|count) == 0) {
              error_type = "inputerror"
              error = "Concilie o estorno anterior antes de solicitar outro."
            }
            db.add pagamento_evento {
              data = {
                event_id: $event_key
                event_type: "INTERNAL_REFUND_REQUEST"
                checkout_id: $checkout.asaas_checkout_id
                status: "received"
                payload: {pedido_id: $checkout.id, usuario_id: $auth.id, operation_key: $input.operation_key, valor_centavos: $input.valor_centavos, operation_status: "created"}
              }
            } as $operation
            var $send_request { value = true }
          }
        }
      }
    }
    conditional {
      if ($send_request) {
        api.lambda {
          code = "async function resolveRefundPayment(order, apiKey, fetcher=fetch) {\n  const headers={access_token:apiKey,'User-Agent':'DROGA-NONIMO/1.0'};\n  const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;\n  const direct=order.forma_pagamento==='debito' && /^pay_[A-Za-z0-9_]+$/.test(order.asaas_checkout_id??'');\n  const url='https://api-sandbox.asaas.com/v3/payments'+(direct?'/'+encodeURIComponent(order.asaas_checkout_id):'?externalReference='+encodeURIComponent(reference)+'&limit=2');\n  const response=await fetcher(url,{headers,signal:AbortSignal.timeout(15000)});\n  if (!response.ok) throw Error('provider_lookup');\n  const body=await response.json();\n  if (!direct && (body.hasMore || !Array.isArray(body.data) || body.data.length!==1)) throw Error('association');\n  const payment=direct?body:body.data[0];\n  if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference ||\n      (direct?payment.id!==order.asaas_checkout_id:payment.checkoutSession!==order.asaas_checkout_id)) throw Error('association');\n  return payment;\n}\n\nfunction refundCents(value) {\n  if (!['number','string'].includes(typeof value) || String(value).trim()==='') return null;\n  const n=Number(value),c=Math.round(n*100);\n  return Number.isSafeInteger(c) && c>=0 && Math.abs(n*100-c)<0.00001?c:null;\n}\n\nfunction refundIdentity(refund) {\n  if (!refund || typeof refund!=='object' || Array.isArray(refund)) return null;\n  const value=refundCents(refund.value);\n  if (value===null || value<=0) return null;\n  if (typeof refund.id==='string' && /^[A-Za-z0-9_-]{1,150}$/.test(refund.id)) return 'id:'+refund.id;\n  if (typeof refund.dateCreated!=='string' || !/^\\d{4}-\\d{2}-\\d{2}(?:[ T]\\d{2}:\\d{2}:\\d{2})?$/.test(refund.dateCreated)) return null;\n  // POST and GET may differ by seconds. With no provider refund ID, a date/value\n  // pair is usable only while unique within the exact payment's refund list.\n  return 'date:'+refund.dateCreated.slice(0,10)+':'+value;\n}\n\nfunction inspectRefundLedger(refunds, gross) {\n  const invalid=reason=>({valid:false,reason});\n  if (!Array.isArray(refunds)) return invalid('invalid_refunds');\n  let done=0,pending=0;\n  const identities=new Set();\n  for (const refund of refunds) {\n    if (!refund || typeof refund!=='object' || Array.isArray(refund)) return invalid('invalid_refunds');\n    const value=refundCents(refund.value);\n    if (value===null || value<=0 || !['DONE','PENDING','CANCELLED'].includes(refund.status))\n      return invalid('invalid_refunds');\n    const identity=refundIdentity(refund);\n    if (!identity || identities.has(identity)) return invalid('ambiguous_refunds');\n    identities.add(identity);\n    if (refund.status==='DONE') done+=value;\n    if (refund.status==='PENDING') pending+=value;\n    if (!Number.isSafeInteger(done+pending) || done+pending>gross) return invalid('refund_exceeds_payment');\n  }\n  return {valid:true,done,pending,identities};\n}\n\nasync function requestRefund(order, amount, key, apiKey, fetcher=fetch) {\n  const failed=reason=>({operation_status:'failed',reason});\n  if (order.status!=='paid' || !Number.isSafeInteger(order.venda_id) || order.venda_id<1 ||\n      !Number.isSafeInteger(amount) || amount<=0 || amount>order.total_centavos ||\n      !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(key)) return failed('invalid_request');\n  let payment;\n  try {payment=await resolveRefundPayment(order,apiKey,fetcher);} catch {return {operation_status:'uncertain',reason:'provider_lookup'};}\n  const gross=refundCents(payment.originalValue??payment.value);\n  if (gross!==order.total_centavos || payment.deleted || payment.chargeback!=null || !['CONFIRMED','RECEIVED'].includes(payment.status) ||\n      !['PIX','CREDIT_CARD'].includes(payment.billingType)) return failed('provider_state');\n  const ledger=inspectRefundLedger(payment.refunds??[],gross);\n  if (!ledger.valid) return failed(ledger.reason);\n  const {done,identities:baseline}=ledger;\n  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());\n  const part=type=>parts.find(p=>p.type===type).value;\n  const today=part('year')+'-'+part('month')+'-'+part('day');\n  const description='farmacia-estorno-'+key;\n  for (const refund of payment.refunds??[]) {\n    const identity=refundIdentity(refund);\n    if (identity==='date:'+today+':'+amount) return failed('ambiguous_refunds');\n    if (refund.description===description || refund.status==='PENDING') return {operation_status:'uncertain',reason:'existing_refund'};\n  }\n  if (!Number.isSafeInteger(done) || done+amount>gross) return failed('refund_exceeds_payment');\n  try {\n    const response=await fetcher('https://api-sandbox.asaas.com/v3/payments/'+encodeURIComponent(payment.id)+'/refund',\n      {method:'POST',headers:{access_token:apiKey,'Content-Type':'application/json','User-Agent':'DROGA-NONIMO/1.0'},\n       body:JSON.stringify({value:amount/100,description}),signal:AbortSignal.timeout(15000)});\n    if (!response.ok) return response.status>=400 && response.status<500 && response.status!==408 ?\n      failed('provider_rejected'):{operation_status:'uncertain',reason:'provider_response'};\n    // Asaas may omit description. Correlate a unique new refund in this POST's response.\n    const data=await response.json();\n    const responseLedger=inspectRefundLedger(data?.refunds,gross);\n    const fresh=responseLedger.valid?data.refunds.filter(r=>!baseline.has(refundIdentity(r))):[];\n    if (data.id!==payment.id || fresh.length!==1 || refundCents(fresh[0].value)!==amount ||\n        !['DONE','PENDING'].includes(fresh[0].status))\n      return {operation_status:'uncertain',payment_id:payment.id,reason:'provider_evidence'};\n    // Only a subsequent read with DONE confirms completion, even if the POST already says DONE.\n    return {operation_status:'pending',payment_id:payment.id,refund_anchor:refundIdentity(fresh[0]),reason:null};\n  } catch {return {operation_status:'uncertain',payment_id:payment.id,reason:'provider_network'};}\n}\n\nasync function reconcileRefund(order, operation, apiKey, fetcher=fetch) {\n  try {\n    const payment=await resolveRefundPayment(order,apiKey,fetcher);\n    if (refundCents(payment.originalValue??payment.value)!==order.total_centavos || !Array.isArray(payment.refunds))\n      return {operation_status:'uncertain',reason:'provider_evidence'};\n    const ledger=inspectRefundLedger(payment.refunds,order.total_centavos);\n    if (!ledger.valid) return {operation_status:'uncertain',reason:ledger.reason};\n    const matches=payment.refunds.filter(r=>operation.refund_anchor?\n      refundIdentity(r)===operation.refund_anchor:r.description==='farmacia-estorno-'+operation.operation_key);\n    if (matches.length!==1 || refundCents(matches[0].value)!==operation.valor_centavos)\n      return {operation_status:'uncertain',reason:'provider_evidence'};\n    const status={DONE:'done',PENDING:'pending',CANCELLED:'failed'}[matches[0].status];\n    return status?{operation_status:status,payment_id:payment.id,reason:null}:{operation_status:'uncertain',reason:'provider_evidence'};\n  } catch {return {operation_status:'uncertain',reason:'provider_lookup'};}\n}\nreturn await requestRefund($var.checkout,$input.valor_centavos,$input.operation_key,$env.ASAAS_API_KEY);"
          timeout = 40
        } as $provider_result
        db.transaction {
          stack {
            db.edit pagamento_lock {
              field_name = "id"
              field_value = $lock.id
              data = {updated_at: "now"}
            } as $locked
            db.get pagamento_evento {
              field_name = "id"
              field_value = $operation.id
            } as $operation
            conditional {
              if ($operation.status != "processed") {
                api.lambda {
                  code = "return {...$var.operation.payload,...$var.provider_result};"
                  timeout = 5
                } as $merged
                var $audit_status { value = "received" }
                conditional {
                  if ($merged.operation_status == "failed" || $merged.operation_status == "done") {
                    var $audit_status { value = "processed" }
                  }
                }
                db.edit pagamento_evento {
                  field_name = "id"
                  field_value = $operation.id
                  data = {payload: $merged, status: $audit_status, processed_at: "now"}
                } as $operation
              }
            }
          }
        }
      }
    }
  }
  response = $operation.payload
}
