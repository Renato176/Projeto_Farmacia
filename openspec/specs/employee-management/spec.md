# employee-management Specification

## Purpose
Definir provisionamento, perfis, aprovação e inativação de funcionários, com autorização no servidor, auditoria e proteção do administrador responsável.

## Requirements

### Requirement: Administrar funcionários autenticados

O sistema MUST disponibilizar `/funcionarios` somente a administrador ativo e
MUST reutilizar `user` como identidade. MUST oferecer listagem paginada,
busca por nome/e-mail e filtros por perfil e estado, sem retornar credenciais.

#### Scenario: Operador tenta consultar funcionários

- **WHEN** um operador chama diretamente a API administrativa ou abre a rota
- **THEN** o acesso é negado sem expor a lista de contas

### Requirement: Provisionar acesso sem elevação pública

Cadastro funcional MUST ser administrativo, idempotente e único por e-mail
normalizado. A conta MUST iniciar pendente. Aprovação, perfil e estado MUST
ser controlados no servidor, sem depender de valores de privilégios públicos.

#### Scenario: Cadastro repetido

- **WHEN** o administrador repete uma criação com a mesma chave idempotente
- **THEN** recebe o mesmo resultado sem criar outro usuário

### Requirement: Verificar permissão em cada operação

O Xano MUST verificar estado ativo e perfil em todos os endpoints operacionais,
inclusive legados. Contas pendentes/inativas MUST NOT operar o domínio.
O perfil administrador MUST NOT substituir a autorização financeira adicional.
Webhooks MUST conservar autenticação própria, independente do estado do criador da cobrança.

#### Scenario: Token anterior à inativação

- **WHEN** uma conta inativada reutiliza um token previamente emitido
- **THEN** sua próxima operação protegida é negada

### Requirement: Preservar histórico e administrador responsável

Inativação MUST preservar usuários, vendas e referências. Alterações MUST usar
controle de versão e auditoria atômica sanitizada. O backend MUST impedir
inativação ou rebaixamento do último administrador ativo sob concorrência.

#### Scenario: Duas alterações removem os últimos administradores

- **WHEN** requisições concorrentes tentam remover os dois últimos acessos administrativos
- **THEN** pelo menos um administrador ativo permanece e a operação incompatível é recusada

#### Scenario: Edição sobre versão antiga

- **WHEN** uma edição usa versão diferente da versão persistida
- **THEN** retorna conflito sem sobrescrever os dados atuais
