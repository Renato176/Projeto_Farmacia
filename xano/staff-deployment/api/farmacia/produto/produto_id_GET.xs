// Get produto record
query "produto/{produto_id}" verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
    int produto_id? filters=min:1
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.get produto {

field_name = "id"

field_value = $input.produto_id
    } as $model

    precondition ($model != null) {

error_type = "notfound"

error = "Not Found"
    }
  }


response = $model
  guid = "-taMkurAFZuehujHlZrMjERRHU0"
}
