# Finalização de vendas com Asaas

## Objetivo e implementação

Pagamento Asaas em Sandbox: checkout hospedado para PIX/crédito e fatura online para débito. O Xano mantém a fonte de verdade para preços, desconto, pedidos, reservas, eventos e vendas; o Reflex acessa apenas os contratos autenticados do Xano.

A implementação preserva 14% para cliente registrado, sem mínimo, conforme confirmação do usuário em 15/11/2026. Produção ainda exige homologação e implementação dos controles pendentes.

O frontend gera ou recupera checkout por chave idempotente, abre o link hospedado, bloqueia mudanças no carrinho durante pagamento e consulta status. Só limpa o carrinho após venda paga persistida. Pedidos recentes podem ser recuperados após nova sessão.

O webhook autentica eventos, confere ID/total e persiste venda e itens sobre a reserva existente. Cancelamentos/expirações liberam a reserva; divergências vão para revisão manual. Retorno do navegador não confirma pagamento.

## Estado e limites

Três tabelas e os endpoints de criação, consulta, cancelamento, recuperação de fatura, eventos e webhook foram publicados no workspace conectado. PATCH/PUT/DELETE de produto participam do controle transacional de reservas. Credenciais e os quinze eventos Sandbox foram configurados. Foram aprovados 24 testes Python, 45 testes JavaScript e a compilação Reflex.

Em 15/11/2026, o usuário confirmou pagamento e Visão geral. Foram comprovados no Xano concorrência pela última unidade, idempotência, cancelamento com liberação, proteção dos três caminhos de estoque, recuperação após perda da resposta e rollback de pedido, estoque, venda e item. A fatura de débito foi emitida e recuperada sem duplicação. A [evidência parcial](../../../../docs/homologacao-asaas-2026-11-15.md) registra os identificadores. Pagamentos separados por método, reenvio de evento pago, expiração, nova sessão visual, estornos, disputas e Produção continuam nas [tarefas](tasks.md).

O [adaptador Python](../../../../farmacia/asaas.py) permanece como alternativa; o fluxo principal usa os endpoints Xano. Não criar cobranças em ambos.

## Referências

- [Contrato e configuração](../../../../docs/integracao-asaas.md)
- [Fontes Xano](../../../../xano/)
- [Interface Reflex](../../../../farmacia/farmacia.py)
- [Cliente Xano de pagamentos](../../../../farmacia/payments.py)
- [Especificação](./specs/payments/spec.md)
- [Tarefas](./tasks.md)

## Estado no arquivamento

O [registro final](archive-status.md) atualiza as evid?ncias acima: cr?dito via API Sandbox, reenvio de evento pago, recupera??o visual e solicita??o parcial de estorno comprovados. Estorno ainda PENDING; tarefas abertas e Produ??o bloqueada.
