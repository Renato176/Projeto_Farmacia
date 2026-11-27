# Operação e homologação de pagamentos

## Encerramento da rodada — 27/11/2026

Os checklists Asaas e estoque/vendas foram encerrados no escopo técnico
possível, por solicitação do usuário. Os critérios ainda sem aceite integral
foram transferidos para as [pendências pós-rodada](pendencias-pos-homologacao-2026-11-27.md).
As rotinas e os critérios financeiros abaixo continuam sendo requisitos para
uma execução futura; o encerramento documental não libera Produção.

## Revisão documental de 26/11/2026 — task12 aberta

Esta revisão usa evidências locais; não executou rede, navegador ou build.
Os resultados datados abaixo são históricos, sem consulta ao estado remoto atual.
O registro de critérios e resultados está no [JSON da task12](evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json).
Sucesso e falha completos na interface do checkout publicado continuam pendentes.
Os cenários de [estado de vendas](../tests/test_sales_state.py) usam transporte
simulado e não homologam pagamento, persistência nem atualização visual reais.

Segundo o [registro PIX](evidencias/agentes-checkout-2026-11-26/task-01-pix.json)
e a atualização do responsável nesta rodada, o login Asaas foi feito, o painel
mostrou zero chaves e o dispositivo não pode gerenciá-las. O bloqueio observado
é de gerenciamento de chaves nesse dispositivo; não prova indisponibilidade
de todas as APIs. As duas sondas remotas foram recusadas pelo usuário e não
executadas ([estorno](evidencias/agentes-checkout-2026-11-26/task-06-estorno-parcial.json)
e [imagens](evidencias/agentes-checkout-2026-11-26/task-13-imagens.json)).
A função temporária de token foi removida, conforme atualização do responsável.
Não repetir essas sondas nem depender dessa função na próxima execução.

## Responsabilidade e ambientes

O operador acompanha pedidos e pagamentos; o responsável financeiro decide
casos de revisão manual, devolução e disputa. O projeto permanece em Sandbox
até concluir as evidências abaixo. Em 15/11/2026, o usuário confirmou a
manutenção de 14% de desconto para clientes cadastrados, sem alterar a regra
existente de elegibilidade e sem valor mínimo.
Credenciais de produção não devem substituir as de Sandbox durante testes.

## Conciliação operacional

A execução auditável também pode ser feita pelo terminal com
`python -m farmacia.reconcile --output conciliacao-AAAAMMDD-HHMM.json`.
O token administrativo é solicitado de forma oculta e não integra o relatório.
A rotina usa somente GET, percorre a paginação administrativa e compara cada
pedido com o Asaas pelo Xano. O arquivo é criado sem sobrescrever execução
anterior. Falha de rede preserva os resultados parciais com `complete=false`;
divergências, indisponibilidade ou execução incompleta retornam código 1.
O relatório deve ficar no armazenamento operacional restrito, fora do Git.
Implementação e testes locais não substituem registrar a execução autenticada.

A evidência sanitizada de homologação de 16/11 está registrada no
[relatório da continuação](homologacao-asaas-2026-11-16.md). A cópia de teste
contém apenas IDs/estados financeiros de Sandbox; relatórios operacionais
cotidianos não devem ser versionados.

No início e fim do expediente, e após incidentes de rede:

1. Consultar os pedidos pendentes no Xano. A consulta retorna páginas de vinte
   pedidos do operador; o aplicativo percorre até cem páginas e sinaliza erro
   se não conseguir concluir. Ela não abrange os demais operadores.
   O responsável autorizado pode consultar todos os operadores em GET
   `/admin/pagamentos?page=1`, seguindo `next_page` até `null`. O acesso exige
   autenticação e ID incluído na variável Xano `PAYMENTS_ADMIN_USER_IDS`
   (lista de IDs separados por vírgula; vazia ou inválida nega acesso).
2. Comparar ID interno, `externalReference`, ID Asaas, valor em centavos,
   método, ambiente, status e venda associada com a conta Asaas correspondente.
3. Para `creating` ou `uncertain`, pesquisar no Asaas a referência
   `farmacia-checkout-<id>` (checkout) ou `farmacia-fatura-<id>` (fatura). Não criar outra cobrança nem liberar a reserva por
   simples timeout. Registrar a evidência e encaminhar ao responsável.
4. Para pagamento confirmado no Asaas sem venda, verificar o log do webhook,
   segredo e evento; reprocessar o evento pelo mecanismo do Asaas somente
   depois de conferir associação e valor. Não marcar como pago pelo retorno
   do navegador ou por edição direta da venda.
5. Para cancelamento/expiração, verificar evento processado e reserva liberada
   uma única vez. Não somar estoque manualmente se a liberação já ocorreu.
6. Para `manual_review`, suspender novas tentativas daquele pedido e registrar
   o motivo, valor, reserva, venda, eventos e decisão do responsável.
7. Registrar data, operador, identificadores, fonte de evidência e ação tomada.
   Não copiar API keys, tokens, dados de cartão ou documentos completos para
   relatórios de suporte ou para o Git.

Se não houver evidência conclusiva do provedor, manter o pedido pendente de
conciliação. Não inferir ausência de cobrança apenas por não encontrá-la na
primeira página de uma listagem.

## Estornos e disputas

Solicitação e conciliação de estorno estão implementadas e publicadas em Sandbox.
Houve solicitação parcial aceita, ainda sem homologação de devolução concluída
`DONE`, de estorno total ou de disputa real. Disputas são identificadas pela
consulta financeira; contestação e envio de documentos continuam no painel.
Até a homologação, o responsável financeiro acompanha o caso no painel Asaas,
registra os identificadores e concilia o resultado, sem solicitar de novo uma
operação pendente ou incerta. Um estorno solicitado não
significa estorno concluído. Estornos parciais precisam de valores acumulados
e identificação por operação; disputas não devem ser contabilizadas como
estorno final sem confirmação.

A devolução financeira não repõe estoque automaticamente: a entrada física
dos produtos exige conferência separada. Medicamentos devolvidos não devem
ser tratados como estoque vendável por simples evento financeiro.

GET `/admin/pagamentos/conciliar?pedido_id=<id>` compara o pedido Sandbox com
a cobrança no Asaas. Confere ID, referência, valor e vínculo ao checkout.
Consulta diretamente faturas conhecidas para incluir cobranças excluídas.
Estornos `DONE` são somados; `PENDING` ficam separados; `CANCELLED` não contam
como devolvidos. Disputas e estornos exigem acompanhamento financeiro. A
resposta distingue `matched`, `manual_review` e `unavailable` e não altera
venda, estoque ou cobrança. Não é um endpoint de solicitação de estorno.

POST `/admin/pagamentos/estornar` recebe `pedido_id`, `valor_centavos` inteiro
positivo e `operation_key` UUID. Exige pedido pago com venda, administrador e
Sandbox. Antes de chamar o provedor, persiste um evento interno
`INTERNAL_REFUND_REQUEST` com chave única `refund:<UUID>`, sob a linha de
controle transacional. Reenviar a chave retorna a operação existente; mudar
pedido ou valor é recusado. Outra solicitação é bloqueada enquanto existir
operação criada, pendente ou incerta para a cobrança.

A chamada confere cobrança, referência, valor e estornos existentes e envia
uma única solicitação. PIX e crédito são aceitos quando o estado do provedor
permite estorno; débito exige homologação específica e é recusado por enquanto.
HTTP 200 significa `pending`; timeout/5xx significa `uncertain`, sem reenvio
automático. Rejeição explícita 4xx, exceto 408, termina como `failed`.

POST `/admin/pagamentos/estornos/conciliar` recebe a mesma `operation_key` e
consulta o provedor e atualiza o registro interno da operação, sem reenviar o
estorno. Conforme a correção de 16/11, associa pelo ID do estorno quando
presente; na ausência, data e centavos devem identificar uma única entrada
da cobrança. A descrição `farmacia-estorno-<UUID>` enviada não basta como
identidade: o provedor retornou descrição nula e horário variável.
Confere valor e estado: `DONE` → `done`, `PENDING` → `pending`, `CANCELLED` → `failed`.
Ausência ou ambiguidade da evidência mantém `uncertain`. Operações terminadas
não regridem. Os registros internos ficam em `pagamento_evento`; não são
eventos recebidos do Asaas. Nenhuma dessas operações altera venda ou estoque.
Não há botão de estorno na tela nesta entrega.

Execução registrada em 15/11/2026: consulta administrativa retornou 20 pedidos
na página 1 e 15 na página 2, sem próxima página. Fatura 35: `matched`, pendente,
860 centavos, nenhum estorno. Fatura 36: `matched`, excluída no Asaas e cancelada
no Xano, sem venda. Acesso sem autenticação retornou 401; conta de teste
autenticada fora da lista administrativa retornou 403. Nenhuma movimentação
financeira foi solicitada por essa rotina.

## Matriz de evidências de homologação

Cada execução deve registrar ambiente, horário, operador, produto de teste,
quantidade e estoque antes/depois, pedido, cobrança/checkout, eventos, venda e
itens. Testes financeiros devem usar Sandbox e dados fictícios autorizados.

| Caso | Resultado a comprovar | Estado |
|---|---|---|
| PIX pago | Uma venda, itens correspondentes, reserva consumida sem nova baixa | Funcionamento informado pelo usuário; evidência completa pendente |
| Crédito pago | Mesmas invariantes e identificação do pagamento de cartão | Pedido 40 confirmado via API Sandbox, venda 3/item 3; crédito pelo checkout hospedado e confirmação visual completos pendentes |
| Mesma chave reenviada | Mesmo pedido e checkout, sem segunda reserva | Comprovado no pedido 27 |
| Evento pago repetido | Nenhuma nova venda, item ou baixa | Evento 23 do pedido 40 reenviado simultaneamente; invariantes preservadas |
| Cancelamento repetido | Reserva liberada uma vez | Cancelamento e repetição da solicitação comprovados; não equivalem a reenvio do evento |
| Expiração automática | Reserva liberada sem ajuste manual | Comprovada em 16/11: pedido 42/evento 31, produto 21 de 4 para 5 |
| Reenvio de expiração | Nenhuma segunda liberação | Pendente: duas tentativas históricas receberam HTTP 429, sem comprovar execução do webhook |
| Última unidade em duas requisições simultâneas | Apenas uma tentativa reserva a unidade | Comprovado em 16/11 no produto 22, operadores 50/51: pedido 44 e uma recusa; cancelamento restituiu saldo 1 |
| Falha durante gravação | Nenhuma alteração parcial após rollback | Comprovado por sonda em rascunho, após quatro gravações |
| Edição concorrente de estoque | Rejeitar edição obsoleta; respeitar reserva | PATCH/PUT/DELETE publicados; três recusas comprovadas no produto 19 |
| Nova sessão | Recuperar o mesmo pedido sem apagar outro carrinho | Logout/nova aba/login comprovados nos pedidos 38 e 45; proteção de outro carrinho e retomada financeira após encerrar navegador/servidor completos ainda exigem prova remota |
| Perda da resposta de criação | Consultar a mesma chave; não recriar cobrança | Comprovada na API, pedido 29; não equivale a reinício completo |
| Interrupção visual do transporte | Erro visível e retomada sem segunda reserva | Comprovada em 16/11: offline e fechamento instrumentado de WebSocket na aba, pedido 45 preservado; não simula queda do Xano |
| Estorno total/parcial e disputa | Eventos deduplicados e valores conciliados | Implementados; pedido 40 teve 200 centavos aceitos como PENDING e mesma chave concorrente sem duplicação. DONE, total, acumulado e disputa real não homologados |
| Débito pela fatura | Cobrança, método efetivo e confirmação autenticada | Emissão, recuperação e eventos reais de criação/cancelamento comprovados; pagamento pendente |

Fontes: [histórico de 15/11](homologacao-asaas-2026-11-15.md),
[continuação de 16/11](homologacao-asaas-2026-11-16.md) e
[limites do reenvio de expiração](evidencias/agentes-checkout-2026-11-26/task-04-expiracao.json).
A matriz anterior ainda dizia pendentes expiração automática, dois operadores
e transporte visual e dizia estornos não implementados. Esses enunciados foram
superados pelas provas de 15/16 de novembro; os relatórios originais preservam
a sequência e as pendências existentes em cada momento.

## Próxima execução de sucesso e falha do checkout publicado

Executar apenas em rodada remota autorizada e coordenada, com operador aprovado,
acesso autenticado existente e URL/versão do frontend registradas. O túnel de
14/11 é histórico; sua disponibilidade atual não foi verificada. Selecionar
fixture Sandbox isolada e contato próprio ou autorizado; confirmar as condições
do método antes de emitir. Não reutilizar pedidos históricos cancelados ou
expirados. A próxima execução precisa registrar:

1. **Antes:** horário e fuso, ambiente, operador, produto, quantidade, estoque
   disponível, carrinho/cliente, subtotal, desconto e total em centavos, além
   das vendas e itens relevantes. Capturar a tela sem credenciais ou dados pessoais.
2. **Emissão única:** chave, pedido, checkout/cobrança, referência, link e método
   pretendido; comprovar reserva e saldo após emissão. Resposta incerta exige
   consulta pela mesma chave/ID, sem nova tentativa com outra chave.
3. **Sucesso:** concluir no checkout hospedado, registrar método efetivo e
   evento autêntico processado, associar uma única venda e seus itens ao mesmo
   pedido/valor. Comprovar reserva consumida sem segunda baixa. Capturar a tela
   após consultar pagamento: carrinho limpo somente com `paid` e venda válida,
   catálogo com saldo correto e histórico contendo a venda uma única vez.
4. **Falha explícita:** em cenário isolado de rejeição conhecida, registrar
   mensagem/HTTP/status reais, carrinho antes/depois preservado, nenhuma venda
   ou item novo e saldo/reserva coerentes com o estágio da falha. Recusa antes
   de reservar não deve alterar saldo; rejeição definitiva na criação deve
   liberar a reserva uma vez. Recusa do cartão na página hospedada não prova
   que o pedido foi encerrado: consultar seu estado antes de qualquer ação.
5. **Falha de transporte:** distinguir rejeição de resultado incerto. Preservar
   carrinho/chave, capturar erro e retomada e consultar o mesmo pedido/link.
   Não liberar reserva por timeout; provar que não houve segunda cobrança,
   reserva, venda ou item. Comparar catálogo e histórico após a retomada.
6. **Fechamento:** repetir apenas consulta para provar estabilidade dos IDs e
   contagens, anexar capturas e resultados sanitizados com fonte/horário, e
   registrar limpeza somente da fixture própria com confirmação posterior.
   Limpeza incerta requer inspeção antes de repetir qualquer escrita.

Uma resposta `paid` fabricada em teste, callback de sucesso, relato de uso,
compilação ou teste local aprovado não satisfazem esses critérios. Resultados
parciais mantêm task12 aberta. O [registro de recuperação](evidencias/agentes-checkout-2026-11-26/task-05-recuperacao.json)
também relata lacunas locais que precisam ser revistas antes de provar retomada
financeira após reinício completo; esta revisão documental não as corrigiu.

## Débito: contrato necessário

A API de checkout usada atualmente aceita `PIX` e `CREDIT_CARD`. Segundo o
[guia oficial de cartão](https://docs.asaas.com/docs/cobrancas-via-cartao-de-credito),
débito deve ser disponibilizado pela fatura `invoiceUrl`, criando a cobrança
com `billingType=CREDIT_CARD` ou `UNDEFINED`; os dados do cartão de débito não
devem ser enviados diretamente pela aplicação.

A opção Débito (fatura Asaas) exige cliente selecionado com nome e CPF. O Xano
localiza ou cria o cliente Asaas por referência interna e gera cobrança com
`billingType=CREDIT_CARD`, sem dados de cartão, como orienta o guia oficial.
`payment.id` é mantido no campo de texto legado `asaas_checkout_id` (prefixo
`pay_`); `invoiceUrl` fica em `checkout_url`. O prazo da fatura é o dia seguinte,
sem juros ou multa. Ela não expira automaticamente como checkout de 30 minutos:
acompanhar e cancelar cobranças abandonadas antes de liberar reservas.

Os eventos `PAYMENT_CREATED`, `PAYMENT_CONFIRMED`, `PAYMENT_RECEIVED` e
`PAYMENT_DELETED` foram adicionados ao webhook existente. A associação exige
ID da cobrança, referência `farmacia-fatura-<pedido>`, ambiente e valor. A venda
usa o `billingType` confirmado (débito ou crédito); a seleção inicial indica a
intenção do operador e não força a forma efetivamente escolhida na fatura.
Método desconhecido ou valor divergente exige revisão manual. A fatura não
confirma venda por simples abertura ou retorno do navegador.

POST `/venda/checkout/conciliar_fatura` recupera uma emissão incerta consultando
a referência exata no Asaas. Exige proprietário autenticado, uma única cobrança
compatível, valor e URL válidos. Associa a fatura sem emitir outra cobrança,
sem alterar estoque e sem confirmar venda. O botão de consultar pagamento usa
essa recuperação para pedidos de débito incertos.

GET `/venda/checkout/eventos` permite ao proprietário consultar os registros
processados do pedido, em páginas de 20, sem expor o conteúdo bruto do webhook.
Cancelamento de fatura consulta o estado no Asaas antes de solicitar exclusão;
a reserva só é liberada quando o evento autenticado é processado.

A fatura é criada sem callback: a conta Sandbox recusou callback sem domínio
cadastrado. O operador retorna ao sistema e consulta o pagamento. Dados de
cartão ficam exclusivamente na página do Asaas. Falha de reCAPTCHA nessa página
exige resolver a verificação no provedor; não autoriza marcar o pedido como pago.

## Liberação de produção

O teste de chargeback no Sandbox exige liberação pelo Asaas mediante o ID da
cobrança, conforme a [matriz oficial](https://docs.asaas.com/docs/o-que-pode-ser-testado).
Antes de solicitar, selecionar cobrança exclusiva desse teste, sem estorno
pendente. Não usar o pedido 40 enquanto seu estorno estiver em processamento.
Após habilitação, registrar eventos de solicitação, disputa e resultado,
comparar a consulta financeira e comprovar preservação da venda e do estoque.
Enviar contestação e documentos pelo painel do provedor, com autorização do
responsável. Nenhum contato ao suporte foi enviado pelo agente.

Concluir a matriz e revisar os controles implementados de acesso administrativo,
edição de estoque transacional e conciliação paginada. A regra de 14% foi
aprovada em 15/11. As restrições de operadores publicadas em 26/11 ainda exigem
a [matriz completa de permissões](evidencias/agentes-checkout-2026-11-26/task-09-permissoes.json).
Publicar uma URL HTTPS estável; um túnel temporário não atende à
operação definitiva. Configurar credenciais, segredo e webhook separados de
produção, conferir eventos e executar a validação final autorizada pelo
responsável. Somente então mudar a implementação que hoje bloqueia produção.

## Registro histórico financeiro de 16/11/2026

Estorno parcial do pedido 40 solicitado uma única vez com a operação
`1328b43b-2667-48e7-b7e1-49fce507d181`, 200 centavos, estado PENDING.
Esse era o último estado comprovado em 16/11, não uma leitura de hoje.
Conciliação não reenvia solicitação incerta. Associação pelo ID de estorno
quando presente; caso ausente, data e centavos devem identificar uma única
entrada da cobrança. Descrição nula e horário variável impedem usá-los
isoladamente como identidade. Ambiguidade exige revisão manual. Somente DONE
contabiliza devolução; PENDING não repõe estoque.

Consulte a [evidência de 15/11 e atualização de 16/11](homologacao-asaas-2026-11-15.md).
Arquivar a mudança não libera Produção.
