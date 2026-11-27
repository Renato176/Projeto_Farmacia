# Gestão de funcionários

## Why

Funcionários aparece no menu, mas não há rota, tela nem gestão de permissões.
O cadastro público recebe token e abre o painel sem aprovação operacional.
É necessário administrar os acessos preservando os usuários e as vendas existentes.

## What Changes

- Criar `/funcionarios` com listagem paginada, busca, filtros, cadastro, edição e ativação/inativação.
- Reutilizar `user` do Xano; acrescentar vínculo funcional, perfil, estado e versão.
- Autorizar operações no backend, incluindo tokens emitidos antes de uma inativação.
- Tratar novos cadastros públicos como pendentes, sem acesso operacional automático.
- Registrar alterações de acesso em `event_log` e proteger o último administrador ativo.

## Capabilities

### New Capabilities

- `employee-management`: cadastro funcional, permissões e ciclo de acesso.

### Modified Capabilities

- `authentication`: login e cadastro passam a respeitar aprovação funcional.

## Impact

Reflex, navegação, autenticação e endpoints operacionais Xano. Depende de
migração explícita das contas existentes; não cria uma segunda tabela de
credenciais. A autorização financeira atual continua adicional e separada.
Folha de pagamento, ponto, comissões e obrigações profissionais ficam fora
desta primeira entrega. A implementação local e o bundle de implantação estão
preparados; publicação, migração aprovada e homologação remota permanecem
pendentes, conforme [tasks.md](tasks.md).
