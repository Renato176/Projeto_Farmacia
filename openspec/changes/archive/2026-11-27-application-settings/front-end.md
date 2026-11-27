# Tela de Configurações — proposta

Rota `/configuracoes`, integrada ao shell de gestão. Preservar identidade
visual, contraste e componentes de formulário existentes.

## Seções

| Seção | Conteúdo | Ações |
|---|---|---|
| Minha conta | Nome editável; e-mail, perfil e estado somente leitura | Salvar nome; Recuperar senha |
| Loja — administrador | Nome de exibição, telefone e endereço comercial | Salvar dados gerais |
| Integrações — administrador | Estados Xano/Asaas, ambiente e horário de consulta | Verificar conexão |
| Regras atuais — administrador | Desconto de 14% e situação de homologação Sandbox | Somente leitura |

Cada formulário possui Salvar e Descartar. Salvar fica desabilitado sem
mudanças, com dados inválidos ou durante a operação. Descartar restaura a
última versão carregada, sem chamada de escrita. Confirmar saída de formulário
alterado antes de descartá-lo. Mudança de seção preserva ou confirma o descarte
do rascunho; nunca salva silenciosamente.

## Estados

Carregamento com indicação textual; dados ausentes orientam o primeiro
cadastro pelo administrador. Falha de leitura mostra Tentar novamente.
Falha de gravação mantém os campos digitados e não mostra confirmação de
sucesso. Conflito 409 exige recarregar a versão persistida, com confirmação
antes de descartar o rascunho. Após salvar, mostrar confirmação e dados
retornados pela API. Diagnóstico mostra horário e resultado específico,
sem confundir configurado com homologado.

Não apresentar campos de API key, webhook token, ambiente editável ou
permissão financeira. Exibir instrução de configuração técnica no backend
somente quando o administrador precisar resolver uma integração ausente.

## Acessibilidade e responsividade

Seções legíveis por teclado, rótulos associados, foco visível e erros próximos
dos campos, com anúncio de status. Em celular, campos e ações empilhados;
seções administrativas não devem causar rolagem horizontal. Conferir nomes
e endereços longos, zoom de 200%, formulário inválido e recuperação de rede.
