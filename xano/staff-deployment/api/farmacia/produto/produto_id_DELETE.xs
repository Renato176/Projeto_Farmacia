// Prevent deletion of a product while payment stock is reserved.
query "produto/{produto_id}" verb=DELETE {

api_group = "Farmacia"

auth = "user"

  input {
    int produto_id filters=min:1
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    db.transaction {
      stack {
        db.add_or_edit pagamento_lock {

field_name = "escopo"

field_value = "estoque"

data = {escopo: "estoque", updated_at: "now"}
        } as $lock

        db.query pagamento_checkout {

where = $db.pagamento_checkout.estoque_reservado == true

return = {type: "list"}
        } as $reserved_orders

        api.lambda {

code = "return !$var.reserved_orders.some(order=>Array.isArray(order.itens)&&order.itens.some(item=>item.produto_id===$input.produto_id));"

timeout = 5
        } as $can_delete

        precondition ($can_delete) {

error_type = "inputerror"

error = "Há reserva de pagamento neste produto. Concilie os pedidos antes de excluir."
        }

        db.del produto {

field_name = "id"

field_value = $input.produto_id
        }
      }
    }
  }


response = null
  guid = "oOnDekzxI8qLTZkAhyKZYfUekt4"
}
