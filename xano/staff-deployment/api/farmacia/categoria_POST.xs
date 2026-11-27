// Add categoria record
query categoria verb=POST {

api_group = "Farmacia"

auth = "user"

  input {
    dblink {
      table = "categoria"
    }
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    db.add categoria {

enforce_hidden_fields = false

data = {
        created_at      : "now"
        nome            : $input.nome
        descricao       : $input.descricao
        categoria_pai_id: $input.categoria_pai_id
        ativo           : $input.ativo
        cor             : $input.cor
      }
    } as $categoria
  }


response = $categoria
  guid = "SBnbSHLIysTnaXMebGzu6bXExfM"
}
