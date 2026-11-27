// Request cancellation at Asaas; release stock only through the authenticated webhook.
query "venda/checkout/cancelar" verb=POST {
  api_group = "Farmacia"
  auth = "user"
  input { int pedido_id }
  stack {
    db.get pagamento_checkout {
      field_name = "id"
      field_value = $input.pedido_id
    } as $checkout
    precondition ($checkout != null) {
      error_type = "inputerror"
      error = "Pedido não encontrado."
    }
    precondition ($checkout.usuario_id == $auth.id) {
      error_type = "accessdenied"
      error = "Pedido indisponível."
    }
    precondition ($checkout.ambiente == "sandbox") {
      error_type = "accessdenied"
      error = "Cancelamento disponível somente em Sandbox."
    }
    api.lambda {
      code = "async function cancelProviderCheckout(checkout, apiKey, fetcher = fetch) {\n  if ([\"canceled\",\"expired\",\"failed\"].includes(checkout.status)) return {ok:true};\n  if (checkout.status !== \"pending\") return {ok:false};\n  const base=\"https://api-sandbox.asaas.com/v3\";\n  const headers={access_token:apiKey,\"User-Agent\":\"DROGA-NONIMO/1.0\"};\n  const signal=AbortSignal.timeout(15000);\n  const id=checkout.asaas_checkout_id;\n  try {\n    if (checkout.forma_pagamento === \"debito\") {\n      if (typeof id !== \"string\" || !/^pay_[A-Za-z0-9_]+$/.test(id)) return {ok:false};\n      const current=await fetcher(base+\"/payments/\"+encodeURIComponent(id),{headers,signal});\n      if (!current.ok) return {ok:false};\n      const payment=await current.json();\n      if (payment.id !== id || ![\"PENDING\",\"OVERDUE\"].includes(payment.status)) return {ok:false};\n      const removed=await fetcher(base+\"/payments/\"+encodeURIComponent(id),{method:\"DELETE\",headers,signal});\n      return {ok:removed.ok};\n    }\n    if (typeof id !== \"string\" || !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(id)) return {ok:false};\n    const response=await fetcher(base+\"/checkouts/\"+encodeURIComponent(id)+\"/cancel\",{method:\"POST\",headers,signal});\n    return {ok:response.ok};\n  } catch { return {ok:false}; }\n}\nreturn await cancelProviderCheckout($var.checkout,$env.ASAAS_API_KEY);"
      timeout = 20
    } as $cancellation
    precondition ($cancellation.ok) {
      error_type = "inputerror"
      error = "Cancelamento não confirmado. Consulte o status antes de alterar o pedido."
    }
  }
  response = {pedido_id: $checkout.id, cancelamento_solicitado: true}
}
