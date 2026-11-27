async function cancelProviderCheckout(checkout, apiKey, fetcher = fetch) {
  if (["canceled","expired","failed"].includes(checkout.status)) return {ok:true};
  if (checkout.status !== "pending") return {ok:false};
  const base="https://api-sandbox.asaas.com/v3";
  const headers={access_token:apiKey,"User-Agent":"DROGA-NONIMO/1.0"};
  const signal=AbortSignal.timeout(15000);
  const id=checkout.asaas_checkout_id;
  try {
    if (checkout.forma_pagamento === "debito") {
      if (typeof id !== "string" || !/^pay_[A-Za-z0-9_]+$/.test(id)) return {ok:false};
      const current=await fetcher(base+"/payments/"+encodeURIComponent(id),{headers,signal});
      if (!current.ok) return {ok:false};
      const payment=await current.json();
      if (payment.id !== id || !["PENDING","OVERDUE"].includes(payment.status)) return {ok:false};
      const removed=await fetcher(base+"/payments/"+encodeURIComponent(id),{method:"DELETE",headers,signal});
      return {ok:removed.ok};
    }
    if (typeof id !== "string" || !/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(id)) return {ok:false};
    const response=await fetcher(base+"/checkouts/"+encodeURIComponent(id)+"/cancel",{method:"POST",headers,signal});
    return {ok:response.ok};
  } catch { return {ok:false}; }
}
