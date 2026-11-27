# Front-end: estoque e vendas

## Encerramento da rodada — 27/11/2026

Os checklists foram encerrados com escopo reduzido por solicitação do usuário.
O aceite visual integral da antiga task12 foi transferido para I01 nas
[pendências pós-rodada](../../../../docs/pendencias-pos-homologacao-2026-11-27.md).
Persistência de imagem agora tem comprovação remota por POST/PATCH/PUT, fixture
removida e hashes comerciais preservados. A revisão de 26/11 abaixo é histórica;
não representa o resultado dessa nova execução nem aprovação financeira integral.

## Estado atual revisado em 26/11/2026

O checkout atual segue a implementação da change
[asaas-checkout arquivada](../2026-11-16-asaas-checkout/proposal.md) e a
[continuação da homologação](../2026-11-27-asaas-checkout-homologacao/tasks.md). Usa
`POST /venda/checkout` e consulta autenticada: PIX/crédito pelo checkout
hospedado ou débito pela fatura Asaas. O Xano calcula a cotação, aplica 14%
para cliente elegível e reserva estoque. O desconto é uma regra confirmada,
não apenas demonstrativo; dinheiro não é um método desse fluxo de checkout.
A intenção débito só é homologada quando o provedor confirma `DEBIT_CARD`.

A tela deve preservar carrinho e chave durante pendência/falha e limpar o
carrinho somente após `paid` com ID de venda válido, atualizando catálogo e
histórico. Callback e abertura do link não confirmam pagamento. Falha de rede
requer consulta pela mesma chave/pedido antes de nova emissão; resposta incerta
não autoriza outra cobrança nem liberação manual da reserva.

A task12 permanece aberta: falta registrar sucesso e falha completos na
interface publicada, com captura antes/depois do carrinho, catálogo e histórico,
correlacionados a pedido, evento autêntico, venda, itens e estoque reais.
Os [testes de estado](../../../../tests/test_sales_state.py) usam fixtures e HTTP
simulado; a recarga de vendas é mockada. Eles não comprovam renderização,
persistência remota ou pagamento hospedado. Consulte os
[critérios e resultados da task12](../../../../docs/evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json)
e o [roteiro da próxima execução](../../../../docs/operacao-pagamentos.md#próxima-execução-de-sucesso-e-falha-do-checkout-publicado).

As evidências de [15/11](../../../../docs/homologacao-asaas-2026-11-15.md) e
[16/11](../../../../docs/homologacao-asaas-2026-11-16.md) comprovam venda por crédito
via API, recuperação em nova aba, expiração automática, concorrência entre
operadores e interrupção visual do transporte nos escopos descritos. Não
comprovam sucesso hospedado completo nem recuperação financeira após reinício
completo. O estado remoto atual não foi consultado nesta revisão.

Nesta rodada o login Asaas foi feito, mas o painel tem zero chaves PIX e
dispositivo não autorizado para gerenciá-las. Duas sondas foram recusadas pelo
usuário e não executadas; a função temporária de token foi removida, conforme
atualização do responsável. As dependências estão na
[operação de pagamentos](../../../../docs/operacao-pagamentos.md).

### Atualizações visuais registradas em 15/11/2026

A Visão geral consulta vendas registradas ao entrar e ao atualizar, com totais
de hoje, últimos sete dias e mês, estoque e dez vendas recentes. Nomes e
quantidades são obtidos dos checkouts pagos disponíveis na consulta recente;
quando indisponíveis, o total permanece visível sem inventar detalhes.

Os cards de produto têm botões Adicionar alinhados, os campos de gestão usam
contraste claro com texto escuro e o filtro exibe apenas Categoria. Os avisos
genéricos de ambiente Sandbox e falha ao atualizar pagamentos pendentes foram
retirados da tela a pedido do usuário; mensagens de uma operação de pagamento
específica continuam disponíveis. O menu lateral permanece visível durante
a rolagem, com rolagem interna quando necessário.

## Localização

- Gestão de Estoque: rota protegida `/estoque`.
- Vendas: rota protegida `/vendas`.
- Implementação Reflex: [`farmacia/farmacia.py`](../../../../farmacia/farmacia.py).
- Estado, validações e chamadas ao Xano: `LoginState`.
- Composição das telas: `stock_page()` e `sales_page()`.

## Gestão de Estoque

A tela carrega os produtos do Xano e oferece busca, filtros de categoria,
indicação de estoque baixo e formulário de criação e edição. O formulário
inclui nome, código de barras, preço, quantidade, categoria opcional e URL da
imagem, com pré-visualização quando a URL é válida.

Nome e código são obrigatórios; preço e quantidade devem ser valores não
negativos. A URL informada deve usar `http` ou `https` e conter um host. Ao
salvar, a aplicação envia os campos para `POST /produto` ou
`PATCH /produto/{produto_id}`, recarrega o produto e compara a URL retornada
com a informada. Se a imagem não tiver sido persistida, a tela apresenta um
erro em vez de sinalizar sucesso.

## Catálogo, carrinho e clientes

A tela de Vendas carrega produtos, clientes e histórico do Xano e apresenta os
produtos em cartões com imagem, preço e estoque. A busca e os filtros ajudam a
localizar itens. O funcionário pode adicionar produtos disponíveis, ajustar ou
remover quantidades e abrir o carrinho pelo resumo flutuante. A quantidade no
carrinho não pode exceder o saldo carregado.

O carrinho permite continuar sem cliente ou selecionar um cliente cadastrado.
Também oferece um formulário de cadastro com nome, CPF de 11 dígitos e
telefone; a aplicação rejeita campos obrigatórios vazios e CPF duplicado na
lista carregada. O cadastro usa `POST /cliente`, mas esse endpoint consta no
relatório do Xano como draft não publicado.

Para clientes com `esta_registrado = true`, a interface apresenta 14% de
desconto e o Xano calcula o valor confiável. No contrato anterior, preservado
como histórico, o desconto era descrito como “demonstrativo” e as opções
dinheiro, PIX, crédito e débito eram apenas registros “sem integração com
gateway”. Essa descrição foi substituída pela integração Sandbox acima.

## Registro histórico — finalização anterior ao Asaas

Esta seção e os limites seguintes preservam o contrato anterior à integração,
não são instruções atuais. O frontend atual usa o checkout descrito no início.

O histórico fica disponível na tela de Vendas e é carregado por `GET /venda`.
O evento de finalização envia `itens` com `produto_id` e `quantidade`,
`cliente_id` opcional e `forma_pagamento` para `POST /venda/finalizar`. O
frontend não envia preço nem total como fonte confiável.

O carrinho só é limpo quando a resposta contém `success: true` e um `venda.id`
inteiro positivo; após essa confirmação, o frontend atualiza catálogo e
histórico. Erros HTTP, de rede, resposta incompleta ou inválida mantêm o
carrinho e apresentam uma mensagem. Em caso de falha de rede, a interface
orienta conferir o histórico antes de tentar novamente, pois não é possível
determinar pelo cliente se uma operação remota chegou a ser processada.

## Registro histórico — limites e validação do contrato anterior

O endpoint Xano `POST /venda/finalizar` (`4119638`) está autenticado, mas
permanece sem inputs, funções ou resposta configurados e não foi publicado.
Assim, o fluxo frontend está preparado, mas não conclui uma venda real nem
baixa estoque no ambiente live. Também não foram executados testes ponta a
ponta nem testes de persistência de `imagem_url`, rollback ou concorrência no
Xano.

O módulo Reflex foi validado com `python -m compileall -q farmacia/farmacia.py`,
e as alterações passaram por `git diff --check`. Essas verificações não
substituem a validação do endpoint e dos fluxos com dados de teste no Xano.
