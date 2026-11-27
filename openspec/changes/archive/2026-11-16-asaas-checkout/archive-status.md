# Estado no arquivamento — 16/11/2026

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
