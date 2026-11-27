// Query all cliente records
query cliente verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.query cliente {

return = {type: "list"}
    } as $model
  }


response = $model
  guid = "WrfWcy0a1OuMtiOB88nxjuxwjQY"
}
