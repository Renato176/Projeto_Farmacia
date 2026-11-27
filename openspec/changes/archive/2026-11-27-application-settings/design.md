## Exploration — 22/11/2026

Exploração do código e dos contratos locais; nenhuma variável secreta foi
consultada nem configuração remota alterada.

| Evidência | Situação encontrada |
|---|---|
| `farmacia/farmacia.py`: menus e registro de páginas | Configurações sem rota ou handler |
| `ForgotPasswordState` e `ResetPasswordState` | Fluxos existentes de recuperação/redefinição |
| `farmacia/xano.py` e `rxconfig.py` | URLs de backend e parâmetros técnicos no servidor |
| `.env.example` e fontes Xano de pagamentos | Credenciais de integração são configuração de backend |
| `CUSTOMER_DISCOUNT_RATE`, cotação Xano e confirmação do usuário | Desconto atual de 14% para cliente elegível, sem mínimo |
| `docs/domain-model.md` | Não há entidade persistida de configurações da loja documentada |

## Scope and permissions

A rota depende de funcionário ativo. Minha conta é acessível ao próprio usuário;
Loja e Integrações, somente a administrador ativo. A guarda Xano descrita em
`employee-management` é pré-requisito de publicação. A lista financeira
`PAYMENTS_ADMIN_USER_IDS` continua independente do perfil administrativo.

## Proposed contracts and persistence

| Método e rota | Dados e regra |
|---|---|
| `GET /me` | Reutiliza a identidade sanitizada proposta em employee-management |
| `PATCH /me` | Somente `name` e `versao`; alvo sempre derivado do token |
| `GET /admin/configuracoes/loja` | Registro de dados gerais e versão |
| `PATCH /admin/configuracoes/loja` | `nome_exibicao`, `telefone`, `endereco`, `versao` |
| `GET /admin/configuracoes/integracoes` | Estado sanitizado, ambiente, horário e regra de desconto; sem segredos |

Os endpoints são propostos, não existentes. Confirmar schema remoto antes da
implementação. Persistir um registro único em `configuracao_loja`, chave
`principal`, versão inteira e timestamps. Reutilizar `user` para nome da conta.
Configuração inicial ausente retorna estado `nao_configurada`, sem criar
dados fictícios ou salvar automaticamente ao abrir a página.

Validar limites no servidor: nome de exibição/nome pessoal 1–120 caracteres,
telefone opcional com formato normalizado e até 20 caracteres, endereço
opcional até 300 caracteres. Tratar texto como texto, não HTML. Não solicitar
dados fiscais ou bancários nesta versão. Recusar campos desconhecidos.
Mudança de nome da loja deve refletir em cabeçalhos identificados como dados
da loja; não altera automaticamente o logo ou nomes técnicos da aplicação.

`PATCH /me` nunca aceita ID de outro usuário, e-mail, perfil ou estado. E-mail
é somente leitura nesta entrega. Alteração de senha usa o fluxo existente,
sem recuperar ou exibir a senha atual. A confirmação neutra de recuperação
continua aplicável, sem revelar se um endereço está cadastrado.

Escritas exigem versão esperada e retornam 409 em conflito. Atualização e
evento de auditoria são atômicos; registrar ator, seção, campos alterados e
horário sem credenciais. O frontend só confirma sucesso após resposta válida.

## Integration diagnostics

Exibir Xano acessível/indisponível e Asaas configurado/não configurado/
indisponível, sempre com horário. Configurado significa presença e validade
estrutural das variáveis no servidor, não pagamento homologado. Se houver
consulta real ao Asaas, fazê-la no Xano, somente leitura, com timeout e limite
de frequência; não disparar cobrança, chave Pix, estorno ou reenvio de webhook.
Recusar acesso ao diagnóstico administrativo para operadores.

Retornar apenas estados permitidos e ambiente, nunca chave parcial, tamanho
de segredo, token, cabeçalho bruto, resposta completa do provedor ou arquivos
de ambiente. Falha de consulta não deve ser exibida como integração saudável.
Produção permanece bloqueada pela homologação Asaas, sem botão de liberação.

Desconto aparece como regra somente leitura: 14% para cliente com
`esta_registrado=true`, sem mínimo. Esta tela não altera cotação, reservas,
faturas, valor de vendas ou método efetivamente pago.

## Validation and rollout

Validar escrita e leitura em nova sessão, proibição de alterar outro perfil,
negação administrativa para operador, conflitos de versão, auditoria e falha
de rede sem sucesso falso. Verificar ausência de segredos nas respostas,
logs e estado público Reflex. Antes de habilitar o menu, publicar guarda e
contratos no Xano, migrar o registro inicial explicitamente e homologar.
