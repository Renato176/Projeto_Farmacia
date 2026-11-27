// Offline acceptance checks on the actual generated Xano lambdas. No HTTP calls.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const base = join(__dirname, '..', 'xano', 'staff-deployment');
const source = path => readFileSync(join(base, path), 'utf8');
const lambdas = text => [...text.matchAll(/\bcode\s*=\s*("(?:[^"\\]|\\.)*")/g)]
  .map(match => new Function('$var', '$input', JSON.parse(match[1])));
const guardSource = source('function/staff/authorize.xs');
const guard = lambdas(guardSource)[0];
const actor = {id:9001, name:'Fixture', email:'operator@example.invalid',
  perfil:'operador', status_funcionario:'ativo', versao:1};

test('published authorization lambda distinguishes active operators from administrators', () => {
  assert.equal(guard({actor}, {admin:false}), true);
  assert.equal(guard({actor}, {admin:true}), false);
  assert.equal(guard({actor:{...actor, perfil:'administrador'}}, {admin:true}), true);
});

test('authorization reloads the current account and ignores an old privileged token claim', () => {
  assert.match(guardSource, /db\.get user\s*\{/);
  assert.match(guardSource, /field_value\s*=\s*\$input\.user_id/);
  assert.doesNotMatch(guardSource, /\$auth\.(perfil|status_funcionario|extras)/);
  for (const status_funcionario of ['pendente','inativo',null,undefined]) {
    const currentActor = {...actor, status_funcionario};
    assert.equal(guard({actor:currentActor}, {admin:false, perfil:'administrador',
      status_funcionario:'ativo', token_issued_before_inactivation:true}), false);
  }
  assert.equal(guard({actor:null}, {admin:false}), false);
});

test('public signup rejects injected profile, active status and legacy role fields', () => {
  const text = source('api/authentication/auth/signup_POST.xs');
  const validateRaw = lambdas(text)[1];
  const raw = {name:'Fixture', email:'signup@example.invalid', password:'local-only-dummy'};
  assert.equal(validateRaw({raw}, {}), true);
  for (const [key,value] of Object.entries({perfil:'administrador', status_funcionario:'ativo',
    role:'admin', id:50, versao:99})) {
    assert.equal(validateRaw({raw:{...raw, [key]:value}}, {}), false);
  }
  assert.match(text, /perfil\s*:\s*"operador"/);
  assert.match(text, /status_funcionario\s*:\s*"pendente"/);
  assert.doesNotMatch(text, /security\.create_auth_token|util\.send_email/);
});

test('password update only writes password and cannot approve or promote an account', () => {
  const text = source('api/authentication/reset/update_password_POST.xs');
  const edit = text.match(/db\.edit user\s*\{([\s\S]*?)\}\s*as/)[1];
  assert.match(text, /auth\s*=\s*"user"/);
  assert.match(edit, /field_value\s*=\s*\$auth\.id/);
  assert.match(edit, /data\s*=\s*\{password:\s*\$input\.password\}/);
  assert.doesNotMatch(edit, /perfil|status_funcionario|role|versao/);
});

test('magic link exchange consumes the reset token without changing functional approval', () => {
  const text = source('api/authentication/reset/magic_link_login_POST.xs');
  const edit = text.match(/db\.edit user\s*\{([\s\S]*?)\}\s*as/)[1];
  assert.match(edit, /password_reset:/);
  assert.match(edit, /used\s*:\s*true/);
  assert.doesNotMatch(edit, /perfil|status_funcionario|role|password\s*:/);
  assert.match(text, /security\.check_password/);
  assert.match(text, /password_reset\.expiration > now/);
  assert.match(text, /password_reset\.used == false/);
});
