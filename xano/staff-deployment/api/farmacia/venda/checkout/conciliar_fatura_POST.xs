// Recover a Sandbox invoice after a lost or invalid creation response. Never creates a charge.
query "venda/checkout/conciliar_fatura" verb=POST {

api_group = "Farmacia"

auth = "user"

  input {
    int pedido_id
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.get pagamento_checkout {

field_name = "id"

field_value = $input.pedido_id
    } as $checkout

    precondition ($checkout != null) {

error_type = "inputerror"

error = "Pedido não encontrado."
    }

    precondition ($checkout.usuario_id == $auth.id && $checkout.ambiente == "sandbox" && $checkout.forma_pagamento == "debito") {

error_type = "accessdenied"

error = "Fatura indisponível."
    }

    conditional {
      if ($checkout.status == "uncertain") {
        api.lambda {

code = """
            async function createDebitInvoice(checkout, customer, apiKey, fetcher = fetch) {
              const failed = {status:"failed",checkout_id:null,url:null};
              const uncertain = {status:"uncertain",checkout_id:null,url:null};
              const base = "https://api-sandbox.asaas.com/v3";
              const headers = {access_token:apiKey,"Content-Type":"application/json","User-Agent":"DROGA-NONIMO/1.0"};
              const signal = AbortSignal.timeout(15000);
              const explicitRejection = response => response.status >= 400 && response.status < 500 && response.status !== 408;
              const rejection = async (response, stage) => {
                let codes=[];
                try { const body=await response.json(); codes=(body.errors??[]).map(e=>e.code).filter(c=>typeof c==="string" && /^[A-Za-z_]{1,80}$/.test(c)); } catch {}
                return {...(explicitRejection(response)?failed:uncertain),diagnostics:{stage,http:response.status,codes}};
              };
              try {
                // Use the server-side customer snapshot, never documents or totals from the browser.
                const reference = "farmacia-169234-cliente-" + customer.id;
                const found = await fetcher(base+"/customers?externalReference="+encodeURIComponent(reference)+"&limit=2",{headers,signal});
                if (!found.ok) return await rejection(found,"customer_lookup");
                const list = await found.json();
                if (!Array.isArray(list.data) || list.hasMore === true || list.data.length > 1) return uncertain;
                let payer = list.data[0];
                if (!payer) {
                  const created = await fetcher(base+"/customers",{method:"POST",headers,signal,
                    body:JSON.stringify({name:customer.nome,cpfCnpj:String(customer.cpf).replace(/\D/g,""),
                      externalReference:reference,notificationDisabled:true})});
                  if (!created.ok) return await rejection(created,"customer_create");
                  payer = await created.json();
                }
                if (!payer || typeof payer.id !== "string" || !/^cus_[A-Za-z0-9_]+$/.test(payer.id)) return uncertain;
                const response = await fetcher(base+"/payments",{method:"POST",headers,signal,
                  body:JSON.stringify({customer:payer.id,billingType:"CREDIT_CARD",
                    value:checkout.total_centavos/100,dueDate:new Date(Date.now()+86400000).toISOString().slice(0,10),
                    description:"Compra DROGA-NONIMO",externalReference:"farmacia-fatura-"+checkout.id,
                    fine:{value:0},interest:{value:0}})});
                if (!response.ok) return await rejection(response,"invoice_create");
                const data = await response.json();
                if (typeof data.id !== "string" || !/^pay_[A-Za-z0-9_]+$/.test(data.id) ||
                    typeof data.invoiceUrl !== "string" || !/^https:\/\/sandbox\.asaas\.com\/i\/[A-Za-z0-9_-]{6,100}$/.test(data.invoiceUrl)) return uncertain;
                // The legacy text column holds the provider resource ID: UUID for checkout, pay_* for invoice.
                return {status:"pending",checkout_id:data.id,url:data.invoiceUrl};
              } catch { return uncertain; }
            }

            async function findDebitInvoice(checkout, apiKey, fetcher = fetch) {
              try {
                const reference="farmacia-fatura-"+checkout.id;
                const response=await fetcher("https://api-sandbox.asaas.com/v3/payments?externalReference="+encodeURIComponent(reference)+"&limit=2",
                  {headers:{access_token:apiKey,"User-Agent":"DROGA-NONIMO/1.0"},signal:AbortSignal.timeout(15000)});
                if (!response.ok) return {found:false};
                const data=await response.json();
                if (data.hasMore || !Array.isArray(data.data) || data.data.length!==1) return {found:false};
                const p=data.data[0];
                const cents=Math.round(Number(p.value)*100);
                if (p.externalReference!==reference || !/^pay_[A-Za-z0-9_]+$/.test(p.id??"") ||
                    !/^https:\/\/sandbox\.asaas\.com\/i\/[A-Za-z0-9_-]{6,100}$/.test(p.invoiceUrl??"") ||
                    p.deleted || !["PENDING","OVERDUE","CONFIRMED","RECEIVED"].includes(p.status) ||
                    !["CREDIT_CARD","DEBIT_CARD"].includes(p.billingType) || !Number.isSafeInteger(cents) ||
                    cents!==checkout.total_centavos || Math.abs(Number(p.value)*100-cents)>0.00001) return {found:false};
                return {found:true,id:p.id,url:p.invoiceUrl};
              } catch { return {found:false}; }
            }
            return await findDebitInvoice($var.checkout,$env.ASAAS_API_KEY);
            """

timeout = 20
        } as $provider

        precondition ($provider.found) {

error_type = "inputerror"

error = "Não foi possível conciliar a fatura com segurança. Confira o pedido no Asaas antes de repetir."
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

            conditional {
              if ($checkout.status == "uncertain" && $checkout.estoque_reservado) {
                db.edit pagamento_checkout {

field_name = "id"

field_value = $checkout.id

data = {
                    asaas_checkout_id: $provider.id
                    checkout_url     : $provider.url
                    status           : "pending"
                    updated_at       : "now"
                  }
                } as $checkout
              }
            }
          }
        }
      }
    }
  }


response = {
    pedido_id     : $checkout.id
    status        : $checkout.status
    checkout_url  : $checkout.checkout_url
    total_centavos: $checkout.total_centavos
    venda_id      : $checkout.venda_id
  }

  guid = "mihg8yicv5FKyAaxT5pkYiihxUI"
}
