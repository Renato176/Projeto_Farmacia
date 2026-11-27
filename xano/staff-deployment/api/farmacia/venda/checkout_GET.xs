// Read the operator's checkout state and recover recent orders after reconnecting.
query "venda/checkout" verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
    int? pedido_id?
    uuid? idempotency_key?
    int page?=1 filters=min:1|max:10000
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.query pagamento_checkout {

where = $db.pagamento_checkout.usuario_id == $auth.id && ($input.pedido_id == null || $db.pagamento_checkout.id == $input.pedido_id) && ($input.idempotency_key == null || $db.pagamento_checkout.idempotency_key == $input.idempotency_key)

sort = {pagamento_checkout.created_at: "desc"}

return = {type: "list", paging: {page: $input.page, per_page: 20}}

output = [
        "curPage"
        "nextPage"
        "items.id"
        "items.idempotency_key"
        "items.status"
        "items.checkout_url"
        "items.total_centavos"
        "items.subtotal_centavos"
        "items.desconto_centavos"
        "items.venda_id"
        "items.forma_pagamento"
        "items.itens"
        "items.created_at"
        "items.cliente_id"
      ]
    } as $orders
  }


response = {
    pedidos  : $orders.items
    page     : $orders.curPage
    next_page: $orders.nextPage
  }

  guid = "Tz0m8Y-BRaYOnXsH-UXihF3h0T4"
}
