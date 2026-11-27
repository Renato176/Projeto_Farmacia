# Banco de dados, estoque e vendas

## Encerramento da rodada — 27/11/2026

O escopo possível desta rodada foi concluído conforme solicitação do usuário.
As entregas comprovadas permanecem em [tasks.md](tasks.md); os três critérios
compostos sem aceite integral foram transferidos para as
[pendências pós-rodada](../../../../docs/pendencias-pos-homologacao-2026-11-27.md).
Persistência de imagem foi comprovada nesta rodada por POST/PATCH/PUT no
Xano, com produto fictício excluído e hashes comerciais preservados. Isso
não comprova renderização da imagem nem o ciclo financeiro ponta a ponta.
Esta atualização prevalece sobre o estado histórico abaixo.

## Estado revisado — 26/11/2026

As tarefas implementadas estão marcadas em [tasks.md](tasks.md). O fluxo
atual usa o checkout Asaas Sandbox publicado no Xano, com reserva de estoque
e confirmação de venda pelo webhook, conforme a change
[asaas-checkout arquivada](../2026-11-16-asaas-checkout/proposal.md) e sua
[continuação](../2026-11-27-asaas-checkout-homologacao/tasks.md). O frontend não usa mais
`POST /venda/finalizar`; a forma de pagamento deixou de ser demonstrativa.

O usuário confirmou o funcionamento do pagamento e da Visão geral com vendas
registradas. O painel agora apresenta totais por período, estoque e últimas
vendas. Também foram implementados contraste dos campos de gestão, filtro de
categoria simplificado, botões alinhados, remoção dos avisos solicitados e
menu lateral fixo durante a rolagem. O backend local usa a porta 8001.

Continuam pendentes evidências completas de sucesso/falha do checkout publicado
(task12), persistência de imagem em criação/edição e fluxo ponta a ponta real.
O [histórico de 15/11](../../../../docs/homologacao-asaas-2026-11-15.md) comprova
rollback por sonda em rascunho, não falha forçada no checkout publicado. A
[continuação de 16/11](../../../../docs/homologacao-asaas-2026-11-16.md) já comprova
concorrência entre operadores 50/51, expiração automática e interrupção visual
de transporte. Reenvio da expiração recebeu 429 e segue pendente. Não manter
esses resultados sob uma pendência genérica de concorrência/expiração/rede.

Há venda por crédito via API e solicitação parcial de estorno implementada,
aceita como PENDING; isso não homologa crédito pelo checkout hospedado,
DEBIT_CARD, estorno DONE/total ou disputa real. Os
[testes de estado](../../../../tests/test_sales_state.py) usam fixtures e HTTP
simulado, sem provar pagamento remoto ou atualização visual de catálogo/histórico.
Critérios completos, resultados e bloqueios da próxima execução estão no
[JSON da task12](../../../../docs/evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json)
e na [operação de pagamentos](../../../../docs/operacao-pagamentos.md).
Login Asaas feito nesta rodada; zero chaves PIX e dispositivo sem autorização
para gerenciá-las. Duas sondas recusadas pelo usuário não foram executadas;
função temporária de token removida, conforme atualização do responsável.
Esta revisão é documental, sem rede, navegador ou build, sem marcar tarefa
concluída ou alterar o checklist compartilhado.

Os textos
abaixo preservam o contexto original da proposta, anterior à integração Asaas;
as referências a finalização indisponível e pagamento demonstrativo são
históricas e foram substituídas pelo fluxo descrito acima.

## Histórico da proposta original — motivo

As alterações feitas no Xano e nas telas de estoque e vendas precisam ficar
registradas juntas em uma Change OpenSpec. O Xano já possui as tabelas e APIs
da farmácia; o frontend já apresenta catálogo, carrinho, identificação de
clientes e histórico. A interface chama `POST /venda/finalizar`, mas o
endpoint ainda não está configurado nem publicado e, portanto, não persiste
vendas nem atualiza o estoque.

## Histórico da proposta original — alterações registradas

- **Xano:** tabelas `cliente`, `produto`, `venda` e `item_venda`; o campo
  opcional `produto.imagem_url`; o enum `venda.forma_pagamento`; endpoints de
  produtos, clientes e histórico de vendas.
- **Estoque:** tela protegida com busca, listagem de produtos, sinalização de
  estoque baixo, cadastro e edição, incluindo pré-visualização e persistência
  da foto por URL.
- **Vendas:** catálogo visual com fotos, preço e saldo; carrinho flutuante com
  ajuste de quantidades; identificação/cadastro de cliente; desconto
  demonstrativo de 14%; histórico em janela própria. O frontend também prepara a
  requisição de finalização e mantém o carrinho quando o Xano não confirma a
  venda.
- **Pendente:** uma operação de finalização atômica que grave venda e itens e
  desconte o estoque.

O detalhamento do contrato de dados está em
[`pharmacy-database`](specs/pharmacy-database/spec.md); os comportamentos
visuais estão em [`stock-sales-interface`](specs/stock-sales-interface/spec.md)
e em [`front-end.md`](front-end.md).

## Histórico da proposta original — limites

As referências de tabela entre venda, usuário, cliente e itens foram
configuradas e conferidas no Xano; os detalhes estão no relatório do projeto.
O seletor de forma de pagamento é demonstrativo; esta Change não integra
adquirentes ou gateways. Até a finalização transacional, o carrinho não
representa uma venda concluída.

## Histórico da proposta original — estado

As alterações de schema e endpoints no Xano estão registradas em
[`docs/relatorio_xano_droga_nonimo.md`](../../../../docs/relatorio_xano_droga_nonimo.md);
as telas correspondentes estão em [farmacia.py](../../../../farmacia/farmacia.py). O relatório confirma
a configuração de `imagem_url` nos endpoints, mas não relata uma chamada real
que valide sua persistência. O evento frontend chama `POST /venda/finalizar`,
mas o endpoint Xano `4119638` continua sem inputs, funções ou resposta e não
está publicado. A tela exige confirmação estruturada antes de limpar o
carrinho; a finalização real, as validações no Xano e as demais pendências
continuavam no [checklist](tasks.md). Este parágrafo é histórico; o estado
atual e as pendências reais estão no início deste documento.
