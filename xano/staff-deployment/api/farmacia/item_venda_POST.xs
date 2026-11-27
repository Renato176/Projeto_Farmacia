query "item_venda" verb=POST {

api_group = "Farmacia"

auth = "user"
  input {

  }
  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor
util.set_header {

value = "HTTP/1.1 410 Gone"

duplicates = "replace"
}

  }

response = {message: "Esta rota foi desativada. Utilize /venda/checkout e consulte a confirmação do pagamento."}

  guid = "YyR7WIeg02oYIqahiQ9JXn6ngdU"
}
