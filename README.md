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

## Guia do usuário

As imagens abaixo mostram a interface do sistema com **dados fictícios de demonstração**. Os nomes, valores e produtos servem apenas para explicar o uso das telas.

**Navegação rápida:** [Acesso](#1-acessar-o-sistema) · [Painel](#2-acompanhar-o-painel) · [Estoque](#3-consultar-e-organizar-o-estoque) · [Editar e excluir](#4-cadastrar-editar-ou-excluir-um-produto) · [Vendas](#5-realizar-uma-venda) · [Funcionários](#6-gerenciar-funcionários) · [Configurações](#7-ajustar-a-conta-e-os-dados-da-loja).

### 1. Acessar o sistema

1. Abra o endereço da aplicação fornecido pelo responsável pela loja.
2. Informe seu **e-mail** e sua **senha** e clique em **Entrar**.
3. Use **Lembrar de mim** se quiser manter o acesso entre visitas, respeitando o prazo da sessão.

Se ainda não tiver uma conta, use **Cadastre-se** e aguarde a aprovação do administrador. Para recuperar o acesso, clique em **Esqueci minha senha** e siga as instruções enviadas por e-mail.

![Tela de acesso com e-mail, senha, opção de lembrar o acesso e recuperação de senha.](docs/imagens/guia-usuario/01-login.png)

### 2. Acompanhar o painel

A tela **Visão Geral** reúne as vendas de hoje, dos últimos sete dias e do mês, além da quantidade de itens em estoque e das últimas vendas registradas.

- Use **Atualizar** para consultar os indicadores novamente.
- Clique em **Nova Venda** para iniciar um atendimento.
- Use o menu lateral para abrir **Gestão de Estoque**, **Vendas**, **Categorias**, **Funcionários** ou **Configurações**, conforme seu perfil de acesso.

![Painel Visão Geral com indicadores, últimas vendas e atalhos para as áreas do sistema.](docs/imagens/guia-usuario/02-painel.png)

### 3. Consultar e organizar o estoque

1. Abra **Gestão de Estoque**.
2. Pesquise pelo **nome** ou pelo **código de barras** do produto.
3. Se necessário, selecione uma categoria ou filtre por **tipo de medicamento**, **conservação**, **lista de controle** e **tipo de receita**.
4. Consulte a quantidade disponível e o preço na lista. Use **Limpar classificação** para remover os filtros farmacêuticos.

As classificações são independentes: um medicamento genérico também pode ser refrigerado ou controlado. Quando aparecer **Classificação a conferir**, o cadastro ainda precisa ser revisado pelo responsável com base na apresentação do produto.

![Gestão de Estoque com busca, filtros farmacêuticos, quantidades e ações de edição.](docs/imagens/guia-usuario/03-estoque.png)

### 4. Cadastrar, editar ou excluir um produto

Estas ações são destinadas ao **administrador**.

1. Clique em **Incluir produto** para cadastrar ou em **Editar** na linha de um item existente.
2. Preencha nome, código de barras, preço, quantidade e categoria. A URL da imagem é opcional.
3. Confira a classificação farmacêutica e acrescente observações quando necessário.
4. Clique em **Salvar produto** e aguarde a confirmação.

Para remover um item, abra **Editar → Excluir produto** e confira a confirmação antes de clicar em **Confirmar exclusão**. **Manter produto** cancela apenas a exclusão e permite continuar editando. A exclusão é definitiva e pode ser recusada quando houver reserva de pagamento vinculada ao produto.

![Formulário de edição de produto com dados de estoque, classificação farmacêutica e opção de exclusão.](docs/imagens/guia-usuario/04-editar-produto.png)

Em **Categorias**, o administrador também pode organizar os grupos do catálogo. Uma exclusão pode ser recusada se houver produtos ou subcategorias vinculados.

### 5. Realizar uma venda

1. Abra **Vendas** e localize os produtos no catálogo.
2. Clique em **Adicionar** nos itens desejados.
3. Abra **Ver carrinho** para conferir os produtos, ajustar quantidades e revisar o total.
4. Selecione um cliente cadastrado ou use a opção de cadastro de cliente. O sistema aplica **14% de desconto** aos clientes elegíveis cadastrados, sem valor mínimo.
5. Escolha a forma de pagamento e clique em **Gerar pagamento**. O débito por fatura Asaas exige cliente identificado.
6. Quando disponível, use **Abrir pagamento no Asaas**. Depois, clique em **Verificar pagamento** para consultar o resultado.

![Tela de Vendas com catálogo, pesquisa e botões para adicionar produtos ao carrinho.](docs/imagens/guia-usuario/05-vendas.png)

![Carrinho de vendas com itens, quantidades, seleção de cliente, totais e forma de pagamento.](docs/imagens/guia-usuario/06-carrinho.png)

Uma cobrança gerada **ainda não significa venda concluída**. Aguarde a confirmação do pagamento pelo sistema. Se a conexão falhar, consulte os pedidos existentes e use **Recuperar pagamento** ou **Tentar recuperar pagamentos**, conforme a tela, antes de gerar outra cobrança. Use **Histórico** para consultar as vendas registradas.

> Os pagamentos estão no **Sandbox do Asaas**, destinado a testes. A homologação financeira completa ainda está em andamento.

### 6. Gerenciar funcionários

Área exclusiva do **administrador**.

1. Abra **Funcionários** e use a busca por nome ou e-mail. Os filtros ajudam a localizar contas por perfil e estado.
2. Use **Cadastrar funcionário** para informar nome, e-mail e perfil. A nova conta inicia pendente.
3. Para liberar o acesso, abra **Editar**, altere o estado para **ativo** e confirme a alteração.
4. Para suspender o acesso, altere o estado para **inativo**. A conta mantém seu histórico.

A senha é definida pelo próprio funcionário pelo fluxo de recuperação. O sistema preserva pelo menos um administrador ativo.

![Área de Funcionários com busca, filtros de perfil e estado e lista da equipe.](docs/imagens/guia-usuario/07-funcionarios.png)

### 7. Ajustar a conta e os dados da loja

Em **Configurações → Minha conta**, cada usuário pode consultar seu perfil e atualizar o próprio nome.

O administrador também pode alterar o **nome de exibição**, o **telefone** e o **endereço da loja**, além de consultar o diagnóstico das integrações. Salve as alterações na seção correspondente e aguarde a confirmação. O diagnóstico informa a configuração das integrações; ele não confirma que um pagamento foi concluído.

Ao terminar o uso, clique em **Sair** para encerrar sua sessão, especialmente em computadores compartilhados.

![Configurações da conta e formulário dos dados da loja para o administrador.](docs/imagens/guia-usuario/08-configuracoes.png)

## Como o projeto é construído

A aplicação utiliza **Python e Reflex** na interface e na lógica do sistema, **Xano** para os serviços de dados e **Asaas** para a integração de pagamentos.

Atualmente, a integração com o Asaas utiliza o ambiente de testes **Sandbox**; a homologação financeira completa ainda está em andamento.

## Objetivo

Tornar a gestão da farmácia mais organizada e prática, centralizando as informações para apoiar o atendimento e o acompanhamento diário da loja.
