function validateMedicineClassification(input, existing, catalog) {
  const fail = message => ({ok:false, message});
  const data = {};
  for (const [field, definition] of Object.entries(catalog)) {
    const value = input[field] ?? existing[field] ?? definition.default;
    if (typeof value !== 'string' || !Object.hasOwn(definition.values, value))
      return fail('Confira o campo ' + field.replaceAll('_', ' ') + '.');
    data[field] = value;
  }
  const notes = input.observacoes_farmaceuticas ?? existing.observacoes_farmaceuticas ?? '';
  if (typeof notes !== 'string' || notes.trim().length > 500)
    return fail('As observações farmacêuticas devem ter até 500 caracteres.');
  data.observacoes_farmaceuticas = notes.trim();
  const controlled = !['nao_informado', 'nao_controlado'].includes(data.lista_controle);
  const special = ['controle_especial','notificacao_a','notificacao_b','notificacao_b2','retinoides','talidomida','especial_outro'];
  if (controlled && ['nao_se_aplica','isento','simples','retencao'].includes(data.tipo_receita))
    return fail('Confira o receituário especial deste medicamento controlado.');
  if (data.lista_controle === 'nao_controlado' && special.includes(data.tipo_receita))
    return fail('Um receituário de controle especial exige conferir a lista de controle.');
  if (data.tipo_medicamento === 'nao_medicamento' && (controlled || !['nao_informado','nao_se_aplica'].includes(data.tipo_receita)))
    return fail('Confira o tipo do produto antes de informar uma receita de medicamento.');
  return {ok:true,data};
}
if (typeof module !== 'undefined') module.exports = {validateMedicineClassification};
