const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const catalog=require('../farmacia/medicine_catalog.json');
const {validateMedicineClassification:check}=require('../xano/logic/medicine');

test('legacy products remain unknown rather than non-controlled or ambient',()=>{
  const result=check({nome:'Genérico B2 geladeira'}, {}, catalog);
  assert.equal(result.ok,true);
  assert.equal(result.data.tipo_medicamento,'nao_classificado');
  assert.equal(result.data.lista_controle,'nao_informado');
  assert.equal(result.data.armazenamento,'nao_informado');
});
test('generic, refrigerated, B2 and blue prescription coexist',()=>{
  const result=check({tipo_medicamento:'generico',armazenamento:'refrigerado',lista_controle:'B2',tipo_receita:'notificacao_b2'}, {}, catalog);
  assert.equal(result.ok,true);
  assert.equal(result.data.lista_controle,'B2');
});
test('reject unknown codes and contradictions, without overwriting other product fields',()=>{
  for(const input of [{lista_controle:'B2',tipo_receita:'isento'},{lista_controle:'nao_controlado',tipo_receita:'notificacao_a'},
    {tipo_medicamento:'nao_medicamento',lista_controle:'C1'},{armazenamento:'Geladeira'},{tipo_receita:[]},{observacoes_farmaceuticas:'x'.repeat(501)},{observacoes_farmaceuticas:'😀'.repeat(300)}])
    assert.equal(check(input,{},catalog).ok,false,JSON.stringify(input));
  assert.equal(Object.hasOwn(check({id:99,estoque_quantidade:999},{},catalog).data,'estoque_quantidade'),false);
});
test('retained recipes do not imply Portaria 344 control, and exceptions remain editable',()=>{
  assert.equal(check({lista_controle:'nao_controlado',tipo_receita:'retencao'},{},catalog).ok,true);
  assert.equal(check({lista_controle:'A1',tipo_receita:'controle_especial'},{},catalog).ok,true);
});
test('partial updates preserve classification and allow notes to clear',()=>{
  const existing={tipo_medicamento:'similar',armazenamento:'refrigerado',lista_controle:'C1',tipo_receita:'controle_especial',observacoes_farmaceuticas:'Anterior'};
  const result=check({observacoes_farmaceuticas:''},existing,catalog);
  assert.equal(result.data.armazenamento,'refrigerado');
  assert.equal(result.data.observacoes_farmaceuticas,'');
});
test('deployed creation, PATCH and PUT execute the tested classification rules',()=>{
  for(const name of ['produto_POST.xs','produto/produto_id_PATCH.xs','produto/produto_id_PUT.xs']){
    const source=fs.readFileSync('xano/medicine-deployment/api/farmacia/'+name,'utf8');
    const blocks=[...source.matchAll(/code = ("(?:\\.|[^"\\])*")/g)].map(m=>JSON.parse(m[1]));
    const code=blocks.find(b=>b.includes('function validateMedicineClassification('));
    assert.ok(code.includes(check.toString()));
    const result=vm.runInNewContext('(function(){'+code+'})()',{$input:{lista_controle:'B2',tipo_receita:'isento'},$var:{raw_input:{lista_controle:'B2',tipo_receita:'isento'},product:{}}});
    assert.equal(result.ok,false);
    assert.match(source,/Staff\/authorize/);
    assert.match(source,/admin: true/);
    if(name.includes('produto_id_')){
      assert.match(source,/db\.transaction/);
      assert.match(source,/estoque_reservado == true/);
      assert.ok(source.indexOf('as $classification')<source.indexOf('db.patch produto'));
    }
  }
});
