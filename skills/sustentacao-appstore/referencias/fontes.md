# Fontes da sustentação AppStore

## Documentação pública (docs.appmax.com.br)

É a documentação que o parceiro lê. Os links que vão na resposta saem daqui.

- **Índice para leitura por IA:** <https://docs.appmax.com.br/llms.txt>. Cada página tem versão em markdown com `.md` no fim da URL, como `https://docs.appmax.com.br/guides/faq.md`. Existe também o `llms-full.txt` (cerca de 580 mil caracteres): só use para procurar um termo, nunca para ler inteiro.
- **Repositório:** a doc pública tem repositório próprio (a wiki indica qual). É por ele que se sugere mudança na doc pública. Se a pessoa tiver um clone local, use-o; senão, a sugestão diz o caminho do arquivo no repositório.
- **Versão em inglês:** `/en/`.

| Tema | Páginas mais usadas |
| --- | --- |
| Começo | `/guides/por-onde-comecar`, `/quickstart`, `/guides/conceitos`, `/guides/faq` |
| Credenciais e instalação | `/guides/autenticacao`, `/guides/instalacao`, `/guides/meus-tokens`, `/guides/callback-instalacao`, `/guides/reaproveitar-loja`, `/guides/automatizar-criacao-credenciais`, `/guides/external-id`, `/guides/criar-aplicativo`, `/guides/identificadores-do-app`, `/guides/validar-url`, `/guides/implementar-url-validacao`, `/guides/publicacao-producao` |
| Ambientes | `/guides/ambientes`, `/guides/rate-limit` |
| Pedidos e clientes | `/api-reference/orders/criar-pedido`, `/consultar-pedido`, `/calculo-valor`, `/upsell`, `/codigo-rastreio`, `/guides/status-pedidos`, `/api-reference/customers/criar-atualizar` |
| Pagamentos | `/api-reference/payments/visao-geral`, `/cartao-credito` (com cartões de teste), `/pix`, `/boleto`, `/parcelas`, `/apple-pay`, `/apple-pay-dominio`, `/apple-pay-appmax-js`, `/google-pay`, `/guides/appmax-js`, `/guides/calculo-parcelas` |
| Assinaturas | `/api-reference/subscriptions/...`: criar, consultar, listar, pausar, reativar, cancelar, alterar dia, periodicidade, forma de pagamento, produtos e descontos por ciclo |
| Split | `/guides/split-pagamentos`, `/guides/split-status`, `/guides/bancos-homologados`, `/guides/split-perguntas-frequentes`, `/api-reference/split/...` (recebedor, facematch, split de pedido, saldos, antecipação, saque) |
| Webhooks | `/guides/webhooks` (inclui teste no sandbox) |
| Estornos e links | `/api-reference/refunds/criar-estorno`, `/api-reference/payment-links/...` |
| Erros | Códigos HTTP em `/api-reference/introduction`, erros de credencial em `/guides/autenticacao` e erros de webhook no FAQ |

Pontos que a doc fixa e que aparecem muito na sustentação:

- **URLs de sandbox:** auth `auth.sandboxappmax.com.br`, API `api.sandboxappmax.com.br`, script `scripts.sandboxappmax.com.br/appmax.min.js` e autorização no painel de sandbox.
- **URLs de produção:** auth `auth.appmax.com.br`, API `api.appmax.com.br`, script `scripts.appmax.com.br/appmax.min.js` e autorização em `admin.appmax.com.br`.
- **Troca de ambiente:** exige trocar o script e o `external_id`. Se só um deles mudar, a tokenização devolve `404 Merchant not found`.
- **Token:** `client_credentials`, com validade de 1 hora e sem refresh token: gera-se outro com as mesmas credenciais.
- **Dois pares de credenciais:** o do app (só para a instalação) e o do merchant (para as operações, válido até a desinstalação).
- **Formato:** valores em centavos e respostas dentro de `data`.

### Páginas ocultas

Não aparecem na navegação e só se acessam pelo link direto. A lista atual está no Confluence, na página "Documentações Ocultas". Releia a página antes de enviar um desses links.

- Envie só quando o parceiro precisar.
- Oculto não é privado: qualquer um com o link lê.
- A página avisa quando um grupo de rotas pode sair do ar no próximo deploy. Confirme com o time antes de mandar um desses links.

## Confluence do time

Busque pelo título, no espaço do time que a wiki indica (CQL `type = page AND title ~ "<título>"`), e leia com a ferramenta do MCP da Atlassian que lê página do Confluence. Os nomes das ferramentas variam entre conectores.

| Página | Quando abrir |
| --- | --- |
| Resolução de tarefas Appstore | Base de casos resolvidos: token de cartão reaproveitado, app privado, pagamento no sandbox, credenciais que não aparecem, webhooks parados, onboarding, site arquivado, bloqueios, integrações de terceiros. |
| Split de Pagamento | Qualquer dúvida de split: regra no painel x API, assinatura, estorno com `refund_charge_percentage`, 403 ao criar recebedor. Tem respostas-modelo. |
| Resolução de problemas com Apple Pay | Registro de domínio, `.well-known`, timeout no registro, IPs de verificação da Apple. |
| Documentações Ocultas | Antes de mandar link oculto ao parceiro. |

Essas páginas citam outras (bloqueios na AppStore, credenciais e permissões no sandbox, publicação de aplicativos). Quando a página traz um procedimento em produção, apresente-o como proposta para quem tem acesso. Não o execute.

## Chatwoot

| Instância | MCP |
| --- | --- |
| Hubmax (suporte Appmax) | `chatwoot-hubmax` |
| AppStore | `chatwoot-appstore` |

Os dois MCPs só leem. O endereço de cada instância fica no `.env` de quem usa, e o `url` que o `get_conversation` devolve diz de qual instância é o link. A resposta é colada no Chatwoot por uma pessoa.

## Sistemas, repositórios, bancos e logs

Ficam na wiki do time, no contexto da AppStore, como manda a investigar-sus: quais sistemas e repositórios participam, os índices de log de cada um, as conexões de banco (produção e sandbox), o fuso de cada banco e os casos conhecidos. Este repositório é público e não guarda esses dados.

Nome de arquivo, classe, tabela ou repositório fica na análise interna, nunca na resposta ao parceiro.
