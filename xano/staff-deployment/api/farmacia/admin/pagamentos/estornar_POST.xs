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
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    var $admin_user_id {

value = $auth.id
    }

    api.lambda {

code = """
        function isPaymentsAdmin(userId, configuredIds) {
          if (!Number.isSafeInteger(userId) || userId < 1 || typeof configuredIds !== 'string') return false;
          const ids=configuredIds.split(',').map(s=>s.trim());
          return ids.length>0 && ids.every(s=>/^[1-9]\d*$/.test(s) && Number.isSafeInteger(Number(s))) && ids.includes(String(userId));
        }

        function assessPayment(order, payment) {
          const manual=reason=>({pedido_id:order.id,result:'manual_review',reason});
          const cents=value=>{
            if ((typeof value!=='number' && typeof value!=='string') || value==='') return null;
            const n=Number(value),c=Math.round(n*100);
            return Number.isFinite(n) && Number.isSafeInteger(c) && c>=0 && Math.abs(n*100-c)<0.00001?c:null;
          };
          const reference=(order.forma_pagamento==='debito'?'farmacia-fatura-':'farmacia-checkout-')+order.id;
          if (!payment || !/^pay_[A-Za-z0-9_]+$/.test(payment.id??'') || payment.externalReference!==reference)
            return manual('provider_association');
          const expectedId=order.asaas_checkout_id;
          if (order.forma_pagamento==='debito' ? payment.id!==expectedId : payment.checkoutSession!==expectedId)
            return manual('provider_association');
          const gross=cents(payment.originalValue??payment.value);
          if (gross!==order.total_centavos) return manual('amount_mismatch');
          const refunds=payment.refunds??[];
          if (!Array.isArray(refunds)) return manual('invalid_refunds');
          let done=0,pending=0;
          for (const refund of refunds) {
            const value=cents(refund.value);
            if (value===null || value<=0 || !['DONE','PENDING','CANCELLED'].includes(refund.status))
              return manual('invalid_refunds');
            if (refund.status==='DONE') done+=value;
            if (refund.status==='PENDING') pending+=value;
          }
          if (!Number.isSafeInteger(done+pending) || done+pending>gross) return manual('refund_exceeds_payment');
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
        return isPaymentsAdmin($var.admin_user_id,$env.PAYMENTS_ADMIN_USER_IDS);
        """

timeout = 5
    } as $allowed

    precondition ($allowed && $env.ASAAS_ENVIRONMENT == "sandbox") {

error_type = "accessdenied"

error = "Estorno administrativo Sandbox necessário."
    }

    var $send_request {

value = false
    }

    var $event_key {

value = "refund:"|concat:$input.operation_key
    }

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
                event_id   : $event_key
                event_type : "INTERNAL_REFUND_REQUEST"
                checkout_id: $checkout.asaas_checkout_id
                status     : "received"
                payload    : {
                pedido_id       : $checkout.id
                usuario_id      : $auth.id
                operation_key   : $input.operation_key
                valor_centavos  : $input.valor_centavos
                operation_status: "created"
              }
              }
            } as $operation

            var $send_request {

value = true
            }
          }
        }
      }
    }

    conditional {
      if ($send_request) {
        api.lambda {

code = """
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
              const value=refundCents(refund?.value);
              if (value===null || value<=0) return null;
              if (typeof refund.id==='string' && /^[A-Za-z0-9_-]{1,150}$/.test(refund.id)) return 'id:'+refund.id;
              if (typeof refund.dateCreated!=='string' || !/^\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2})?$/.test(refund.dateCreated)) return null;
              // POST and GET may differ by seconds. With no provider refund ID, a date/value
              // pair is usable only while unique within the exact payment's refund list.
              return 'date:'+refund.dateCreated.slice(0,10)+':'+value;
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
              if (!Array.isArray(payment.refunds??[])) return failed('invalid_refunds');
              let done=0;
              const baseline=new Set();
              const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
              const part=type=>parts.find(p=>p.type===type).value;
              const today=part('year')+'-'+part('month')+'-'+part('day');
              const description='farmacia-estorno-'+key;
              for (const refund of payment.refunds??[]) {
                const value=refundCents(refund.value);
                const identity=refundIdentity(refund);
                if (!identity || baseline.has(identity)) return failed('ambiguous_refunds');
                baseline.add(identity);
                if (identity==='date:'+today+':'+amount) return failed('ambiguous_refunds');
                if (refund.description===description || refund.status==='PENDING') return {operation_status:'uncertain',reason:'existing_refund'};
                if (value===null || value<=0 || !['DONE','CANCELLED'].includes(refund.status)) return failed('invalid_refunds');
                if (refund.status==='DONE') done+=value;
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
                const fresh=Array.isArray(data.refunds)?data.refunds.filter(r=>refundIdentity(r) && !baseline.has(refundIdentity(r))):[];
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
                const matches=payment.refunds.filter(r=>operation.refund_anchor?
                  refundIdentity(r)===operation.refund_anchor:r.description==='farmacia-estorno-'+operation.operation_key);
                if (matches.length!==1 || refundCents(matches[0].value)!==operation.valor_centavos)
                  return {operation_status:'uncertain',reason:'provider_evidence'};
                const status={DONE:'done',PENDING:'pending',CANCELLED:'failed'}[matches[0].status];
                return status?{operation_status:status,payment_id:payment.id,reason:null}:{operation_status:'uncertain',reason:'provider_evidence'};
              } catch {return {operation_status:'uncertain',reason:'provider_lookup'};}
            }
            return await requestRefund($var.checkout,$input.valor_centavos,$input.operation_key,$env.ASAAS_API_KEY);
            """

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

                var $audit_status {

value = "received"
                }

                conditional {
                  if ($merged.operation_status == "failed" || $merged.operation_status == "done") {
                    var $audit_status {

value = "processed"
                    }
                  }
                }

                db.edit pagamento_evento {

field_name = "id"

field_value = $operation.id

data = {
                    payload     : $merged
                    status      : $audit_status
                    processed_at: "now"
                  }
                } as $operation
              }
            }
          }
        }
      }
    }
  }


response = $operation.payload
  guid = "4ykJYRbfYr9UirNL21MW9bzgGgY"
}
