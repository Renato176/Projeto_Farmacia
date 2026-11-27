// Get categoria record
query "categoria/{categoria_id}" verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
    int categoria_id? filters=min:1
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.get categoria {

field_name = "id"

field_value = $input.categoria_id
    } as $categoria

    precondition ($categoria != null) {

error_type = "notfound"

error = "Not Found."
    }
  }


response = $categoria
  guid = "Xm15Epxc09IqbfNNJqmEr5czQGE"
}
