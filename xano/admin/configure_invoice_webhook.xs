// Maintenance only: run as unpublished draft, then restore cancellation endpoint.
query "venda/checkout/cancelar" verb=POST {
api_group = "Farmacia"
auth = "user"
input { int pedido_id? }
stack {
precondition ($auth.id == 50 && $env.ASAAS_ENVIRONMENT == "sandbox") {
error_type = "accessdenied"
error = "Somente manutenção Sandbox autorizada."
}
api.lambda {
code = "const base='https://api-sandbox.asaas.com/v3'; const headers={access_token:$env.ASAAS_API_KEY,'Content-Type':'application/json','User-Agent':'DROGA-NONIMO/1.0'}; try {const response=await fetch(base+'/webhooks?limit=100',{headers,signal:AbortSignal.timeout(15000)});if(!response.ok)return {ok:false,stage:'list',http:response.status};const list=await response.json();if(list.hasMore)return {ok:false,stage:'pagination'};const matches=(list.data??[]).filter(w=>w.url==='https://x8ki-letl-twmt.n7.xano.io/api:M6el3Cg8/webhooks/asaas');if(matches.length!==1)return {ok:false,stage:'association',count:matches.length};const current=matches[0];if(!Array.isArray(current.events))return {ok:false,stage:'events'};const events=[...new Set([...current.events,'PAYMENT_CREATED','PAYMENT_CONFIRMED','PAYMENT_RECEIVED','PAYMENT_DELETED'])];const updated=await fetch(base+'/webhooks/'+encodeURIComponent(current.id),{method:'PUT',headers,signal:AbortSignal.timeout(15000),body:JSON.stringify({events})});if(!updated.ok)return {ok:false,stage:'update',http:updated.status};const data=await updated.json();return {ok:true,id:data.id,events:data.events,enabled:data.enabled,interrupted:data.interrupted};} catch {return {ok:false,stage:'network'};}"
timeout = 40
} as $result
}
response = $result
}
