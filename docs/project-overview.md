# Visão geral — DROGA-NONIMO

Atualizado em 13/11/2026 por leitura do código local. O Xano remoto não foi consultado nesta revisão.

## Arquitetura

Sistema web de gestão de farmácia com Python e Reflex 0.10.0. O servidor Reflex acessa o Xano por httpx. Não há banco local de domínio implementado.

- [rxconfig.py](../rxconfig.py): configuração e plugins.
- [farmacia.py](../farmacia/farmacia.py): telas, estados, validações e eventos.
- [xano.py](../farmacia/xano.py): cliente HTTP e tratamento das respostas.
- [Mapa de implementação](./changes-map.md): rotas e responsabilidades.

## Funcionalidades atuais

| Módulo | Implementação e limites |
|---|---|
| Autenticação | Login, cadastro público, logout, recuperação e redefinição de senha |
| Dashboard | Painel protegido com indicadores estáticos, sem métricas remotas |
| Estoque | Listagem, busca, filtro por categoria, criação e edição com imagem |
| Categorias | Hierarquia persistida, busca, criação, edição, ativação e exclusão com confirmação |
| Vendas | Catálogo, carrinho, cliente opcional, formulário de cadastro, pagamento e histórico |
| Funcionários e configurações | Rótulos de navegação; sem rotas ou telas operacionais |

Login e cadastro aceitos passam por `/splash` antes de abrir `/dashboard`. O token fica em `LoginState._auth_token`, no estado privado do servidor Reflex. A guarda verifica sua presença; não há consulta remota de validade, cookie ou expiração local de 24 horas implementados.

O carrinho demonstra **14% de desconto** quando o cliente selecionado tem `esta_registrado=true`, sem subtotal mínimo. A descrição antiga de 15% acima de R$ 100 não corresponde ao código atual. A regra definitiva no backend permanece pendente.

Não há gateway de pagamento integrado. Dinheiro, PIX, crédito e débito são opções para registro.

## Configuração

| Variável | URL padrão |
|---|---|
| `XANO_API_URL` | `https://x8ki-letl-twmt.n7.xano.io/api:t7Ptjfi3` |
| `XANO_PHARMACY_API_URL` | `https://x8ki-letl-twmt.n7.xano.io/api:M6el3Cg8` |

A primeira atende autenticação e recuperação; a segunda atende o domínio da farmácia. O cliente acrescenta as rotas e envia Bearer token quando informado. `XANO_API_BASE_URL` e o prefixo `/farmacia-final/` não são usados.

## Pendências e validação

O [relatório Xano](./relatorio_xano_droga_nonimo.md), atualizado em 08/11/2026, registra `POST /cliente` em draft e `POST /venda/finalizar` como draft vazio não publicado. Esse estado remoto não foi revalidado nesta revisão.

O frontend só limpa o carrinho após `success: true` e `venda.id` inteiro positivo. Checkout atômico, baixa de estoque, rollback, concorrência e testes ponta a ponta continuam pendentes nas [tarefas de estoque e vendas](../openspec/changes/droga-nonimo-inventory-sales/tasks.md).

Não foram encontrados testes automatizados nos arquivos inspecionados. Esta revisão não executou a aplicação nem alterou dados remotos.

## Referências

- [Modelo de domínio](./domain-model.md)
- [Especificação do projeto](./especificacao_projeto_farmacia.md)
- [Catálogo de categorias](./catalogo-categorias.md)
- [OpenSpec](../openspec/specs/)
