# Evidências de homologação parcial — 15/11/2026

Ambiente: Asaas Sandbox, Xano workspace 169234-0, grupo Farmacia 437376.
Execuções autenticadas como operador 50, pela API pública do projeto.
Não foram usadas credenciais ou cobranças de produção.

## Concorrência, idempotência e reserva

Produto de teste 18, código `HOMO-20261115-1794774119676`, preço R$ 10,00,
estoque inicial 1. Duas requisições POST `/venda/checkout` foram enviadas
simultaneamente, com quantidade 1, cliente nulo, crédito e chaves diferentes.

| Verificação | Evidência observada |
|---|---|
| Primeira tentativa | HTTP 200, pedido 27, `pending`, total 1000 centavos |
| Segunda tentativa concorrente | HTTP 400, estoque insuficiente |
| Estoque após concorrência | 0 |
| Reenvio da chave vencedora | Mesmo pedido 27 e mesmo link, sem segunda reserva |
| Edição de quantidade com reserva | HTTP 400: há reserva de pagamento neste produto |
| Edição obsoleta, teste separado no produto 16 | Recusada: o estoque mudou durante a edição |

Chave vencedora: `a69e2510-ba20-4a6e-bf5e-24b9a32e2971`.
Checkout Asaas: `a4c265e4-05fb-40b1-a721-abeed434e9e3`.

## Cancelamento real e liberação

Endpoint autenticado POST `/venda/checkout/cancelar`, ID Xano 4128722,
publicado com verificação de proprietário e ambiente Sandbox. Solicita
cancelamento ao Asaas e não altera estoque nem status diretamente.

1. Solicitação para pedido 27: HTTP 200, `cancelamento_solicitado=true`.
2. Consulta posterior: pedido 27 `canceled`, `venda_id=null`; produto 18 com
   estoque 1. A atualização depende do webhook autenticado existente.
3. Repetição da solicitação: HTTP 200; estoque permaneceu 1.
4. Requisição sem autenticação: HTTP 401.
5. Após confirmar o encerramento, o produto fictício 18 foi removido
   (HTTP 200). O pedido de auditoria permanece registrado no Xano.

Repetir a solicitação não equivale a reenviar o mesmo evento: a prova de
deduplicação de um webhook pago repetido continua pendente.

## Edição de estoque e recuperação paginada

PATCH `/produto/{produto_id}` 4103437 publicado: usa a mesma linha de controle
transacional das reservas; permite somente campos editáveis; exige saldo
esperado para alterar quantidade; bloqueia alteração de quantidade enquanto
há reserva ativa. O formulário envia o saldo observado ao iniciar a edição.
PUT 4103438 foi substituído pelo mesmo controle do PATCH; DELETE 4103435
agora verifica reservas ativas dentro da transação, antes de excluir.

Foi criado um segundo produto fictício, ID 19, com estoque 1 e preço R$ 10,00.
O pedido 28, checkout `3c9a0b79-3801-42f8-85dd-06a2b58a1fea`, reservou essa
unidade. PATCH e PUT tentando definir saldo 5 com saldo esperado 0 retornaram
HTTP 400 por reserva ativa. DELETE também retornou HTTP 400 por reserva ativa.
O cancelamento do pedido 28 retornou HTTP 200 e o estoque voltou a 1.

## Perda da resposta após criação

O navegador interceptou a requisição POST, aguardou a resposta HTTP 200 real
do Xano e abortou sua entrega com `net::ERR_FAILED`. Portanto, a criação
ocorreu no servidor e o consumidor recebeu uma falha de rede.

Chave: `2a0b9d6c-2355-4e5a-a820-48da1ac09c50`. Uma consulta nova pela chave
recuperou o pedido 29, checkout `4f5096a2-db6b-40b9-a353-1c280f206dcf`,
`pending`, 1000 centavos. Reenviar a chave retornou o mesmo pedido e link;
estoque permaneceu 0. O pedido foi cancelado depois do teste e o saldo voltou
a 1. Isso comprova recuperação pela API após perda da resposta; não comprova
todo o fluxo visual após encerrar sessão ou fechar o aplicativo.

## Rollback após gravações

Uma sonda restrita ao produto fictício 19 foi executada como rascunho
temporário, sem publicação e sem chamadas ao Asaas. Dentro de uma transação,
ela adquiriu a linha de controle, inseriu pedido, reduziu estoque, inseriu
venda e item e então lançou `ROLLBACK_HOMOLOGACAO_ESPERADO`.
O Xano executou 11 instruções em 100 ms e retornou esse erro esperado.

Após a falha: estoque 1; busca pela chave
`bef832aa-9027-4fe1-bae3-1888dab1690f` retornou `pedidos: []`; a lista de vendas
continuou contendo somente a venda 1; consulta de itens pelo produto 19 retornou
`itens: []` (2 instruções, 20 ms). O rascunho foi restaurado para a exclusão
protegida. A sonda fica em `xano/tests/rollback_probe.xs` para referência de
homologação e não deve ser publicada.

Ao encerrar, a exclusão protegida removeu o produto fictício 19 (7 instruções,
100 ms). Nenhum rascunho de teste permaneceu no endpoint; os pedidos de
auditoria 27, 28 e 29 foram preservados como cancelados, sem venda.

GET `/venda/checkout` 4125217 publicado com páginas de 20 pedidos e
`next_page`. Consulta real retornou página 1 e próxima página 2. O cliente
Python percorre páginas, deduplica IDs e recusa paginação inválida ou falha
posterior em vez de retornar sucesso parcial. Limite defensivo de 100 páginas;
acima disso, exige tratamento explícito. A consulta continua restrita ao
proprietário; não substitui uma consulta administrativa.

Validação local: 23 testes Python, 17 testes JavaScript e compilação Reflex.

## Fatura de débito — pedidos 35 e 36

Regra comercial confirmada pelo usuário: manter desconto de 14% para cliente
cadastrado. Produto fictício 20, preço de R$ 10,00; cliente fictício 3.
A fatura do pedido 35 foi emitida por R$ 8,60, com desconto de R$ 1,40,
e referência `farmacia-fatura-35`. O Asaas disponibilizou a opção de débito
na página hospedada. A confirmação pelo navegador parou na indisponibilidade
do reCAPTCHA; nenhum pagamento foi declarado como concluído.

As tentativas 31–34 foram rejeitadas pelo provedor porque o callback exige
domínio cadastrado na conta. As reservas foram liberadas. A emissão de fatura
passou a omitir callback. Uma validação excessivamente restrita de `pay_`
classificou a resposta real do pedido 35 como incerta: IDs reais podem conter
outros sublinhados. A expressão foi corrigida e coberta por teste.

POST `/venda/checkout/conciliar_fatura` encontrou a única cobrança existente
pela referência e valor, associou `pay_0_qqdgtas5ued2w8` e recuperou o link
sem nova emissão nem reserva. Pedido 35 passou a `pending`; estoque 2 → 1.

Pedido 36 foi emitido por R$ 8,60. Reenvio da mesma chave retornou o mesmo
pedido e URL, sem nova cobrança; estoque 1 → 0. A solicitação de cancelamento
retornou HTTP 200. A liberação depende do evento autenticado e ainda precisa
ser conferida; não houve ajuste manual de estoque.

O log Asaas registrou tentativas de `PAYMENT_CREATED` do pedido 35 antes da
recuperação da associação, com erro e penalização de reenvio. O painel recusou
reenvio manual durante o intervalo. Em teste técnico, o conteúdo real reduzido
ao contrato do webhook foi reenviado do Xano com o segredo mantido no servidor:
evento `evt_05b708f961d739ea7eba7e4db318f621&25189253`, cobrança
`pay_0_qqdgtas5ued2w8`, referência `farmacia-fatura-35`, valor 8,60,
`billingType=CREDIT_CARD`, estado `PENDING`. Primeira entrega: HTTP 200,
`received: true`, 550 ms. Repetição: HTTP 200, `received: true`, 140 ms.
Isso valida recebimento/reenvio do evento de criação; não comprova pagamento
ou nova entrega automática pelo Asaas. O helper foi executado somente como
rascunho e o endpoint de cancelamento foi restaurado depois.

GET autenticado `/venda/checkout/eventos?pedido_id=35` retornou somente um
registro, ID 15, `PAYMENT_CREATED`, `status=processed`, após os dois envios.
O pedido permaneceu `pending`, `venda_id=null`, total 860 centavos. A consulta
do pedido 36 ainda retornou `pending` e nenhum evento nesse instante.

Na tentativa automática seguinte, por volta de 22:47 de 15/11 (Brasília),
a fila avançou. O pedido 36 recebeu os eventos reais:

- Registro 16: `PAYMENT_CREATED`, evento
  `evt_05b708f961d739ea7eba7e4db318f621&25196576`, `processed`.
- Registro 17: `PAYMENT_DELETED`, evento
  `evt_d545b50fbb17a226c5f4f4fd193922b7&25196603`, `processed`.

GET do pedido confirmou `canceled`, `venda_id=null`. GET `/produto/20`
confirmou estoque 1, liberando somente a unidade reservada pelo pedido 36.
Repetir POST de cancelamento retornou HTTP 200 e manteve estoque 1. O pedido
35 segue pendente com sua unidade reservada. O produto e cliente fictícios
foram preservados enquanto esse pagamento aguarda conclusão.

Validação local atualizada: 24 testes Python, 27 testes JavaScript e compilação
Reflex aprovados. Produção continua bloqueada.

## Consulta administrativa e conciliação

Publicados GET `/admin/pagamentos` (4128900) e GET
`/admin/pagamentos/conciliar` (4128901), com autenticação e lista administrativa
configurada exclusivamente no Xano. A listagem abrange os operadores e expõe
somente campos de auditoria; documentos, tokens e payloads não são retornados.
Teste sem token: 401. Conta fictícia autenticada fora da lista: 403.

Primeira execução: página 1 com 20 pedidos, próxima 2; página 2 com 15 pedidos,
próxima nula. Conferidos 35 registros, em ordem de ID. Pedido 35 retornou
`matched`, `PENDING`, 860 centavos e zero estorno. Pedido 36 também retornou
`matched` após consulta direta ao recurso excluído, com cancelamento local
compatível. A listagem padrão do provedor omitia a cobrança excluída; por isso
a consulta direta por ID foi implementada e testada.

O comparador soma somente estornos `DONE`, separa `PENDING`, ignora
`CANCELLED`, verifica limites em centavos e sinaliza disputas para acompanhamento.
Essa leitura não solicita estornos, não altera venda e não repõe estoque.
Estornos/disputas reais continuam sem homologação; Produção segue bloqueada.

Tentativa visual PIX do pedido 37: provedor recusou a emissão; pedido `failed`,
sem venda e reserva liberada. Não foi homologado como pagamento concluído.
Log oficial Asaas `103471118`, POST `/api/v3/checkouts`, retornou
`invalid_object`: a conta precisa cadastrar uma chave Pix para gerar cobranças.
O painel confirmou ausência de chave. Foi tentada configuração EVP Sandbox
por helper restrito ao operador 50, não publicado: resultado
`network_uncertain` após 15,93 s. O painel continuou sem mostrar chave. Não
houve repetição automática da criação; o endpoint original foi restaurado.
Pedido 38 foi emitido pela tela, com cliente fictício 3 e total de 860 centavos,
para testar recuperação de sessão com conta fictícia separada.

Testes locais: 24 Python e 37 JavaScript (incluindo dez testes de conciliação).

## Recuperação visual em nova sessão

Conta fictícia de homologação criada pela tela local. Pedido 38 emitido na
tela de Vendas: chave `d92671e1-0a97-44ae-9eec-6e0d54a34e92`, cliente 3,
produto 20, uma unidade, subtotal 1000, desconto 140, total 860 centavos,
fatura `https://sandbox.asaas.com/i/0_5q3i9bidmpcdf0`, estado `pending`.
Estoque disponível caiu de 1 para 0 somente na emissão.

Executado logout pela interface, aberto login em nova aba e autenticada a
mesma conta fictícia. Vendas exibiu “Pagamentos pendentes — Pedido #38”,
com carrinho vazio. Ao clicar “Recuperar pagamento”, a interface restaurou
o produto e quantidade, cliente, desconto de 14%, total R$ 8,60, método
Débito (fatura Asaas) e exatamente o mesmo link. Não houve nova emissão.
Isso comprova logout/nova aba/login; não é teste de encerramento do processo
do servidor ou de toda a aplicação de navegador. A perda real de resposta de
rede continua comprovada separadamente na API, pedido 29.

Ao terminar, cancelamento autenticado do pedido 38 retornou HTTP 200.
Consulta administrativa confirmou `canceled`, `estoque_reservado=false`,
`venda_id=null`; produto 20 voltou a estoque 1. O pedido 35 continua pendente
e sua unidade reservada foi preservada. A conta fictícia de teste é o operador
51, fora da lista administrativa, mantida para auditoria desses pedidos.

## Pendências que esta execução não comprova

Solicitação de estorno publicada em POST `/admin/pagamentos/estornar`
(4128910), com registro durável e chave única antes da chamada ao provedor.
Conciliação da operação publicada em POST
`/admin/pagamentos/estornos/conciliar` (4128911). Ambas restritas a administrador
e Sandbox. Sem autenticação, solicitação recusada com 401; tentativa sobre o
pedido 35 ainda pendente recusada com 400, antes de inserir operação. Consulta
da chave inexistente retornou 400. Nenhum estorno financeiro foi executado.
Seis testes simulados adicionais passaram; total atual: 24 Python e 43 JS.
Concorrência/idempotência de estorno no banco e devolução real ainda exigem
pagamento de teste e homologação. Eventos de disputa são lidos na conciliação,
sem contestação automática ou envio de documentos pela aplicação.

- PIX e crédito pagos separadamente, com evento, venda, itens e estoque.
- Reenvio do mesmo evento, expiração e concorrência entre operadores.
- Recuperação após encerramento de todo o navegador/servidor e falha de rede visual; logout/nova aba/login e perda da resposta na API já comprovados.
- Pagamento de débito pela fatura, estornos parciais/totais e disputas.
- Liberação de produção e solicitação de estorno com auditoria durável. Consulta administrativa já publicada; regra de desconto confirmada.

Produção continua bloqueada. Esta evidência é parcial e não libera cobrança real.
## Atualiza??o de 16/11 e arquivamento


Arquivamento solicitado pelo usuário com implementação Sandbox e homologação parcial. Não significa conclusão integral das tarefas nem liberação de Produção. O artefato design.md não foi produzido; a documentação existente está na proposta, nos contratos e nas fontes Xano.

Validação local mais recente: 24 testes Python e 45 JavaScript aprovados. Fontes administrativas, eventos financeiros e conciliação de estornos publicadas no Xano Sandbox.

## Evidências finais

- Pedido 40: cobrança `pay_0_e5t4b0mqlrv19g`, total 860 centavos, desconto 140, produto 20, uma unidade. Pagamento CREDIT_CARD confirmado via API oficial Sandbox. Venda 3 e item 3 persistidos; estoque 0 e reserva consumida. A intenção inicial era débito pela fatura, mas o método efetivo foi crédito: não comprova débito nem conclusão do checkout hospedado.
- Evento pago 23 reenviado duas vezes simultaneamente ao webhook publicado: HTTP 200 em ambos, um registro de evento, uma venda, um item e nenhuma nova baixa.
- Estorno parcial de 200 centavos: primeira operação recusada pelo provedor por ocorrer no dia do pagamento (log 103479311). Nova operação `1328b43b-2667-48e7-b7e1-49fce507d181`, em 16/11, aceita (log 103480367), ainda PENDING. Duas chamadas simultâneas com a mesma chave não duplicaram a solicitação. Mesma chave com outro valor e nova chave durante pendência foram recusadas.
- Conciliação somente por leitura: âncora `date:2026-11-16:200`, única na cobrança. O provedor retornou descrição nula e horário variável; a associação usa ID quando presente ou data e centavos, recusando ambiguidade. A operação recebeu recuperação auditada com referência ao log original, sem repetir o estorno.
- Auditoria administrativa autenticada comprovou venda/itens; listagem final percorreu 39 pedidos (20 + 19). Sem token: 401; operador fora da lista: 403.
- Pedido 35 permanece pendente com reserva. PIX 37 recusado por ausência de chave Pix; checkout de crédito 39 emitido e cancelado sem conclusão do formulário hospedado. Recuperação visual do pedido 38 comprovada por logout/nova aba/login e cancelamento posterior.

## Pendências preservadas

PIX pago; crédito pelo checkout hospedado; débito efetivamente DEBIT_CARD pela fatura (reCAPTCHA); estorno DONE e estorno total; disputa real; expiração; concorrência entre operadores distintos; falha de rede visual e recuperação após encerramento completo do navegador/servidor. Produção permanece bloqueada, incluindo revisão de autorização de operadores, HTTPS estável e credenciais/webhooks separados.

Os eventos financeiros são auditados sem desfazer venda ou repor estoque automaticamente. A soma de estornos concluídos exclui PENDING; o saldo calculado sobre o pagamento não representa saldo disponível da conta Asaas.
