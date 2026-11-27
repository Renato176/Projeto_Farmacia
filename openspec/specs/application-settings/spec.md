# application-settings Specification

## Purpose
Definir edição do próprio perfil, dados da loja e diagnósticos sanitizados, com autorização, controle de versão e preservação das regras comerciais.

## Requirements

### Requirement: Configurar o próprio perfil

A tela `/configuracoes` MUST exigir funcionário ativo. Minha conta MUST
permitir atualizar somente o próprio nome, com alvo derivado do token.
E-mail, perfil e estado MUST ser somente leitura nessa operação. Recuperação
de senha MUST reutilizar o fluxo existente sem expor credenciais.

#### Scenario: Alterar privilégio pelo formulário de perfil

- **WHEN** o cliente envia ID de terceiro, perfil ou estado em PATCH /me
- **THEN** o backend recusa a requisição sem alterar acesso ou identidade de terceiros

### Requirement: Persistir dados gerais da loja

Somente administrador ativo MUST poder ler/alterar a configuração administrativa.
O backend MUST manter registro único da loja, validar os campos, exigir versão
esperada e auditar a atualização atomicamente. A interface MUST permitir
salvar e descartar mudanças, sem gravar automaticamente ao carregar a tela.

#### Scenario: Duas sessões editam a mesma configuração

- **WHEN** a segunda gravação usa versão já substituída pela primeira
- **THEN** retorna conflito sem sobrescrever a configuração atual

#### Scenario: Primeira abertura sem dados da loja

- **WHEN** não existe configuração persistida
- **THEN** a tela orienta cadastro inicial sem criar valores fictícios

### Requirement: Diagnosticar integrações sem expor segredos

O diagnóstico MUST ser administrativo, somente leitura e limitado por frequência
e timeout. MUST retornar somente estados sanitizados, ambiente e horário.
MUST NOT expor credenciais nem gerar cobranças, estornos, chaves Pix ou reenvios.
Configuração presente MUST NOT ser apresentada como homologação concluída.

#### Scenario: Provedor não responde

- **WHEN** a consulta de diagnóstico ao Asaas falha ou excede o timeout
- **THEN** a tela indica indisponibilidade sem sucesso falso ou alteração financeira

### Requirement: Preservar regra comercial e bloqueio de Produção

Configurações MUST apresentar o desconto atual de 14% para cliente elegível,
sem mínimo, como somente leitura. MUST NOT alterar ambiente, regra de cotação
ou bloqueio de Produção definido pela homologação financeira.

#### Scenario: Administrador consulta pagamentos em Configurações

- **WHEN** a seção de integrações é aberta
- **THEN** informa o ambiente e a situação de homologação sem oferecer liberação de Produção

### Requirement: Recuperar falhas sem perder o formulário

A interface MUST diferenciar carregamento, falha, ausência de dados e sucesso.
Falha de escrita MUST preservar rascunho e MUST NOT exibir sucesso.
Descartar ou sair com mudanças MUST exigir decisão explícita do usuário.

#### Scenario: Falha de rede durante gravação

- **WHEN** a gravação não é confirmada pela API
- **THEN** os campos permanecem disponíveis para conferência e nova consulta antes de reenviar
