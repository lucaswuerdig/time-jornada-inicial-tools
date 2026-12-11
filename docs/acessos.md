# Acessos do Claude Code

Este guia explica como dar ao Claude Code os mesmos acessos que o time usa no dia a dia: logs de produção, réplica do banco, GitLab, Slack, Shopify Dev e os sandboxes. A configuração é feita pelo próprio Claude, com a skill `/jornada:configurar-acessos`, e cada pessoa usa a própria credencial.

## Para começar

1. Instale o plugin `jornada`, como o [README](../README.md#instalação) explica. A `configurar-acessos` e as skills de uso de cada acesso vêm com ele.
2. Na pasta do repositório em que você vai investigar, peça ao Claude "configure meus acessos" ou rode `/jornada:configurar-acessos`. Os servidores de logs e de banco ficam só nesse repositório, porque leem dados de produção; em outro, rode a skill de novo, ou peça para valerem em todos os projetos. Para um acesso só, use `/jornada:configurar-acessos gitlab`, por exemplo.
3. O Claude mostra o que já está pronto e o que falta, diz o que vai mudar na sua máquina e só segue com o seu aceite.
4. Ele copia os endereços da wiki do time, que é privada. Para isso, você precisa de acesso à wiki, ou de alguém do time que passe os endereços.
5. Quando ele pedir, preencha o arquivo de credencial no seu editor. Nos acessos com login pelo navegador, faça o login.
6. Abra uma sessão nova do Claude Code. Os servidores MCP só carregam na abertura da sessão.

## O que cada acesso dá

| Acesso | O que o Claude passa a fazer | Skill de uso | Você precisa ter |
| --- | --- | --- | --- |
| Logs de produção (`elasticsearch` e `kibana-read`) | Investigar erros, casos de cliente e a saúde de um deploy pelos logs do sistema | `consultar-logs` | Login no Kibana pelo Keycloak, para criar a sua API key; Docker; Node 18+ |
| Réplica do MySQL (`mysql-readonly`) | Consultar o estado atual de pedidos, sites, carrinhos e transações | `consultar-banco` | Usuário de leitura da réplica; NetBird; Node 18+ |
| GitLab (`gitlab`) | Ler MRs, pipelines, logs de job e arquivos; abrir e comentar MR com a sua confirmação | `usar-gitlab` | Conta no GitLab da Plataforma; NetBird |
| Slack (conector do claude.ai) | Ler canais, threads e buscas para trazer contexto | `ler-slack` | Conta do Claude da empresa com o Slack conectado |
| Sandboxes (SSH) | Entrar nos sandboxes por atalho, rodar tinker e ler log | `acessar-sandbox` | Usuário SSH criado pelo SRE; NetBird |
| Shopify Dev (`shopify-dev-mcp`) | Consultar a documentação da Shopify e validar GraphQL | Nenhuma | Node 18+ |

O Jira fica de fora porque o `/jornada:setup` já configura o MCP oficial da Atlassian. NetBird, Docker e Node não são instalados pela skill: ela diz o que falta.

O `/jornada:setup` também configura o servidor `elasticsearch`, para a investigação de sustentação. As duas skills usam a mesma imagem e o mesmo arquivo, o `~/.es-mcp.env`: se você já configurou por uma, a outra aproveita e só completa o que falta, como o `kibana-read`. A única diferença está na receita da API key: a da `configurar-acessos` inclui a leitura do space do time no Kibana, que o `kibana-read` precisa.

## Onde fica cada coisa

| O quê | Onde | Quem mexe |
| --- | --- | --- |
| Endereços (Elastic, Kibana, réplica, GitLab) e IPs dos sandboxes | Na wiki do time, que é privada | O time, pelo fluxo da wiki |
| A sua cópia dos endereços | `~/.config/appmax-mcp/enderecos.env` e `sandboxes.tsv` | A skill, a partir da wiki, com o seu aceite |
| Versões fixas dos servidores | Lançadores em `skills/configurar-acessos/mcp/` | O time, por PR |
| Cópia dos lançadores, que os servidores usam | `~/.config/appmax-mcp/lancadores/` | A skill, a partir do plugin |
| Endereço e API key do Elastic | `~/.es-mcp.env` (600), o mesmo do `/jornada:setup` | Você; a skill só grava o endereço e, a seu pedido, a chave copiada |
| Suas outras credenciais | `~/.config/appmax-mcp/` (pasta 700, arquivos 600) | Só você |
| Travas de permissão | `settings.json` da sua pasta pessoal, a partir do `permissoes.json` | A skill, com o seu aceite |
| Atalhos dos sandboxes | Um bloco entre marcadores no fim do `~/.ssh/config` | A skill, com o seu aceite |

A credencial nunca passa pelo Claude. Ele cria o arquivo modelo, você preenche (no Elastic, um script grava a chave direto da área de transferência), e os servidores leem direto do arquivo. Para saber se está preenchido, o Claude usa um script que só responde sim ou não. GitLab e Slack nem usam arquivo: o login é pelo navegador.

Os servidores apontam para a cópia em `~/.config/appmax-mcp/lancadores/`, e não para o plugin, porque a pasta do plugin muda a cada atualização e o Claude Code guarda o caminho de cada servidor.

Os endereços não ficam neste repositório porque ele é público. Quando um endereço ou um IP mudar, o conserto é na wiki; quando uma versão mudar, é um PR aqui. Nos dois casos, depois rode `/jornada:configurar-acessos`: ele atualiza a sua cópia dos endereços, a dos lançadores e o bloco do `~/.ssh/config`, sem reconfigurar os servidores.

## Como a leitura é garantida

| Acesso | Barreira no servidor | Barreira no Claude Code | Regra de uso |
| --- | --- | --- | --- |
| Réplica do MySQL | A réplica recusa escrita (`read_only=1`) | Escrita desligada no lançador | Limite de 40 s por consulta e filtro por índice |
| Elasticsearch | A API key é criada só de leitura (`read` e `view_index_metadata`) | Nenhuma: as ferramentas do servidor só leem | Janela curta e só leitura |
| Kibana | A mesma chave, só com `space_read` no space do time | Deny nas 5 ferramentas que alteram saved objects ou chamam a API livre | Janela curta e só leitura |
| GitLab | As permissões da sua conta | Deny em merge, pipeline, job, commit pela API e fork; confirmação para MR, comentário e issue | Merge e deploy seguem o fluxo humano |
| Slack | O conector tem escopo de escrita | Deny nas 15 ferramentas de escrita | Só leitura; quem posta é você |
| Sandboxes | As permissões do seu usuário SSH | Nenhuma | Combinar antes de mexer num ambiente compartilhado |

### A chave do Elastic

Desde 27/11/2026, o login nos Kibanas da Elastic Cloud é pelo Keycloak, com a conta Google da empresa, e não existe mais usuário com senha. Para os servidores MCP, cada pessoa cria a própria API key no Kibana de produção. O Claude mostra o passo a passo: entrar pelo Keycloak, abrir a tela de API keys **dentro do space do time** (fora dele, o Kibana diz que você não tem permissão), criar a chave com validade de 90 dias e com o bloco de privilégios só de leitura, e copiar o valor Encoded.

A chave nunca passa pelo chat nem pela linha de comando. Com o valor copiado, o Claude roda um script que lê da área de transferência, grava no `~/.es-mcp.env` (sem aspas, porque o Docker lê o arquivo ao pé da letra) e limpa a área de transferência. Depois, o mesmo script confere se a chave se autentica, quando ela vence e se ela lê mas não escreve.

Quando a chave estiver perto de vencer, peça ao Claude para renovar. O passo a passo é o mesmo, e no fim a chave antiga é invalidada.

## Quando algo não funciona

Peça ao Claude "meu acesso ao <x> não funciona". A skill roda a checagem, testa o servidor e mostra a causa. Os casos mais comuns estão em [problemas.md](../skills/configurar-acessos/referencias/problemas.md): sessão aberta antes da configuração, endereço que ainda não veio da wiki, NetBird desconectada, Docker fechado, Node fora do PATH e IP de sandbox que mudou.
