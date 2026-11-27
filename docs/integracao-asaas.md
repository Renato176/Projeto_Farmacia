# Integração Asaas — Sandbox

Revisão documental em 26/11/2026, sem nova consulta remota. Código e endpoints
Sandbox foram publicados no Xano conforme os registros de
[15/11](homologacao-asaas-2026-11-15.md) e [16/11](homologacao-asaas-2026-11-16.md).
Há prova de venda por crédito via API oficial, expiração automática,
concorrência entre operadores e interrupção visual do transporte. Pagamento
completo por PIX, crédito no checkout hospedado e débito efetivo, assim como
sucesso/falha visuais completos da task12, continuam sem homologação.
O relato anterior de funcionamento do usuário não substitui essas evidências.
Critérios e resultados: [task12](evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json)
e [roteiro operacional](operacao-pagamentos.md#próxima-execução-de-sucesso-e-falha-do-checkout-publicado).

Nesta rodada o login Asaas foi feito; o painel mostrou zero chaves PIX e
dispositivo sem autorização para gerenciá-las, conforme o
[registro PIX](evidencias/agentes-checkout-2026-11-26/task-01-pix.json).
As duas sondas remotas recusadas pelo usuário não foram executadas nem
repetidas ([estorno](evidencias/agentes-checkout-2026-11-26/task-06-estorno-parcial.json),
[imagens](evidencias/agentes-checkout-2026-11-26/task-13-imagens.json)).
A função temporária de token foi removida, conforme atualização do responsável.
Uma próxima execução depende de canal autenticado existente e autorização
específica; este documento não instrui recriar essa função ou contornar o dispositivo.

## Configuração realizada em 14/11/2026

Registro histórico: os endereços, processos e configurações desta seção não
foram revalidados em 26/11. Conferir o ambiente antes de executar; não assumir
que o túnel temporário continua disponível.

- Acesso ao Sandbox realizado pela área de Integrações da conta Asaas.
- Chave exclusiva `Projeto Farmacia - Xano Sandbox` criada sem permissão de saques.
- `ASAAS_API_KEY`, `ASAAS_ENVIRONMENT=sandbox` e `ASAAS_WEBHOOK_TOKEN` salvos nas variáveis do workspace Xano. Valores secretos não são reproduzidos neste documento.
- Webhook `Projeto Farmacia - Xano Sandbox` cadastrado com confirmação de sucesso no Asaas, versão v3, envio sequencial e os quatro eventos de checkout descritos abaixo.
- `ASAAS_RETURN_URL` configurada em 14/11/2026 como `https://house-portfolio-multiple-normal.trycloudflare.com/vendas`, por um túnel HTTPS temporário. O endereço exige o computador, o Reflex e o túnel ligados; ao recriar o túnel, atualizar essa variável com a nova URL.
- A página de login foi aberta pelo endereço público e `/_health` respondeu HTTP 200 com `status=true`. Nenhum pagamento foi criado ou confirmado nesta configuração. A autenticação da API e a entrega dos eventos ainda precisam ser verificadas em um teste completo.

### Túnel temporário de testes

O cliente oficial Cloudflare foi baixado para a pasta temporária do agente e executado com `cloudflared.exe tunnel --url http://127.0.0.1:3100 --no-autoupdate --protocol http2`.

O Reflex foi iniciado com `REFLEX_API_URL` e `REFLEX_DEPLOY_URL` apontando para a origem HTTPS gerada, usando `reflex run --env prod --single-port --frontend-port 3100 --backend-port 3100`. Isso mantém frontend, backend e WebSocket sob a mesma origem HTTPS. Saída local em `reflex-tunnel.log`, ignorada pelo Git.

Para encerrar o acesso público, interromper o processo `cloudflared` deste teste. O túnel é temporário e não substitui a publicação definitiva.

Na correção de conexão de 14/11/2026, o Reflex e o túnel foram reiniciados com `Start-Process -WindowStyle Hidden`, em segundo plano e com rede habilitada. O processo anterior estava restrito pela sandbox do agente e falhava ao acessar o Xano; esse erro não exigiu mudanças na API de cadastro. Um login com credenciais fictícias recebeu `Invalid Credentials.` do Xano através da interface pública, confirmando a comunicação sem criar contas. Erros do processo ficam em `reflex-tunnel-error.log`, ignorado pelo Git.

## Arquitetura implementada

### Execução local

Em 15/11/2026, o backend local foi configurado em `rxconfig.py` na porta 8001, porque a porta 8000 já atende outro projeto (VMA.HUB). Executar `reflex run` e abrir `http://localhost:3000`; a comunicação de eventos usa `ws://localhost:8001/_event`. A página retornou HTTP 200 e `http://localhost:8001/_health` respondeu `{"status":true}` após o reinício. Ao alternar entre o túnel e o desenvolvimento local, a configuração gerada do frontend muda; atualizar a aba para carregar a versão correspondente.

O **Xano é o orquestrador**: calcula preços, persiste cotação, reserva estoque, cria checkout Asaas e processa a confirmação. O Reflex chama somente os endpoints autenticados do Xano, sem receber a API key Asaas.

| Recurso | ID no Xano | Finalidade |
|---|---|---|
| `pagamento_checkout` | `914947` | Cotação em centavos, itens, proprietário, chave única, checkout e venda |
| `pagamento_evento` | `914948` | Eventos autenticados, deduplicados por índice único |
| `pagamento_lock` | `914949` | Linha compartilhada atualizada dentro das transações de estoque |
| `POST /venda/checkout` | `4125214` | Criar ou recuperar a mesma tentativa |
| `GET /venda/checkout` | `4125217` | Consultar pedidos recentes do operador ou filtrar por ID/chave |
| `POST /webhooks/asaas` | `4125218` | Receber eventos autenticados do Asaas |

Grupo Farmacia: `https://x8ki-letl-twmt.n7.xano.io/api:M6el3Cg8`.
As tabelas foram criadas em `169234-0`, branch `v1`, fonte `live`, sem gravar vendas ou alterar produtos nos testes realizados.

Fontes remotas estão reproduzidas em [xano/](../xano/). Os [testes JavaScript](../tests/test_xano_logic.cjs) conferem que as funções testadas são as mesmas embutidas nos endpoints.

O [adaptador Python Asaas](../farmacia/asaas.py) é uma alternativa independente; **não é chamado pelo fluxo atual**. Não executar dois criadores de checkout para o mesmo pedido. O fluxo escolhido usa [payments.py](../farmacia/payments.py) para acessar o Xano.

## Configuração necessária no Xano

Em Keys & Variables, configurar:

| Variável | Valor |
|---|---|
| `ASAAS_API_KEY` | API key da conta **Sandbox**, mantida secreta |
| `ASAAS_ENVIRONMENT` | `sandbox` |
| `ASAAS_WEBHOOK_TOKEN` | Segredo independente, 32–255 caracteres sem espaços; não usar a API key |
| `ASAAS_RETURN_URL` | URL HTTPS da tela real de Vendas |

A criação é bloqueada antes das gravações quando faltam configurações. O endpoint usa exclusivamente a API Sandbox: `/v3/checkouts` para PIX/crédito e `/v3/payments` para a fatura de débito. Configurar `production` não habilita produção.

No Asaas Sandbox, cadastrar o webhook:

`https://x8ki-letl-twmt.n7.xano.io/api:M6el3Cg8/webhooks/asaas`

Usar o mesmo segredo no campo `authToken` e selecionar `CHECKOUT_CREATED`, `CHECKOUT_PAID`, `CHECKOUT_CANCELED`, `CHECKOUT_EXPIRED`, `PAYMENT_CREATED`, `PAYMENT_CONFIRMED`, `PAYMENT_RECEIVED` e `PAYMENT_DELETED`. Preferir envio sequencial. API key usa header `access_token`; webhook usa `asaas-access-token`.

[.env.example](../.env.example) serve de referência; não é carregado automaticamente. No fluxo escolhido, os segredos devem ficar no Xano. Nenhuma credencial foi adicionada ao Git.

## Fluxo de venda

A Visão geral consulta o histórico persistido de vendas ao entrar no painel e pelo botão Atualizar. Mostra receita e quantidade de vendas de hoje, receita dos últimos sete dias (incluindo hoje), receita do mês e estoque disponível. As datas são interpretadas no horário de Brasília (UTC−3); os totais usam aritmética decimal e não incluem pedidos sem venda registrada. A lista apresenta as dez vendas mais recentes, enriquecidas com nomes e quantidades dos checkouts pagos retornados pela consulta paginada de pedidos do operador. Quando esse detalhamento não estiver disponível, a venda e seu total continuam aparecendo, com orientação para consultar o histórico. Validação local: 23 testes Python e compilação Reflex aprovados.

1. O Reflex envia chave UUID, IDs, quantidades, cliente e método `pix`, `credito` ou `debito`. Débito exige cliente identificado com nome e CPF.
2. O Xano consulta catálogo/cliente, rejeita itens repetidos e saldo insuficiente e calcula valores em centavos. Preserva a regra atual de 14% para cliente com `esta_registrado=true`, sem mínimo.
3. Dentro da transação, registra a cotação e desconta a quantidade disponível como **reserva**. A linha de controle serializa as transações deste fluxo.
4. Fora da transação, cria checkout avulso de 30 minutos para PIX/crédito ou cobrança com fatura para débito. O total vem da cotação persistida; itens detalhados permanecem no Xano. A fatura vence no dia seguinte, sem juros/multa e sem expiração automática de 30 minutos.
5. Persiste ID e link retornados. Reenvios com a mesma chave retornam o pedido existente; mudanças de carrinho sob a mesma chave são recusadas.
6. O operador abre o checkout hospedado em outra aba. Dados do pagador/cartão são coletados pelo Asaas.
7. O webhook autentica o segredo e associa o evento ao checkout persistido. Um evento pago com total correspondente cria venda e itens e consome a reserva; não desconta estoque novamente.
8. A tela consulta o Xano e só limpa o carrinho após `status=paid` com ID de venda válido.

As URLs de callback apenas navegam; não confirmam pagamento. Débito usa a opção “Débito (fatura Asaas)” e abre `invoiceUrl`; dados do cartão são coletados exclusivamente pelo Asaas. O método efetivo da venda vem do evento confirmado. A fatura é emitida sem callback porque esta conta exige domínio cadastrado para redirecionamento.

POST `/venda/checkout/conciliar_fatura` permite ao proprietário recuperar uma emissão incerta por referência exata, valor e URL, sem criar nova cobrança nem confirmar venda. A consulta de pagamento da tela usa essa recuperação. GET `/venda/checkout/eventos` retorna o histórico paginado do pedido sem payload bruto. A regra de 14% para cliente cadastrado foi confirmada pelo usuário em 15/11/2026.

## Falhas e recuperação

- Correção publicada em 14/11/2026 para `Missing param: field_value` na compra sem cliente: a consulta `db.get cliente` executa somente quando `cliente_id` foi informado. A condição foi conferida no Function Stack publicado. Teste autenticado com `cliente_id=null` e produto inexistente percorreu 13 instruções em 280 ms e retornou a validação esperada de estoque, passando pela identificação opcional sem erro de parâmetro. Nenhum checkout ou pagamento foi criado nesse teste.

- Timeout, erro 5xx ou resposta inválida na criação: pedido fica incerto e a reserva é preservada para conciliação; não criar outra cobrança automaticamente.
- Rejeição explícita 4xx do provedor, exceto timeout: tentativa falha e a reserva é restaurada.
- Cancelamento/expiração autenticados: reserva liberada uma única vez.
- Evento repetido: deduplicado; eventos de criação/cancelamento não regridem venda já paga.
- Valor divergente, pagamento após reserva liberada ou restauração impossível: `manual_review`, sem conclusão automática.
- Evento antes da associação do checkout: erro para reenvio pelo Asaas.
- Falha no navegador: carrinho e chave são preservados. Reenvio usa a mesma chave.
- Nova sessão: a tela lista pedidos recentes pendentes; recuperar outro pedido não apaga um carrinho em andamento.

A consulta retorna páginas de 20 pedidos do operador. O cliente percorre até 100 páginas; paginação inválida, excesso desse limite ou falha posterior impedem sucesso parcial. A consulta não abrange outros operadores. Casos incertos e revisão manual exigem conferência no painel Asaas e no Xano; não há conciliação financeira automática nem botão de estorno. POST `/venda/checkout/cancelar` permite solicitar cancelamento Sandbox ao proprietário; somente o webhook libera estoque. Ainda não há botão para esse endpoint na tela.

## Validação realizada

- 24 testes Python com HTTP simulado.
- 45 testes JavaScript de cotação, evento, estoque, fatura, recuperação, conciliação, estorno e correspondência com fontes Xano.
- Compilação Reflex aprovada em 15/11/2026.
- No Xano: webhook sem segredo recusado; criação autenticada sem configuração bloqueada antes da transação; consulta autenticada retornou `pedidos: []`.

Foram criados e cancelados os checkouts Sandbox dos pedidos 27, 28 e 29.
Concorrência pela última unidade, reenvio da mesma chave, liberação após
cancelamento e recusas de PATCH/PUT/DELETE com reserva foram comprovados.
Perda da resposta HTTP foi recuperada pela chave (pedido 29); uma falha
deliberada em rascunho reverteu pedido, estoque, venda e item, sem provar
falha forçada pelo endpoint publicado. Consulte a
[evidência detalhada de 15/11 e sua atualização](homologacao-asaas-2026-11-15.md).
PATCH e PUT exigem saldo esperado; DELETE bloqueia produto reservado sob a
mesma linha de controle transacional.

A redação anterior mantinha repetição de webhook, expiração e recuperação
visual genericamente abertas. A atualização de 15/16 de novembro comprova
reenvio simultâneo do evento pago 23 do pedido 40 sem duplicação e recuperação
por logout/nova aba/login do pedido 38. A
[continuação de 16/11](homologacao-asaas-2026-11-16.md) comprova expiração
automática do pedido 42/evento 31, disputa da última unidade entre operadores
50/51 no produto 22 e queda/retomada instrumentada do WebSocket do pedido 45.
Reenvio de expiração segue aberto: recebeu 429, sem execução comprovada.
Reinício completo do navegador/servidor com recuperação financeira e proteção
de outro carrinho ainda exigem evidência remota específica. A consulta de
18/11 do pedido 41 comprova crédito e venda vinculada, sem provar itens,
estoque ou confirmação visual.

Os [testes de estado de vendas](../tests/test_sales_state.py) usam fixtures,
respostas HTTP simuladas e recarga substituída por mock. Cobrem pedido
pendente, resposta paga com venda válida e erro 409 preservando carrinho;
não mostram catálogo/histórico reais nem evento Asaas. O
[resultado da task14](evidencias/agentes-checkout-2026-11-26/task-14-e2e.json)
registra a execução local anterior; esta revisão não executou testes ou build.

A implementação não habilita Produção. Consulta administrativa, comparação
financeira e solicitação/conciliação de estorno Sandbox estão implementadas
e descritas na [rotina operacional](operacao-pagamentos.md). Pedido 40 teve
estorno parcial de 200 centavos aceito como PENDING e concorrência da mesma
chave sem duplicação; não há prova de DONE, estorno total/acumulado ou disputa
real. Esses são resultados históricos, sem atualização do estado remoto hoje.
Pendências atuais: [registro pós-rodada](pendencias-pos-homologacao-2026-11-27.md).
O [checklist da rodada](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md) foi encerrado
com escopo reduzido em 27/11/2026; essa mudança não aprova Produção.
O [checklist arquivado](../openspec/changes/archive/2026-11-16-asaas-checkout/tasks.md)
preserva o histórico e não equivale à homologação integral.

## Fontes oficiais

- [Criar checkout](https://docs.asaas.com/reference/criar-novo-checkout)
- [Checkout PIX](https://docs.asaas.com/docs/checkout-para-pix)
- [Link e callbacks](https://docs.asaas.com/docs/link-do-checkout-e-redirecionamento-do-cliente)
- [Eventos de checkout](https://docs.asaas.com/docs/eventos-para-checkout)
- [Receber webhooks](https://docs.asaas.com/docs/receba-eventos-do-asaas-no-seu-endpoint-de-webhook)
