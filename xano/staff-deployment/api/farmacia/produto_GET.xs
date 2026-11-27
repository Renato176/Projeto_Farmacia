// Query all produto records
query produto verb=GET {

api_group = "Farmacia"

auth = "user"

  input {
  }

  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: false}
} as $staff_actor

    db.query produto {

return = {type: "list"}
    } as $model
  }


response = $model
  guid = "HNgeCRXkfWTe0RtfmJTze7sL2dU"
}
