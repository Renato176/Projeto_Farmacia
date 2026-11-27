// Add cliente record
query cliente verb=POST {

api_group = "Farmacia"

auth = "user"

  input {
    dblink {
      table = "cliente"
    }
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.add cliente {

enforce_hidden_fields = false

data = {
        nome           : $input.nome
        cpf            : $input.cpf
        telefone       : $input.telefone
        esta_registrado: $input.esta_registrado
        criado_em      : $input.criado_em
        atualizado_em  : $input.atualizado_em
      }
    } as $model
  }


response = $model
  guid = "gny3R6kMkzPibTD90KrUx_gpj0M"
}
