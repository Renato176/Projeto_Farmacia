// Sandbox-only checkout creation. Stock is reserved before creating the payment.
query "venda/checkout" verb=POST {

api_group = "Farmacia"

auth = "user"

  input {
    uuid idempotency_key
    json itens
    int? cliente_id?
    enum forma_pagamento {

values = ["pix", "credito", "debito"]
    }
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    api.lambda {

code = 'return {ready:!!$env.ASAAS_API_KEY && typeof $env.ASAAS_RETURN_URL==="string" && /^https:\/\/[^\s]+$/.test($env.ASAAS_RETURN_URL) && typeof $env.ASAAS_WEBHOOK_TOKEN==="string" && $env.ASAAS_WEBHOOK_TOKEN.length>=32 && (!$env.ASAAS_ENVIRONMENT || $env.ASAAS_ENVIRONMENT==="sandbox")};'

timeout = 5
    } as $config

    precondition ($config.ready) {

error = "Configure a integração Sandbox do Asaas no backend antes de cobrar."
    }

    var $should_create {

value = false
    }

    db.transaction {
      stack {
        db.add_or_edit pagamento_lock {

field_name = "escopo"

field_value = "estoque"

data = {escopo: "estoque", updated_at: "now"}
        } as $lock

        db.get pagamento_checkout {

field_name = "idempotency_key"

field_value = $input.idempotency_key
        } as $checkout

        conditional {
          if ($checkout != null) {
            precondition ($checkout.usuario_id == $auth.id) {

error_type = "accessdenied"

error = "Pedido indisponível."
            }

            api.lambda {

code = "const expected=$var.checkout;const normalize=xs=>Array.isArray(xs)?xs.map(i=>[i.produto_id,i.quantidade]).sort((a,b)=>a[0]-b[0]):null;return expected.forma_pagamento===$input.forma_pagamento && (expected.cliente_id??null)===($input.cliente_id??null) && JSON.stringify(normalize(expected.itens))===JSON.stringify(normalize($input.itens));"

timeout = 5
            } as $same_request

            precondition ($same_request) {

error_type = "inputerror"

error = "A chave já pertence a outro carrinho. Recupere o pedido existente."
            }
          }

          else {
            db.query produto {

return = {type: "list"}
            } as $products

            var $customer {

value = null
            }

            conditional {
              if ($input.cliente_id != null) {
                db.get cliente {

field_name = "id"

field_value = $input.cliente_id
                } as $customer
              }
            }

            api.lambda {

code = """
                function calculateQuote(input, products, customer) {
                  const fail = message => ({ok:false, message});
                  if (!Array.isArray(input.itens) || input.itens.length < 1 || input.itens.length > 100)
                    return fail("Informe entre 1 e 100 produtos.");
                  if (!["pix","credito","debito"].includes(input.forma_pagamento))
                    return fail("Selecione PIX, crédito ou débito pela fatura.");
                  if (input.cliente_id != null && (!customer || customer.id !== input.cliente_id))
                    return fail("Cliente não encontrado.");
                  if (input.forma_pagamento === "debito" && (!customer ||
                      typeof customer.nome !== "string" || !customer.nome.trim() ||
                      !/^\d{11}$/.test(String(customer.cpf ?? "").replace(/\D/g,""))))
                    return fail("Selecione um cliente com nome e CPF para emitir a fatura de débito.");
                  const seen = new Set();
                  const items = [];
                  let subtotal = 0;
                  for (const item of input.itens) {
                    if (!item || !Number.isSafeInteger(item.produto_id) || item.produto_id < 1 ||
                        !Number.isSafeInteger(item.quantidade) || item.quantidade < 1 || item.quantidade > 100000)
                      return fail("Produto ou quantidade inválidos.");
                    if (seen.has(item.produto_id)) return fail("Não repita produtos no pedido.");
                    seen.add(item.produto_id);
                    const product = products.find(p => p.id === item.produto_id);
                    if (!product || !Number.isSafeInteger(product.estoque_quantidade) ||
                        product.estoque_quantidade < item.quantidade)
                      return fail("Estoque insuficiente. Atualize o catálogo.");
                    const value = String(product.preco);
                    if (!/^\d+(\.\d{1,2})?$/.test(value)) return fail("Preço inválido no catálogo.");
                    const [whole, fraction=""] = value.split(".");
                    const cents = Number(whole)*100 + Number(fraction.padEnd(2,"0"));
                    subtotal += cents*item.quantidade;
                    if (!Number.isSafeInteger(subtotal) || subtotal > 100000000)
                      return fail("Valor fora do limite desta integração.");
                    items.push({produto_id:product.id, nome:product.nome, quantidade:item.quantidade,
                      preco_unitario_centavos:cents, estoque_apos_reserva:product.estoque_quantidade-item.quantidade});
                  }
                  const discount = customer && customer.esta_registrado === true ? Math.floor((subtotal*14+50)/100) : 0;
                  const total = subtotal-discount;
                  if (total < 1) return fail("O total deve ser maior que zero.");
                  return {ok:true, itens:items, subtotal_centavos:subtotal,
                    desconto_centavos:discount, total_centavos:total};
                }
                return calculateQuote($input,$var.products,$var.customer);
                """

timeout = 5
            } as $quote

            precondition ($quote.ok) {

error_type = "inputerror"

error = $quote.message
            }

            db.add pagamento_checkout {

data = {
                idempotency_key  : $input.idempotency_key
                usuario_id       : $auth.id
                cliente_id       : $input.cliente_id
                ambiente         : "sandbox"
                status           : "creating"
                forma_pagamento  : $input.forma_pagamento
                itens            : $quote.itens
                subtotal_centavos: $quote.subtotal_centavos
                desconto_centavos: $quote.desconto_centavos
                total_centavos   : $quote.total_centavos
                estoque_reservado: true
                updated_at       : "now"
              }
            } as $checkout

            foreach ($quote.itens) {
              each as $item {
                db.edit produto {

field_name = "id"

field_value = $item.produto_id

data = {estoque_quantidade: $item.estoque_apos_reserva}
                } as $reserved_product
              }
            }

            var $should_create {

value = true
            }
          }
        }
      }
    }

    conditional {
      if ($should_create) {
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
            if ($var.checkout.forma_pagamento === "debito") return await createDebitInvoice($var.checkout,$var.customer,$env.ASAAS_API_KEY);
            // CHECKOUT_PROVIDER
            try {
            const response = await fetch("https://api-sandbox.asaas.com/v3/checkouts", {
             method:"POST",
             headers:{"access_token":$env.ASAAS_API_KEY,"Content-Type":"application/json","User-Agent":"DROGA-NONIMO/1.0"},
             signal:AbortSignal.timeout(15000),
             body:JSON.stringify({
             billingTypes:[$var.checkout.forma_pagamento==="pix"?"PIX":"CREDIT_CARD"],
             chargeTypes:["DETACHED"], minutesToExpire:30,
             externalReference:"farmacia-checkout-"+$var.checkout.id,
             callback:{successUrl:$env.ASAAS_RETURN_URL,cancelUrl:$env.ASAAS_RETURN_URL,expiredUrl:$env.ASAAS_RETURN_URL},
             items:[{name:"Compra DROGA-NONIMO",quantity:1,value:$var.checkout.total_centavos/100}]
             })
            });
            if(response.status>=400 && response.status<500 && response.status!==408)
             return {status:"failed",checkout_id:null,url:null};
            if(!response.ok) return {status:"uncertain",checkout_id:null,url:null};
            const data=await response.json();
            if(typeof data.id!=="string" || !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(data.id))
             return {status:"uncertain",checkout_id:null,url:null};
            return {status:"pending",checkout_id:data.id,url:"https://sandbox.asaas.com/checkoutSession/show?id="+encodeURIComponent(data.id)};
            } catch {return {status:"uncertain",checkout_id:null,url:null};}
            """

timeout = 20
        } as $provider

        db.transaction {
          stack {
            db.edit pagamento_lock {

field_name = "id"

field_value = $lock.id

data = {updated_at: "now"}
            } as $lock_update

            conditional {
              if ($provider.status == "failed") {
                foreach ($checkout.itens) {
                  each as $item {
                    db.get produto {

field_name = "id"

field_value = $item.produto_id
                    } as $product

                    var $restored_stock {

value = $product.estoque_quantidade|add:$item.quantidade
                    }

                    db.edit produto {

field_name = "id"

field_value = $item.produto_id

data = {estoque_quantidade: $restored_stock}
                    } as $restored_product
                  }
                }
              }
            }

            db.edit pagamento_checkout {

field_name = "id"

field_value = $checkout.id

data = {
                status           : $provider.status
                asaas_checkout_id: $provider.checkout_id
                checkout_url     : $provider.url
                estoque_reservado: $provider.status != "failed"
                updated_at       : "now"
              }
            } as $checkout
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

  guid = "YSd14IDMVxJx37ZG-mlA8Lid8eg"
}
