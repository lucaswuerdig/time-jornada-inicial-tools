---
name: configurar-acessos
description: Configura, confere e testa na máquina de quem desenvolve os acessos que o time usa pelo Claude Code: logs de produção (Elasticsearch e Kibana), réplica de leitura do MySQL, GitLab, Slack, Shopify Dev e SSH dos sandboxes. Usa a credencial da própria pessoa sem nunca ver nem gravar o valor, e aplica as travas de só leitura. Use quando alguém pedir para configurar, instalar, conectar, testar ou consertar um desses acessos ou um MCP do time, quando uma ferramenta deles não aparecer na sessão, ou com /jornada:configurar-acessos [elastic|mysql|gitlab|slack|sandbox|shopify-dev].
argument-hint: "[elastic|mysql|gitlab|slack|sandbox|shopify-dev]"
---

# Configurar acessos

Esta skill prepara os acessos de quem desenvolve. Os endereços são iguais para todo o time, mas são internos: ficam na wiki do time, que é privada, e a skill copia de lá para arquivos da pessoa. A credencial é de cada pessoa: o Claude cria um arquivo modelo, a pessoa preenche no editor dela, e os servidores leem de lá. Onde existe login pelo navegador (GitLab e Slack), nem arquivo existe.

Explique cada passo em linguagem simples, diga o que vai mudar na máquina antes de mudar e não peça para a pessoa rodar comandos que você mesmo consegue rodar.

## Os acessos

| Acesso | Para que serve | Como autentica | Depende de | Passo a passo |
| --- | --- | --- | --- | --- |
| `elastic`: servidores `elasticsearch` e `kibana-read` | Ler os logs de produção | API key pessoal só de leitura, criada pela pessoa no Kibana (login pelo Keycloak), em `~/.es-mcp.env`, o mesmo arquivo do `/jornada:setup` | Docker e Node | [referencias/elastic.md](referencias/elastic.md) |
| `mysql`: servidor `mysql-readonly` | Consultar a réplica de leitura de produção | Usuário de leitura da réplica, em `mysql-readonly.env` | NetBird e Node | [referencias/mysql.md](referencias/mysql.md) |
| `gitlab`: servidor `gitlab` | MRs, pipelines, logs de job, arquivos e issues | OAuth no navegador, sem token | NetBird | [referencias/gitlab.md](referencias/gitlab.md) |
| `slack`: conector `claude.ai Slack` | Ler canais, threads e buscas | Login no claude.ai | Conta do Claude da empresa | [referencias/slack.md](referencias/slack.md) |
| `sandbox`: atalhos no `~/.ssh/config` | SSH nos sandboxes do sistema | Chave SSH da pessoa | NetBird e usuário criado pelo SRE | [referencias/sandbox.md](referencias/sandbox.md) |
| `shopify-dev`: servidor `shopify-dev-mcp` | Documentação da Shopify e validação de GraphQL | Nenhuma | Node | [referencias/shopify-dev.md](referencias/shopify-dev.md) |

O Jira não está aqui porque o `/jornada:setup` já configura o MCP oficial da Atlassian. O setup também configura o servidor `elasticsearch`, para a investigação de sustentação: as duas skills dividem esse servidor e o `~/.es-mcp.env`, e o que uma configurou a outra aproveita.

Cada acesso tem uma skill de uso com as regras e as armadilhas que o time já aprendeu: `consultar-logs`, `consultar-banco`, `usar-gitlab`, `ler-slack` e `acessar-sandbox`. Esta skill só configura.

## Onde fica cada coisa

- **A pasta desta skill** é `${CLAUDE_PLUGIN_ROOT}/skills/configurar-acessos`, dentro do plugin. Confira que `${CLAUDE_PLUGIN_ROOT}/skills/configurar-acessos/checar.sh` existe. Se não existir, a skill não está rodando a partir do plugin: oriente a instalar o plugin `jornada` como o README do repositório explica, e pare. No texto abaixo e nas referências, essa pasta aparece como `$S`. Cada comando roda num terminal novo, onde `$S` não existe: troque pelo caminho completo antes de rodar.
- **Servidores MCP** não apontam para `$S`. A pasta do plugin muda a cada atualização, porque a versão faz parte do caminho, e o Claude Code guarda o caminho absoluto de cada servidor. Por isso o `lancadores.py` copia os lançadores de `$S/mcp/` para `~/.config/appmax-mcp/lancadores/`, e os servidores apontam para essa cópia. Depois de atualizar o plugin, a pessoa roda esta skill de novo: o `checar.sh` mostra os lançadores desatualizados, e a atualização não exige reconfigurar os servidores. Nas referências, ela aparece como `<lancadores>`: use o caminho que o `lancadores.py checar` informa.
- **Credenciais** ficam em `~/.config/appmax-mcp/`, ou na pasta de `APPMAX_MCP_DIR`: pasta com permissão 700 e arquivos com 600. Nunca dentro de um repositório. O Elastic é a exceção: o endereço e a API key ficam no `~/.es-mcp.env`, onde o `/jornada:setup` também procura. O Docker lê esse arquivo ao pé da letra, então ele não tem aspas.
- **Endereços** ficam na wiki do time. A skill copia para `~/.config/appmax-mcp/enderecos.env` e `sandboxes.tsv`, e para a linha `ES_URL` do `~/.es-mcp.env`, como explica [referencias/wiki.md](referencias/wiki.md). Eles não são segredo e podem ser lidos e mostrados. Quando um mudar, o conserto é na wiki; depois, a pessoa roda esta skill de novo.

## Passo a passo

### 1. Veja o estado

```bash
bash "${CLAUDE_PLUGIN_ROOT}/skills/configurar-acessos/checar.sh"
```

O script só lê. Ele pode levar alguns segundos, porque o `claude mcp list` inicia os servidores para testar a conexão.

| Linha | Significado |
| --- | --- |
| `ferramenta netbird conectada`, `desconectada` ou `ausente` | A VPN que o GitLab, a réplica e os sandboxes exigem. |
| `ferramenta docker rodando`, `parado` ou `ausente` | O `elasticsearch` roda em contêiner. Parado não é problema: o lançador abre o OrbStack ou o Docker Desktop. |
| `ferramenta node ok` ou `ausente` | Node 18 ou mais novo, achado também pelo nvm. |
| `ferramenta claude ok <caminho>` ou `ausente` | O comando `claude`, usado para adicionar os servidores. Se `claude` não existir no terminal, rode os comandos com esse caminho. Se o caminho estiver dentro de `.nvm`, ponha a pasta dele no começo do PATH: `PATH="$(dirname <caminho>):$PATH" <caminho> mcp add ...`. |
| `enderecos ok`, `faltando` ou `incompleto faltam=<variáveis>` | Os endereços copiados da wiki para o `enderecos.env`. Sem eles, só o `shopify-dev`, o Slack e o `elasticsearch` já configurado pelo setup funcionam. |
| `credencial <arquivo> ok` | O arquivo existe, está preenchido e com permissão 600. O do Elastic é o `~/.es-mcp.env`. |
| `credencial <arquivo> faltando`, `vazia` ou `permissao-aberta` | Falta criar, falta a pessoa preencher, ou falta `chmod 600`. |
| `credencial elastic sem-url` | O `~/.es-mcp.env` existe, mas sem o `ES_URL`: falta copiar o endereço da wiki. |
| `credencial elastic aspas` | Um valor está entre aspas. O Docker lê o arquivo ao pé da letra, e as aspas quebram a chave. |
| `credencial elastic senha-antiga` | O arquivo só tem usuário e senha, e esse login acabou em 27/11/2026. Falta criar a API key. |
| `credencial elastic formato-invalido` | A chave não é o valor Encoded: em geral, colaram o formato Beats, o Logstash ou o JSON. |
| `lancadores ok <pasta>` | A cópia fixa dos lançadores existe e bate com o plugin. |
| `lancadores faltando` ou `desatualizado` | Falta instalar a cópia, ou o plugin foi atualizado e a cópia ficou para trás. |
| `mcp <servidor> nosso <status>` | Configurado por esta skill. O status vem do `claude mcp list`. |
| `mcp elasticsearch setup <status>` | Registrado pelo `/jornada:setup`, com a mesma imagem e o mesmo `~/.es-mcp.env`. Vale como pronto. |
| `mcp <servidor> antigo <status>` | Configurado por esta skill antes do plugin: aponta para uma cópia da skill que muda de lugar ou foi apagada. Falta apontar para os lançadores. |
| `mcp <servidor> outro <status>` | Existe um servidor com esse nome, mas configurado de outro jeito. |
| `mcp <servidor> faltando` | Não configurado. |
| `mcp sem-cli` ou `mcp lista-erro` | Não foi possível listar os servidores. Não adicione nada às cegas. |
| `conector slack conectado`, `autenticar`, `falha` ou `faltando` | Estado do conector do Slack do claude.ai. |
| `permissoes <integração> aplicadas`, `parciais` ou `faltando` | Travas de só leitura no `settings.json`. `pessoa=<n>` conta as que a pessoa deixou mais abertas de propósito. |
| `ssh sandboxes ok`, `faltando` ou `desatualizado` | Atalhos no `~/.ssh/config`. `desatualizado` quer dizer que algum IP mudou na lista da pessoa. |
| `ssh sandboxes sem-lista` | Falta copiar a lista de sandboxes da wiki. |
| `ssh sobrescrito <atalho>` | Outra regra do `~/.ssh/config`, como um `Host *` com `User`, vence a do bloco. |
| `alcance <destino> ok`, `sem-rota` ou `sem-endereco` | Se a porta abre desta máquina. `sem-rota` no GitLab ou na réplica quase sempre é NetBird desconectada, ou rota ainda não liberada pelo SRE. `sem-endereco` quer dizer que o endereço ainda não veio da wiki. |

### 2. Combine o que fazer

Se a pessoa pediu um acesso específico, foque nele. Senão, mostre uma tabela curta com cada acesso, o estado e o que falta, e pergunte quais ela quer. Nem todo mundo precisa de tudo: quem não mexe nos apps Shopify não precisa do `shopify-dev`, por exemplo.

Antes de mudar qualquer coisa, diga onde vai mexer: na configuração de MCP do Claude Code (escopo local deste repositório, ou de usuário se a pessoa pedir), em `~/.config/appmax-mcp/`, no `~/.es-mcp.env`, no `settings.json` e no `~/.ssh/config`. Só siga depois do aceite.

### 3. Copie os endereços da wiki

Com `enderecos faltando` ou `incompleto`, `credencial elastic faltando` ou `sem-url`, ou `ssh sandboxes sem-lista`, siga [referencias/wiki.md](referencias/wiki.md) para os acessos escolhidos: achar a wiki, ler os endereços, mostrar à pessoa e gravar. O `shopify-dev` e o Slack não precisam de endereço. Se a pessoa não tiver a wiki e não souber os endereços, configure o que não depende deles e diga o que ficou para depois.

### 4. Configure cada acesso

Siga a referência de cada acesso escolhido. Antes de adicionar ou testar um servidor que roda na máquina (`elasticsearch`, `kibana-read`, `mysql-readonly` ou `shopify-dev-mcp`), instale os lançadores quando estiverem `faltando` ou `desatualizado`:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/configurar-acessos/lancadores.py" instalar
```

A cópia é da skill e é substituída inteira a cada atualização. Os servidores já configurados passam a usar a versão nova quando sobem de novo, sem precisar adicioná-los outra vez.

Para os servidores MCP, valem estas regras em todas as referências:

- **`faltando`:** adicione com o comando da referência. O `elasticsearch`, o `kibana-read` e o `mysql-readonly` vão no escopo local (`-s local`), que vale só no repositório em que o Claude Code foi aberto: eles leem logs e banco de produção e não precisam estar em todo projeto. Rode a skill de dentro do repositório em que a pessoa vai investigar. Fora de um repositório git, o escopo local vale só na pasta exata. Em outro repositório, o `checar.sh` volta a mostrar `faltando`, e é o esperado: adicione lá também. Se a pessoa pedir para valer em todos os projetos, troque `-s local` por `-s user`. O `gitlab` e o `shopify-dev-mcp` ficam no escopo de usuário, como nas referências deles, porque não tocam dado de produção.
- **`setup`:** só no `elasticsearch`, registrado pelo `/jornada:setup`. Também está pronto: não remova e não adicione de novo. Siga para o que falta, como o `kibana-read`, as travas e o teste.
- **`nosso`:** já está configurado. Não adicione de novo. Se o status mostrar falha, veja [referencias/problemas.md](referencias/problemas.md).
- **`antigo`:** instale os lançadores, remova o servidor com `claude mcp remove <servidor>` e adicione de novo com o comando da referência, no mesmo escopo de antes: a mensagem da remoção diz de qual saiu (`local config` ou `user config`). Se o nome existir em mais de um escopo, o Claude Code não remove e lista os comandos com `-s` de cada um. A credencial fica onde está.
- **`outro`:** existe um servidor com esse nome, por exemplo criado à mão antes desta skill. Não remova nem substitua sem o aceite da pessoa. Diga que ele existe e qual é o status, mas não mostre o comando dele, que pode ter token. Se ela quiser trocar pelo do time, remova com `claude mcp remove <servidor>`; se o nome existir em mais de um escopo, o Claude Code não remove e lista os comandos com `-s` de cada um. As travas do `settings.json` usam o nome do servidor, então um servidor com outro nome fica sem elas.

### 5. Teste

Para os servidores que rodam na máquina:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/configurar-acessos/testar.py" <elasticsearch|kibana-read|mysql-readonly|shopify-dev-mcp>
```

O teste sobe o servidor do mesmo jeito que o Claude Code, lista as ferramentas e faz uma chamada inofensiva que confere credencial e rede. Na primeira vez, baixa a imagem ou o pacote e pode levar até dois minutos. Por isso, rode antes de a pessoa abrir a sessão nova: o download não come o tempo que o Claude Code dá para o servidor subir.

| Linha | Significado |
| --- | --- |
| `handshake ok` e `ferramentas <n>` | O servidor sobe. |
| `chamada ok` | Credencial e rede funcionando. |
| `chamada erro <mensagem>` | Subiu, mas a chamada falhou. Em geral é credencial errada (401) ou rede (timeout). |
| `chamada alerta` | Só no `mysql-readonly`: o servidor não respondeu `read_only=1`. Pare, remova o servidor e avise a pessoa: aquilo não é a réplica. |
| `falhou <motivo>` | Não subiu. O motivo é a mensagem do lançador. |

O GitLab e o Slack são testados na sessão nova, como diz a referência de cada um. Os sandboxes têm teste próprio no `ssh_sandboxes.py`.

### 6. Feche

Resuma em poucas linhas:

- o que foi configurado, o que já estava pronto e o que a pessoa preferiu não configurar;
- o que ainda depende dela: preencher um arquivo, fazer o login no navegador, pedir rota ou usuário ao SRE;
- que os servidores novos só aparecem numa **sessão nova** do Claude Code;
- um pedido para testar cada acesso na sessão nova, por exemplo: "quantas linhas o sistema logou nos últimos 15 minutos?", "rode SELECT 1 na réplica", "liste meus MRs abertos no GitLab", "resuma as últimas mensagens do canal X no Slack", "rode hostname no sandbox-dev".

Se algum passo falhou, mostre o erro e diga o que não foi feito. Não descreva como pronto o que não foi.

## Regras

- **A credencial nunca passa pelo Claude.** Não peça, não leia e não imprima. Para saber se um arquivo está preenchido, use o `checar.sh`, que só responde preenchido ou vazio. Não use `cat`, `grep` que mostre a linha, `source` seguido de `echo`, nem ferramenta que devolva o conteúdo do arquivo. Não rode `claude mcp get`, que imprime a configuração do servidor. Se a pessoa colar uma credencial na conversa, avise que ela ficou no histórico e recomende trocá-la.
- **Só a pessoa preenche a credencial.** Crie o arquivo a partir do modelo, passe o caminho e sugira abrir no editor dela, como `code <arquivo>`. Evite o TextEdit: ele troca aspas retas por curvas e o arquivo deixa de funcionar. A API key do Elastic é exceção: o `chave_elastic.py gravar` lê da área de transferência e grava sem que o valor passe pela conversa. No `~/.es-mcp.env`, o Claude só grava o `ES_URL`, e só pelo `chave_elastic.py url`, que não lê nem mostra a chave.
- **Credencial nunca vai como argumento de comando.** Ela fica no histórico do shell e aparece na lista de processos. Se a pessoa passar uma assim, recomende trocá-la e apagar a linha do histórico.
- **Nada fora do combinado.** Esta skill só mexe na configuração de MCP do Claude Code, em `~/.config/appmax-mcp/` (credenciais, endereços e a cópia dos lançadores), no `~/.es-mcp.env` (pelo `chave_elastic.py`), no `settings.json` (pelo `permissoes.py`) e no `~/.ssh/config` (pelo `ssh_sandboxes.py`), sempre com aceite. Na wiki, só lê: uma correção vira sugestão para a pessoa levar pelo fluxo da wiki. Não instala programas como NetBird, Docker ou Node: diga o que falta e como instalar.
- **Leitura por padrão.** Ao configurar Slack, Kibana ou GitLab, ofereça as travas do `permissoes.json`. Se a pessoa quiser liberar alguma ferramenta, a decisão é dela: explique o risco e prefira `ask` a tirar a regra.
- **Teste de rede só com `nc -z` ou `curl`.** Nunca com `/dev/tcp`: em host da AWS, isso dispara o alerta de reverse shell do GuardDuty e aciona o SOC.
