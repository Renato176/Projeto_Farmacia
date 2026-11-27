# Mapa de implementação e changes

Em 27/11/2026, as cinco changes concluídas foram arquivadas no
[histórico OpenSpec](../openspec/changes/archive/), com especificações
consolidadas em [specs](../openspec/specs/). Não há changes ativas nesta entrega.

Em 27/11/2026, a rodada técnica Asaas e estoque/vendas foi encerrada com
escopo reduzido por solicitação do usuário. Correções de estornos publicadas,
imagens persistidas e limpeza comprovada no Xano. Os critérios sem aceite
integral foram retirados dos checklists ativos e preservados nas
[pendências pós-rodada](pendencias-pos-homologacao-2026-11-27.md); Produção
continua sem liberação. Esta atualização prevalece sobre os estados abaixo.

Atualizado em 26/11/2026. O restante do documento conserva decisões anteriores;
as atualizações abaixo prevalecem sobre os status históricos.

- Funcionários e Configurações já têm rotas, componentes, estados e contratos
  publicados. A matriz completa de autorização e concorrência continua aberta.
- Classificação farmacêutica publicada e validada no Xano: criação, PATCH,
  PUT, leitura e rejeição de combinação inválida. Produtos fictícios removidos
  e hashes comerciais preservados. Ver [classificação](classificacao-medicamentos.md).
- Nome da loja preservado na identidade sanitizada e exibido nos cabeçalhos,
  com fallback da marca e quebra de nomes longos no celular.
- Sessão de navegador implementada em [sessions.py](../farmacia/sessions.py):
  credencial somente no servidor, cookie HttpOnly, ticket de uso único, prazo
  máximo de 24 horas, restauração por identidade ativa e revogação no logout.
- Checkout ainda é Sandbox; homologação por método, estornos e disputas seguem
  nas [pendências pós-rodada](pendencias-pos-homologacao-2026-11-27.md).

## Arquivos

| Arquivo | Responsabilidade |
|---|---|
| [farmacia.py](../farmacia/farmacia.py) | Estados, validações, eventos, componentes e registro de rotas |
| [xano.py](../farmacia/xano.py) | Cliente HTTP assíncrono, URLs e leitura das respostas |
| [asaas.py](../farmacia/asaas.py) | Adaptador Asaas alternativo, não chamado pelo fluxo principal |
| [payments.py](../farmacia/payments.py) | Cliente autenticado e validação dos contratos de checkout Xano |
| [xano/](../xano/) | Fontes dos novos endpoints, tabelas e regras de pagamento |
| [rxconfig.py](../rxconfig.py) | Configuração Reflex e plugins |
| [requirements.txt](../requirements.txt) | Reflex 0.10.0 |
| [assets/](../assets/) | Logo e favicon |

Estoque e autenticação visual ainda compartilham o módulo principal. Resumos,
administração e sessões já possuem módulos de suporte próprios.

## Rotas registradas

| Rota | Componente | Carregamento |
|---|---|---|
| `/` | `login_page` | `LoginState.clear_login_message` |
| `/register` | `register_page` | `LoginState.clear_register_message` |
| `/recuperar-senha` | `forgot_password_page` | `ForgotPasswordState.clear_message` |
| `/redefinir-senha` | `reset_password_page` | `ResetPasswordState.prepare_reset` |
| `/splash` | `splash_page` | `SplashState.go_dashboard` |
| `/dashboard` | `dashboard_page` | `LoginState.require_login` |
| `/estoque` | `stock_page` | `LoginState.load_stock` |
| `/categorias` | `categories_page` | `LoginState.require_login`, `load_categories`, `clear_category_search` |
| `/vendas` | `sales_page` | `LoginState.load_sales` |

Estoque e vendas revalidam a identidade no carregamento. Login aceito passa
por splash; cadastro público permanece pendente de aprovação. `/funcionarios`
e `/configuracoes` são rotas operacionais, com permissões específicas. Não há
rotas `/login` ou `/cadastro`.

## Estados e eventos

Todos estão em [farmacia.py](../farmacia/farmacia.py).

| Estado | Eventos principais |
|---|---|
| `LoginState`: autenticação | `handle_login`, `handle_register`, `require_login`, `logout` |
| `LoginState`: categorias | `load_categories`, `save_category`, `delete_category`, busca e formulários |
| `LoginState`: estoque | `load_stock`, `save_product`, busca, filtros e formulário de criação/edição |
| `LoginState`: vendas | `load_sales`, `add_to_cart`, `change_cart_quantity`, `clear_cart`, `save_customer`, `finalize_sale`, `check_payment`, `resume_checkout` |
| `SplashState` | `go_dashboard` |
| `ForgotPasswordState` | `handle_recover` |
| `ResetPasswordState` | `prepare_reset`, `handle_reset` |

Componentes compartilhados incluem `auth_page_shell`, `management_page_shell`, `management_sidebar` e controles de formulário. O dashboard tem composição própria e indicadores persistidos, carregados por `load_dashboard` e `farmacia/overview.py`.

## Cliente e integrações

[xano.py](../farmacia/xano.py) oferece `request`, `response_data`, `response_message`, `auth_token` e `response_records`.

| Grupo | Rotas usadas |
|---|---|
| Authentication | `POST /auth/login`, `POST /auth/signup`, `GET /reset/request-reset-link`, `POST /reset/magic-link-login`, `POST /reset/update_password` |
| Farmacia | `GET/POST /categoria`, `PATCH/DELETE /categoria/{id}` |
| Farmacia | `GET/POST /produto`, `GET/PATCH /produto/{id}` |
| Farmacia | `GET/POST /cliente`, `GET /venda`, `GET/POST /venda/checkout` |

O Asaas envia eventos a `POST /webhooks/asaas` no Xano, autenticado por segredo próprio. `POST /venda/finalizar` é legado e não é mais chamado pela interface. Os IDs, configuração e limites estão no [contrato Asaas](./integracao-asaas.md).

A chamada no frontend não comprova homologação. O [relatório Xano](./relatorio_xano_droga_nonimo.md) mantém o histórico e a atualização de checkout; o [contrato Asaas](./integracao-asaas.md) registra os novos recursos e testes realizados no workspace conectado.

## Entregas OpenSpec

A entrega de estoque/vendas está em [droga-nonimo-inventory-sales/](../openspec/changes/archive/2026-11-27-droga-nonimo-inventory-sales), com [tarefas](../openspec/changes/archive/2026-11-27-droga-nonimo-inventory-sales/tasks.md), especificações e documentação da interface. A preparação da integração de pagamento está em [asaas-checkout/](../openspec/changes/archive/2026-11-16-asaas-checkout/); o [contrato Asaas](./integracao-asaas.md) distingue o adaptador local das etapas remotas ainda pendentes.

O histórico fica em [archive/](../openspec/changes/archive/), incluindo banco, autenticação, categorias e atalhos. Especificações consolidadas ficam em [specs/](../openspec/specs/).

Descrições históricas de categorias locais e atalhos textuais correspondem a etapas anteriores. Atualmente há categorias persistidas e vínculo opcional aos produtos: veja [catalogo-categorias.md](./catalogo-categorias.md).

## Pendências

- Publicar e validar cadastro de cliente conforme a pendência anterior.
- Configurar credenciais e webhook Asaas; homologar o checkout Sandbox, reserva, rollback e concorrência.
- Validar persistência de imagens e fluxos ponta a ponta.
- Confirmar a regra definitiva de desconto antes de Produção; carrinho e cotação atual usam 14% sem mínimo.
- Validar visualmente o dashboard autenticado e comparar indicadores com o Xano; implementação e testes locais estão concluídos na [change overview-dashboard](../openspec/changes/archive/2026-11-27-overview-dashboard/tasks.md).

Novas entregas devem manter este mapa coerente com arquivos e rotas existentes e distinguir implementação local, evidência remota e validação pendente.

A continuação da homologação está na [mudança Asaas ativa](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md), com [evidências de 16/11](homologacao-asaas-2026-11-16.md). O arquivo anterior preserva a entrega parcial; arquivamento não significa liberação de Produção.

A [Visão Geral funcional](../openspec/changes/archive/2026-11-27-overview-dashboard/proposal.md) tem [tarefas marcadas](../openspec/changes/archive/2026-11-27-overview-dashboard/tasks.md), decisões e especificação próprias. A validação visual autenticada permanece pendente e não encerra a homologação Asaas.

## Propostas de Funcionários e Configurações — 22/11/2026

A exploração do código confirmou que os dois módulos permanecem sem rotas
operacionais. As changes abaixo documentam o desenvolvimento futuro; somente
exploração e documentação estão marcadas como concluídas.

| Change | Escopo proposto | Dependências |
|---|---|---|
| [employee-management](../openspec/changes/archive/2026-11-27-employee-management/proposal.md) | Funcionários, perfis, aprovação, inativação e auditoria | Revisão do schema Xano e migração controlada de usuários |
| [application-settings](../openspec/changes/archive/2026-11-27-application-settings/proposal.md) | Minha conta, dados da loja e diagnóstico sanitizado | Guarda de autorização de employee-management |

Cada change inclui `design.md`, `front-end.md`, cenários de especificação e
`tasks.md`. Administração financeira continua sujeita à autorização própria;
as propostas não liberam Produção nem alteram o desconto de 14%.
