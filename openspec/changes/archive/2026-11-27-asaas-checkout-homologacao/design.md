# Design da homologação e correções do checkout Asaas

## Context

O Xano mantém pedidos, reservas, eventos e vendas. O Reflex envia IDs, quantidades e chave idempotente. Cartões são tratados pelo checkout/fatura hospedados. A entrega anterior tem testes e evidências parciais; consultar a proposta e o histórico arquivado.

## Goals / Non-Goals

Concluir cada requisito com identificadores do provedor, eventos processados, venda, itens e saldo de estoque. Simulações locais verificam contratos, mas não substituem eventos reais. Produção segue bloqueada até concluir a matriz.

## Decisions

- Preservar o arquivo anterior e registrar a continuação separadamente para não reescrever evidências históricas.
- Usar fixtures fictícias Sandbox; preservar pedidos e operações incertas para conciliação. Recriar cobrança ou repetir estorno após timeout poderia duplicar operações.
- Confirmar venda exclusivamente por webhook autenticado e transação Xano. O retorno do navegador não comprova pagamento.
- Conciliar estorno por consulta: somente DONE é devolução concluída. Débito precisa de evento DEBIT_CARD; pagamento CREDIT_CARD não atende à homologação de débito.
- Manter venda e estoque físico separados de estorno/disputa: uma devolução financeira não torna medicamento apto à revenda.

## Risks / Trade-offs

- Sessão administrativa expirada → aguardar login do usuário; não recuperar senhas.
- reCAPTCHA/3DS → conclusão pelo usuário no provedor; não contornar verificações.
- Disputa Sandbox restrita → obter liberação do provedor antes de declarar homologação.
- Operação incerta → preservar chave e evidência, consultar antes de qualquer repetição.
- Túnel temporário e configuração Sandbox → não liberar Produção com essa configuração.

## Migration Plan

Validar fontes e testes, publicar apenas alterações revisadas no Sandbox, executar matriz e conciliar fixtures. Configurar Produção separadamente após a homologação, com HTTPS estável e revisão de acesso. Em falha, bloquear novas cobranças e conciliar operações existentes; não apagar eventos ou repor reservas manualmente.
