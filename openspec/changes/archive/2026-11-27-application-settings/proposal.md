# Configurações da aplicação

## Why

Configurações aparece no menu, mas não possui rota ou persistência própria.
É necessário separar dados da conta, dados gerais da loja e situação das
integrações, com permissões claras e sem expor credenciais financeiras.

## What Changes

- Criar `/configuracoes` com seções Minha conta, Loja e Integrações.
- Permitir atualizar o próprio nome e acessar a recuperação de senha existente.
- Persistir nome de exibição, telefone e endereço comercial da loja para administradores.
- Consultar a situação sanitizada das integrações e as regras comerciais atuais.
- Preservar desconto de 14% para cliente elegível e bloqueio de Produção.
- Auditar alterações e impedir sobrescrita concorrente com versão esperada.

## Capabilities

### New Capabilities

- `application-settings`: perfil, dados da loja e diagnóstico administrativo.

## Impact

Reflex, novos contratos e persistência Xano, reutilizando `user` e `event_log`.
Depende da autorização descrita em `employee-management`. Não fornece edição
de API keys, tokens, permissões financeiras ou ambiente de pagamento. Não
implementa promoções, horários, avisos em massa ou pausa de vendas. Esta
change é documentação para implementação futura, sem publicação remota.
