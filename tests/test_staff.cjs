const {test}=require('node:test');
const assert=require('node:assert/strict');
const {publicStaff,authorized,validateStaffInput,planStaffEdit,validateStore,diagnostic}=require('../xano/logic/staff');
const active={id:50,name:'Responsável',email:'admin@example.invalid',perfil:'administrador',status_funcionario:'ativo',versao:2};

test('roles fail closed for pending, missing, inactive and unknown roles, regardless of token age',()=>{
  assert.equal(authorized(active,true),true);
  for(const status of ['pendente','inativo',null,undefined])assert.equal(authorized({...active,status_funcionario:status},true),false);
  assert.equal(authorized({...active,perfil:'owner'}),false);
  assert.equal(authorized({...active,perfil:'operador'},true),false);
  assert.equal(authorized({...active,perfil:'operador'}),true);
});
test('public staff projection drops credentials and defaults unmigrated accounts to pending',()=>{
  const data=publicStaff({...active,password:'HASH',password_reset:{token:'SECRET'},authToken:'SECRET',role:'admin'});
  assert.deepEqual(Object.keys(data).sort(),['id','name','email','perfil','status_funcionario','versao','updated_at'].sort());
  assert.equal(publicStaff({id:7,name:'Legacy'}).status_funcionario,'pendente');
  assert.equal(publicStaff({id:true}),null);
});
test('self profile rejects any other identity, email or privilege field',()=>{
  assert.equal(validateStaffInput({name:'Nome',versao:0},'self').ok,true);
  for(const key of ['id','email','perfil','status_funcionario','password','role'])
    assert.equal(validateStaffInput({name:'Nome',versao:0,[key]:'injected'},'self').ok,false);
});
test('creation normalizes email, validates UUID and refuses privileged state fields',()=>{
  const input={name:' Pessoa ',email:' TEST@Example.invalid ',perfil:'operador',operation_key:'00000000-0000-4000-8000-000000000001'};
  const checked=validateStaffInput(input);
  assert.equal(checked.value.email,'test@example.invalid');
  assert.equal(checked.value.name,'Pessoa');
  for(const invalid of [{email:'invalid'},{operation_key:'bad'},{name:'x'.repeat(121)},{status_funcionario:'ativo'}])
    assert.equal(validateStaffInput({...input,...invalid}).ok,false);
});
test('last active administrator cannot be demoted or deactivated',()=>{
  const edit={name:active.name,perfil:'operador',status_funcionario:'ativo',versao:2};
  assert.equal(planStaffEdit(active,edit,1).status,409);
  assert.equal(planStaffEdit(active,{...edit,perfil:'administrador',status_funcionario:'inativo'},1).status,409);
  assert.equal(planStaffEdit(active,edit,2).ok,true);
  // After one serialized removal, the next plan sees only one active administrator.
  assert.equal(planStaffEdit({...active,id:51},edit,1).ok,false);
});
test('stale versions and missing users never produce a mutation plan',()=>{
  assert.equal(planStaffEdit(active,{versao:1},2).status,409);
  assert.equal(planStaffEdit(null,{versao:0},1).status,404);
  const result=planStaffEdit(active,{name:'Novo nome',versao:2},1,true);
  assert.deepEqual(result.data,{name:'Novo nome',versao:3});
});
test('store configuration rejects hidden settings and invalid fields',()=>{
  const valid={nome_exibicao:'Farmácia',telefone:'(11) 99999-9999',endereco:'Rua A',versao:0};
  assert.equal(validateStore(valid).ok,true);
  for(const invalid of [{versao:true},{nome_exibicao:''},{telefone:'<script>'},{endereco:'x'.repeat(301)},{ASAAS_API_KEY:'secret'},{desconto:0}])
    assert.equal(validateStore({...valid,...invalid}).ok,false);
});
test('integration diagnostics never return secrets or authorize production',()=>{
  const result=diagnostic('production','PRIVATE_KEY_SAMPLE','S'.repeat(40),'https://example.invalid','2026-11-22T00:00:00Z');
  assert.equal(result.producao_liberada,false);
  assert.equal(result.desconto_percentual,14);
  assert.equal(result.ambiente,'nao_homologado');
  assert.equal(JSON.stringify(result).includes('PRIVATE_KEY_SAMPLE'),false);
  assert.equal(JSON.stringify(result).includes('S'.repeat(40)),false);
  assert.equal(diagnostic('sandbox',null,null,null,'now').asaas,'nao_configurado');
});
