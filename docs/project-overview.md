# Visão geral — DROGA-NONIMO

Arquivamento em 27/11/2026: as cinco changes concluídas estão no
[histórico OpenSpec](../openspec/changes/archive/), com contratos consolidados
nas [especificações](../openspec/specs/). O aceite financeiro integral continua
separado do encerramento técnico.

Atualização de 27/11/2026: rodada técnica Asaas e estoque/vendas encerrada
com escopo reduzido por solicitação do usuário. Correções de estornos
publicadas e persistência de imagens comprovada no Xano, com fixture removida
e hashes preservados. Os critérios financeiros/remotos sem aceite integral
foram transferidos para as [pendências pós-rodada](pendencias-pos-homologacao-2026-11-27.md).
O encerramento dos checklists não libera Produção; esta atualização prevalece
sobre os estados históricos abaixo.

Atualizado em 26/11/2026 por leitura do código, publicação no Xano e evidências de testes. Limites de validação estão descritos abaixo.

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
| Dashboard | Painel protegido com resumo remoto, atualização e preservação dos dados anteriores em falha; conciliação integral com o Xano ainda pendente |
| Estoque | Listagem, busca, categoria, criação/edição com imagem e classificação farmacêutica independente por tipo, conservação, lista e receita |
| Categorias | Hierarquia persistida, busca, criação, edição, ativação e exclusão com confirmação |
| Vendas | Catálogo, carrinho, cliente opcional, checkout Asaas Sandbox, consulta de status, recuperação de pedidos e histórico |
| Funcionários | Tela administrativa, busca, filtros, paginação, cadastro, edição e guardas publicadas; matriz HTTP parcialmente comprovada |
| Configurações | Minha conta, dados da loja, diagnóstico sanitizado e regras comerciais; nome configurado aplicado nos cabeçalhos |

Login aceito passa por `/splash` antes de abrir `/dashboard`. O token Xano fica no servidor; [sessions.py](../farmacia/sessions.py) mantém sessões com limite de 24 horas e cookie opaco HttpOnly/SameSite=Lax. “Lembrar de mim” controla a persistência do cookie. Restauração e guarda conferem identidade ativa; logout revoga a sessão. O armazenamento SQLite local atende somente sessões, não os dados de domínio da farmácia. Os [testes de navegador com backend fictício](evidencias/sessoes-2026-11-26/verificacao.json) comprovaram restauração, logout entre abas, recusa de inativo e reinício completo do processo com novo contexto de navegador. O atributo Secure foi verificado separadamente por teste ASGI HTTPS; não se trata de homologação financeira ou de toda a matriz Xano.

O carrinho e a cotação Xano usam **14% de desconto** para cliente com `esta_registrado=true`, sem subtotal mínimo. O usuário confirmou manter essa regra em 15/11/2026.

O fluxo de pagamento usa checkout hospedado para PIX/crédito e fatura Asaas para débito em **Sandbox**. Credenciais e eventos estão configurados; a homologação completa por método continua pendente. Débito exige cliente identificado e confirma o método efetivamente pago pelo evento. Consulte o [contrato Asaas](./integracao-asaas.md).

## Configuração

| Variável | URL padrão |
|---|---|
| `XANO_API_URL` | `https://x8ki-letl-twmt.n7.xano.io/api:t7Ptjfi3` |
| `XANO_PHARMACY_API_URL` | `https://x8ki-letl-twmt.n7.xano.io/api:M6el3Cg8` |

A primeira atende autenticação e recuperação; a segunda atende o domínio da farmácia. O cliente acrescenta as rotas e envia Bearer token quando informado. `XANO_API_BASE_URL` e o prefixo `/farmacia-final/` não são usados.

## Pendências e validação

O [relatório Xano de 08/11/2026](./relatorio_xano_droga_nonimo.md) é histórico. Em 26/11 o pacote de funcionários foi publicado e o bootstrap ativou somente o administrador indicado, ID 50. As três escritas legadas `POST /venda`, `/item_venda` e `/venda/finalizar` retornaram HTTP 410 sem alterações comerciais. A [matriz HTTP parcial](evidencias/medicamentos-acesso-2026-11-26.json) também confirmou 401 sem token, `/me` do administrador com 200 e recusa 403 de conta não aprovada em produtos e funcionários.

O frontend atual chama `POST /venda/checkout` e só limpa o carrinho após consulta com `status=paid` e ID de venda válido. A implementação Xano reserva estoque e processa eventos; os itens restantes de homologação permanecem nas [tarefas Asaas atuais](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md). O endpoint legado `POST /venda/finalizar` não é mais chamado pela tela.

Na rodada local de 26/11 passaram 89 testes Python, 61 JavaScript e a compilação Reflex. A [classificação de medicamentos](classificacao-medicamentos.md) foi publicada e comprovada por criação, leitura, PATCH, PUT e recusa de combinação inválida; produtos fictícios foram removidos e hashes de 3 vendas, 3 itens, 14 produtos e 44 pedidos foram preservados. Falta a revisão farmacêutica das apresentações reais; lotes, validade e acompanhamento de temperatura não estão implementados.

No histórico de homologação financeira, foram comprovados reserva sob concorrência, idempotência, proteção de PATCH/PUT/DELETE, cancelamento com liberação, rollback e recuperação após perda da resposta. A fatura de débito foi emitida e recuperada sem duplicação; isso não comprova pagamento concluído. Consulte a [homologação parcial de 15/11/2026](homologacao-asaas-2026-11-15.md). Pagamentos por método, recuperação financeira após encerramento completo, estornos, disputas e liberação de produção permanecem abertos. O teste de reinício da sessão de login não encerra o aceite de recuperação de pedidos financeiros.

Faltam ainda a matriz remota completa de funcionários (operador ativo, token antigo, cadastro público, recuperação de senha, último administrador e duplicidade/idempotência), aceite remoto de configurações (versão, persistência, autorização e concorrência) e validação integral de estoque, imagens, carrinho e indicadores com backend real. A aplicação do nome da loja e a legibilidade foram verificadas em navegador com backend fictício; esse teste não substitui o aceite remoto.

## Referências

- [Modelo de domínio](./domain-model.md)
- [Especificação do projeto](./especificacao_projeto_farmacia.md)
- [Catálogo de categorias](./catalogo-categorias.md)
- [OpenSpec](../openspec/specs/)
