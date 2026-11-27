# payments Specification

## Purpose
Definir contratos de pagamento Asaas Sandbox com cotação persistida, reserva de estoque, confirmação autenticada e recuperação idempotente. A homologação parcial não autoriza Produção. A entrega inicial está em [2026-11-16-asaas-checkout](../../changes/archive/2026-11-16-asaas-checkout/proposal.md); a continuação é [asaas-checkout-homologacao](../../changes/archive/2026-11-27-asaas-checkout-homologacao/proposal.md), com critérios remanescentes no [registro pós-rodada](../../../docs/pendencias-pos-homologacao-2026-11-27.md).

## Requirements

### Requirement: Criar checkout autenticado com cotação persistida

O backend MUST recalcular preços e desconto a partir do catálogo e cliente no
Xano, persistir os valores em centavos e reservar o saldo em transação antes
de criar checkout PIX ou cartão de crédito no Asaas Sandbox. O frontend MUST
enviar apenas chave idempotente, IDs, quantidades, cliente opcional e método.

#### Scenario: Reenvio da mesma tentativa

- **WHEN** a requisição é reenviada com a mesma chave e carrinho
- **THEN** o backend retorna o pedido existente sem criar nova cobrança
- **AND** mudança de itens, cliente ou método sob a mesma chave é recusada

#### Scenario: Configuração ausente

- **WHEN** chave Asaas, token de webhook ou URL de retorno não estão configurados
- **THEN** a operação é recusada antes de reservar estoque ou chamar o Asaas

### Requirement: Confirmar pagamento por evento autenticado

O webhook MUST autenticar o header Asaas antes de gravar eventos. MUST usar
índice único por evento, vincular pelo checkout persistido e conferir o total.
Eventos pagos MUST criar venda e itens uma única vez e consumir a reserva sem
descontar estoque novamente. Callbacks do navegador MUST NOT confirmar venda.

#### Scenario: Evento repetido ou atrasado

- **WHEN** um evento já processado é reenviado
- **THEN** venda, itens e estoque não são alterados novamente
- **WHEN** um evento de criação chega após a venda paga
- **THEN** a venda permanece paga

#### Scenario: Cancelamento ou divergência

- **WHEN** um checkout não pago é cancelado ou expira
- **THEN** a reserva é liberada uma única vez
- **WHEN** há valor divergente ou pagamento depois de reserva liberada
- **THEN** o pedido exige conferência manual e não conclui venda automaticamente

### Requirement: Preservar e recuperar atendimento

O frontend MUST manter o carrinho bloqueado durante pagamento pendente,
permitir abrir o checkout hospedado e consultar o estado autenticado no Xano.
MUST limpar o carrinho apenas após estado pago com ID de venda válido.

#### Scenario: Rede indisponível

- **WHEN** a criação tem resultado incerto
- **THEN** o carrinho e a chave são preservados e o reenvio reutiliza a chave
- **AND** consulta de status não pode confirmar outro pedido por engano

#### Scenario: Nova sessão

- **WHEN** o operador autenticado abre Vendas
- **THEN** pedidos recentes pendentes são consultados no Xano e podem ser recuperados
- **AND** recuperar um pedido não apaga um carrinho diferente em andamento

### Requirement: Débito pela fatura hospedada

O backend MUST exigir cliente identificado com nome e CPF para débito,
preservar o desconto de 14% para cliente cadastrado e emitir fatura Sandbox
sem receber dados de cartão. MUST associar eventos PAYMENT_* por ID e
referência interna e registrar o método efetivamente confirmado pelo Asaas.

#### Scenario: Emissão incerta de fatura

- **WHEN** a resposta da emissão é incerta
- **THEN** a recuperação consulta a referência exata e o valor no Asaas
- **AND** associa uma única cobrança compatível sem emitir outra ou confirmar venda

#### Scenario: Método confirmado na fatura

- **WHEN** evento pago autenticado informa DEBIT_CARD ou CREDIT_CARD
- **THEN** a venda registra débito ou crédito conforme esse evento
- **AND** método desconhecido exige revisão manual

### Requirement: Manter bloqueio de Produção até homologação

O sistema MUST manter Produção bloqueada até homologação financeira documentada e aprovação explícita de liberação. Arquivamento técnico e testes locais não substituem o aceite dos pagamentos, estornos e disputas no provedor.

#### Scenario: Homologação incompleta

- **WHEN** existem pendências de pagamento, estorno ou disputa
- **THEN** arquivar a mudança não autoriza cobranças em Produção

### Requirement: Registrar execução da conciliação administrativa

A rotina administrativa MUST percorrer todas as páginas e produzir relatório com início, fim, pedidos e resultado de comparação. MUST usar apenas consultas e MUST NOT registrar tokens ou conteúdo bruto do provedor. Falha de rede ou paginação MUST produzir resultado incompleto.

#### Scenario: Perda de rede durante a rotina

- **WHEN** uma consulta falha após pedidos já terem sido processados
- **THEN** o relatório preserva os identificadores já consultados e sinaliza execução incompleta
- **AND** nenhuma cobrança, estorno ou reserva é alterada

#### Scenario: Divergência financeira

- **WHEN** a comparação retorna manual_review ou unavailable
- **THEN** o relatório exige revisão e não declara todos os pedidos conciliados

## Contexto histórico preservado no arquivamento

O sistema MUST manter Produção bloqueada até homologação documentada. As regras estão implementadas para Sandbox e possuem testes locais de cálculo,
contrato e autenticação. Credenciais e webhook Sandbox foram configurados e o
usuário confirmou o funcionamento do pagamento em 15/11/2026. A homologação
separada de pagamentos PIX, crédito e débito ainda exige conclusão e evidências.
Concorrência pela última unidade, rollback, recuperação após perda da resposta,
emissão e recuperação de fatura já possuem evidências no Xano. Produção,
estornos, disputas e conciliação financeira automática permanecem pendentes.
