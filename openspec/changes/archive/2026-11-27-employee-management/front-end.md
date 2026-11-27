# Tela de Funcionários

Implementada e validada localmente em 23/11/2026. A publicação dos contratos,
a migração aprovada e a homologação do Xano permanecem pendentes, conforme
[tasks.md](tasks.md). As capturas e os detalhes estão em [design.md](design.md).

Rota `/funcionarios`, visível e acessível somente a administrador ativo.
Reutilizar o shell de gestão, mantendo a identidade visual atual.

## Conteúdo e ações

- Cabeçalho Funcionários, descrição curta e botão Cadastrar funcionário.
- Busca por nome/e-mail, filtro de perfil, filtro de estado e opção de limpar filtros.
- Lista paginada com nome, e-mail, perfil, estado e ações. Estado deve ter texto,
  além de cor. Não exibir senha ou dados pessoais sem finalidade operacional.
- Formulário com nome, e-mail e perfil; cadastro inicia pendente. Explicar como
  o funcionário define sua senha, conforme o contrato de recuperação homologado.
- Edição de nome/perfil; e-mail existente somente leitura. Alterar estado por
  ação explícita. Confirmar inativação e mudança de privilégio, identificando o alvo.
- Mensagem de proteção para o último administrador; erro 409 preserva formulário
  e orienta recarregar a versão atual. Nunca apresentar sucesso antes da API.

## Estados e acessibilidade

Carregamento com botões bloqueados; lista vazia com ação de cadastro;
busca sem resultados com Limpar filtros; falha com Tentar novamente.
Preservar filtros e dados digitados em erro de rede. Ao filtrar, voltar à
primeira página. Em celular, usar linhas empilhadas e ações identificadas,
sem depender de rolagem horizontal. Rótulos associados, foco visível,
navegação por teclado e fechamento de diálogo sem perder o foco de origem.

Quando a sessão perder permissão, bloquear o conteúdo e orientar novo login
ou retorno a uma área permitida. Ocultar o menu não substitui a guarda Xano.

## Critérios visuais de aceite

Conferir desktop e celular com nomes longos, contas pendentes/inativas,
mais de uma página e erro de atualização. Os controles devem seguir o
contraste já adotado nos campos de busca do estoque e de vendas.
