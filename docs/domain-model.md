# Modelo de domínio — DROGA-NONIMO

Atualizado em 13/11/2026. O domínio original está no [relatório Xano](./relatorio_xano_droga_nonimo.md). A integração Sandbox acrescenta tabelas e endpoints descritos no [contrato Asaas](./integracao-asaas.md), criados no workspace conectado.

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
| `pagamento_checkout` | Cotação, itens, valores em centavos, usuário/cliente, chave única, status, checkout Asaas, venda e reserva |
| `pagamento_evento` | ID único do evento, tipo, checkout, payload reduzido e processamento |
| `pagamento_lock` | Linha compartilhada atualizada nas transações do fluxo de checkout |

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

A regra antiga de 15% acima de R$ 100 não corresponde ao código atual. A nova cotação Xano também calcula 14% para cliente registrado, sem mínimo. Confirmar a regra antes de Produção.

### Finalização e pagamento

O frontend envia chave UUID idempotente, `itens` com `produto_id` e `quantidade`, `cliente_id` opcional e `forma_pagamento` para `POST /venda/checkout`. Não envia preços ou totais como fonte confiável. O checkout Asaas Sandbox oferece `pix` e `credito`; o pagador informa seus dados na página hospedada.

O Xano persiste a cotação e reserva a quantidade disponível antes de criar checkout. Confirmação autenticada `CHECKOUT_PAID` com total correspondente cria venda e itens sobre essa reserva, sem baixar estoque duas vezes. Cancelamento e expiração liberam a reserva; divergências exigem revisão manual. Somente consulta com `status=paid` e ID válido de venda limpa o carrinho. Falhas preservam chave e atendimento; o reenvio usa a mesma chave.

O endpoint legado `POST /venda/finalizar` não é mais chamado pela interface. A implementação Sandbox está descrita no [contrato Asaas](./integracao-asaas.md); credenciais, pagamento real de teste, rollback e concorrência ainda precisam de homologação. As edições de estoque legadas precisam ser adaptadas ao controle de reservas antes de Produção.

### Sessão e métricas

O token Xano fica somente no servidor: estado privado `LoginState._auth_token`
e repositório SQLite de sessões, fora do controle de versão. O navegador recebe
um identificador aleatório em cookie `HttpOnly`, `SameSite=Lax`, com `Secure`
em HTTPS. HTTP é permitido somente em loopback. A transferência após login usa
ticket de uso único, válido por 60 segundos; respostas não incluem o token Xano.

Com **Lembrar de mim**, o cookie tem prazo de até 24 horas; desmarcado, ele é
um cookie de sessão do navegador. Ambos expiram no servidor em 24 horas e não
renovam a validade do token Xano. Cada restauração consulta `/me` e exige
funcionário ativo. Logout revoga a sessão e bloqueia o encaminhamento do token
revogado pelo cliente Xano, inclusive quando outra aba conserva estado antigo.

`PHARMACY_SESSION_DB` permite selecionar o arquivo SQLite persistente; o padrão
é `.sessions/sessions.sqlite3`. O arquivo contém credenciais e requer volume
protegido. A implementação atende um servidor com disco persistente. Antes de
usar múltiplas réplicas, adotar um repositório compartilhado com a mesma
semântica de expiração, troca atômica de ticket e revogação. HTTPS é necessário
fora do localhost; frontend e backend devem estar no mesmo site. Para portas
distintas, configurar a origem exata em `PHARMACY_SESSION_ORIGINS`; não usar `*`.
O navegador pode restaurar cookies de sessão ao recuperar uma sessão fechada;
fechar sua janela não equivale a revogar o acesso. Use **Sair** para isso.

O dashboard usa vendas persistidas e valores decimais com fuso de negócio para
receita diária, semanal e mensal. A comparação completa com o Xano permanece
nas tarefas de homologação da Visão Geral.

## Referências

- [Implementação](../farmacia/farmacia.py)
- [Cliente HTTP](../farmacia/xano.py)
- [Categorias](./catalogo-categorias.md)
- [Tarefas pendentes](../openspec/changes/archive/2026-11-27-droga-nonimo-inventory-sales/tasks.md)
