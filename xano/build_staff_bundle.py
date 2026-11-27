"""Build a reviewable Xano migration from a fresh definitions-only pull.

No environment values or live records are read/copied. Never pushes changes.
Usage: python xano/build_staff_bundle.py BASELINE OUTPUT
"""
from pathlib import Path
import argparse
import json
import re

ROOT = Path(__file__).resolve().parent
FIELDS = '["id", "name", "email", "perfil", "status_funcionario", "versao", "updated_at"]'
LOGIC = (ROOT / 'logic/staff.js').read_text(encoding='utf-8').split("if(typeof module")[0]
RETIRED_SALES_WRITES = {('venda', 'POST'), ('item_venda', 'POST'), ('venda/finalizar', 'POST')}


def format_xs(content):
    """Keep statement attributes on separate lines, without editing quoted code."""
    tokens = re.split(r'("(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`)', content)
    attributes = r'(error_type|error|value|duplicates|field_name|field_value|output|data|input|code|timeout|where|sort|return|auth|schema|index|response|api_group|enforce_hidden_fields|encoding|exclude_middleware|values)'
    for index in range(0, len(tokens), 2):
        tokens[index] = re.sub(r'(?<![\w.])' + attributes + r'\s*=', r'\n\1 =', tokens[index])
    return ''.join(tokens)


def lam(code, name):
    return 'api.lambda {\n  code = ' + json.dumps(LOGIC + '\n' + code, ensure_ascii=False) + '\n  timeout = 5\n} as $' + name + '\n'


def guard(admin=False):
    return ('function.run "Staff/authorize" {\n  input = {user_id: $auth.id, admin: '
            + str(admin).lower() + '}\n} as $staff_actor\n')


def error_if(variable):
    # Return before any mutation when validation/planning fails.
    return f'''conditional {{
  if (${variable}.ok == false) {{
    conditional {{
      if (${variable}.status == 409) {{
        util.set_header {{ value = "HTTP/1.1 409 Conflict" duplicates = "replace" }}
      }}
      elseif (${variable}.status == 404) {{
        util.set_header {{ value = "HTTP/1.1 404 Not Found" duplicates = "replace" }}
      }}
      else {{
        util.set_header {{ value = "HTTP/1.1 400 Bad Request" duplicates = "replace" }}
      }}
    }}
    return {{ value = {{message: ${variable}.message}} }}
  }}
}}
'''


LOCK = '''db.add_or_edit staff_lock {
  field_name = "escopo"
  field_value = "funcionarios"
  data = {escopo: "funcionarios", updated_at: "now"}
} as $staff_lock
'''
RAW = '''util.get_raw_input { encoding = "json" exclude_middleware = false } as $raw
'''


def api(route, verb, inputs, stack, response):
    return f'''query "{route}" verb={verb} {{
  api_group = "Farmacia"
  auth = "user"
  input {{
{inputs}
  }}
  stack {{
{stack}
  }}
  response = {response}
}}
'''


def build(baseline, output):
    baseline, output = Path(baseline).resolve(), Path(output).resolve()
    if output == baseline or baseline in output.parents:
        raise ValueError('O destino deve ser separado da fonte original.')
    written = []

    def write(relative, content):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(format_xs(content), encoding='utf-8')
        written.append(relative)

    user = (baseline / 'table/user.xs').read_text(encoding='utf-8')
    if 'status_funcionario' in user:
        raise ValueError('Schema já migrado. Revise antes de reconstruir o bundle.')
    user = user.replace('    int id', '''    enum perfil? { values = ["administrador", "operador"] }
    enum status_funcionario? { values = ["pendente", "ativo", "inativo"] }
    int versao?=0
    uuid? staff_operation_key?
    json? staff_cadastro?
    int id''', 1)
    user = user.replace('  index = [', '''  index = [
    {type: "btree|unique", field: [{name: "staff_operation_key", op: "asc"}]}''', 1)
    write('table/user.xs', user)
    write('table/staff_lock.xs', '''table staff_lock {
  auth = false
  schema {
    int id
    text escopo
    timestamp updated_at?=now
    json? diagnostico?
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "escopo", op: "asc"}]}
  ]
}
''')
    write('table/configuracao_loja.xs', '''table configuracao_loja {
  auth = false
  schema {
    int id
    text chave
    text nome_exibicao filters=trim
    text telefone? filters=trim
    text endereco? filters=trim
    int versao?=1
    timestamp updated_at?=now
  }
  index = [
    {type: "primary", field: [{name: "id"}]}
    {type: "btree|unique", field: [{name: "chave", op: "asc"}]}
  ]
}
''')
    write('function/staff/authorize.xs', f'''function "Staff/authorize" {{
  input {{
    int user_id
    bool admin?=false
  }}
  stack {{
    db.get user {{ field_name = "id" field_value = $input.user_id output = {FIELDS} }} as $actor
    {lam('return authorized($var.actor,$input.admin);', 'allowed')}
    precondition ($allowed) {{ error_type = "accessdenied" error = "Funcionário ativo e perfil autorizado necessários." }}
  }}
  response = $actor
}}
''')
    # Apply staff guard to every authenticated domain endpoint, including legacy writes.
    guarded = []
    for source in sorted((baseline / 'api/farmacia').rglob('*.xs')):
        content = source.read_text(encoding='utf-8')
        if 'auth = "user"' not in content:
            continue  # Asaas keeps its own token authentication, even for former staff.
        route_match = re.search(r'query\s+(?:"([^"]+)"|([^\s]+))\s+verb=(\w+)', content)
        if not route_match:
            raise ValueError(f'Rota inválida: {source}')
        route, verb = route_match[1] or route_match[2], route_match[3]
        admin = route.startswith('admin/') or (verb != 'GET' and route.split('/')[0] in ('produto', 'categoria'))
        retired = (route, verb) in RETIRED_SALES_WRITES
        if retired:
            # Keep the remote identity so deployment replaces, rather than duplicates,
            # the old route. No user-supplied sale fields or database writes survive.
            identity = re.search(r'\bguid\s*=\s*("[^"\n]+")', content)
            if not identity:
                raise ValueError(f'Identidade ausente na rota legada: {source}')
            content = api(route, verb, '', guard() + '''util.set_header {
  value = "HTTP/1.1 410 Gone"
  duplicates = "replace"
}
''', '{message: "Esta rota foi desativada. Utilize /venda/checkout e consulte a confirmação do pagamento."}')
            content = content.rstrip()[:-1] + '\n  guid = ' + identity[1] + '\n}\n'
        else:
            content = content.replace('  stack {', '  stack {\n' + guard(admin), 1)
        relative = source.relative_to(baseline).as_posix()
        write(relative, content)
        guarded.append({'file': relative, 'route': route, 'verb': verb, 'admin': admin, 'retired': retired})

    # Sanitize authentication audits; hash and reset tokens must never reach event_log.
    for source in (baseline / 'api/authentication').rglob('*.xs'):
        content = source.read_text(encoding='utf-8')
        original = content
        # Match the entire variable: $user1 must not become {user_id: $user.id}1.
        content = re.sub(r'metadata\s*:\s*\$(user\w*)\b',
                         lambda match: 'metadata: {user_id: $' + match[1] + '.id}', content)
        if source.name == 'signup_POST.xs':
            content = content.replace('    // Check if a user record', RAW + lam("return validateStaffInput({name:$input.name,email:$input.email,perfil:'operador',operation_key:'00000000-0000-4000-8000-000000000000'});", 'checked') + error_if('checked') + '''
    api.lambda {
      code = "return $var.raw && typeof $var.raw==='object' && Object.keys($var.raw).every(k=>['name','email','password'].includes(k));"
      timeout = 5
    } as $valid_signup
    precondition ($valid_signup) { error_type = "inputerror" error = "Campo não permitido no cadastro." }
    // Check if a user record''', 1)
            content = content.replace('        role      : "member"', '''        role      : "member"
        perfil    : "operador"
        status_funcionario: "pendente"
        versao    : 1''')
            content = content.replace('name      : $input.name', 'name      : $checked.value.name')
            content = content.replace('email     : $input.email', 'email     : $checked.value.email')
            content = content.replace('field_value = $input.email', 'field_value = $checked.value.email')
            # Public signup does not create a privileged/operational session.
            content = re.sub(r'    // Create an authentiction token.*?} as \$authToken\s*', '', content, flags=re.S)
            content = content.replace('response = {authToken: $authToken, user_id: $user.id}', 'response = {user_id: $user.id, status_funcionario: "pendente", message: "Conta criada. Aguarde aprovação."}')
        if source.name == 'me_GET.xs':
            content = content.replace('  stack {', '  stack {\n' + guard(), 1)
        if content != original:
            write(source.relative_to(baseline).as_posix(), content)

    # Existing audit history can contain legacy credential payloads. Do not expose it.
    for source in (baseline / 'api/event_logs').rglob('*.xs'):
        content = source.read_text(encoding='utf-8')
        if 'auth = "user"' not in content:
            continue
        content = content.replace('  stack {', '  stack {\n' + guard(), 1)
        content = content.replace('return = {type: "list"}',
                                  'return = {type: "list"}\n      output = ["id", "created_at", "user_id", "action"]')
        write(source.relative_to(baseline).as_posix(), content)

    # Identity can be read by a pending account so the UI can explain its access state.
    me = f'''db.get user {{ field_name = "id" field_value = $auth.id output = {FIELDS} }} as $person
precondition ($person != null) {{ error_type = "unauthorized" error = "Sessão inválida." }}
db.get configuracao_loja {{ field_name = "chave" field_value = "principal" }} as $shop
''' + lam("return {...publicStaff($var.person),loja_nome:$var.shop?.nome_exibicao??''};", 'result')
    write('api/farmacia/me_GET.xs', api('me', 'GET', '', me, '$result'))

    # Server-side filtering and pagination; credentials never enter the result/lambda.
    listing = guard(True) + '''db.query user {
  where = ($input.q == "" || $db.user.name includes $input.q || $db.user.email includes $input.q) && ($input.perfil == "" || $db.user.perfil == $input.perfil) && ($input.status == "" || $db.user.status_funcionario == $input.status)
  sort = {user.name: "asc", user.id: "asc"}
  return = {type: "list", paging: {page: $input.page, per_page: 20, totals: true}}
  output = ["items.id", "items.name", "items.email", "items.perfil", "items.status_funcionario", "items.versao", "items.updated_at", "curPage", "nextPage", "itemsTotal"]
} as $people
''' + lam("return {items:$var.people.items.map(publicStaff),page:$var.people.curPage,next_page:$var.people.nextPage,total:$var.people.itemsTotal};", 'result')
    write('api/farmacia/admin/funcionarios_GET.xs', api('admin/funcionarios', 'GET', '''int page?=1 filters=min:1|max:10000
text q?="" filters=trim|max:120
text perfil?=""
text status?=""''', listing, '$result'))

    # All staff/profile changes serialize through the same durable lock.
    for self_edit in (False, True):
        inputs = 'text name\nint versao filters=min:0'
        if not self_edit:
            inputs += '\nint funcionario_id filters=min:1\ntext perfil\ntext status_funcionario'
        stack = guard(not self_edit) + RAW + lam("return validateStaffInput($var.raw," + json.dumps('self' if self_edit else 'edit') + ");", 'checked') + error_if('checked')
        # Path ID is never trusted as an editable body field.
        stack = stack.replace('return validateStaffInput($var.raw,', 'return validateStaffInput($var.raw,')
        target = '$auth.id' if self_edit else '$input.funcionario_id'
        staff_fields = '' if self_edit else ', perfil: $plan.data.perfil, status_funcionario: $plan.data.status_funcionario'
        stack += '''db.transaction {
  stack {
''' + LOCK + guard(not self_edit) + f'''db.get user {{ field_name = "id" field_value = {target} output = {FIELDS} }} as $target
db.query user {{
  where = $db.user.perfil == "administrador" && $db.user.status_funcionario == "ativo"
  return = {{type: "list"}}
  output = ["id"]
}} as $admins
''' + lam('return planStaffEdit($var.target,$var.checked.value,$var.admins.length,' + str(self_edit).lower() + ');', 'plan') + error_if('plan') + f'''db.edit user {{
  field_name = "id"
  field_value = {target}
  data = {{name: $plan.data.name, versao: $plan.data.versao, updated_at: "now"{staff_fields}}}
  output = {FIELDS}
}} as $saved
db.add event_log {{ data = {{user_id: $auth.id, action: "staff_updated", metadata: {{target_id: $saved.id, fields: $plan.data}}}} }} as $audit
  }}
}}
''' + lam('return publicStaff($var.saved);', 'result')
        route = 'me' if self_edit else 'admin/funcionarios/{funcionario_id}'
        filename = 'me_PATCH.xs' if self_edit else 'admin/funcionarios/funcionario_id_PATCH.xs'
        write('api/farmacia/' + filename, api(route, 'PATCH', inputs, stack, '$result'))

    create = guard(True) + RAW + lam('return validateStaffInput($var.raw);', 'checked') + error_if('checked')
    create += '''db.transaction {
  stack {
''' + LOCK + guard(True) + '''db.get user { field_name = "staff_operation_key" field_value = $checked.value.operation_key } as $prior
conditional {
  if ($prior != null) {
''' + lam('const p=$var.prior.staff_cadastro,c=$var.checked.value; return {ok:p?.actor_id===$auth.id&&p?.name===c.name&&p?.email===c.email&&p?.perfil===c.perfil,status:409,message:"Chave já utilizada com outros dados."};', 'replay') + error_if('replay') + lam('return publicStaff($var.prior);', 'existing') + '''return { value = $existing }
  }
}
db.get user { field_name = "email" field_value = $checked.value.email output = ["id"] } as $duplicate
conditional {
  if ($duplicate != null) {
    util.set_header { value = "HTTP/1.1 409 Conflict" duplicates = "replace" }
    return { value = {message: "Este e-mail já está cadastrado."} }
  }
}
db.add user {
  data = {name: $checked.value.name, email: $checked.value.email, role: "member", perfil: $checked.value.perfil, status_funcionario: "pendente", versao: 1, updated_at: "now", staff_operation_key: $checked.value.operation_key, staff_cadastro: {actor_id: $auth.id, name: $checked.value.name, email: $checked.value.email, perfil: $checked.value.perfil}}
  output = ''' + FIELDS + '''
} as $saved
db.add event_log { data = {user_id: $auth.id, action: "staff_created", metadata: {target_id: $saved.id, perfil: $saved.perfil, status: "pendente"}} } as $audit
  }
}
''' + lam('return publicStaff($var.saved);', 'result')
    write('api/farmacia/admin/funcionarios_POST.xs', api('admin/funcionarios','POST','text name\nemail email\ntext perfil\nuuid operation_key',create,'$result'))

    read_shop = guard(True) + '''db.get configuracao_loja { field_name = "chave" field_value = "principal" } as $shop
''' + lam("const s=$var.shop;return {nome_exibicao:s?.nome_exibicao??'',telefone:s?.telefone??'',endereco:s?.endereco??'',versao:s?.versao??0,status:s?'configurada':'nao_configurada'};", 'result')
    write('api/farmacia/admin/configuracoes/loja_GET.xs',api('admin/configuracoes/loja','GET','',read_shop,'$result'))
    save_shop = guard(True) + RAW + lam('return validateStore($var.raw);', 'checked') + error_if('checked') + '''db.transaction {
  stack {
''' + LOCK + guard(True) + '''db.get configuracao_loja { field_name = "chave" field_value = "principal" } as $shop
''' + lam("return {ok:($var.shop?.versao??0)===$var.checked.value.versao,status:409,message:'Os dados da loja foram alterados. Recarregue antes de salvar.'};", 'plan') + error_if('plan') + '''db.add_or_edit configuracao_loja {
  field_name = "chave"
  field_value = "principal"
  data = {chave: "principal", nome_exibicao: $checked.value.nome_exibicao, telefone: $checked.value.telefone, endereco: $checked.value.endereco, versao: $checked.value.versao + 1, updated_at: "now"}
} as $saved
db.add event_log { data = {user_id: $auth.id, action: "store_settings_updated", metadata: {target_id: $saved.id, versao: $saved.versao, fields: ["nome_exibicao", "telefone", "endereco"]}} } as $audit
  }
}
''' + lam("return {nome_exibicao:$var.saved.nome_exibicao,telefone:$var.saved.telefone??'',endereco:$var.saved.endereco??'',versao:$var.saved.versao,status:'configurada'};", 'result')
    write('api/farmacia/admin/configuracoes/loja_PATCH.xs', api('admin/configuracoes/loja','PATCH','text nome_exibicao\ntext telefone?=""\ntext endereco?=""\nint versao filters=min:0',save_shop,'$result'))

    diag = guard(True) + '''db.transaction {
  stack {
db.add_or_edit staff_lock { field_name = "escopo" field_value = "diagnostico" data = {escopo: "diagnostico", updated_at: "now"} } as $cache
''' + lam("const cached=$var.cache.diagnostico;if(cached && Date.now()-cached.checked_ms<30000)return cached;return {checked_ms:Date.now(),result:diagnostic($env.ASAAS_ENVIRONMENT,$env.ASAAS_API_KEY,$env.ASAAS_WEBHOOK_TOKEN,$env.ASAAS_RETURN_URL,new Date().toISOString())};",'checked') + '''db.edit staff_lock { field_name = "id" field_value = $cache.id data = {diagnostico: $checked} } as $cached
  }
}
'''
    write('api/farmacia/admin/configuracoes/integracoes_GET.xs', api('admin/configuracoes/integracoes','GET','',diag,'$checked.result'))

    # One-shot maintenance function; NOT an exposed endpoint and never auto-run.
    bootstrap = '''function "Staff/bootstrap" {
input {
int approved_admin_id
email approved_admin_email filters=trim|lower
}
stack {
precondition ($env.ASAAS_ENVIRONMENT == "sandbox") { error_type = "accessdenied" error = "Migração apenas no Sandbox." }
db.transaction {
stack {
''' + LOCK + '''db.query user { where = $db.user.perfil == "administrador" && $db.user.status_funcionario == "ativo" return = {type: "list"} output = ["id"] } as $admins
precondition (($admins|count) == 0) { error_type = "accessdenied" error = "Migração inicial já concluída." }
db.get user { field_name = "id" field_value = $input.approved_admin_id output = ["id", "email"] } as $approved
precondition ($approved != null && $input.approved_admin_id > 0 && $approved.email == $input.approved_admin_email) { error_type = "accessdenied" error = "Responsável previamente identificado necessário." }
db.edit user { field_name = "id" field_value = $approved.id data = {perfil: "administrador", status_funcionario: "ativo", versao: 1, updated_at: "now"} } as $migrated
db.add event_log { data = {user_id: $input.approved_admin_id, action: "staff_bootstrap", metadata: {approved_admin_id: $input.approved_admin_id}} } as $audit
}
}
}
response = {success: true, approved_admin_id: $input.approved_admin_id}
}
'''
    write('function/staff/bootstrap.xs', bootstrap)
    manifest = {'baseline': str(baseline), 'guarded': guarded, 'files': written,
                'new_endpoints': ['/me', '/admin/funcionarios', '/admin/funcionarios/{funcionario_id}', '/admin/configuracoes/loja', '/admin/configuracoes/integracoes'],
                'records_imported': False, 'environment_imported': False, 'bootstrap_auto_run': False}
    (output / 'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('output')
    args = parser.parse_args()
    result = build(args.baseline,args.output)
    print(f"Prepared {len(result['files'])} definitions; {len(result['guarded'])} guarded endpoints. No remote writes.")
