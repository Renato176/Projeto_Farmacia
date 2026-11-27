// Product catalog and stock for DROGA-NONIMO
table produto {
  auth = false

  schema {
    enum tipo_medicamento? {
      values = ["nao_classificado", "generico", "similar", "referencia", "outro", "nao_medicamento"]
    }
    enum armazenamento? {
      values = ["nao_informado", "ambiente", "refrigerado", "congelado"]
    }
    enum lista_controle? {
      values = ["nao_informado", "nao_controlado", "A1", "A2", "A3", "B1", "B2", "C1", "C2", "C3", "C4", "C5", "outro"]
    }
    enum tipo_receita? {
      values = ["nao_informado", "nao_se_aplica", "isento", "simples", "retencao", "controle_especial", "notificacao_a", "notificacao_b", "notificacao_b2", "retinoides", "talidomida", "especial_outro"]
    }
    text? observacoes_farmaceuticas? filters=trim|max:500
    int id
    text nome
    text? codigo_barras?
    decimal preco
    int estoque_quantidade?
    timestamp criado_em?=now
    timestamp atualizado_em?=now

    // URL da imagem do produto (opcional)
    text? imagem_url? filters=trim

    // Categoria associada ao produto; manter nulo para itens ainda não classificados
    int? categoria_id? {
      table = "categoria"
    }
  }

  index = [
    {type: "primary", field: [{name: "id"}]}
    {
      type : "btree|unique"
      field: [{name: "codigo_barras", op: "asc"}]
    }
  ]

  guid = "9HK42wTLgf4Z3QhBHC-9CBmEozA"
}
