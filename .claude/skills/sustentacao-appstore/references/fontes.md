# Fontes da sustentação AppStore

## Documentação pública (docs.appmax.com.br)

É a documentação que o parceiro lê. Os links que vão na resposta saem daqui.

- **Índice para leitura por IA:** <https://docs.appmax.com.br/llms.txt>. Cada página tem versão em markdown com `.md` no fim da URL, como `https://docs.appmax.com.br/guides/faq.md`. Existe também o `llms-full.txt` (cerca de 580 mil caracteres): só use para procurar um termo, nunca para ler inteiro.
- **Repositório:** `appmax-space/appstore-doc`. É por ele que se sugere mudança na doc pública. Se a pessoa tiver um clone local, use-o; senão, a sugestão diz o caminho do arquivo no repositório.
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

- **URLs de sandbox:** auth `auth.sandboxappmax.com.br`, API `api.sandboxappmax.com.br`, script `scripts.sandboxappmax.com.br/appmax.min.js` e autorização no Breaking Code.
- **URLs de produção:** auth `auth.appmax.com.br`, API `api.appmax.com.br`, script `scripts.appmax.com.br/appmax.min.js` e autorização em `admin.appmax.com.br`.
- **Troca de ambiente:** exige trocar o script e o `external_id`. Se só um deles mudar, a tokenização devolve `404 Merchant not found`.
- **Token:** `client_credentials`, com validade de 1 hora e sem refresh token: gera-se outro com as mesmas credenciais.
- **Dois pares de credenciais:** o do app (só para a instalação) e o do merchant (para as operações, válido até a desinstalação).
- **Formato:** valores em centavos e respostas dentro de `data`.

### Páginas ocultas

Não aparecem na navegação e só se acessam pelo link direto. A lista atual está no Confluence, na página [Documentações Ocultas](https://tecnologia-appmax.atlassian.net/wiki/spaces/JIMEA/pages/2671411207). Releia a página antes de enviar um desses links.

- Envie só quando o parceiro precisar.
- Oculto não é privado: qualquer um com o link lê.
- As rotas `/api-reference/p/...` (marketplace e recebedores) podem sair do ar no próximo deploy. Confirme com o time antes de mandar.

## Confluence do time (espaço JIMEA)

Leia pela ferramenta de ler página por id do MCP da Atlassian (no conector oficial, `getConfluenceContent`, com cloudId `tecnologia-appmax.atlassian.net`, `detail: full` e `content_format: markdown`). Os nomes das ferramentas podem variar entre conectores; procure a que lê página do Confluence por id.

| Página | Id | Quando abrir |
| --- | --- | --- |
| Resolução de tarefas Appstore | 2513207399 | Base de casos resolvidos: token reaproveitado, app privado, pagamento no sandbox, credenciais sumidas, webhooks parados, onboarding, site arquivado, bloqueios, Bling. |
| Split de Pagamento | 2912419874 | Qualquer dúvida de split: regra x API, assinatura, estorno com `refund_charge_percentage`, 403 ao criar recebedor. Tem respostas-modelo. |
| Resolução de problemas com Apple Pay | 2688352257 | Registro de domínio, `.well-known`, timeout no Checkout, IPs da Apple. |
| Documentações Ocultas | 2671411207 | Antes de mandar link oculto ao parceiro. |

Outras páginas que essas citam: Bloqueios na Appstore, Guia para Configuração Manual de Credenciais e Permissões (Produção para BC Sandbox) e Publicação de Aplicativos (Sandbox e Produção). Para procurar mais, use a busca do Confluence no espaço JIMEA.

## Banco (MCP `dbeaver-db`)

Os nomes das conexões são os que cada pessoa deu no próprio DBeaver. Rode `list_connections` e procure pela função; a tabela mostra os nomes mais comuns no time.

| Função | Nome comum | Como reconhecer |
| --- | --- | --- |
| Produção da plataforma: pedidos, sites, companies, apps instalados, split, assinaturas | `sistema` | Banco `sistema`, host de produção |
| Produção da api-appbox (API da AppStore) | `api_appbox_producao` | Banco `api_appbox_producao` |
| Produção do Apphook (webhooks) | `apphook_prod` | Banco `api_apphook_producao` |
| Sandbox (Breaking Code): empresas e credenciais de teste | `breaking_code` | Banco `breaking_code`, host de homologação |
| Homologação e local, para comparar | `*_hml`, `*_local` | Palavra hml, homolog, develop ou local no nome ou no host |

Conexões com túnel SSH no DBeaver e PostgreSQL de produção não são aceitas pelo MCP; `list_connections` marca essas com `suportado: false`.

Tabelas que a documentação do time já usa: `orders`, `site`/`sites`, `companies`, `company`, `users`, `app_site_client`, `app_sites`, `appstore_company_blocked_list`, `appstore_site_blocked_list`, `companies_accreditation_status`, `calls`, `customers`. Rode `describe_table` antes, porque os nomes variam entre os bancos.

## Logs (MCP `elasticsearch`)

| Serviço | Índices (produção) |
| --- | --- |
| Sistema (Laravel) | `laravel-sistema-logstash`, `nginx-sistema-logstash`, `nginx-error-sistema-logstash`, `php-fpm-sistema-logstash` |
| API da AppStore (api-appbox) | `api-appbox-php-api-appstore-producao-filebeat-8.10.4`, `api-appstore-php-api-appstore-producao-filebeat-8.10.4`, `api-appstore-nginx-api-appstore-producao-filebeat-8.10.4`, `api-appstore-supervisor-api-appstore-producao-filebeat-8.10.4` |
| Apphook (webhooks) | `api-apphook-php-api-apphook-producao-filebeat-8.10.4`, `api-apphook-consumer-api-apphook-producao-filebeat-8.10.4`, `api-apphook-queue-consumer-api-apphook-producao-filebeat-8.10.4`; para todos de uma vez, `api-apphook-*` |
| Checkout | `api-checkout-max-php-api-checkout-max-producao-filebeat-8.10.4`; consumers em `api-checkout-max-process-*` e `api-checkout-max-queue-*` |

Os nomes com versão (`filebeat-8.10.4`) mudam quando a infraestrutura atualiza: confirme com `list_indices` (`pattern: "*apphook*"`). Padrão com curinga precisa de ao menos 8 caracteres fixos antes do `*`, e `*sistema*` só serve como `pattern` do `list_indices`, nunca como `index`. Para homologação, troque `producao` por `homolog` ou `develop`.

## Chatwoot

| Instância | Host | MCP |
| --- | --- | --- |
| Hubmax (suporte Appmax) | `chatwoot.dados.appmax.io` | `chatwoot-hubmax` |
| AppStore | `chatw.contato-lojavirtual.com` | `chatwoot-appstore` |

Os dois MCPs só leem. A resposta é colada no Chatwoot por uma pessoa.

## Repositórios

Os repositórios ficam na organização `appmax-space` no GitHub. Use o clone local quando a pessoa tiver um (pergunte onde ficam os projetos, se não souber). Sem clone, siga com a documentação e os logs e diga que o código não foi conferido.

| Repositório | O que é |
| --- | --- |
| `sistema` | Plataforma principal (Laravel). `/v1/*` do API Gateway vira `/v4/*` aqui. Pastas `app/Services/Appstore`, `app/Services/Apphook`, `app/Services/Subscription`, `app/Entities/SplitOrder`. |
| `api-appbox` | API da AppStore. |
| `api-apphook` | Envio de webhooks (RabbitMQ). |
| `api-checkout-max` | Checkout, inclusive Apple Pay. |
| `api-transaction-manager` | Transaction Manager (cartão). |
| `appstore-auth-management`, `spa-appstore-authorization` | Autorização e instalação de apps. |
| `spa-appbox`, `appmax-client-vue3` | Fronts. |
| `appmax-fingersecurity` | Appmax JS (script de segurança e tokenização). |
| `terraform-api-gateway-cognito` | API Gateway (rotas `/v1`). |
| `appstore-doc` | Documentação pública. |
| `appstore-demo-nextjs` | Projeto de exemplo de integração. |

Leia o código para confirmar uma regra. Nome de arquivo, classe ou tabela fica na análise interna, nunca na resposta ao parceiro.
