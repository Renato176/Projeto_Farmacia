# Tarefas concluídas — Gestão de funcionários

Atualizado em 27/11/2026 por solicitação do usuário. Este checklist
contém somente as entregas finalizadas. Atividades não concluídas
foram excluídas, sem convertê-las em testes ou homologações aprovadas.
As observações de alcance das entregas comprovadas foram preservadas.

## 1. Exploração e documentação

- [x] 1.1 Explorar navegação, rotas, autenticação, modelo de usuário e autorização financeira existentes.
- [x] 1.2 Documentar escopo, contratos propostos, matriz de acesso, migração e auditoria.
- [x] 1.3 Especificar tela, estados, acessibilidade e cenários de aceite.

## 2. Backend e autorização

- [x] 2.1 Conferir schema e contratos publicados no Xano antes de migrar usuários.
- [x] 2.2 Implementar campos funcionais, unicidade e procedimento controlado do administrador inicial (publicado; bootstrap executado somente para a conta indicada, ID 50).
- [x] 2.3 Implementar GET /me, listagem paginada, cadastro idempotente e edição com controle de versão (contratos publicados; homologação completa ainda aberta).
- [x] 2.4 Aplicar guarda de perfil/estado a todos os endpoints operacionais, inclusive legados (27 endpoints publicados em 26/11/2026; homologação direta permanece nas tarefas 4.1–4.2).
- [x] 2.5 Manter autorização financeira adicional e autenticação independente do webhook no bundle.
- [x] 2.8 Implementar inativação, proteção transacional do último administrador e auditoria atômica (publicado; concorrência remota ainda não homologada).
- [x] 2.9 Migrar somente contas aprovadas pelo responsável, preservando histórico (bootstrap somente do administrador ID 50; demais contas não promovidas e hashes comerciais preservados).

## 3. Frontend

- [x] 3.1 Implementar /funcionarios e navegação condicionada à permissão.
- [x] 3.2 Implementar busca, filtros, paginação, cadastro e edição.
- [x] 3.3 Implementar confirmações, estados de rede, conflito e acesso negado.

## 4. Homologação

- [x] 4.3 Compilar Reflex e validar a interface autenticada em desktop e celular (Edge/Playwright com backend fictício local; backend publicado, matriz remota completa ainda pendente).

## Validação local em 23/11/2026

- [x] Regressões Python: cliente, respostas inválidas, estado, falha de rede, conflito, revogação, cadastro pendente, geração do bundle e sintaxe dos lambdas.
- [x] Regras JavaScript: perfis, projeção, validação, versão e proteção do último administrador; suíte financeira existente preservada.
- [x] Compilar Reflex com `reflex compile --dry`.
- [x] Consultar definições remotas e executar prévia de implantação sem publicar alterações.

## Proteção das vendas — 26/11/2026

- [x] Reconsultar as 56 definições remotas, sem registros ou variáveis (leitura histórica anterior à publicação do schema funcional).
- [x] Desativar no bundle `POST /venda`, `POST /item_venda` e `POST /venda/finalizar`, preservando GUIDs, autenticação e guardas, sem escrita no banco.
- [x] Corrigir o gerador para não restaurar essas escritas e adicionar regressões de reconstrução e ausência de mutação.
- [x] Executar 63 testes Python, incluindo os novos testes de proteção das rotas legadas.
- [x] Executar prévia autenticada da implantação sem publicação: 2 tabelas novas, 1 atualizada, 2 funções novas, 8 endpoints novos e 33 atualizados.
- [x] Documentar sequência de migração, janela sem operação e matriz de aceite em [implantacao-acesso.md](../../../../docs/implantacao-acesso.md).
- [x] Receber identificação da conta inicial: responsável indicou a conta ID 50; nenhuma outra conta foi promovida.
- [x] Publicar o pacote e executar bootstrap controlado; leitura remota confirmou administrador ativo e hashes comerciais preservados.
- [x] Corrigir expressão XanoScript de `db.edit user` rejeitada pelo importador para usar objeto explícito de campos; 64 testes Python passaram nessa etapa.
- [x] Comprovar HTTP 410 e ausência de mutações nas rotas legadas publicadas com chamadas autenticadas diretas (26/11: administrador, três rotas; hashes comerciais preservados).

## Evidências

[Implantação](../../../../docs/implantacao-acesso.md), [evidência HTTP](../../../../docs/evidencias/medicamentos-acesso-2026-11-26.json) e [sessões](../../../../docs/evidencias/sessoes-2026-11-26/verificacao.json).
