## Context

O dashboard já tinha uma estrutura visual própria. O carregamento anterior
chamava a tela inteira de vendas e repetia a consulta paginada de pedidos.
Os atalhos de promoções, horário, avisos e pausa não tinham handlers.

## Decisions

- Manter o visual existente e usar `load_summary` para buscar somente vendas,
  produtos e pedidos autenticados. Vendas e produtos são consultados em
  paralelo; pedidos são percorridos uma única vez, incluindo a paginação.
- Somar vendas persistidas, deduplicadas pelo ID, com moeda decimal e fuso
  de negócio UTC−3. Hoje, últimos sete dias incluindo hoje e mês corrente
  usam datas da venda; vendas antigas não passam a contar como vendas de hoje.
- Relacionar produtos por `venda_id` de pedidos pagos. Detalhes indisponíveis
  não impedem os totais, mas geram aviso. A consulta de pedidos respeita o
  escopo do usuário; vendas sem pedido acessível mostram texto alternativo.
- Exibir o método registrado na venda, não a intenção de pagamento do pedido.
  Fatura iniciada como débito e quitada por crédito deve aparecer como crédito.
- Os totais representam valores das vendas registradas, sem deduzir estornos
  pendentes nem inventar uma conciliação líquida de caixa.
- Usar estado exclusivo de carregamento com `yield` antes das requisições.
  Atualização malsucedida preserva resumo e horário anteriores. Antes da
  primeira atualização bem-sucedida, mostrar traço em vez de zeros presumidos.
- Substituir atalhos inertes por links para rotas existentes e adaptar a
  disposição dos grupos de indicadores e seções a larguras menores.

## Validation

Em 18/11/2026 passaram 35 testes Python, incluindo sete de resumo/carregamento
da Visão Geral, e `reflex compile --dry`. O detector Impeccable retornou lista
vazia para a interface alterada; `git diff --check` não apresentou erros.
Os testes cobrem consultas autenticadas sem duplicidade, método efetivo,
dados parciais, ausência de token e rejeição de falhas/formato inválido.

## Remaining validation

O navegador local permaneceu no login. Conferência visual autenticada,
navegação dos atalhos e comparação dos indicadores com os dados reais ainda
precisam ser executadas. A evidência remota de pagamento do pedido 41 não
substitui essa validação do dashboard.
