# Especificação do projeto — DROGA-NONIMO

Atualizada em 13/11/2026 para refletir o código e os recursos de checkout Sandbox criados no Xano. A homologação de pagamentos continua pendente.

## Arquitetura e dados

Frontend Python com Reflex 0.10.0; backend remoto Xano, acessado pelo servidor Reflex via httpx. OpenSpec mantém requisitos e histórico.

O domínio usa `cliente`, `produto`, `categoria`, `venda` e `item_venda`, além das tabelas preexistentes `user` e `event_log`. Produtos possuem imagem e categoria opcionais; categorias são hierárquicas. Os campos e referências estão no [modelo de domínio](./domain-model.md).

## Autenticação

O frontend chama `POST /auth/login` e `POST /auth/signup`. Após sucesso, mantém o token no estado privado do servidor e passa por `/splash` antes de abrir `/dashboard`.

A recuperação usa `GET /reset/request-reset-link`, `POST /reset/magic-link-login` e `POST /reset/update_password`. O destino local documentado é `http://localhost:3000/redefinir-senha`. Consulte a [especificação de autenticação](../openspec/specs/authentication/spec.md).

## Operação e limites

Estoque permite consultar, criar e editar produtos. Categorias permite gerenciar departamentos e subcategorias. Vendas reúne catálogo, carrinho, cliente opcional, cadastro de cliente, pagamento e histórico.

O carrinho e a cotação Xano usam 14% para cliente registrado, sem subtotal mínimo. O checkout hospedado Asaas foi integrado para PIX e cartão de crédito em Sandbox; credenciais, webhook e homologação ainda são necessários. Consulte a [integração Asaas](./integracao-asaas.md). Produção permanece bloqueada.

O dashboard usa indicadores estáticos. Funcionários e Configurações não possuem telas operacionais ou rotas registradas.

O [relatório Xano](./relatorio_xano_droga_nonimo.md), de 08/11/2026, registra o endpoint legado de finalização vazio. A tela agora usa os novos endpoints de checkout; nenhuma cobrança ou venda de teste foi criada durante esta integração. O cadastro de cliente continua com a pendência de publicação anterior.

## Referências e validação

- [Visão geral e configuração](./project-overview.md)
- [Mapa de arquivos, estados e rotas](./changes-map.md)
- [Categorias](./catalogo-categorias.md)
- [Tarefas de estoque e vendas](../openspec/changes/archive/2026-11-27-droga-nonimo-inventory-sales/tasks.md)

Publicação, atomicidade, persistência e testes ponta a ponta continuam pendentes. Nenhuma tarefa foi marcada como concluída nesta revisão documental.
