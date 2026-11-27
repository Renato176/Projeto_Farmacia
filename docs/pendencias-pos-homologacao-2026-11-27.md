# Pendências fora da rodada técnica concluída em 27/11/2026

Por solicitação do usuário, os critérios não comprovados nesta rodada foram
retirados dos checklists ativos de Asaas e estoque/vendas e preservados aqui.
O encerramento é da rodada técnica com escopo reduzido. Os itens desta página
continuam sem aceite completo; a retirada não representa aprovação financeira
integral, liberação pública ou autorização de Produção.

## Exploração antes da execução

Foram confrontados os dois checklists, as 14 evidências individuais, os
relatórios históricos e a [publicação de estornos](evidencias/publicacao-estornos-2026-11-27.json).
O painel Asaas continua sem chave Pix, com cadastro desabilitado por dispositivo
não autorizado e erro de conexão com reCAPTCHA. Login no painel não resolve
essas dependências. Os testes locais aprovados não substituem eventos e
movimentações reais do provedor.

A validação de persistência de imagens foi selecionada para execução com
produto fictício sem estoque, leitura após POST/PATCH/PUT, exclusão e comparação
dos dados existentes. A [evidência da execução](evidencias/agentes-checkout-2026-11-26/task-13-imagens.json)
registra o resultado e os limites. Não houve pagamento ou estorno novo nesta rodada.

## Critérios Asaas transferidos

| ID | Critério ainda não aceito | O que existe e o que falta para retomar |
|---|---|---|
| A01 | PIX pago, evento, venda, itens e estoque | Painel sem chave e dispositivo não autorizado. Usuário precisa concluir segurança no painel; depois verificar chave e uma tentativa nova, evento autenticado e invariantes. [Evidência 01](evidencias/agentes-checkout-2026-11-26/task-01-pix.json). |
| A02 | Crédito pelo checkout hospedado | Criação e tratamento de incerteza testados localmente. Falta concluir o formulário com contato autorizado e eventual desafio humano, correlacionando evento, venda, itens e estoque. Crédito via API histórico não satisfaz. [Evidência 02](evidencias/agentes-checkout-2026-11-26/task-02-credito.json). |
| A03 | Pagamento efetivo DEBIT_CARD pela fatura | Emissão/recuperação e normalização testadas. Falta pagamento hospedado efetivo DEBIT_CARD; pedido 41 CREDIT_CARD não comprova débito. [Evidência 03](evidencias/agentes-checkout-2026-11-26/task-03-debito.json). |
| A04 | Reenvio real de expiração sem segunda liberação | Expiração original e regressões locais comprovadas. Reenvios históricos receberam 429; falta payload real e execução autenticada deduplicada, com estado antes/depois. [Evidência 04](evidencias/agentes-checkout-2026-11-26/task-04-expiracao.json). |
| A05 | Recuperação financeira após encerrar navegador e servidor | Corrigidos bloqueio de nova emissão com descoberta incompleta e confirmação durante retomada. Login após reinício com backend fictício não prova pedido financeiro real. Falta uma tentativa Sandbox acompanhada antes/depois do reinício completo. [Evidência 05](evidencias/agentes-checkout-2026-11-26/task-05-recuperacao.json). |
| A06 | Estorno parcial do pedido 40 confirmado DONE | O PENDING disponível é histórico. Consulta anterior recusada não foi repetida nesta rodada; não há nova confirmação de estado. Retomar somente com leitura específica autorizada e identidade exata da operação, sem novo estorno para resolver incerteza. [Evidência 06](evidencias/agentes-checkout-2026-11-26/task-06-estorno-parcial.json). |
| A07 | Estorno total e conciliação acumulada sem repor estoque | Três falhas corrigidas, 31 regressões aprovadas e cinco rotas publicadas/verificadas. Falta pagamento próprio novo, operação confirmada DONE e comparação financeira/estoque/venda. Publicar a correção não executou um estorno. [Evidência 07](evidencias/agentes-checkout-2026-11-26/task-07-estorno-total.json). |
| A08 | Disputa e contestação autorizada pelo Asaas | Preparação e regras locais disponíveis. Falta procedimento/ativação do provedor e autorização para eventual contato e envio de evidências. Nenhuma mensagem ao suporte foi enviada. [Evidência 08](evidencias/agentes-checkout-2026-11-26/task-08-disputa.json). |
| A09 | Matriz remota completa de provisionamento e recuperação | Restrições publicadas, conta não aprovada recusada e cinco novos testes locais aprovados. Falta percorrer cadastro público, operador aprovado, inativação/token antigo e recuperação sem aprovação automática. Recuperação real pode enviar e-mail e exige estratégia de teste controlada. [Evidência 09](evidencias/agentes-checkout-2026-11-26/task-09-permissoes.json). |
| A10 | HTTPS, credenciais e webhook exclusivos de Produção | Nenhum domínio definitivo informado e integração atual é Sandbox. Exige ambiente separado, URL estável e configuração coordenada após aceite; não basta trocar uma variável. [Evidência 10](evidencias/agentes-checkout-2026-11-26/task-10-producao.json). |
| A11 | Aprovação financeira integral e liberação de Produção | Revisão técnica e evidências desta rodada entregues. Liberação continua condicionada aos critérios financeiros e operacionais, inclusive A09/A10, e aprovação explícita. [Evidência 11](evidencias/agentes-checkout-2026-11-26/task-11-liberacao.json). |

## Critérios estoque/vendas transferidos

| ID | Critério ainda não aceito | O que existe e o que falta para retomar |
|---|---|---|
| I01 | Evidências completas de sucesso/falha do checkout publicado | Documentação corrigida, testes de estado e provas históricas parciais disponíveis. Falta a prova visual correlacionada ao backend/provedor, com catálogo/histórico atualizados e carrinho preservado ou limpo no momento correto. [Evidência 12](evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json). |
| I02 | Parte restante do critério composto imagens/rollback/concorrência | Persistência de imagem tem execução própria nesta rodada. Concorrência entre operadores foi comprovada historicamente; rollback foi uma sonda em rascunho. Falta a falha controlada pelo endpoint publicado de finalização e o alcance adicional exigido pelo aceite composto. Não forçar erro em venda real para produzir evidência. [Evidência 13](evidencias/agentes-checkout-2026-11-26/task-13-imagens.json). |
| I03 | Ponta a ponta real de estoque, cliente, carrinho e finalização | Centavos, validação de preço e integração de handlers aprovados localmente. Falta o ciclo completo com backend e evento financeiro reais, dados de teste próprios e limpeza verificável. [Evidência 14](evidencias/agentes-checkout-2026-11-26/task-14-e2e.json). |

## Como interpretar o encerramento

Os checklists [Asaas](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md) e
[estoque/vendas](../openspec/changes/archive/2026-11-27-droga-nonimo-inventory-sales/tasks.md)
passam a conter somente entregas efetivamente concluídas no escopo encerrado.
Os relatórios históricos e especificações de aceite foram preservados.
Esta página é a referência dos 14 critérios retirados, incluindo a parte
remanescente de critérios parcialmente atendidos. Nenhum deles foi convertido
em teste aprovado sem evidência.
