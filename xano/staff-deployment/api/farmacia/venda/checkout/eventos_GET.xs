// Operator audit trail, scoped to an owned payment. No secrets or card data.
query "venda/checkout/eventos" verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
    int pedido_id
    int page?=1 filters=min:1|max:10000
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

    precondition ($checkout.usuario_id == $auth.id && $checkout.asaas_checkout_id != null) {

error_type = "accessdenied"

error = "Eventos indisponíveis."
    }

    db.query pagamento_evento {

where = $db.pagamento_evento.checkout_id == $checkout.asaas_checkout_id

sort = {pagamento_evento.created_at: "desc"}

return = {type: "list", paging: {page: $input.page, per_page: 20}}

output = [
        "curPage"
        "nextPage"
        "items.id"
        "items.event_id"
        "items.event_type"
        "items.status"
        "items.processed_at"
      ]
    } as $events
  }


response = {
    pedido_id: $checkout.id
    eventos  : $events.items
    page     : $events.curPage
    next_page: $events.nextPage
  }

  guid = "KtPTRb5umvTx8zhd5vFXG3plmB8"
}
