## MODIFIED Requirements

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
