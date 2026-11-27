# Visão Geral funcional

## Why

A Visão Geral precisa mostrar vendas e estoque persistidos, sem consultas
duplicadas nem controles que aparentam funcionar sem executar uma ação.
Falhas de atualização não podem ser confundidas com ausência de vendas.

## What Changes

- Carregar vendas e produtos diretamente do Xano e consultar os pedidos uma vez.
- Exibir totais de hoje, últimos sete dias e mês, unidades disponíveis e últimas vendas.
- Mostrar produtos vendidos quando houver pedido pago associado, valor, data e método efetivo da venda.
- Exibir carregamento, atualização manual, horário da consulta e falhas explícitas.
- Preservar o último resumo válido quando uma atualização falhar.
- Substituir modificações sem ação por links para vendas, estoque e categorias.

## Capabilities

### New Capabilities

- `overview-dashboard`: indicadores, últimas vendas e navegação da Visão Geral.

## Impact

Estado e componentes Reflex em `farmacia/farmacia.py`, resumo e cliente em
`farmacia/overview.py` e testes em `tests/test_overview.py`. Reutiliza os
contratos publicados do Xano, sem alterar pagamentos, estoque ou credenciais.
Não implementa promoções, expediente, avisos nem suspensão da loja. Não libera
Produção nem encerra a homologação financeira da change `asaas-checkout-homologacao`.
