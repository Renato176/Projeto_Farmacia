# Organização farmacêutica dos produtos

Implementação de 26/11/2026. A categoria comercial continua independente da
classificação farmacêutica: um medicamento pode ser genérico, ficar na geladeira
e pertencer à lista B2 ao mesmo tempo.

## Estado da entrega

Publicado em 26/11/2026 às 20:35:27 UTC com HTTP 200 e transação. A leitura
prévia confirmou que as quatro definições ainda coincidiam com a base revisada;
o pacote foi regenerado dessa leitura. A nova prévia confirmou somente uma
tabela e três endpoints atualizados, sem exclusões ou importação de registros.
A publicação levou 1,61 segundo. A leitura posterior confirmou os cinco campos
e as validações nas rotas de criação, PATCH e PUT.

A tentativa anterior de 18:26:01 UTC havia retornado HTTP 400 por espera de lock
na tabela `produto` (referência `5893ec9b-166f-470a-95e7-eeb241bc3eb8`). A retomada
autorizada conferiu o estado antes de publicar; nenhum processo remoto foi encerrado.

Aceite remoto: criação com genérico/geladeira/B2, edição para similar/A1,
leitura dos campos, recusa HTTP 400 de controlado declarado isento sem alteração
persistida, e PUT para referência/ambiente/sem controle especial. Foram usados
somente produtos fictícios com estoque zero; IDs 23 e 24 foram removidos. Nenhum
produto real foi classificado por inferência. A função interna temporária de
autenticação foi removida após os testes; senhas e tokens não foram salvos.

O limite de 10 requisições por 20 segundos produziu HTTP 429 na primeira
tentativa de PUT e limpeza do ID 24. Antes de retomar, o produto foi reconsultado
e sua identidade conferida. A retomada respeitou o intervalo, concluiu PUT,
leitura e exclusão. Os hashes finais coincidem com os anteriores à migração:
3 vendas, 3 itens, 14 produtos e 44 pedidos, preservando dados comerciais.
As [evidências sanitizadas](evidencias/medicamentos-acesso-2026-11-26.json)
distinguem a rodada interrompida e a retomada concluída.

Validação local nesta retomada: 76 testes Python e compilação Reflex passaram.
O navegador com backend fictício já havia confirmado filtros combinados,
edição, observações e celular de 390 px. O responsável farmacêutico ainda deve
conferir e classificar as apresentações reais.

## Cadastro e busca

| Campo | Opções |
|---|---|
| Tipo de medicamento | Genérico, similar, referência, outro medicamento, não é medicamento ou a conferir |
| Conservação | Temperatura ambiente, geladeira, congelado ou a conferir |
| Lista de controle especial | A1, A2, A3, B1, B2, C1, C2, C3, C4, C5, outro controle, sem controle especial ou a conferir |
| Tipo de receita | Isento, simples, retenção, controle especial branca em duas vias, notificação A, B ou B2, retinoides, talidomida, outro receituário especial, não se aplica ou a conferir |
| Observações farmacêuticas | Até 500 caracteres, incluindo condições de conservação da apresentação conforme bula |

Estoque e Vendas permitem combinar os quatro filtros com categoria e busca por
nome/código. O filtro **Todos os controlados** reúne listas efetivamente
classificadas. Produtos sem informação aparecem como **a conferir**, sem
concluir que sejam isentos de controle ou que possam ficar em temperatura ambiente.
**Limpar classificação** limpa somente os filtros, sem alterar produtos.

O formulário restaura a classificação existente ao editar, verifica combinações
incompatíveis e confirma os campos retornados após salvar. Se a API descartar
a classificação, o formulário informa a falha e preserva o preenchimento.

## Regras de informação

- Não inferir categoria regulatória, controle ou conservação pelo nome do produto.
  Conferir registro, apresentação, embalagem e bula com o responsável farmacêutico.
- As listas A1/A2/A3 usam, em regra, a Notificação A amarela; B1 usa B azul e B2
  usa B2 azul. A lista da substância e o receituário do produto são campos
  distintos: adendos e exceções podem alterar a exigência para uma apresentação.
- Receita com retenção não significa automaticamente controle especial da
  Portaria 344. O cadastro permite retenção com **Sem controle especial**.
- O formulário não fixa prazo de receita, limite de quantidade ou regra de
  substituição entre genérico, similar e referência.
- A conservação deve corresponder à apresentação e às condições previstas na
  bula, inclusive após abertura quando aplicável. Não presumir uma faixa de
  temperatura única para todos os produtos marcados como geladeira.
- Esta entrega organiza o catálogo. Ela não implementa escrituração SNGPC,
  emissão/validação de receitas, integração SNCR ou autorização de dispensação.

## Contrato técnico

[medicine_catalog.json](../farmacia/medicine_catalog.json) mantém códigos e
rótulos compartilhados. [medicine.py](../farmacia/medicine.py) normaliza,
valida e filtra o cadastro. A [regra JavaScript](../xano/logic/medicine.js)
executa a validação correspondente no servidor Xano.

O [pacote de implantação](../xano/medicine-deployment/) acrescenta cinco campos
opcionais a `produto` e atualiza criação, PATCH e PUT. As guardas administrativas,
transações e proteção das reservas de estoque permanecem presentes. Produtos
existentes não são reclassificados nem têm preço, quantidade ou categoria alterados.
O [gerador](../xano/build_medicine_bundle.py) exige uma leitura atual do schema
anterior à migração e recusa regeneração cega sobre um schema já migrado.
Não republicar bundles antigos de funcionários ou produto que removam estes
campos/validações; partir sempre das definições atuais publicadas.

## Fontes consultadas em 26/11/2026

- [Anvisa: receituário físico e modelos vigentes](https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/controlados/sncr/receituario-fisico).
- [Portaria SVS/MS 344/1998, texto atualizado](https://anvisalegis.datalegis.net/action/ActionDatalegis.php?acao=abrirTextoAto&codTipo=&cod_menu=1696&cod_modulo=134&desItem=&desItemFim=&numeroAto=00000344&orgao=SVS%2FMS&pesquisa=true%3Fapp%3Dtrue&seqAto=000&tipo=POR&valorAno=1998).
- [Anvisa: informações específicas de cada bula, incluindo conservação](https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/bulas-e-rotulos/perguntas-e-respostas-sobre-bulas).

Os modelos vigentes devem ser consultados na Anvisa; esta entrega não reproduz
modelos antigos revogados ou toma a cor como única identificação da receita.
