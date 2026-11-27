# pharmacy-database Specification

## Purpose
Definir as tabelas e relações de clientes, produtos, vendas e itens no Xano, preservando autenticação, registros de eventos e integridade dos dados existentes.

## Requirements

### Requirement: Store pharmacy records in Xano

The DROGA-NONIMO backend MUST store pharmacy data in the project's Xano workspace. It MUST provide `cliente`, `produto`, `venda`, and `item_venda` tables with the fields documented in the project specification and the implementation report. Each table MUST use an Xano-generated integer `id` primary key.

#### Scenario: Pharmacy tables are available

- **WHEN** a developer opens the Xano database for workspace `169234-0`
- **THEN** the `cliente`, `produto`, `venda`, and `item_venda` tables are available
- **AND** each table has its documented domain fields and generated `id`

### Requirement: Preserve Xano's existing authentication and event tables

The pharmacy schema MUST reuse the existing Xano `user` table for user records and the existing `event_log` table for event records. Creating pharmacy tables MUST NOT delete or replace either table or its existing records.

#### Scenario: Pharmacy schema is added to an initialized workspace

- **GIVEN** the workspace already contains `user` and `event_log`
- **WHEN** the pharmacy database tables are created
- **THEN** both existing tables and their records remain intact
- **AND** no duplicate `usuario` or `registro_de_evento` table is created

### Requirement: Enforce relationships with Xano table references

The relationship fields MUST be configured as Xano Table Reference fields, not plain integer fields:

- `venda.usuario_id` references `user`
- `venda.cliente_id` references `cliente`
- `item_venda.venda_id` references `venda`
- `item_venda.produto_id` references `produto`

#### Scenario: Relationship fields are configured

- **WHEN** the pharmacy database schema is ready for use
- **THEN** each relationship field is a Table Reference to its specified table
- **AND** Xano identifies the related records through the configured reference fields

### Requirement: Provide fictitious products for initial UI testing

The initial Xano catalog MAY contain three generated, fictitious products for UI testing. Test data MUST NOT contain real customer, personal, or health information.

#### Scenario: Initial product catalog is tested

- **WHEN** the initial test data is generated
- **THEN** three fictitious records are available in `produto`
- **AND** no real customer records are added as part of this setup

### Requirement: Manter o schema de farmácia no Xano

O banco Xano da aplicação MUST manter as tabelas `cliente`, `produto`, `venda`
e `item_venda` com os campos usados pelas APIs e telas de estoque e vendas.
`produto` MUST incluir `imagem_url` como campo opcional para a URL da foto.
`venda` MUST incluir `forma_pagamento` com os valores `dinheiro`, `pix`,
`credito` e `debito`.

#### Scenario: Estrutura do catálogo

- **WHEN** a API lista, cria ou atualiza um produto
- **THEN** os campos usados pelo frontend incluem `nome`, `codigo_barras`,
  `preco`, `estoque_quantidade` e `imagem_url`
- **AND** `imagem_url` pode estar vazia para produtos sem foto

#### Scenario: Estrutura de cliente

- **WHEN** a API cadastra um cliente para uso no carrinho
- **THEN** o registro contém `nome`, `cpf`, `telefone` e `esta_registrado`

#### Scenario: Estrutura de venda e itens

- **WHEN** as APIs consultam ou registram vendas
- **THEN** a venda usa `usuario_id`, `cliente_id`, `valor_total`,
  `desconto_aplicado`, `forma_pagamento` e os campos de data existentes
- **AND** cada item usa `venda_id`, `produto_id`, `quantidade` e
  `preco_unitario`

### Requirement: Expor operações autenticadas de estoque e vendas

As operações de farmácia usadas pelo frontend MUST exigir autenticação e
manter os contratos existentes: `GET /produto`, `POST /produto`,
`GET /produto/{id}`, `PUT /produto/{id}` e `DELETE /produto/{id}`;
`GET /cliente` e `POST /cliente`; e `GET /venda`. Os endpoints de cadastro e
edição de produto MUST aceitar e persistir `imagem_url` quando fornecida.

#### Scenario: Criar ou atualizar produto com foto

- **GIVEN** que o cliente envia `imagem_url` junto aos dados válidos do produto
- **WHEN** `POST /produto` ou `PUT /produto/{produto_id}` conclui a gravação
- **THEN** o registro mantém a URL e a resposta/listagem permite recuperá-la

#### Scenario: Operação sem autenticação

- **WHEN** uma solicitação não autenticada acessa uma operação privada da
  farmácia
- **THEN** o Xano recusa a solicitação sem alterar os registros

### Requirement: Preservar e verificar relacionamentos de banco

Os campos que associam vendas e itens às suas entidades MUST ser referências
de tabela no schema do Xano: `venda.usuario_id` para `user`,
`venda.cliente_id` para `cliente`, `item_venda.venda_id` para `venda` e
`item_venda.produto_id` para `produto`. A documentação MUST refletir os
destinos confirmados no workspace.

#### Scenario: Relacionamentos confirmados

- **WHEN** o schema da aplicação é consultado no Xano
- **THEN** `venda.usuario_id` referencia `user`, `venda.cliente_id` referencia
  `cliente`, `item_venda.venda_id` referencia `venda` e
  `item_venda.produto_id` referencia `produto`
