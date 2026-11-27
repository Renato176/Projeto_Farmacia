# Tarefas — Asaas Sandbox

- [x] Consultar a documentação oficial de checkout e eventos.
- [x] Preparar adaptador Python server-side e testes HTTP simulados.
- [x] Conectar ao workspace Xano 169234-0 pelo navegador.
- [x] Criar tabelas de checkout, eventos e controle de transações.
- [x] Implementar cotação server-side em centavos e regra atual de 14%.
- [x] Implementar reserva de estoque e chave idempotente para criação.
- [x] Implementar consulta autenticada por proprietário, ID e chave.
- [x] Implementar webhook com autenticação, deduplicação e confirmação de venda.
- [x] Implementar cancelamento/expiração e encaminhamento de divergências para revisão.
- [x] Integrar tela de vendas, link hospedado, consulta e recuperação.
- [x] Bloquear edição do carrinho enquanto o pagamento está em andamento.
- [x] Executar 24 testes Python e 45 testes JavaScript; compilação Reflex aprovada antes das alterações exclusivamente administrativas desta rodada.
- [x] Testar no Xano a recusa de webhook sem segredo.
- [x] Testar no Xano a recusa de criação sem configuração, antes das gravações.
- [x] Testar no Xano consulta autenticada sem pedidos.
- [x] Configurar API key Sandbox e token independente de webhook no Xano.
- [x] Configurar URL HTTPS temporária de retorno no Xano e verificar login e saúde do backend pelo túnel.
- [x] Cadastrar webhook v3 sequencial na conta Asaas Sandbox, com os quatro eventos de checkout.
- [x] Confirmar funcionamento do pagamento Sandbox com o usuário em 15/11/2026; o usuário informou que o pagamento está funcionando.
- [x] Publicar correção de checkout sem cliente e testar que a requisição alcança a validação de estoque sem erro de parâmetro.
- [x] Integrar vendas persistidas à Visão geral e receber confirmação de funcionamento do usuário.
- [ ] Registrar homologação separada de PIX e cartão de ponta a ponta, com evidências de eventos, venda, itens e estoque para cada método.
- [ ] Testar duplicidade, reserva, liberação, rollback e concorrência no Xano.
- [x] Comprovar concorrência pela última unidade, reenvio idempotente, reserva e cancelamento real com liberação no Xano, conforme evidências de 15/11/2026.
- [x] Injetar falha após gravações de pedido, estoque, venda e item em rascunho de homologação e comprovar rollback das quatro alterações.
- [ ] Completar reenvio de webhook pago e expiração.
- [x] Testar recuperação após nova sessão (visual, pedido 38) e perda real de resposta (API, pedido 29), conforme escopos registrados na evidência.
- [x] Interromper a entrega da resposta após HTTP 200 real do Xano; recuperar pedido pela mesma chave e comprovar que reenvio não duplica cobrança nem reserva.
- [x] Homologar recuperação visual após logout, nova aba e novo login: pedido 38, mesmo link, itens, cliente, desconto e total; sem nova cobrança.
- [x] Adaptar edição de estoque legada para respeitar reservas e controle transacional.
- [x] Publicar PATCH transacional de produto, exigir saldo esperado e recusar alteração de quantidade com reserva ativa; conectar formulário e testar as recusas.
- [x] Publicar e testar PUT com os mesmos controles do PATCH e DELETE transacional com bloqueio por reserva ativa.
- [x] Definir rotina operacional de conciliação para pedidos incertos e revisão manual em `docs/operacao-pagamentos.md`.
- [x] Implementar consulta administrativa paginada e registrar execução da rotina de conciliação Sandbox (35 pedidos em duas páginas; pedidos 35/36 comparados com o Asaas).
- [x] Recusar consulta administrativa sem autenticação (401) e para conta autenticada fora da lista administrativa (403).
- [x] Implementar leitura financeira de estornos parciais, concluídos/pendentes e disputas; validar por testes simulados. Solicitação de estorno e homologação real continuam pendentes.
- [x] Publicar paginação da consulta do operador e percorrer páginas no cliente, sem aceitar sucesso parcial em falha de rede.
- [ ] Implementar débito pela fatura Asaas e eventos de cobrança, com confirmação do método efetivamente pago.
- [x] Implementar opção Débito (fatura Asaas), cliente identificado, emissão idempotente e recuperação por referência sem nova cobrança.
- [x] Configurar eventos PAYMENT_* no webhook Sandbox e associar fatura ao pedido com conferência de referência, valor e método.
- [x] Reenviar o evento real PAYMENT_CREATED da fatura 35 ao webhook publicado: dois HTTP 200 e somente um registro processado, sem confirmar venda.
- [x] Comprovar entrega automática de PAYMENT_CREATED/PAYMENT_DELETED da fatura 36, cancelamento e estoque 0 → 1; repetir cancelamento sem segunda liberação.
- [ ] Concluir pagamento de débito na fatura e comprovar evento, venda, itens e estoque; reCAPTCHA do provedor impediu conclusão pelo navegador do agente.
- [x] Confirmar regra definitiva de desconto: usuário manteve 14% para clientes cadastrados, sem alteração da regra existente, em 15/11/2026.
- [ ] Implementar e homologar estornos, disputas e conciliação para Produção.
- [x] Implementar solicitação administrativa de estorno Sandbox com registro durável, chave idempotente, bloqueio de operação incerta e conciliação somente por leitura; sete testes simulados aprovados.
- [ ] Homologar solicitação parcial/total paga no provedor e concorrência das operações de estorno; débito estornado e contestação de disputa continuam pendentes.
- [ ] Revisar e liberar Produção após homologação; permanece bloqueada.

## Resultado adicional e arquivamento

- [x] Comprovar cr?dito via API oficial Sandbox na fatura 40, venda 3, item 3 e estoque 0; checkout hospedado e d?bito efetivo continuam pendentes.
- [x] Comprovar solicita??o parcial aceita, concorr?ncia da mesma chave e bloqueio de outra opera??o durante estorno pendente.
- [ ] Comprovar estorno DONE, estorno total e disputa real.

Arquivada por solicita??o do usu?rio em 16/11/2026 com pend?ncias preservadas. Consulte [estado final](archive-status.md). Produ??o permanece bloqueada.
