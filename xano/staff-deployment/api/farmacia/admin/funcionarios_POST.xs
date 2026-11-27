query "admin/funcionarios" verb=POST {

api_group = "Farmacia"

auth = "user"
  input {
text name
email email
text perfil
uuid operation_key
  }
  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor
util.get_raw_input {
encoding = "json"
exclude_middleware = false } as $raw
api.lambda {

code = "// Pure rules shared by Xano lambdas and executable contract tests.\nconst STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];\nfunction publicStaff(user) {\n  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;\n  return {id:user.id,name:user.name??'',email:user.email??'',\n    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',\n    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',\n    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};\n}\nfunction authorized(user,admin=false) {\n  return !!user && user.status_funcionario==='ativo' &&\n    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');\n}\nfunction validateStaffInput(raw,mode='create') {\n  const fail=message=>({ok:false,status:400,message});\n  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');\n  const allowed=mode==='create'?['name','email','perfil','operation_key']:\n    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];\n  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');\n  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');\n  const value={name:raw.name.trim()};\n  if (mode!=='self') {\n    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');\n    value.perfil=raw.perfil;\n  }\n  if (mode==='create') {\n    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');\n    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');\n    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();\n  } else {\n    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');\n    value.versao=raw.versao;\n    if(mode!=='self') {\n      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');\n      value.status_funcionario=raw.status_funcionario;\n    }\n  }\n  return {ok:true,value};\n}\nfunction planStaffEdit(target,input,activeAdmins,self=false) {\n  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};\n  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};\n  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)\n    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};\n  const data={name:input.name,versao:input.versao+1};\n  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});\n  return {ok:true,data};\n}\nfunction validateStore(raw) {\n  const fail=message=>({ok:false,status:400,message});\n  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');\n  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');\n  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\\+?[\\d\\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');\n  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');\n  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');\n  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};\n}\nfunction diagnostic(environment,key,webhook,returnUrl,now) {\n  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\\/\\//.test(returnUrl);\n  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',\n    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,\n    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};\n}\n\nreturn validateStaffInput($var.raw);"

timeout = 5
} as $checked
conditional {
  if ($checked.ok == false) {
    conditional {
      if ($checked.status == 409) {
        util.set_header {
value = "HTTP/1.1 409 Conflict"
duplicates = "replace" }
      }
      elseif ($checked.status == 404) {
        util.set_header {
value = "HTTP/1.1 404 Not Found"
duplicates = "replace" }
      }
      else {
        util.set_header {
value = "HTTP/1.1 400 Bad Request"
duplicates = "replace" }
      }
    }
    return {
value = {message: $checked.message} }
  }
}
db.transaction {
  stack {
db.add_or_edit staff_lock {

field_name = "escopo"

field_value = "funcionarios"

data = {escopo: "funcionarios", updated_at: "now"}
} as $staff_lock
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor
db.get user {
field_name = "staff_operation_key"
field_value = $checked.value.operation_key } as $prior
conditional {
  if ($prior != null) {
api.lambda {

code = "// Pure rules shared by Xano lambdas and executable contract tests.\nconst STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];\nfunction publicStaff(user) {\n  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;\n  return {id:user.id,name:user.name??'',email:user.email??'',\n    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',\n    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',\n    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};\n}\nfunction authorized(user,admin=false) {\n  return !!user && user.status_funcionario==='ativo' &&\n    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');\n}\nfunction validateStaffInput(raw,mode='create') {\n  const fail=message=>({ok:false,status:400,message});\n  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');\n  const allowed=mode==='create'?['name','email','perfil','operation_key']:\n    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];\n  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');\n  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');\n  const value={name:raw.name.trim()};\n  if (mode!=='self') {\n    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');\n    value.perfil=raw.perfil;\n  }\n  if (mode==='create') {\n    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');\n    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');\n    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();\n  } else {\n    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');\n    value.versao=raw.versao;\n    if(mode!=='self') {\n      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');\n      value.status_funcionario=raw.status_funcionario;\n    }\n  }\n  return {ok:true,value};\n}\nfunction planStaffEdit(target,input,activeAdmins,self=false) {\n  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};\n  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};\n  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)\n    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};\n  const data={name:input.name,versao:input.versao+1};\n  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});\n  return {ok:true,data};\n}\nfunction validateStore(raw) {\n  const fail=message=>({ok:false,status:400,message});\n  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');\n  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');\n  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\\+?[\\d\\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');\n  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');\n  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');\n  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};\n}\nfunction diagnostic(environment,key,webhook,returnUrl,now) {\n  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\\/\\//.test(returnUrl);\n  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',\n    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,\n    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};\n}\n\nconst p=$var.prior.staff_cadastro,c=$var.checked.value; return {ok:p?.actor_id===$auth.id&&p?.name===c.name&&p?.email===c.email&&p?.perfil===c.perfil,status:409,message:\"Chave já utilizada com outros dados.\"};"

timeout = 5
} as $replay
conditional {
  if ($replay.ok == false) {
    conditional {
      if ($replay.status == 409) {
        util.set_header {
value = "HTTP/1.1 409 Conflict"
duplicates = "replace" }
      }
      elseif ($replay.status == 404) {
        util.set_header {
value = "HTTP/1.1 404 Not Found"
duplicates = "replace" }
      }
      else {
        util.set_header {
value = "HTTP/1.1 400 Bad Request"
duplicates = "replace" }
      }
    }
    return {
value = {message: $replay.message} }
  }
}
api.lambda {

code = "// Pure rules shared by Xano lambdas and executable contract tests.\nconst STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];\nfunction publicStaff(user) {\n  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;\n  return {id:user.id,name:user.name??'',email:user.email??'',\n    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',\n    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',\n    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};\n}\nfunction authorized(user,admin=false) {\n  return !!user && user.status_funcionario==='ativo' &&\n    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');\n}\nfunction validateStaffInput(raw,mode='create') {\n  const fail=message=>({ok:false,status:400,message});\n  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');\n  const allowed=mode==='create'?['name','email','perfil','operation_key']:\n    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];\n  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');\n  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');\n  const value={name:raw.name.trim()};\n  if (mode!=='self') {\n    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');\n    value.perfil=raw.perfil;\n  }\n  if (mode==='create') {\n    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');\n    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');\n    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();\n  } else {\n    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');\n    value.versao=raw.versao;\n    if(mode!=='self') {\n      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');\n      value.status_funcionario=raw.status_funcionario;\n    }\n  }\n  return {ok:true,value};\n}\nfunction planStaffEdit(target,input,activeAdmins,self=false) {\n  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};\n  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};\n  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)\n    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};\n  const data={name:input.name,versao:input.versao+1};\n  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});\n  return {ok:true,data};\n}\nfunction validateStore(raw) {\n  const fail=message=>({ok:false,status:400,message});\n  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');\n  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');\n  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\\+?[\\d\\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');\n  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');\n  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');\n  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};\n}\nfunction diagnostic(environment,key,webhook,returnUrl,now) {\n  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\\/\\//.test(returnUrl);\n  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',\n    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,\n    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};\n}\n\nreturn publicStaff($var.prior);"

timeout = 5
} as $existing
return {
value = $existing }
  }
}
db.get user {
field_name = "email"
field_value = $checked.value.email
output = ["id"] } as $duplicate
conditional {
  if ($duplicate != null) {
    util.set_header {
value = "HTTP/1.1 409 Conflict"
duplicates = "replace" }
    return {
value = {message: "Este e-mail já está cadastrado."} }
  }
}
db.add user {

data = {name: $checked.value.name, email: $checked.value.email, role: "member", perfil: $checked.value.perfil, status_funcionario: "pendente", versao: 1, updated_at: "now", staff_operation_key: $checked.value.operation_key, staff_cadastro: {actor_id: $auth.id, name: $checked.value.name, email: $checked.value.email, perfil: $checked.value.perfil}}

output = ["id", "name", "email", "perfil", "status_funcionario", "versao", "updated_at"]
} as $saved
db.add event_log {
data = {user_id: $auth.id, action: "staff_created", metadata: {target_id: $saved.id, perfil: $saved.perfil, status: "pendente"}} } as $audit
  }
}
api.lambda {

code = "// Pure rules shared by Xano lambdas and executable contract tests.\nconst STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];\nfunction publicStaff(user) {\n  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;\n  return {id:user.id,name:user.name??'',email:user.email??'',\n    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',\n    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',\n    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};\n}\nfunction authorized(user,admin=false) {\n  return !!user && user.status_funcionario==='ativo' &&\n    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');\n}\nfunction validateStaffInput(raw,mode='create') {\n  const fail=message=>({ok:false,status:400,message});\n  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');\n  const allowed=mode==='create'?['name','email','perfil','operation_key']:\n    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];\n  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');\n  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');\n  const value={name:raw.name.trim()};\n  if (mode!=='self') {\n    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');\n    value.perfil=raw.perfil;\n  }\n  if (mode==='create') {\n    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');\n    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');\n    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();\n  } else {\n    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');\n    value.versao=raw.versao;\n    if(mode!=='self') {\n      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');\n      value.status_funcionario=raw.status_funcionario;\n    }\n  }\n  return {ok:true,value};\n}\nfunction planStaffEdit(target,input,activeAdmins,self=false) {\n  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};\n  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};\n  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)\n    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};\n  const data={name:input.name,versao:input.versao+1};\n  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});\n  return {ok:true,data};\n}\nfunction validateStore(raw) {\n  const fail=message=>({ok:false,status:400,message});\n  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');\n  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');\n  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\\+?[\\d\\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');\n  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');\n  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');\n  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};\n}\nfunction diagnostic(environment,key,webhook,returnUrl,now) {\n  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\\/\\//.test(returnUrl);\n  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',\n    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,\n    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};\n}\n\nreturn publicStaff($var.saved);"

timeout = 5
} as $result

  }

response = $result
}
