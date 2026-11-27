# Tarefas concluídas — Configurações da aplicação

Atualizado em 27/11/2026 por solicitação do usuário. Este checklist
contém somente as entregas finalizadas. Atividades não concluídas
foram excluídas, sem convertê-las em testes ou homologações aprovadas.
As observações de alcance das entregas comprovadas foram preservadas.

## 1. Exploração e documentação

- [x] 1.1 Explorar navegação, identidade, recuperação de senha e configuração técnica existentes.
- [x] 1.2 Documentar seções, permissões, persistência e contratos propostos.
- [x] 1.3 Documentar regras de desconto, diagnóstico sem segredos e estados da interface.

## 2. Dependências e backend

- [x] 2.2 Confirmar schema remoto e criar configuracao_loja com registro único e versão (schema publicado; aceite de edição remoto ainda aberto).
- [x] 2.3 Implementar PATCH /me limitado ao nome do próprio usuário e controle de versão (contrato publicado; testes locais).
- [x] 2.4 Implementar leitura/edição administrativa de dados da loja com validação e auditoria atômica (contrato publicado; concorrência remota não homologada).
- [x] 2.5 Implementar diagnóstico administrativo sanitizado, somente leitura, com timeout e limite de frequência (código e testes locais; aceite remoto pendente).
- [x] 2.6 Definir registro inicial da loja sem valores fictícios e expor regra comercial somente leitura.

## 3. Frontend

- [x] 3.1 Implementar /configuracoes e navegação conforme perfil.
- [x] 3.2 Implementar Minha conta e integração com recuperação de senha existente.
- [x] 3.3 Implementar dados da Loja, Salvar, Descartar e proteção de rascunhos.
- [x] 3.4 Implementar diagnóstico e regras atuais com estados de erro, ausência e atualização.
- [x] 3.5 Aplicar nome de exibição persistido nos cabeçalhos da loja, sem alterar logo ou configuração técnica (identidade sanitizada, login, atualização e fallback; testes locais e navegador com backend fictício em 26/11).

## Evidências

[Implantação](../../../../docs/implantacao-acesso.md) e [sessões](../../../../docs/evidencias/sessoes-2026-11-26/verificacao.json).
