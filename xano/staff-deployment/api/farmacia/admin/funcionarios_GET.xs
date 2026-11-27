query "admin/funcionarios" verb=GET {

api_group = "Farmacia"

auth = "user"
  input {
int page?=1 filters=min:1|max:10000
text q?="" filters=trim|max:120
text perfil?=""
text status?=""
  }
  stack {
function.run "Staff/authorize" {

input = {user_id: $auth.id, admin: true}
} as $staff_actor
db.query user {

where = ($input.q == "" || $db.user.name includes $input.q || $db.user.email includes $input.q) && ($input.perfil == "" || $db.user.perfil == $input.perfil) && ($input.status == "" || $db.user.status_funcionario == $input.status)

sort = {user.name: "asc", user.id: "asc"}

return = {type: "list", paging: {page: $input.page, per_page: 20, totals: true}}

output = ["items.id", "items.name", "items.email", "items.perfil", "items.status_funcionario", "items.versao", "items.updated_at", "curPage", "nextPage", "itemsTotal"]
} as $people
api.lambda {

code = "// Pure rules shared by Xano lambdas and executable contract tests.\nconst STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];\nfunction publicStaff(user) {\n  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;\n  return {id:user.id,name:user.name??'',email:user.email??'',\n    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',\n    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',\n    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};\n}\nfunction authorized(user,admin=false) {\n  return !!user && user.status_funcionario==='ativo' &&\n    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');\n}\nfunction validateStaffInput(raw,mode='create') {\n  const fail=message=>({ok:false,status:400,message});\n  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');\n  const allowed=mode==='create'?['name','email','perfil','operation_key']:\n    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];\n  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');\n  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');\n  const value={name:raw.name.trim()};\n  if (mode!=='self') {\n    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');\n    value.perfil=raw.perfil;\n  }\n  if (mode==='create') {\n    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');\n    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');\n    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();\n  } else {\n    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');\n    value.versao=raw.versao;\n    if(mode!=='self') {\n      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');\n      value.status_funcionario=raw.status_funcionario;\n    }\n  }\n  return {ok:true,value};\n}\nfunction planStaffEdit(target,input,activeAdmins,self=false) {\n  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};\n  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};\n  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)\n    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};\n  const data={name:input.name,versao:input.versao+1};\n  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});\n  return {ok:true,data};\n}\nfunction validateStore(raw) {\n  const fail=message=>({ok:false,status:400,message});\n  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');\n  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');\n  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\\+?[\\d\\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');\n  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');\n  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');\n  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};\n}\nfunction diagnostic(environment,key,webhook,returnUrl,now) {\n  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\\/\\//.test(returnUrl);\n  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',\n    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,\n    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};\n}\n\nreturn {items:$var.people.items.map(publicStaff),page:$var.people.curPage,next_page:$var.people.nextPage,total:$var.people.itemsTotal};"

timeout = 5
} as $result

  }

response = $result
}
