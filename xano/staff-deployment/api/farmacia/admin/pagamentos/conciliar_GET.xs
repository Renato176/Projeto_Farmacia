// Read-only financial comparison. Never confirms sales or returns stock.
query "admin/pagamentos/conciliar" verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
    int pedido_id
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

error = "Conciliação administrativa Sandbox necessária."
    }

    db.get pagamento_checkout {

field_name = "id"

field_value = $input.pedido_id
    } as $checkout

    precondition ($checkout != null && $checkout.ambiente == "sandbox") {

error_type = "inputerror"

error = "Pedido Sandbox indisponível."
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
        return await reconcilePayment($var.checkout,$env.ASAAS_API_KEY);
        """

timeout = 20
    } as $result
  }


response = $result
  guid = "oV1AvmqNHJPkknm3XcKT1_S5hUA"
}
