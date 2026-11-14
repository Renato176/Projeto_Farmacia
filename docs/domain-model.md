# Modelo de domínio — DROGA-NONIMO

Atualizado em 13/11/2026. Descreve o frontend atual e o schema registrado no [relatório Xano](./relatorio_xano_droga_nonimo.md); não houve nova verificação remota.

## Entidades

O workspace registrado é `169234-0`, branch `v1`, fonte `live`. Os nomes atuais não usam o prefixo `farmacia_final_`.

| Entidade | Campos relevantes |
|---|---|
| `user` | Credenciais geridas pelo grupo Authentication; formulário envia `name`, `email`, `password` |
| `cliente` | `id`, `nome`, `cpf`, `telefone`, `esta_registrado`, `criado_em`, `atualizado_em` |
| `categoria` | `id`, `nome`, `descricao`, `categoria_pai_id`, `ativo`, `cor` |
| `produto` | `id`, `nome`, `codigo_barras`, `preco`, `estoque_quantidade`, `imagem_url`, `categoria_id`, `criado_em`, `atualizado_em` |
| `venda` | `id`, `usuario_id`, `cliente_id`, `valor_total`, `desconto_aplicado`, `forma_pagamento`, `criado_em`, `atualizado_em` |
| `item_venda` | `id`, `venda_id`, `produto_id`, `quantidade`, `preco_unitario`, `criado_em` |
| `event_log` | `user_id`, `action`, `metadata`, `created_at`; tabela preexistente preservada |

As tabelas de domínio têm IDs inteiros gerados pelo Xano segundo o relatório. O código não implementa seleção de cargos, nem entidades locais `funcionario`, `cargo`, `pedido` ou `item_pedido`.

## Relacionamentos

- Categoria tem pai opcional em `categoria`.
- Produto tem categoria opcional.
- Venda referencia `user` e cliente opcional.
- Item de venda referencia venda e produto.

Referências no schema não garantem transação de checkout ou baixa de estoque.

## Regras presentes no frontend

### Produtos e categorias

Produto exige nome e código de barras; preço e estoque devem ser não negativos. A imagem é uma URL HTTP(S) opcional com host válido. O formulário envia a categoria selecionada ou ausência de classificação. Após salvar, a aplicação recarrega o produto e confere a imagem retornada.

Categoria exige nome e cor hexadecimal válida, com pai opcional e status ativo. A exclusão exige confirmação. O filtro de departamento inclui suas subcategorias.

### Clientes

O formulário solicita nome, CPF de 11 dígitos e telefone. Verifica CPF duplicado na lista carregada. Isso não comprova unicidade no backend nem validação dos dígitos verificadores, e não protege contra cadastros simultâneos.

### Carrinho e desconto

Quantidades são limitadas ao estoque carregado. O subtotal soma preço multiplicado por quantidade. A constante `CUSTOMER_DISCOUNT_RATE = 14` define desconto demonstrativo de 14% para cliente selecionado com `esta_registrado=true`, sem subtotal mínimo. Sem cliente elegível, o desconto é zero.

A regra antiga de 15% acima de R$ 100 não corresponde ao código atual. O cálculo definitivo no backend ainda precisa ser definido e validado.

### Finalização e pagamento

O frontend envia `itens` com `produto_id` e `quantidade`, `cliente_id` opcional e `forma_pagamento` para `POST /venda/finalizar`. Não envia preços ou totais como fonte confiável. Formas aceitas: `dinheiro`, `pix`, `credito`, `debito`; não há gateway integrado.

Somente uma resposta com `success: true` e `venda.id` inteiro positivo limpa o carrinho e atualiza catálogo e histórico. Falhas preservam o carrinho. Resposta incerta exige conferir o histórico antes de repetir.

O último relatório registra o endpoint como draft vazio não publicado. Atomicidade, validação final de saldo, preços, descontos, baixa de estoque, rollback e concorrência permanecem pendentes de implementação e validação remota.

### Sessão e métricas

O token fica no estado privado do servidor, em `LoginState._auth_token`. A guarda verifica sua presença, sem consultar validade remota. Não há cookie ou expiração local de 24 horas implementados.

O dashboard usa indicadores estáticos. Relatórios financeiros diário, semanal e mensal não estão integrados.

## Referências

- [Implementação](../farmacia/farmacia.py)
- [Cliente HTTP](../farmacia/xano.py)
- [Categorias](./catalogo-categorias.md)
- [Tarefas pendentes](../openspec/changes/droga-nonimo-inventory-sales/tasks.md)
