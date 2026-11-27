// Add produto record
query produto verb=POST {
  api_group = "Farmacia"
  auth = "user"

  input {
    dblink {
      table = "produto"
    }
  }

  stack {
    function.run "Staff/authorize" {
      input = {user_id: $auth.id, admin: true}
    } as $staff_actor

api.lambda {
  code = "const catalog = {\"tipo_medicamento\": {\"default\": \"nao_classificado\", \"filter\": \"Todos os tipos\", \"values\": {\"nao_classificado\": \"Tipo a conferir\", \"generico\": \"Genérico\", \"similar\": \"Similar\", \"referencia\": \"Referência\", \"outro\": \"Outro medicamento\", \"nao_medicamento\": \"Não é medicamento\"}}, \"armazenamento\": {\"default\": \"nao_informado\", \"filter\": \"Toda conservação\", \"values\": {\"nao_informado\": \"Conservação a conferir\", \"ambiente\": \"Temperatura ambiente\", \"refrigerado\": \"Geladeira\", \"congelado\": \"Congelado\"}}, \"lista_controle\": {\"default\": \"nao_informado\", \"filter\": \"Todas as listas\", \"values\": {\"nao_informado\": \"Controle a conferir\", \"nao_controlado\": \"Sem controle especial\", \"A1\": \"A1\", \"A2\": \"A2\", \"A3\": \"A3\", \"B1\": \"B1\", \"B2\": \"B2\", \"C1\": \"C1\", \"C2\": \"C2\", \"C3\": \"C3\", \"C4\": \"C4\", \"C5\": \"C5\", \"outro\": \"Outro controle especial\"}}, \"tipo_receita\": {\"default\": \"nao_informado\", \"filter\": \"Todas as receitas\", \"values\": {\"nao_informado\": \"Receita a conferir\", \"nao_se_aplica\": \"Não se aplica\", \"isento\": \"Isento de prescrição\", \"simples\": \"Receita simples\", \"retencao\": \"Receita com retenção\", \"controle_especial\": \"Controle especial · branca (2 vias)\", \"notificacao_a\": \"Notificação A · amarela\", \"notificacao_b\": \"Notificação B · azul\", \"notificacao_b2\": \"Notificação B2 · azul\", \"retinoides\": \"Notificação especial · retinoides\", \"talidomida\": \"Notificação especial · talidomida\", \"especial_outro\": \"Outro receituário especial\"}}};\nfunction validateMedicineClassification(input, existing, catalog) {\n  const fail = message => ({ok:false, message});\n  const data = {};\n  for (const [field, definition] of Object.entries(catalog)) {\n    const value = input[field] ?? existing[field] ?? definition.default;\n    if (typeof value !== 'string' || !Object.hasOwn(definition.values, value))\n      return fail('Confira o campo ' + field.replaceAll('_', ' ') + '.');\n    data[field] = value;\n  }\n  const notes = input.observacoes_farmaceuticas ?? existing.observacoes_farmaceuticas ?? '';\n  if (typeof notes !== 'string' || notes.trim().length > 500)\n    return fail('As observações farmacêuticas devem ter até 500 caracteres.');\n  data.observacoes_farmaceuticas = notes.trim();\n  const controlled = !['nao_informado', 'nao_controlado'].includes(data.lista_controle);\n  const special = ['controle_especial','notificacao_a','notificacao_b','notificacao_b2','retinoides','talidomida','especial_outro'];\n  if (controlled && ['nao_se_aplica','isento','simples','retencao'].includes(data.tipo_receita))\n    return fail('Confira o receituário especial deste medicamento controlado.');\n  if (data.lista_controle === 'nao_controlado' && special.includes(data.tipo_receita))\n    return fail('Um receituário de controle especial exige conferir a lista de controle.');\n  if (data.tipo_medicamento === 'nao_medicamento' && (controlled || !['nao_informado','nao_se_aplica'].includes(data.tipo_receita)))\n    return fail('Confira o tipo do produto antes de informar uma receita de medicamento.');\n  return {ok:true,data};\n}\n\nreturn validateMedicineClassification($input,{},catalog);"
  timeout = 5
} as $classification
precondition ($classification.ok) {
  error_type = "inputerror"
  error = $classification.message
}

    db.add produto {
      enforce_hidden_fields = false
      data = {
        nome              : $input.nome
        codigo_barras     : $input.codigo_barras
        preco             : $input.preco
        estoque_quantidade: $input.estoque_quantidade
        criado_em         : $input.criado_em
        atualizado_em     : $input.atualizado_em
        imagem_url        : $input.imagem_url
        categoria_id      : $input.categoria_id
        tipo_medicamento: $classification.data.tipo_medicamento
        armazenamento: $classification.data.armazenamento
        lista_controle: $classification.data.lista_controle
        tipo_receita: $classification.data.tipo_receita
        observacoes_farmaceuticas: $classification.data.observacoes_farmaceuticas
      }
    } as $model
  }

  response = $model
  guid = "JJYnSTtqxlRH2EX-saSsWTkDorc"
}
