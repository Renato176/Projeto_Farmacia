## Exploration — 22/11/2026

Leitura de código, contratos locais e documentação; não houve nova inspeção
do schema remoto nesta rodada.

| Evidência | Situação encontrada |
|---|---|
| `farmacia/farmacia.py`: `management_sidebar`, `dashboard_page` | Funcionários sem link operacional |
| Registro `app.add_page` | Não existe `/funcionarios` |
| `LoginState.handle_register`, `handle_login`, `require_login` | Token permite seguir para o painel; guarda verifica presença local |
| `docs/domain-model.md` e especificação de banco | Credenciais em `user`; vendas referenciam o usuário; `event_log` já existe |
| `xano/api/payments_admin_get.xs` | Administração financeira usa lista `PAYMENTS_ADMIN_USER_IDS` |
| Change `asaas-checkout-homologacao` | Restrição do provisionamento de operadores é pendência de Produção |

## Goals and scope

Administrar quem pode operar o sistema, sem apagar o histórico de vendas.
Usar a estrutura de navegação e os formulários Reflex existentes. Os nomes
de campos e endpoints abaixo são contratos propostos, ainda não publicados.

## Data model

Acrescentar a `user` os campos `perfil` (`administrador` ou `operador`),
`status_funcionario` (`pendente`, `ativo`, `inativo`), `versao` inteira e
`atualizado_em`. Aproveitar `name`, `email` e timestamps existentes após
confirmar o schema. Não expor senha, hash, token ou campos de recuperação.
Novos cadastros públicos recebem estado pendente e perfil operador no servidor;
campos de privilégio enviados pelo cliente são recusados.

E-mail deve ser normalizado e único no backend. A primeira versão não altera
e-mail de contas existentes; exibe o endereço como identificação. Inativação
substitui exclusão física. As referências de vendas e auditoria são preservadas.

## Proposed access matrix

| Operação | Operador ativo | Administrador ativo |
|---|---|---|
| Dashboard e vendas | Sim, respeitando o escopo de cada endpoint | Sim |
| Consultar estoque e categorias | Sim | Sim |
| Alterar estoque e categorias | Não | Sim |
| Listar e administrar funcionários | Não | Sim |
| Alterar dados gerais da loja | Não | Sim |
| Consultar o próprio perfil | Sim | Sim |
| Operações financeiras administrativas | Não | Somente se também autorizado em `PAYMENTS_ADMIN_USER_IDS` |

Essa matriz é a proposta para implementação, não uma descrição de permissões
já aplicadas. Não inferir administrador financeiro a partir do novo perfil.
Contas pendentes/inativas podem acessar apenas os fluxos de conta expressamente
permitidos; não operam estoque, vendas, clientes, categorias ou dashboard.

## Backend contracts

Grupo Farmacia, todas as rotas autenticadas e com projeção explícita de campos:

| Método e rota propostos | Contrato |
|---|---|
| `GET /me` | ID, nome, e-mail, perfil, estado e versão do usuário autenticado |
| `GET /admin/funcionarios` | `page`, `q`, `perfil`, `status`; páginas de 20; `items`, `page`, `next_page`, `total` |
| `POST /admin/funcionarios` | Nome, e-mail, perfil, chave idempotente; cria acesso pendente |
| `PATCH /admin/funcionarios/{id}` | Nome, perfil, estado e `versao` esperada; não aceita senha ou e-mail |

Busca e filtros devem ocorrer no servidor, com ordenação estável por nome e ID,
limites de tamanho e combinação com paginação. Duplicidade retorna 409;
versão obsoleta retorna 409 sem sobrescrever. Respostas de escrita retornam
somente o registro sanitizado e a nova versão. Recusar campos desconhecidos.

Reutilizar a recuperação de senha para o usuário definir sua própria senha;
verificar primeiro se o fluxo atual suporta provisionamento pendente. Não
enviar senhas por e-mail nem dar acesso operacional pela redefinição. Falhas
de envio devem ser explícitas e reenvios limitados, sem duplicar o cadastro.

## Authorization and migration

Implementar guarda reutilizável Xano que consulta o usuário e seu estado em
cada requisição protegida. Aplicar também a endpoints legados e de escrita
direta, não apenas às novas telas. Webhook Asaas conserva sua autenticação
própria: inativar um operador não impede concluir eventos de cobranças já criadas.

Migrar somente contas revisadas pelo responsável. Não promover todos os
usuários existentes, inclusive contas fictícias de homologação. Definir um
administrador inicial por procedimento controlado, sem endpoint público de
elevação. A alteração do último administrador ativo precisa ser recusada
sob transação, inclusive em requisições concorrentes. Inativação e rebaixamento
devem surtir efeito na próxima requisição mesmo com token anterior.

Auditar ator, alvo, ação, horário e campos funcionais alterados em `event_log`.
Não registrar credenciais nem payloads completos. A gravação da mudança e
do evento deve ser atômica. Reativar não muda perfil silenciosamente.

## Dependencies and validation

Coordenar a restrição de cadastro com a pendência de autorização em
`asaas-checkout-homologacao`; não marcá-la concluída por esta documentação. Validar 401/403,
tentativa de elevação por payload, conta pendente, token antigo, último admin
sob concorrência, e-mail duplicado e preservação das vendas. Publicar guarda,
migração e telas em sequência controlada para não bloquear o responsável.

## Implementação e nova exploração — 23/11/2026

O código local já continha a primeira implementação de funcionários e um bundle
Xano, embora a checklist ainda descrevesse somente uma proposta. Esta rodada
conferiu a implementação, corrigiu lacunas e regenerou o bundle usando uma
leitura atual do workspace 169234 pela CLI Xano 1.3.4. Foram baixadas 56
definições, sem registros nem variáveis de ambiente. O schema remoto de `user`
ainda não contém os campos funcionais. Nenhuma definição foi publicada.

### Código e comportamento

- A [tela](../../../../farmacia/admin_pages.py) usa a rota já registrada,
  paginação de 20 registros, busca/filtros no servidor, cadastro pendente,
  edição com e-mail somente leitura e confirmação antes da escrita.
- O [estado](../../../../farmacia/admin_state.py) preserva formulário e chave
  idempotente na falha de rede. Em conflito, bloqueia nova gravação e oferece
  carregar explicitamente a versão atual pelo e-mail imutável. Falha ao mudar
  de página restaura o número da página anteriormente carregada. Revogação
  de acesso limpa lista e fecha os diálogos administrativos.
- O [cliente](../../../../farmacia/administration.py) valida nome/e-mail, tipos,
  versões e a página inteira antes de consumir uma resposta; recusa IDs
  repetidos, páginas maiores que 20, total negativo e metadados inválidos.
- O [login e as rotas](../../../../farmacia/farmacia.py) consultam `/me` para
  confirmar acesso ativo, inclusive ao entrar novamente nas áreas operacionais.
  Falha de login não conserva token nem perfil de uma sessão anterior.
  Cadastro público não utiliza eventual token legado para abrir o painel.
- A navegação compartilhada de gestão tem apresentação compacta no celular;
  os filtros possuem nomes acessíveis no elemento de interação, os botões de
  edição identificam o funcionário e os subtítulos usam nível h2. O estado
  continua escrito em texto, com cor adicional para distinguir as situações.

### Backend preparado

O [gerador](../../../../xano/build_staff_bundle.py) produziu 46 definições em
[staff-deployment](../../../../xano/staff-deployment). A guarda consulta `user`
em cada requisição e protege 27 endpoints existentes, com restrição
administrativa para escrita de estoque/categorias e administração financeira.
A lista financeira adicional continua necessária. O webhook Asaas não foi
alterado. As escritas funcionais usam transação, lock compartilhado, releitura
da permissão, controle de versão e evento de auditoria.

Foi corrigida a sanitização de auditoria: a substituição anterior podia
transformar `$user1` em uma expressão inválida ao remover o objeto completo
do log de recuperação. Agora cada variável é reconhecida por inteiro e
somente seu ID entra nos metadados. Todos os lambdas gerados passam por
checagem sintática com Node. O cadastro público usa nome/e-mail normalizados,
inicia pendente e não emite token. O bootstrap deixou de fixar o ID 50:
recebe a conta expressamente indicada e não é um endpoint público.

Prévia remota, sem escrita: 2 tabelas criadas (`staff_lock` e
`configuracao_loja`), 1 tabela atualizada (`user`), 2 funções criadas,
8 endpoints criados e 33 endpoints atualizados. Configurações já estavam
acopladas ao bundle local da change irmã; não se declara a entrega dessa
outra change a partir desta preparação.

A consulta de eventos legados também recebe guarda de acesso ativo e projeção
somente de ID, horário, usuário e ação. Metadados históricos potencialmente
sensíveis não são devolvidos. Nenhum evento antigo foi apagado ou reescrito.

### Evidências locais

Validação final: 61 testes Python e 55 JavaScript aprovados; compilação Reflex
aprovada e `git diff --check` sem erros de whitespace. O detector Impeccable
não apontou achados nos arquivos de interface examinados.

Playwright com Edge headless e backend fictício restrito a loopback verificou
listagem com 24 contas, paginação, edição, e-mail bloqueado para alteração,
confirmação, busca vazia, limpeza e aplicação de filtro, nomes acessíveis,
hierarquia h1/h2, viewport móvel de 390 px e diálogo de cadastro. Não houve
erro JavaScript nesses cenários. Largura da página e viewport móvel: 390 px,
sem rolagem horizontal. A lista usa identidade acima das ações no celular
para que nomes longos não sejam comprimidos entre os controles.

Capturas com dados fictícios: [desktop](../../../../docs/evidencias/funcionarios-2026-11-23/desktop.png),
[celular](../../../../docs/evidencias/funcionarios-2026-11-23/celular.png) e
[cadastro no celular](../../../../docs/evidencias/funcionarios-2026-11-23/cadastro-celular.png).
Essas capturas não comprovam o funcionamento do Xano publicado.

### Limites e próximos passos obrigatórios

A conta inicial foi solicitada ao responsável; não se inferiu autorização a
partir do histórico financeiro do usuário 50. Não executar bootstrap ou
publicar as guardas antes de preparar a sequência de migração aprovada.
O bootstrap disponibilizado torna as demais contas pendentes, preservando
IDs, vendas e eventos; essa mudança de acesso exige a indicação do responsável.

A recuperação publicada contém link fixo para localhost e captura falhas de
envio sem distingui-las no retorno. Portanto, a definição de senha para contas
provisionadas ainda exige correção/configuração do envio, limite de reenvio
e homologação com destinatário autorizado. Nenhum e-mail foi enviado nesta
rodada. A UI explicita o fluxo esperado, mas não comprova sua entrega.

A prévia da CLI não é validação de execução XanoScript. Ainda faltam publicar
na sequência controlada e testar diretamente conta pendente/inativa, operador,
token anterior à inativação, duplicidade e replay idempotente, versão obsoleta,
concorrência dos últimos administradores, auditoria e preservação do histórico.
