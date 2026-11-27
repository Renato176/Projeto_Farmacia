# Implantação de acesso e proteção das vendas

Registro de preparação, publicação e aceite parcial em 26/11/2026.
As duas atualizações seguintes descrevem o estado atual; a prévia e o
procedimento original abaixo são mantidos como histórico de implantação.

## Atualização de implantação — 26/11/2026

O pacote de 46 definições foi publicado com HTTP 200 e transação, após corrigir
uma expressão inválida de `db.edit user` para usar um objeto de campos explícitos.
O `Staff/bootstrap` concluiu com sucesso para a conta indicada pelo responsável,
ID 50. A leitura posterior confirmou perfil administrador e estado ativo.
As demais contas não foram promovidas.

Hashes antes/depois confirmaram preservação dos 3 registros de venda, 3 itens,
14 produtos e 44 pedidos. Não houve uso da senha informada nem alteração de
credenciais financeiras. Os 64 testes Python locais passaram nessa etapa.

A primeira tentativa pela API excedeu o limite local de 45 segundos; a leitura
remota foi conferida antes de repetir. Com prazo de até 180 segundos, logs de
progresso e medição de memória, o erro de sintaxe foi identificado e corrigido;
a publicação final concluiu em aproximadamente 7 segundos. Memória Node medida:
53–56 MB, sem evidência de esgotamento. A publicação não usou PTY/stdin.

## Aceite direto parcial — 26/11/2026, retomada

Chamadas HTTP publicadas comprovaram: `GET /produto` sem token retorna 401;
administrador ativo consulta `/me` com 200; conta existente não aprovada recebe
403 em `/produto` e `/admin/funcionarios`; as três rotas legadas de escrita
`POST /venda`, `/item_venda` e `/venda/finalizar` retornam 410 para administrador.
Hashes comerciais antes/depois coincidem para vendas, itens, produtos e pedidos.
Ver [evidências sanitizadas](evidencias/medicamentos-acesso-2026-11-26.json).

Tokens de debug do Xano pertencem a objetos isolados e foram recusados pelas
rotas públicas; isso não indica falha do login normal. O teste final utilizou
função interna temporária, sem endpoint público, para emitir tokens de cinco
minutos somente em memória. A função foi removida e sua ausência confirmada.
Nenhuma conta adicional foi aprovada ou teve perfil/estado alterado.

A matriz completa permanece aberta: operador ativo, revogação de token antigo,
cadastro público, recuperação de senha, concorrência do último administrador,
duplicidade e idempotência de cadastro ainda exigem evidência própria.

## Histórico da prévia — anterior à publicação

- Leitura autenticada de 56 definições do workspace Xano `169234`, branch `v1`,
  sem registros ou variáveis de ambiente. As definições coincidem com a base
  anterior; `user` ainda não possui `status_funcionario`.
- O [pacote](../xano/staff-deployment/) contém 46 definições e guardas para 27
  endpoints operacionais existentes. Os endpoints financeiros conservam a
  exigência adicional de `PAYMENTS_ADMIN_USER_IDS`.
- `POST /venda`, `POST /item_venda` e `POST /venda/finalizar` passam a responder
  HTTP 410 para funcionários ativos, sem aceitar campos ou gravar no banco.
  As rotas mantêm seus GUIDs para substituir as definições existentes.
  Usuários não autorizados continuam sujeitos à autenticação e à guarda.
- Vendas e itens continuam sendo registrados pelo processamento autenticado
  de pagamento do checkout. O webhook não faz parte deste pacote e conserva
  sua autenticação própria.
- O [gerador](../xano/build_staff_bundle.py) mantém esse bloqueio em novas
  gerações. As regressões verificam a ausência de escrita e a preservação dos
  GUIDs também ao reconstruir o pacote a partir de rotas inseguras.
- Prévia autenticada concluída: 2 tabelas criadas, 1 tabela atualizada,
  2 funções criadas, 8 endpoints criados e 33 endpoints atualizados. Nenhuma
  definição foi publicada; o bootstrap não foi executado.

## Critérios utilizados para a migração inicial

O responsável identificou a conta inicial por ID e e-mail. Somente essa conta
foi ativada no bootstrap registrado acima. Novas aprovações continuam dependendo
da revisão do responsável; contas de homologação não são aprovadas por inferência.

O bootstrap ativa apenas a conta indicada. Contas antigas sem campos funcionais
são tratadas pela guarda como pendentes; seus registros não são apagados.
Aprovar depois somente as contas revisadas, usando a administração de funcionários.

## Sequência de implantação

1. Conferir a conta inicial, ambiente Sandbox e contas aprovadas. Preparar uma
   janela breve sem operação: publicar guardas antes do bootstrap bloqueia
   temporariamente as contas antigas.
2. Fazer nova leitura apenas de definições e comparar com a base revisada. Se
   houver diferenças, incorporá-las antes de regenerar; não sobrescrever mudanças
   remotas a partir de uma base antiga.
3. Executar a prévia e revisar as definições afetadas:

   ```powershell
   xano.cmd workspace push -w 169234 -b v1 -d xano/staff-deployment --dry-run --transaction
   ```

   Não usar `--records`, `--env`, `--delete`, `--truncate` ou `--no-transaction`.
   Nesta versão, `--no-records` e `--no-env` não são aceitos: omitir as opções
   positivas já evita essas importações.
4. Publicar o mesmo pacote revisado com transação e confirmação normal da CLI.
   O pacote inclui schema, funções, endpoints de identidade/administração e
   substituição das rotas operacionais. Não executar bootstrap automaticamente.
5. Executar a função interna `Staff/bootstrap` com `approved_admin_id` e
   `approved_admin_email` conferidos. A função recusa outro ambiente, conta
   incompatível e repetição depois de existir administrador ativo.
6. Entrar com a conta inicial, conferir `/me` e aprovar somente os funcionários
   indicados. Manter a lista financeira separada do perfil de administrador.
7. Executar a matriz abaixo antes de reabrir a operação. Registrar IDs das
   evidências e resultados, sem senhas ou tokens.

## Matriz de aceite remoto

| Cenário | Resultado esperado |
|---|---|
| Sem token; conta pendente/inativa | Nenhum acesso operacional ou gravação |
| Operador ativo | Consulta e checkout permitidos; administração negada |
| Administrador ativo | Gestão permitida; financeiro exige também a lista específica |
| Token emitido antes de inativar | Próxima requisição operacional recusada |
| Cadastro público com perfil/estado enviados | Recusado; cadastro normal inicia pendente sem token operacional |
| POST nas três rotas legadas, inclusive como administrador | HTTP 410; nenhuma venda, item ou alteração de estoque |
| Checkout e webhook autenticado de teste | Venda/itens somente pela confirmação; nenhuma duplicação |
| Dois pedidos simultâneos de rebaixamento dos últimos administradores | Pelo menos um administrador ativo preservado |
| Versão obsoleta, e-mail duplicado, replay idempotente | Conflito ou repetição coerente, sem gravação extra |
| Recuperação de senha de conta pendente | Senha pode ser definida sem aprovar acesso funcional |
| Histórico de vendas/eventos | IDs e vínculos preservados; credenciais ausentes das respostas |

Prévia da CLI e testes locais não executam essas provas remotas. A homologação
financeira permanece na [checklist Asaas](../openspec/changes/archive/2026-11-27-asaas-checkout-homologacao/tasks.md).

## Recuperação em caso de falha

Falha de importação deve usar o rollback da transação. Se a publicação concluir
e o bootstrap falhar, manter a janela sem operação e corrigir a conta indicada
ou a função; não reabrir rotas de escrita direta ou retirar guardas para
restabelecer acesso. Não apagar usuários, vendas, itens ou eventos.
