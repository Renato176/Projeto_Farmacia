// Add produto record
query produto verb=POST {

api_group = "Farmacia"

auth = "user"

  input {
    dblink {
      table = "produto"
    }
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor

    db.add produto {

enforce_hidden_fields = false

data = {
        nome              : $input.nome
        codigo_barras     : $input.codigo_barras
        preco             : $input.preco
        estoque_quantidade: $input.estoque_quantidade
        criado_em         : $input.criado_em
        atualizado_em     : $input.atualizado_em
        imagem_url        : $input.imagem_url
        categoria_id      : $input.categoria_id
      }
    } as $model
  }


response = $model
  guid = "JJYnSTtqxlRH2EX-saSsWTkDorc"
}
