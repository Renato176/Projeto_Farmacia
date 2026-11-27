# Tarefas — rodada técnica concluída em 27/11/2026

Status: **concluída no escopo desta rodada**, conforme ajuste solicitado pelo
usuário. Os três critérios compostos sem comprovação integral foram retirados
deste checklist e registrados nas [pendências pós-rodada](../../../../docs/pendencias-pos-homologacao-2026-11-27.md)
(I01–I03). Os testes locais não equivalem ao aceite financeiro ponta a ponta.

- [x] Registrar as tabelas do Xano `cliente`, `produto`, `venda` e
      `item_venda` e seus campos conforme o relatório do projeto.
- [x] Registrar `produto.imagem_url` e sua configuração nos endpoints de
      criação e atualização de produto.
- [x] Registrar `venda.forma_pagamento` com as opções `dinheiro`, `pix`,
      `credito` e `debito`.
- [x] Registrar as rotas do Xano usadas para produtos, clientes e histórico.
- [x] Carregar produtos do Xano na tela autenticada de estoque.
- [x] Criar e editar produtos com nome, código de barras, preço, quantidade e
      `imagem_url`.
- [x] Validar campos obrigatórios, valores não negativos e URLs HTTP(S) da foto.
- [x] Recarregar o produto após salvar e sinalizar quando `imagem_url` não for
      persistida pelo Xano.
- [x] Carregar vendas, produtos e clientes para a tela de vendas.
- [x] Permitir busca no catálogo e controlar quantidades do carrinho sem
      ultrapassar o estoque carregado.
- [x] Cadastrar cliente com nome, CPF de 11 dígitos e telefone, evitando CPF
      duplicado na lista carregada.
- [x] Calcular e exibir desconto demonstrativo de 14% para cliente cadastrado.
- [x] Exibir histórico de vendas e formas de pagamento PIX e crédito pelo checkout Asaas Sandbox.
- [x] Registrar as mudanças visuais do estoque, do catálogo de vendas, do
      carrinho, do cadastro de clientes e do histórico.
- [x] Confirmar no schema Xano as referências `venda.usuario_id` → `user`,
      `venda.cliente_id` → `cliente`, `item_venda.venda_id` → `venda` e
      `item_venda.produto_id` → `produto`.
- [x] Integrar `POST /venda/checkout` e consulta autenticada de pagamento;
      limpar o carrinho apenas com estado pago e ID de venda persistida,
      preservá-lo em falhas e atualizar catálogo/histórico após confirmação.
- [x] Documentar a interface e os limites atuais da integração em
      `front-end.md` nesta change.
- [x] Publicar o fluxo autenticado de checkout com reserva de estoque e webhook
      para gravar venda e itens em transações no Xano, implementado na change
      [entrega Sandbox Asaas arquivada](../2026-11-16-asaas-checkout/proposal.md). O antigo endpoint `4119638` não é usado pelo frontend.
- [x] Confirmar com o usuário o funcionamento do pagamento e da Visão geral com vendas registradas em 15/11/2026.
- [x] Exibir receita de hoje, últimos sete dias e mês, estoque disponível e últimas dez vendas na Visão geral.
- [x] Padronizar altura e alinhamento dos botões Adicionar no catálogo.
- [x] Melhorar contraste dos campos de pesquisa, seleção de categoria e pagamento nas telas de gestão.
- [x] Simplificar o filtro para Categoria e remover os dois avisos solicitados pelo usuário da tela de vendas.
- [x] Manter o menu lateral visível durante a rolagem das telas de gestão e da Visão geral.
- [x] Configurar backend local na porta 8001 para evitar conflito com o VMA.HUB na porta 8000.
- [x] Corrigir cálculos em centavos e validação de preços inválidos;
      comparar 1.000 valores com a cotação JavaScript e validar handlers de
      estoque, cliente, carrinho, estado pendente/pago e recusa de estoque.
- [x] Comprovar persistência de imagem_url no Xano por POST, PATCH e PUT com
      leituras posteriores; remover produto fictício 25 e confirmar hashes
      comerciais preservados. Acesso temporário interno removido ao final.
- [x] Distinguir provas históricas de rollback em rascunho e concorrência
      entre operadores do critério remanescente de finalização publicada.
- [x] Atualizar documentação do checkout e transferir evidências visuais e
      ponta a ponta ainda incompletas para o registro pós-rodada.

## Evidências do encerramento

- [Imagens no Xano](../../../../docs/evidencias/agentes-checkout-2026-11-26/task-13-imagens.json):
  POST/PATCH/PUT persistidos, fixture excluída e hashes idênticos de 14 produtos,
  3 vendas, 3 itens e 44 pedidos. URLs fictícias testam persistência, não
  disponibilidade HTTP ou renderização de uma imagem real.
- [Integração local](../../../../docs/evidencias/agentes-checkout-2026-11-26/task-14-e2e.json)
  e [critérios visuais](../../../../docs/evidencias/agentes-checkout-2026-11-26/task-12-checkout-evidencias.json).
- [Pendências transferidas](../../../../docs/pendencias-pos-homologacao-2026-11-27.md): a parte remanescente de
  I02 e os critérios I01/I03 não foram convertidos em aprovação integral.
