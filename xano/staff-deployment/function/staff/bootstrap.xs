function "Staff/bootstrap" {
input {
int approved_admin_id
email approved_admin_email filters=trim|lower
}
stack {
precondition ($env.ASAAS_ENVIRONMENT == "sandbox") {
error_type = "accessdenied"
error = "Migração apenas no Sandbox." }
db.transaction {
stack {
db.add_or_edit staff_lock {

field_name = "escopo"

field_value = "funcionarios"

data = {escopo: "funcionarios", updated_at: "now"}
} as $staff_lock
db.query user {
where = $db.user.perfil == "administrador" && $db.user.status_funcionario == "ativo"
return = {type: "list"}
output = ["id"] } as $admins
precondition (($admins|count) == 0) {
error_type = "accessdenied"
error = "Migração inicial já concluída." }
db.get user {
field_name = "id"
field_value = $input.approved_admin_id
output = ["id", "email"] } as $approved
precondition ($approved != null && $input.approved_admin_id > 0 && $approved.email == $input.approved_admin_email) {
error_type = "accessdenied"
error = "Responsável previamente identificado necessário." }
db.edit user {
field_name = "id"
field_value = $approved.id
data = {perfil: "administrador", status_funcionario: "ativo", versao: 1, updated_at: "now"} } as $migrated
db.add event_log {
data = {user_id: $input.approved_admin_id, action: "staff_bootstrap", metadata: {approved_admin_id: $input.approved_admin_id}} } as $audit
}
}
}

response = {success: true, approved_admin_id: $input.approved_admin_id}
}
