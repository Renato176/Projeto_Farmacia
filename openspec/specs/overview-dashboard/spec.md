# overview-dashboard Specification

## Purpose
Definir indicadores de vendas e estoque persistidos, atualização autenticada, acessos à gestão e apresentação de erros sem perder o último resumo válido.

## Requirements

### Requirement: Consultar indicadores persistidos

A Visão Geral MUST consultar vendas e produtos no Xano com autenticação e
MUST consultar os pedidos paginados uma única vez por atualização. MUST
apresentar totais do dia, dos últimos sete dias incluindo hoje e do mês,
unidades disponíveis e quantidade de produtos. Os totais MUST considerar
vendas persistidas sem duplicar IDs, usando moeda decimal e fuso UTC−3.

#### Scenario: Venda de data anterior

- **WHEN** uma venda ocorreu antes de hoje, mas dentro dos últimos sete dias
- **THEN** seu valor compõe o indicador semanal e não o indicador de hoje

### Requirement: Apresentar últimas vendas e método efetivo

O dashboard MUST apresentar até dez últimas vendas com valor, data e método
registrado na venda. MUST associar produtos pelo vínculo a um pedido pago
acessível e apresentar texto alternativo quando os detalhes não existirem.

#### Scenario: Fatura quitada por método diferente da intenção

- **WHEN** o pedido foi iniciado como débito e a venda registra crédito
- **THEN** a Visão Geral apresenta Crédito como método efetivo

### Requirement: Atualizar sem mascarar falhas

A interface MUST oferecer atualização manual com carregamento e horário da
última carga de totais bem-sucedida. MUST preservar o resumo anterior em
falhas e distinguir carregamento, erro, resultado vazio e detalhes parciais.
Antes da primeira carga válida, MUST evitar indicadores zerados presumidos.

#### Scenario: Falha na consulta dos pedidos

- **WHEN** vendas e produtos são carregados, mas a consulta de pedidos falha
- **THEN** os totais são exibidos com aviso de detalhes indisponíveis

#### Scenario: Falha ao atualizar vendas ou produtos

- **WHEN** uma atualização falha após um carregamento válido
- **THEN** o resumo e o horário anteriores são preservados com mensagem de erro

### Requirement: Oferecer acessos rápidos funcionais

Os acessos rápidos MUST navegar para vendas, estoque e categorias usando
rotas existentes, sem apresentar controles de operações não implementadas.

#### Scenario: Abrir gestão de estoque

- **WHEN** o usuário aciona o acesso Estoque
- **THEN** a interface navega para `/estoque`
