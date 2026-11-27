const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {prepareStockEdit} = require('../xano/logic/stock_edit');
const product = {id:1,estoque_quantidade:8};
const reservation = {estoque_reservado:true,itens:[{produto_id:1,quantidade:2}]};
test('reject stale stock without silently replacing reserved quantities',()=>{
  assert.equal(prepareStockEdit({estoque_quantidade:12,estoque_esperado:10},product,[]).ok,false);
  assert.equal(prepareStockEdit({estoque_quantidade:12},product,[]).ok,false);
});
test('active reservation blocks inventory adjustment but allows unchanged stock',()=>{
  assert.equal(prepareStockEdit({estoque_quantidade:10,estoque_esperado:8},product,[reservation]).ok,false);
  assert.equal(prepareStockEdit({estoque_quantidade:8,estoque_esperado:8,nome:'Novo nome'},product,[reservation]).ok,true);
});
test('released or unrelated reservations do not block inventory adjustment',()=>{
  for(const order of [{...reservation,estoque_reservado:false},{...reservation,itens:[{produto_id:2}]}])
    assert.equal(prepareStockEdit({estoque_quantidade:10,estoque_esperado:8},product,[order]).ok,true);
});
test('validate money, stock and whitelist editable fields',()=>{
  for(const input of [{preco:NaN},{preco:1.234},{estoque_quantidade:-1},{imagem_url:'javascript:alert(1)'}])
    assert.equal(prepareStockEdit(input,product,[]).ok,false);
  assert.deepEqual(prepareStockEdit({nome:' Produto ',id:99,usuario_id:99},product,[]).data,{nome:'Produto'});
  assert.deepEqual(prepareStockEdit({categoria_id:null},product,[]).data,{categoria_id:null});
});
test('tested function is embedded in the transactional endpoint',()=>{
  const source=fs.readFileSync('xano/api/produto_patch.xs','utf8');
  const match=source.match(/code = ("(?:\\.|[^"\\])*")/);
  assert.ok(JSON.parse(match[1]).startsWith(prepareStockEdit.toString()));
});

test('PUT uses the same reservation and stale-stock guards as PATCH',()=>{
  const patch=fs.readFileSync('xano/api/produto_patch.xs','utf8');
  const put=fs.readFileSync('xano/api/produto_put.xs','utf8');
  assert.equal(put,patch.replace('verb=PATCH','verb=PUT'));
});

test('DELETE refuses products referenced by an active reservation',()=>{
  const source=fs.readFileSync('xano/api/produto_delete.xs','utf8');
  const match=source.match(/code = ("(?:\\.|[^"\\])*")/);
  const code=JSON.parse(match[1]);
  for(const [orders,expected] of [[[{itens:[{produto_id:1}]}],false],[[],true],[[{itens:[{produto_id:2}]}],true]]) {
    assert.equal(vm.runInNewContext('(function(){'+code+'})()',{$var:{reserved_orders:orders},$input:{produto_id:1}}),expected);
  }
  assert.match(source,/db\.transaction/);
  assert.match(source,/estoque_reservado == true/);
});
