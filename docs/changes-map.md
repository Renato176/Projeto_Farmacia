# Mapa de implementação e changes

Atualizado em 13/11/2026 por leitura do código local. Documentos arquivados preservam as etapas anteriores.

## Arquivos

| Arquivo | Responsabilidade |
|---|---|
| [farmacia.py](../farmacia/farmacia.py) | Estados, validações, eventos, componentes e registro de rotas |
| [xano.py](../farmacia/xano.py) | Cliente HTTP assíncrono, URLs e leitura das respostas |
| [rxconfig.py](../rxconfig.py) | Configuração Reflex e plugins |
| [requirements.txt](../requirements.txt) | Reflex 0.10.0 |
| [assets/](../assets/) | Logo e favicon |

Não existem módulos separados de autenticação, estoque ou dashboard na estrutura atual.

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

Estoque e vendas verificam o token no carregamento. Login e cadastro aceitos passam por splash antes do dashboard. Funcionários e Configurações são rótulos sem rotas registradas. Não há rotas `/login` ou `/cadastro`.

## Estados e eventos

Todos estão em [farmacia.py](../farmacia/farmacia.py).

| Estado | Eventos principais |
|---|---|
| `LoginState`: autenticação | `handle_login`, `handle_register`, `require_login`, `logout` |
| `LoginState`: categorias | `load_categories`, `save_category`, `delete_category`, busca e formulários |
| `LoginState`: estoque | `load_stock`, `save_product`, busca, filtros e formulário de criação/edição |
| `LoginState`: vendas | `load_sales`, `add_to_cart`, `change_cart_quantity`, `clear_cart`, `save_customer`, `finalize_sale` |
| `SplashState` | `go_dashboard` |
| `ForgotPasswordState` | `handle_recover` |
| `ResetPasswordState` | `prepare_reset`, `handle_reset` |

Componentes compartilhados incluem `auth_page_shell`, `management_page_shell`, `management_sidebar` e controles de formulário. O dashboard tem composição própria e indicadores estáticos.

## Cliente e integrações

[xano.py](../farmacia/xano.py) oferece `request`, `response_data`, `response_message`, `auth_token` e `response_records`.

| Grupo | Rotas usadas |
|---|---|
| Authentication | `POST /auth/login`, `POST /auth/signup`, `GET /reset/request-reset-link`, `POST /reset/magic-link-login`, `POST /reset/update_password` |
| Farmacia | `GET/POST /categoria`, `PATCH/DELETE /categoria/{id}` |
| Farmacia | `GET/POST /produto`, `GET/PATCH /produto/{id}` |
| Farmacia | `GET/POST /cliente`, `GET /venda`, `POST /venda/finalizar` |

A chamada no frontend não comprova disponibilidade remota. O [relatório Xano](./relatorio_xano_droga_nonimo.md) registra verificações de 08/11/2026, sem nova consulta remota nesta revisão.

## Entregas OpenSpec

A entrega ativa está em [droga-nonimo-inventory-sales/](../openspec/changes/droga-nonimo-inventory-sales/), com [tarefas](../openspec/changes/droga-nonimo-inventory-sales/tasks.md), especificações e documentação da interface.

O histórico fica em [archive/](../openspec/changes/archive/), incluindo banco, autenticação, categorias e atalhos. Especificações consolidadas ficam em [specs/](../openspec/specs/).

Descrições históricas de categorias locais e atalhos textuais correspondem a etapas anteriores. Atualmente há categorias persistidas e vínculo opcional aos produtos: veja [catalogo-categorias.md](./catalogo-categorias.md).

## Pendências

- Publicar e validar cadastro de cliente e checkout conforme o último relatório remoto.
- Implementar e testar checkout atômico, baixa de estoque, rollback e concorrência.
- Validar persistência de imagens e fluxos ponta a ponta.
- Definir a regra definitiva de desconto no backend; o carrinho demonstra 14% sem mínimo.
- Integrar métricas reais ao dashboard.

Novas entregas devem manter este mapa coerente com arquivos e rotas existentes e distinguir implementação local, evidência remota e validação pendente.
