# Continuação da homologação Asaas — 16/11/2026

Esta execução complementa o [histórico](homologacao-asaas-2026-11-15.md). A [mudança ativa](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md) preserva todas as pendências; o arquivo anterior não foi marcado como integralmente concluído.

## Concorrência entre operadores distintos

Produto fictício 22, `HOMO-ASAAS-20261116-DOIS-OPERADORES`, preço R$ 10,00, saldo inicial 1. Requisições simultâneas aos endpoints publicados, com tokens de teste gerados pelo Xano para os operadores 50 e 51, sem coletar senhas:

| Operador | Chave | Resultado |
|---|---|---|
| 50 | `855c4a36-4c31-4129-8de5-08da769f0492` | HTTP 200, pedido 44, pendente, checkout `f8702f35-f60e-400f-88b0-4f4d4cd3bcfe` |
| 51 | `a7bb98fb-430d-46a9-a5ef-b2da96f1c8b1` | HTTP 400, estoque insuficiente |

Saldo observado após disputa: 0. Cancelamento autenticado do pedido 44: HTTP 200. Eventos reais processados: 28, CHECKOUT_CREATED, `evt_37260be8159d4472b4458d3de13efc2d&25301127`; 29, CHECKOUT_CANCELED, `evt_f390d3d9a3d0f77451d3932f88e83879&25301212`. Consulta posterior: canceled, venda nula, saldo do produto 22 igual a 1. Não houve venda nem segunda reserva.

## Pagamentos e limites observados

- Produto fictício 21, código `HOMO-ASAAS-20261116-CONCLUSAO`, saldo inicial 6, preço R$ 10,00.
- Pedido 42, chave `a3fd2d58-1b38-46af-9d55-33f5f53cf514`: crédito hospedado, cliente 3, subtotal 1000, desconto 140, total 860 centavos; checkout `45b68012-9a92-41fe-bca0-2cd9a2e8de31`. Emissão confirmada; formulário recusou telefone fictício com “Informe um celular válido”. Contato autorizado solicitado ao usuário; pagamento não comprovado.
- Pedido 43, chave `e32f2a92-0adf-4bad-a033-1f119eaef069`: tentativa PIX, status failed e URL nula. Saldo do produto 21 voltou a 5, preservando somente a reserva do pedido 42.
- Painel Asaas Sandbox: cadastro de chave aleatória solicitado. Exibiu “Solicitação para cadastro de chave realizada”, mas a sessão expirou após a confirmação. Ativação não comprovada; nenhuma segunda criação solicitada.
- Pedido 40: conciliação autenticada retornou refund_pending, 200 centavos pendentes e zero concluídos. Operação `1328b43b-2667-48e7-b7e1-49fce507d181` continua pending. Auditoria confirma venda 3, item 3, produto 20 e uma unidade. Nenhum novo estorno enviado.
- Pedido 41 foi encontrado na conta durante a execução, pendente. Não é fixture criada pelo agente nesta rodada e não foi alterado.

## Conciliação administrativa

Primeira execução sem espaçamento atingiu HTTP 429, limite Xano de dez requisições por vinte segundos. Uma tentativa com 2,5 segundos ainda recebeu 429, pois a cota é compartilhada. Nenhuma dessas execuções comprova varredura completa.

A rotina local passou a espaçar consultas por cinco segundos e, somente para GET com 429, aguardar trinta segundos e tentar novamente até duas vezes. Falhas mantêm relatório incompleto. Token não aparece no relatório e não é argumento de linha de comando. Execução completa autenticada deve ser registrada separadamente.

Execução autenticada final, 22:56:26–23:01:26 UTC: 43 pedidos, três páginas, `complete=true`. Quatro comparações matched, 38 manual_review por ausência de associação única no provedor e uma manual_review por estorno pendente (pedido 40). O [relatório JSON](evidencias/conciliacao-asaas-2026-11-16.json) contém os resultados. Todos os pedidos foram consultados; isso não resolve automaticamente as divergências históricas. Não houve alteração de cobrança, venda, estoque ou estorno durante a varredura.

## Interrupção de conexão visual

Conta fictícia 52 criada pela interface, com contato `.invalid`. Pedido 45 gerado pela tela, produto 21, uma unidade, total 1000 centavos, chave `748b6709-aff2-496c-89a2-881342c0073c`, checkout `d5fbae6d-2063-4052-90fd-85526d9fe385`. Saldo do produto 21 após as reservas dos pedidos 42 e 45: 4.

Primeira tentativa de modo offline isolado não comprovou queda do WebSocket já conectado. Na segunda, foi aplicado modo offline à aba e encerrada a conexão WebSocket capturada por instrumentação de teste no navegador; tentativas de reconexão falharam e a interface exibiu “Cannot connect to server: websocket error”. Após restaurar a rede, houve nova conexão aberta, mantendo carrinho, total e pedido 45. Consulta autenticada confirmou a mesma chave, pedido e link, sem segunda reserva. A instrumentação ficou apenas na aba de teste, sem alteração no código da aplicação ou rede do Windows.

O teste cobre indisponibilidade do transporte da interface com pagamento pendente; não simula queda de toda a infraestrutura do Xano nem substitui o teste de perda da resposta de criação já registrado no pedido 29.

Uma nova aba, iniciada na tela de login e autenticada pela conta fictícia 52, apresentou pedido 45 pendente com carrinho vazio. Recuperar pagamento restaurou uma unidade, total R$ 10,00, Crédito e exatamente `https://sandbox.asaas.com/checkoutSession/show?id=d5fbae6d-2063-4052-90fd-85526d9fe385`. Esta verificação é de nova sessão do cliente, sem reiniciar o processo do backend ou todo o navegador.

## Expiração automática

Pedido 42 expirou automaticamente no provedor: evento 31, `CHECKOUT_EXPIRED`, identificador `evt_884a48b028bcb7db7b8309144e273e69&25303018`, processado em `1794871435450`. Consulta ao endpoint publicado confirmou status expired e venda nula. Produto 21 passou de 4 para 5 unidades, preservando a reserva do pedido 45. Nenhum cancelamento ou ajuste de estoque manual foi usado para produzir essa expiração.

Reenvio técnico simultâneo desse evento foi tentado duas vezes por sonda administrativa Sandbox não publicada; as chamadas ao webhook receberam HTTP 429. O saldo permaneceu 5, mas esse resultado não comprova deduplicação na execução do webhook: a segunda etapa da homologação de expiração continua pendente. A fonte canônica foi restaurada após a sonda.

## Revisão de disputas e liberação

A revisão de acesso confirmou que o cadastro público da conta fictícia 52 habilitou operação de Vendas e acesso ao dashboard. O acesso financeiro administrativo continua restrito (operador 51 recebeu 403), mas o provisionamento de operadores precisa de aprovação/restrição no Xano antes de exposição pública. Ocultar o cadastro na interface não resolve essa autorização no backend. Essa correção e sua homologação continuam nas tarefas ativas.

Foi identificada lacuna na comparação: `payment.status=CONFIRMED` podia encobrir `payment.chargeback.status`. Correção trata o objeto de disputa, preserva enums de status/motivo e exige revisão mesmo após REVERSED, sem inferir recebimento ou estorno. Solicitação de estorno recusa cobrança com chargeback existente. Testes verificam estados conhecidos, futuros e dados malformados.

Correção publicada apenas nos cinco endpoints administrativos revisados: 4128900, 4128901, 4128910, 4128911 e 4128925. Dois rascunhos preexistentes de cliente/cancelamento foram excluídos da publicação. Verificação posterior no endpoint publicado: administrador 50 HTTP 200 com campos chargeback_status/chargeback_reason e estado refund_pending do pedido 40; operador 51 HTTP 403. Nenhuma cobrança real ou ambiente produtivo habilitado. Validação local: 31 testes Python, 47 JavaScript e compilação Reflex aprovados.

Homologação de chargeback exige liberação do provedor com o ID da cobrança, conforme a [matriz oficial](https://docs.asaas.com/docs/o-que-pode-ser-testado). A [documentação de chargeback](https://docs.asaas.com/docs/chargeback) define os estados do objeto; [estornos](https://docs.asaas.com/docs/estornos) somente se concluem em DONE. Não foi enviado contato ao suporte, documento de disputa ou solicitação de estorno adicional.

Produção permanece bloqueada: faltam pagamentos PIX/crédito hospedado/débito completos, conclusão e totalização dos estornos, disputa real e recuperação após reinício completo do backend/navegador. HTTPS estável, separação de credenciais/webhook e autorização de operadores ainda precisam da revisão final. Expiração automática, nova sessão autenticada e interrupção visual do transporte têm evidências acima. Testes simulados não encerram as pendências financeiras.

## Encerramento da rodada

Pedido 45 cancelado com HTTP 200 e confirmação posterior canceled, venda nula. Evento 32, CHECKOUT_CANCELED, `evt_f390d3d9a3d0f77451d3932f88e83879&25303541`, processado em `1794871960430`. Produtos fictícios 21 e 22 e conta 52 foram preservados; a última consulta de saldo não retornou a lista esperada, portanto não foi realizada exclusão automática. Pedidos 35/40 e o pedido 41 encontrado na conta não foram alterados por essa limpeza. A sonda de expiração não foi publicada; a fonte canônica de conciliação de estorno foi restaurada e reenviada para publicação.

## Verificação posterior em 18/11/2026

Consulta somente de leitura aos painéis autenticados encontrou o log Asaas
`11313194`, de 16/11 às 21:13, com evento `PAYMENT_CONFIRMED`
`evt_15e444ff9b9ab9ec29294aa1abe68025&25305269`. A cobrança
`pay_0_4wzvw3wu4bgs7z`, referência `farmacia-fatura-41`, apresenta
`status=CONFIRMED`, `billingType=CREDIT_CARD` e valor R$ 16,33. O webhook
respondeu `received=true`.

O registro 41 em `pagamento_checkout` no Xano está `paid`, com
`total_centavos=1633`, `venda_id=4` e atualização em 16/11 às 21:13.
O campo de intenção `forma_pagamento=debito` não comprova débito efetivo:
o método informado pelo provedor foi crédito. Esta consulta não verifica
isoladamente os itens da venda, o saldo de estoque nem a apresentação da
confirmação no site; a sessão local abriu na tela de login. Nenhuma cobrança,
venda ou reserva foi alterada nesta verificação.
