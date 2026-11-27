# Especificacao de autenticacao e recuperacao de senha

O frontend Reflex integra o grupo Xano `Authentication`, configurado pela variavel de ambiente `XANO_API_URL`. O valor padrao atual e `https://x8ki-letl-twmt.n7.xano.io/api:t7Ptjfi3`.

**Contrato verificado:** login `POST /auth/login`; cadastro `POST /auth/signup`; solicitacao de link `GET /reset/request-reset-link`; troca do magic token `POST /reset/magic-link-login`; redefinicao autenticada `POST /reset/update_password`.

## Purpose

Definir os comportamentos de autenticacao, cadastro e recuperacao de senha entre o frontend Reflex e o grupo Authentication do Xano.

## Requirements

### Requirement: Autenticar usuario

O frontend MUST enviar e-mail e senha a `POST /auth/login` e manter o token
somente no estado privado do servidor Reflex. Antes de abrir áreas operacionais,
MUST consultar a identidade funcional no Xano. Somente funcionário ativo com
permissão pode acessar o painel; o backend MUST validar o estado a cada operação.
Senhas e tokens MUST NOT aparecer em estado público ou logs.

#### Scenario: Login aceito

- **WHEN** o login é aceito e o Xano confirma vínculo funcional ativo
- **THEN** a sessão segue para a área operacional autorizada

#### Scenario: Login recusado ou indisponivel

- **WHEN** o Xano rejeita credenciais, retorna resposta inválida ou ocorre falha de rede
- **THEN** o frontend informa o erro sem abrir o painel

#### Scenario: Conta pendente ou inativa entra

- **WHEN** as credenciais são aceitas, mas o vínculo não está ativo
- **THEN** a interface informa a restrição e não abre o painel operacional

### Requirement: Cadastrar usuario

O cadastro público MUST receber nome, e-mail e senha sem aceitar campos de
privilégio. O Xano MUST criar vínculo pendente sem conceder operação automática.
O frontend MUST apresentar orientação de aprovação e MUST NOT encaminhar
uma conta pendente ao dashboard como funcionário autorizado.

#### Scenario: Cadastro aceito

- **WHEN** uma pessoa cria uma conta por `POST /auth/signup`
- **THEN** a conta fica pendente de aprovação e não recebe acesso operacional

#### Scenario: Cadastro recusado ou indisponivel

- **WHEN** o Xano rejeita o cadastro ou a requisição falha
- **THEN** o frontend informa o erro e permanece no formulário sem conceder acesso

#### Scenario: Tentativa de informar perfil administrador

- **WHEN** o cadastro público inclui perfil ou estado privilegiado
- **THEN** o backend recusa os campos e não concede o privilégio solicitado

### Requirement: Solicitar recuperacao de senha

O frontend MUST enviar o e-mail como query parameter ao endpoint `GET /reset/request-reset-link`. O endpoint Xano envia um link de uso unico por e-mail. A interface MUST orientar o usuario a verificar a caixa postal e abrir esse link, sem encaminhar diretamente para a pagina de redefinicao.

#### Scenario: Link solicitado

- **WHEN** o endpoint responder a solicitacao com qualquer status HTTP
- **THEN** o frontend exibe a mesma confirmacao neutra sem indicar se o e-mail esta cadastrado
- **AND** permanece na pagina de recuperacao ate que o usuario abra o link recebido

#### Scenario: Falha de transporte na solicitacao

- **WHEN** a requisicao falhar por erro de rede
- **THEN** o frontend registra a falha sem dados sensiveis e exibe a mesma mensagem neutra de recuperacao

### Requirement: Evitar enumeracao de contas

A interface MUST exibir a mesma confirmacao neutra para qualquer resposta HTTP do endpoint de recuperacao e MUST NOT exibir o status ou a mensagem da API. O endpoint publico Xano MUST responder de modo equivalente para e-mails cadastrados e nao cadastrados.

#### Scenario: E-mail cadastrado ou nao cadastrado

- **WHEN** uma solicitacao e feita para um e-mail cadastrado ou nao cadastrado
- **THEN** a interface exibe a mesma confirmacao neutra
- **AND** o endpoint retorna respostas equivalentes para ambos os casos

### Requirement: Validar magic link e redefinir senha

O frontend MUST validar o magic token antes de autorizar a redefinicao, manter o authToken em estado privado e autenticar a atualizacao de senha conforme o contrato Xano.

#### Scenario: Link valido

- **GIVEN** que a URL contem `magic_token` e `email`
- **AND** o link abre `/redefinir-senha` com esses valores na query string
- **AND** o frontend envia esses valores a `POST /reset/magic-link-login`
- **WHEN** o Xano validar o token e retornar `authToken`
- **THEN** o frontend remove os parametros de uso unico da URL e exibe o formulario de redefinicao

#### Scenario: Link ausente, invalido ou expirado

- **WHEN** os parametros estiverem ausentes ou o Xano rejeitar o token
- **THEN** o frontend nao permite a alteracao de senha e orienta o usuario a solicitar outro link

#### Scenario: Senhas invalidas ou diferentes

- **WHEN** uma senha estiver vazia ou a confirmacao nao coincidir
- **THEN** o frontend mostra erro de validacao sem chamar o endpoint de atualizacao

#### Scenario: Redefinicao aceita

- **GIVEN** que o frontend envia `password` e `confirm_password` a `POST /reset/update_password`, usando o `authToken` privado como Bearer token
- **WHEN** o Xano aceitar a requisicao autenticada com `200` ou `201`
- **THEN** o frontend confirma a alteracao, limpa os campos e invalida o token temporario local

#### Scenario: Redefinicao recusada ou indisponivel

- **WHEN** o Xano retornar erro ou a requisicao falhar
- **THEN** o frontend exibe uma mensagem de falha sem comunicar sucesso

### Requirement: Destino do link de recuperacao

O endpoint Xano `GET /reset/request-reset-link` MUST gerar links para a rota Reflex `/redefinir-senha` com `magic_token` e `email`. No escopo atual de desenvolvimento local, o destino e `http://localhost:3000`. Uma implantacao publica nao faz parte deste escopo; se o frontend vier a ser publicado, o destino deve ser atualizado para a origem publica antes de habilitar a recuperacao nesse ambiente.

#### Scenario: Link direcionado ao frontend

- **WHEN** o endpoint gera um link de recuperacao
- **THEN** o link aponta para `/redefinir-senha` e inclui `magic_token` e `email`
- **AND** usa `http://localhost:3000` no ambiente local
