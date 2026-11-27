# Encerramento da rodada técnica — 27/11/2026

Cada tarefa recebeu uma frente própria. As evidências distinguem testes locais,
execução remota e dependências do usuário/provedor. Testes locais não encerram
homologação financeira ou testes ponta a ponta no ambiente publicado.

Por solicitação do usuário, a rodada foi encerrada com escopo reduzido. Os
checklists ativos contêm as entregas concluídas; os critérios sem aceite
integral foram transferidos para as [pendências pós-rodada](../../pendencias-pos-homologacao-2026-11-27.md).
A tabela abaixo preserva a rastreabilidade dos 14 critérios originais.

| Tarefa | Evidência | Situação |
|---|---|---|
| 01 — Pix | [Resultado](task-01-pix.json) | Painel sem chave; cadastro desabilitado por dispositivo não autorizado |
| 02 — Crédito hospedado | [Resultado](task-02-credito.json) | Testes locais aprovados; pagamento hospedado pendente |
| 03 — Débito hospedado | [Resultado](task-03-debito.json) | Testes locais aprovados; pagamento efetivo DEBIT_CARD pendente |
| 04 — Reenvio de expiração | [Resultado](task-04-expiracao.json) | Testes locais aprovados; replay real pendente |
| 05 — Recuperação financeira | [Resultado](task-05-recuperacao.json) | Falhas locais corrigidas e regressões aprovadas; recuperação financeira real pendente |
| 06 — Estorno parcial | [Resultado](task-06-estorno-parcial.json) | Consulta remota recusada na aprovação; não executada nem repetida |
| 07 — Estorno total | [Resultado](task-07-estorno-total.json) | Validações corrigidas e publicadas no Xano; homologação financeira pendente |
| 08 — Disputa | [Resultado](task-08-disputa.json) | Depende de procedimento autorizado pelo provedor |
| 09 — Permissões | [Resultado](task-09-permissoes.json) | Cinco testes locais aprovados; matriz remota completa pendente |
| 10 — Produção | [Resultado](task-10-producao.json) | Domínio HTTPS e configuração exclusiva pendentes |
| 11 — Liberação | [Resultado](task-11-liberacao.json) | Bloqueada até homologação financeira e aprovação |
| 12 — Evidências visuais de checkout | [Resultado](task-12-checkout-evidencias.json) | Documentação atualizada; sucesso/falha completos no checkout publicado pendentes |
| 13 — Imagens, rollback e concorrência | [Resultado](task-13-imagens.json) | Imagens aprovadas no Xano por POST/PATCH/PUT; produto 25 excluído e hashes preservados; critério composto restante transferido |
| 14 — Estoque e venda ponta a ponta | [Resultado](task-14-e2e.json) | Corrigidos centavos e preços inválidos; integração local aprovada; ponta a ponta remoto pendente |

## Verificação conjunta

Em 27/11/2026, após as correções de valores, recuperação e estornos:
113 testes Python e 98 JavaScript aprovados, sem falhas esperadas, TODOs ou
casos ignorados. A contagem JavaScript inclui o teste de expiração mantido
nesta pasta. Compilação Reflex `compile --dry` aprovada. Antes da compilação,
a medição indicou 906 MB de memória disponível; não foi iniciado outro servidor.

As correções de estornos foram [publicadas e verificadas no Xano em 27/11](../publicacao-estornos-2026-11-27.json):
cinco rotas administrativas, oito lambdas, outras 63 definições preservadas,
sem importar registros ou configurações. As 31 regressões pertinentes passaram.
A rodada técnica está concluída. O aceite financeiro integral permanece
dependente dos critérios transferidos; o encerramento não libera Produção.

O navegador Asaas compartilhado é conduzido pelo agente principal. Operações
remotas são coordenadas para evitar disputa entre agentes. A função interna
temporária de autenticação foi removida e a remoção foi confirmada em 27/11 UTC.
As tentativas recusadas de 26/11 não executaram chamadas remotas. Na nova rodada
autorizada de 27/11, o teste de imagens passou: URLs persistidas em criação,
PATCH e PUT; fixture excluída; hashes idênticos de 14 produtos, 3 vendas,
3 itens e 44 pedidos. A função interna temporária foi removida novamente e
a remoção confirmada. Esse teste não realizou pagamento nem estorno.
