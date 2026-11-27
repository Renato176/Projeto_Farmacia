# DROGA-NONIMO

Sistema web de gestão de farmácia, criado para reunir estoque, medicamentos, clientes e vendas em um só lugar.

O projeto busca facilitar a rotina da loja, oferecendo uma visão clara dos produtos disponíveis, dos atendimentos e das informações necessárias para acompanhar o negócio.

## Para que serve

- **Acompanhar a loja:** consultar indicadores de vendas, estoque e movimentações recentes no painel inicial.
- **Organizar o estoque:** cadastrar e editar produtos, adicionar imagens, pesquisar itens e organizar categorias.
- **Classificar medicamentos:** identificar genéricos, similares e medicamentos de referência, além de registrar conservação, listas de controle e tipos de receita.
- **Gerenciar clientes e vendas:** manter o cadastro de clientes, montar o carrinho e consultar o histórico de vendas.
- **Integrar pagamentos:** encaminhar o checkout para o Asaas e acompanhar o status dos pedidos.
- **Administrar a operação:** gerenciar funcionários, perfis de acesso, dados da loja e configurações da conta.

## Operador e administrador

O **operador** atua no atendimento e nas vendas. O **administrador** também gerencia o catálogo, os funcionários e os dados da loja.

| Permissão | Operador | Administrador |
|---|:---:|:---:|
| Consultar painel, estoque e categorias | Sim | Sim |
| Cadastrar clientes e realizar vendas | Sim | Sim |
| Consultar vendas e acompanhar pagamentos dos pedidos | Sim | Sim |
| Cadastrar, editar e excluir produtos e categorias | Não | Sim |
| Cadastrar, aprovar e inativar funcionários | Não | Sim |
| Alterar perfis de acesso | Não | Sim |
| Alterar dados da loja e consultar o diagnóstico das integrações | Não | Sim |
| Alterar o próprio nome | Sim | Sim |

Os dois perfis precisam estar com a conta **ativa** para acessar o sistema. Contas pendentes aguardam aprovação do administrador.

Estornos e administração financeira exigem **autorização financeira adicional**, mesmo para administradores. O sistema também impede a inativação ou o rebaixamento do último administrador ativo.

## Como o projeto é construído

A aplicação utiliza **Python e Reflex** na interface e na lógica do sistema, **Xano** para os serviços de dados e **Asaas** para a integração de pagamentos.

Atualmente, a integração com o Asaas utiliza o ambiente de testes **Sandbox**; a homologação financeira completa ainda está em andamento.

## Objetivo

Tornar a gestão da farmácia mais organizada e prática, centralizando as informações para apoiar o atendimento e o acompanhamento diário da loja.
