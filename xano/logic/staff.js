// Pure rules shared by Xano lambdas and executable contract tests.
const STAFF_FIELDS=['id','name','email','perfil','status_funcionario','versao','updated_at'];
function publicStaff(user) {
  if (!user || !Number.isSafeInteger(user.id) || user.id<1) return null;
  return {id:user.id,name:user.name??'',email:user.email??'',
    perfil:['administrador','operador'].includes(user.perfil)?user.perfil:'operador',
    status_funcionario:['pendente','ativo','inativo'].includes(user.status_funcionario)?user.status_funcionario:'pendente',
    versao:Number.isSafeInteger(user.versao)?user.versao:0,updated_at:user.updated_at??null};
}
function authorized(user,admin=false) {
  return !!user && user.status_funcionario==='ativo' &&
    ['administrador','operador'].includes(user.perfil) && (!admin || user.perfil==='administrador');
}
function validateStaffInput(raw,mode='create') {
  const fail=message=>({ok:false,status:400,message});
  if (!raw || typeof raw!=='object' || Array.isArray(raw)) return fail('Dados inválidos.');
  const allowed=mode==='create'?['name','email','perfil','operation_key']:
    mode==='self'?['name','versao']:['name','perfil','status_funcionario','versao'];
  if (Object.keys(raw).some(k=>!allowed.includes(k))) return fail('Campo não permitido.');
  if (typeof raw.name!=='string' || !raw.name.trim() || raw.name.trim().length>120) return fail('Informe um nome com até 120 caracteres.');
  const value={name:raw.name.trim()};
  if (mode!=='self') {
    if (!['administrador','operador'].includes(raw.perfil)) return fail('Perfil inválido.');
    value.perfil=raw.perfil;
  }
  if (mode==='create') {
    if (typeof raw.email!=='string' || raw.email.length>254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(raw.email.trim())) return fail('E-mail inválido.');
    if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(raw.operation_key??'')) return fail('Chave inválida.');
    value.email=raw.email.trim().toLowerCase();value.operation_key=raw.operation_key.toLowerCase();
  } else {
    if (!Number.isSafeInteger(raw.versao)||raw.versao<0) return fail('Versão inválida.');
    value.versao=raw.versao;
    if(mode!=='self') {
      if(!['pendente','ativo','inativo'].includes(raw.status_funcionario))return fail('Estado inválido.');
      value.status_funcionario=raw.status_funcionario;
    }
  }
  return {ok:true,value};
}
function planStaffEdit(target,input,activeAdmins,self=false) {
  if(!target)return {ok:false,status:404,message:'Funcionário não encontrado.'};
  if((target.versao??0)!==input.versao)return {ok:false,status:409,message:'Este cadastro foi alterado. Recarregue antes de salvar.'};
  if(!self && authorized(target,true) && (input.perfil!=='administrador'||input.status_funcionario!=='ativo') && activeAdmins<=1)
    return {ok:false,status:409,message:'Mantenha pelo menos um administrador ativo.'};
  const data={name:input.name,versao:input.versao+1};
  if(!self)Object.assign(data,{perfil:input.perfil,status_funcionario:input.status_funcionario});
  return {ok:true,data};
}
function validateStore(raw) {
  const fail=message=>({ok:false,status:400,message});
  if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['nome_exibicao','telefone','endereco','versao'].includes(k)))return fail('Campo não permitido.');
  if(typeof raw.nome_exibicao!=='string'||!raw.nome_exibicao.trim()||raw.nome_exibicao.trim().length>120)return fail('Informe o nome da loja com até 120 caracteres.');
  if(typeof raw.telefone!=='string'||raw.telefone.length>20|| (raw.telefone.trim()&&!/^\+?[\d\s().-]+$/.test(raw.telefone)))return fail('Telefone inválido.');
  if(typeof raw.endereco!=='string'||raw.endereco.trim().length>300)return fail('Endereço deve ter até 300 caracteres.');
  if(!Number.isSafeInteger(raw.versao)||raw.versao<0)return fail('Versão inválida.');
  return {ok:true,value:{nome_exibicao:raw.nome_exibicao.trim(),telefone:raw.telefone.trim(),endereco:raw.endereco.trim(),versao:raw.versao}};
}
function diagnostic(environment,key,webhook,returnUrl,now) {
  const configured=typeof key==='string'&&key.length>10&&typeof webhook==='string'&&webhook.length>=32&&webhook.length<=255&&!/\s/.test(webhook)&&typeof returnUrl==='string'&&/^https:\/\//.test(returnUrl);
  return {xano:'acessivel',asaas:configured?'configurado':'nao_configurado',ambiente:environment==='sandbox'?'sandbox':'nao_homologado',
    verificado_em:now,desconto_percentual:14,desconto_regra:'Cliente cadastrado elegível, sem valor mínimo.',producao_liberada:false,
    observacao:'Verificação de configuração; não comprova pagamento homologado nem disponibilidade do provedor.'};
}
if(typeof module!=='undefined')module.exports={publicStaff,authorized,validateStaffInput,planStaffEdit,validateStore,diagnostic};
