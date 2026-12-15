---
name: setup
description: Prepara a máquina de quem instalou o plugin jornada. Remove as cópias antigas dos agents e das skills que o setup de antes do plugin deixava na pasta pessoal, configura o MCP do Jira, orienta a conectar as fontes da investigação de sustentação (Kibana e banco de dados), que é opcional, e oferece o kit de orquestração, também opcional. Rode com /jornada:setup depois de instalar ou atualizar o plugin.
disable-model-invocation: true
---

# Setup

Quem roda esta skill pode ser de produto ou de projetos e não ter familiaridade com terminal. Explique cada passo em linguagem simples, diga o que vai mudar na máquina antes de mudar e não peça para a pessoa rodar comandos que você mesmo consegue rodar.

Os agents e as skills chegam pelo plugin e se atualizam com ele: o setup não copia mais nada para a pasta pessoal. Ele cuida do que o plugin não consegue fazer sozinho: limpar as cópias antigas, configurar o MCP do Jira, conectar o Kibana e o banco para a `/jornada:investigar-sus` e instalar o kit de orquestração. Pode ser rodado quantas vezes for preciso, e vale rodar de novo depois de atualizar o plugin, para atualizar o kit.

Nos comandos abaixo, `${CLAUDE_PLUGIN_ROOT}` é a pasta em que o plugin está instalado.

## Passo a passo

### 1. Confirme que o plugin está instalado

Confira que `${CLAUDE_PLUGIN_ROOT}/skills/setup/checar.sh` existe. Se não existir, a skill não está rodando a partir do plugin: oriente a instalar com `/plugin install jornada@time-jornada-inicial`, depois de adicionar o marketplace como o README do repositório explica, e pare.

### 2. Verifique o que falta

Rode o script de verificação. Ele não instala nem altera nada, mas pode levar alguns segundos: para testar a conexão, o Claude Code inicia os servidores MCP que a pessoa já tem configurados.

```bash
bash "${CLAUDE_PLUGIN_ROOT}/skills/setup/checar.sh"
```

Cada linha da saída é um item:

| Linha | Significado |
| --- | --- |
| `agent copia-antiga igual` ou `skill copia-antiga igual` | Uma cópia feita pelo setup de antes do plugin, idêntica à do plugin. |
| `agent copia-antiga diferente` ou `skill copia-antiga diferente` | Uma cópia na pasta pessoal com o mesmo nome, mas com conteúdo diferente do plugin. |
| `skill aposentada` | A skill saiu do plugin, mas a cópia antiga continua na pasta pessoal. |
| `mcp oficial` | O MCP oficial da Atlassian já está configurado. |
| `mcp outro` | Existe outro servidor MCP com "atlassian" ou "jira" no nome ou no comando, como o `mcp-atlassian`. |
| `mcp faltando` | Não há MCP de Jira. |
| `mcp erro` | Não foi possível listar os servidores MCP. O resto da linha traz o erro. |
| `mcp sem-cli` | O comando `claude` não existe no terminal, então não dá para verificar nem configurar por aqui. |
| `docker ok`, `docker parado` ou `docker faltando` | O Docker, que roda o MCP do Elasticsearch, está rodando, instalado mas parado, ou não instalado. |
| `es-env ok`, `es-env incompleto` ou `es-env faltando` | O arquivo `~/.es-mcp.env` tem `ES_URL` e uma credencial completa (`ES_API_KEY`, ou `ES_USERNAME` com `ES_PASSWORD`) preenchidos, existe mas falta alguma, ou não existe. Com `permissao-aberta` no fim, outros usuários da máquina conseguem ler o arquivo (a permissão não é `600` nem `400`). |
| `es-mcp configurado` ou `es-mcp faltando` | Há um MCP de Elasticsearch ou Kibana visível nesta pasta. A linha não traz a configuração, que pode conter a API key. `faltando` também aparece quando ele foi configurado só para outro projeto. A linha não aparece com `mcp erro` ou `mcp sem-cli`. |
| `mysql ok <n>`, `mysql sem-editor 0` ou `mysql faltando 0` | O `mysql-client` está instalado, com `<n>` login-paths criados; há um `mysql` sem o `mysql_config_editor` (ex. o cliente do MariaDB), que não guarda login-path; ou não há cliente. |
| `psql ok <n>` ou `psql faltando` | O `psql` está instalado; `<n>` é o número de serviços em `~/.pg_service.conf`. O fim da linha diz se o `~/.pgpass` existe com a permissão certa (`pgpass-ok`), não existe ou está aberto. |

Agents e skills que não aparecem na saída não têm cópia antiga: o plugin já os entrega e não há nada a fazer.

Nas linhas `mcp oficial` e `mcp outro`, o resto da linha é o que o Claude Code informou sobre o servidor: conectado, pedindo autenticação ou com falha de conexão.

A pasta pessoal é a que estiver em `CLAUDE_CONFIG_DIR` ou, se a variável não existir, `~/.claude`. Descubra qual é com `echo "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"` e use esse caminho em todos os passos seguintes.

### 3. Mostre o resumo e peça o aceite

Mostre uma tabela curta com o que já está pronto e o que será feito.

Não há nada a fazer quando não há nenhuma `copia-antiga` nem `skill aposentada` e o MCP é `oficial` conectado, `outro` conectado ou `sem-cli`. Nesse caso, diga isso e pule para o passo 6. No `sem-cli`, o resumo do passo 8 precisa dizer que o MCP não foi verificado. As linhas das fontes de investigação (`docker`, `es-env`, `es-mcp`, `mysql`, `psql`) não entram nessa conta: são tratadas no passo 6, só para quem vai investigar sustentação.

Nos outros casos, só siga depois que a pessoa aceitar. O setup apaga e grava na pasta pessoal dela, e ela precisa saber disso antes.

### 4. Remova as cópias antigas

Antes do plugin, o setup copiava os agents e as skills para a pasta pessoal. Com o plugin instalado, essas cópias duplicam o que ele entrega: o Claude passa a ver o `revisor` e o `jornada:revisor`, a `/descricao-de-pr` e a `/jornada:descricao-de-pr`, e pode escolher a cópia, que não se atualiza mais.

- **`copia-antiga igual`:** explique a duplicação e ofereça apagar. Depois do aceite, apague o arquivo do agent ou a pasta da skill na pasta pessoal.
- **`copia-antiga diferente`:** mostre o que muda com `diff -ru -x .DS_Store -x .skill-meta.json -x __pycache__ <pasta pessoal> "${CLAUDE_PLUGIN_ROOT}"/<agents ou skills>/<nome>` e explique que as linhas com `-` são as da cópia da pessoa e as com `+` são as do plugin. A diferença pode ser uma versão antiga, mas também pode ser um ajuste que a pessoa fez de propósito ou outra ferramenta com o mesmo nome. Pergunte, item por item, se pode apagar, e só apague com o aceite.
- **Aposentada:** hoje é só a `tlc-spec-driven`, que o time trocou pela `tlc-spec-lean`. Explique que a `/jornada:desenvolver-tarefa` não a usa mais e que, com as duas instaladas, o Claude pode escolher a antiga ao ouvir "especificar" ou "implementar". Ofereça apagar a pasta e só apague com o aceite da pessoa: ela pode ter instalado a skill por conta própria, de outra fonte, e querer manter.

### 5. Configure o MCP do Jira

- **`mcp oficial` conectado:** não faça nada.
- **`mcp oficial` pedindo autenticação:** siga para o login abaixo.
- **`mcp oficial` ou `mcp outro` com falha de conexão:** não adicione outro servidor. Mostre a linha que o script devolveu, diga que o MCP existe mas não está funcionando e oriente a pessoa a abrir o `/mcp` para ver o erro. Registre isso como pendência no resumo.
- **`mcp outro` conectado:** diga qual servidor foi encontrado e pergunte se a pessoa já usa o Jira por ele. O nome sozinho não garante: um servidor da Atlassian pode estar configurado só para o Confluence. Se ela usa, não faça nada, porque dois servidores de Jira na mesma sessão confundem a escolha das ferramentas. Se não usa ou não sabe, ofereça adicionar o oficial.
- **`mcp faltando`:** adicione o servidor oficial da Atlassian para todos os projetos da pessoa:

  ```bash
  claude mcp add --transport http --scope user atlassian https://mcp.atlassian.com/v2/mcp
  ```

- **`mcp erro`:** não adicione nada. Sem a listagem não dá para saber se já existe um MCP de Jira, e adicionar às cegas pode duplicar o servidor. Mostre o erro e registre como pendência.
- **`mcp sem-cli`:** não tente instalar o Claude Code. Diga que o MCP não foi verificado e que, se faltar, precisa ser adicionado pela tela de conectores do aplicativo que a pessoa usa, com o endereço `https://mcp.atlassian.com/v2/mcp`.

O login é feito pela própria pessoa, no navegador, com a conta Atlassian dela. O servidor oficial não usa token nem senha: nunca peça credenciais na conversa. Oriente assim:

1. Abrir o `claude` em um terminal.
2. Digitar `/mcp`, escolher `atlassian` e seguir para a autenticação.
3. Fazer o login no navegador e autorizar o acesso ao Jira da empresa.

Esses três passos valem para quem tem o comando `claude`. No caso `sem-cli`, o login acontece na mesma tela de conectores em que o servidor foi adicionado.

Um servidor recém-adicionado só aparece em uma sessão nova. Avise que é preciso fechar e abrir o Claude Code depois do setup.

### 6. Conecte as fontes da investigação de sustentação

A `/jornada:investigar-sus` cruza o card do Jira com a wiki, o Confluence, os logs do Kibana, o banco de dados e o código. A `/jornada:sustentacao-appstore` usa o mesmo método e lê também as conversas do Chatwoot. O Jira e o Confluence vêm do passo 5. Este passo conecta os logs, o banco e o Chatwoot, e é opcional: pergunte se a pessoa atende sustentação ou investiga problemas em produção. Se não, diga em uma frase que ele existe e siga para o passo 7.

Mostre o que já está pronto pelas linhas do passo 2 e pergunte por quais fontes ela quer seguir. Tudo aqui envolve credenciais pessoais. Você prepara os arquivos e os comandos; a senha e a API key a pessoa digita ou cola sozinha, fora da conversa. Nunca peça, leia nem mostre esses valores, e não rode `cat` nem `grep` que imprima o conteúdo dos arquivos.

Quando faltar um programa (Docker, `mysql-client`, `libpq`), mostre o comando de instalação e deixe que a pessoa rode, com `!` na frente para rodar nesta sessão. O setup não instala programas. Comando que pede senha é diferente: a pessoa roda num terminal separado, fora do Claude Code, para a senha não passar pela sessão.

#### Logs: MCP do Elasticsearch (Kibana)

O MCP oficial da Elastic roda num contêiner Docker e lê o endereço e a credencial de `~/.es-mcp.env`. O cluster é o de observabilidade de produção, o mesmo que o time já usa no Kibana, e é compartilhado com outros times.

1. **Docker.** Com `docker faltando`, oriente a instalar o Docker Desktop (`brew install --cask docker`) ou o OrbStack (`brew install --cask orbstack`). Com `docker parado`, peça para abrir o app. O Docker precisa estar rodando antes de registrar o MCP e em toda sessão que for usá-lo.
2. **Endpoint.** É o host do Kibana com `.kb.` trocado por `.es.` no domínio, na porta 443. O endereço do cluster está na wiki do time (busque por `Kibana`); se a pessoa não tiver a wiki, peça o endereço do Kibana que ela usa, ou que ela pergunte a alguém do time. Monte o endpoint e **confirme com ela** antes de configurar. Endereços internos não ficam escritos neste repositório, que é público.
3. **Credencial.** O padrão é uma **API key somente leitura**, criada pela própria pessoa. Nunca peça o valor: diga só quais variáveis ela vai preencher.
   - **API key (padrão):** no Kibana, **Stack Management → Security → API keys → Create API key**, do tipo **User API key**, com nome como `mcp-claude-<nome>`, uma expiração (ex. 90 dias) e, em **Control security privileges**, só leitura:

     ```json
     {
       "leitura-logs": {
         "cluster": ["monitor"],
         "indices": [{ "names": ["*", "-.kibana*"], "privileges": ["read", "view_index_metadata"] }]
       }
     }
     ```

     Copiar o valor **Encoded**, que só aparece uma vez. A chave nunca tem mais acesso do que a própria pessoa: com essas restrições, ela não escreve no cluster mesmo que o login da pessoa escreva.
   - **Usuário e senha (alternativa):** só quando a pessoa não tiver privilégio para criar API keys. Um login pessoal pode ter mais permissões do que leitura, então a leitura passa a depender das regras da skill: explique isso à pessoa e sugira pedir o privilégio de criar API keys.
4. **Arquivo.** Fica fora de qualquer repositório e da configuração do Claude Code. Com `es-env faltando`, crie com as variáveis vazias da opção escolhida e feche a permissão:

   ```bash
   # API key (padrão)
   [ -e ~/.es-mcp.env ] || printf 'ES_URL=\nES_API_KEY=\n' > ~/.es-mcp.env
   # ou usuário e senha
   [ -e ~/.es-mcp.env ] || printf 'ES_URL=\nES_USERNAME=\nES_PASSWORD=\n' > ~/.es-mcp.env
   chmod 600 ~/.es-mcp.env
   ```

   Peça para a pessoa abrir o arquivo no editor dela, fora do Claude Code, e preencher `ES_URL` com o endpoint confirmado e a credencial nas outras variáveis, sem aspas e sem espaço. Com `permissao-aberta`, rode só o `chmod 600`. Depois, rode o `checar.sh` de novo e confira que a linha virou `es-env ok`.
5. **Registro.** Com `es-mcp faltando`, registre o servidor no escopo **local**, que vale só para o projeto aberto e fica fora do repositório. Rode a partir do repositório em que a pessoa investiga:

   ```bash
   claude mcp add elasticsearch -s local -- docker run -i --rm --env-file "$HOME/.es-mcp.env" docker.elastic.co/mcp/elasticsearch:0.4.6 stdio
   ```

   O escopo local evita carregar o acesso ao cluster de produção em todo projeto. Quem investiga em vários repositórios pode repetir o comando em cada um, ou usar `-s user` se preferir, sabendo que o servidor passa a subir em todas as sessões. Nesse caso, não instale também o `elasticsearch` do plugin (abaixo), que usa o mesmo nome no escopo user.
6. **Reiniciar.** O Claude Code só conecta o MCP quando a sessão começa. Depois de registrar, é preciso **fechar e abrir** a sessão: pedir para reconectar na mesma sessão não resolve.
7. **Teste,** na sessão nova: `/mcp` mostra o `elasticsearch` conectado. As ferramentas chegam adiadas: carregue com `ToolSearch` (`select:mcp__elasticsearch__search`) e faça uma busca pequena, com `size: 0` e janela de 15 minutos, num índice que a wiki indique. `list_indices` e `get_shards` podem dar 403 por falta do privilégio de cluster `monitor`: não é falha.

As regras de uso do cluster (só leitura, janela curta, nunca tocar em `.kibana*`) estão na skill `investigar-sus` e valem para qualquer consulta feita por esse MCP.

**Alternativa sem Docker, com travas no próprio MCP.** O plugin traz um servidor `elasticsearch` próprio, em `${CLAUDE_PLUGIN_ROOT}/mcp/elasticsearch`. Ele lê o mesmo `~/.es-mcp.env` (API key ou usuário e senha) e tem `search`, `count`, `list_indices` e `get_mappings`. Não tem ES|QL nem aceita busca no padrão `*`, então a descoberta de índice por `*` da investigar-sus não funciona nele: o índice vem da wiki ou do `list_indices` com um filtro. Em vez de depender só das regras da skill, ele recusa no código o que pode custar caro ou vazar dado:

- busca sem janela de tempo, ou com janela acima de 72 horas;
- `script`, regex e curinga no começo do termo;
- índice `*` e os de segurança.

Ele também aplica timeout e mascara dado pessoal e segredo na resposta. Precisa só do `python3`, sem Docker. Ofereça como opção a quem não quer ou não pode rodar Docker, ou quer as travas. Os dois têm o mesmo nome, então registre só um: o do Docker no escopo local, ou este no escopo user, com o instalador descrito em "MCPs com travas" abaixo.

#### Banco: MySQL

1. **Cliente.** Com `mysql faltando`, oriente `brew install mysql-client`. O Homebrew não coloca no `PATH`; a skill acha o cliente em `/opt/homebrew/opt/mysql-client/bin` ou `/usr/local/opt/mysql-client/bin`.
2. **Usuário.** Use um usuário **somente leitura**, pedido ao time de dados ou de infraestrutura. Nunca o usuário da aplicação nem um com escrita.
3. **Login-path.** Guarda host, usuário e senha cifrados em `~/.mylogin.cnf`, e a senha nunca aparece na linha de comando. Pergunte o nome (ex. `<sistema>_prod`), o host, a porta e o usuário, que não são segredo, e monte o comando para a pessoa rodar **num terminal separado**, fora do Claude Code. O `-p` faz o cliente pedir a senha nesse terminal, e ela não passa pela sessão:

   ```
   /opt/homebrew/opt/mysql-client/bin/mysql_config_editor set --login-path=<nome> --host=<host> --port=<porta> --user=<usuario> -p
   ```

   Ajuste o caminho para `/usr/local/opt/...` em Mac Intel. Um login-path por banco e ambiente.
4. **Teste,** em modo somente leitura:

   ```bash
   /opt/homebrew/opt/mysql-client/bin/mysql --login-path=<nome> --init-command="SET SESSION TRANSACTION READ ONLY" -e "SELECT 1"
   ```

Banco que só se alcança por túnel SSH ou VPN: a conexão precisa estar aberta antes; aponte o login-path para o endereço local do túnel.

**Opcional: o MCP `dbeaver-db`.** O plugin traz um MCP de banco, em `${CLAUDE_PLUGIN_ROOT}/mcp/dbeaver-db`, que lê os login-paths criados acima (e as conexões do DBeaver, para quem usa). Nele as travas ficam no código:

- só leitura, mesmo que o usuário do banco escreva;
- em produção, timeout de 15 segundos e `EXPLAIN` antes, que recusa varredura de tabela grande;
- dado pessoal e segredo mascarados na resposta, mesmo com alias ou função.

O nome do login-path diz o ambiente. Com `prod` no nome, a conexão é tratada como produção. Com `hml`, `homolog`, `dev`, `develop`, `staging`, `stg`, `qa`, `test`, `sandbox` ou `local`, não. Sem nenhuma dessas palavras, também é produção. Por isso, use nomes como `<sistema>_prod` e `<sistema>_hml`. O login-path não guarda o banco padrão: sem a variável `DB_MCP_DATABASES` no registro do MCP, as consultas usam `banco.tabela`. Para definir, depois de instalar, refaça o registro com a variável (`claude mcp remove dbeaver-db -s user` e `claude mcp add -s user -e DB_MCP_DATABASES=app_prod=app,app_hml=app_hml dbeaver-db -- <o mesmo comando que o checar mostra>`). O `instalar --substituir` mantém as variáveis do registro anterior. Ofereça a quem vai consultar banco com frequência. Instale com o instalador descrito em "MCPs com travas" abaixo. Ele precisa do [uv](https://docs.astral.sh/uv/).

#### Banco: PostgreSQL

1. **Cliente.** Com `psql faltando`, oriente `brew install libpq` (só o cliente). Como o `mysql-client`, ele fica fora do `PATH`, em `/opt/homebrew/opt/libpq/bin` ou `/usr/local/opt/libpq/bin`.
2. **Usuário.** Também **somente leitura**.
3. **Serviço.** Em `~/.pg_service.conf`, um bloco por banco e ambiente, sem senha. Pergunte nome, host, porta, banco e usuário e acrescente ao arquivo, sem apagar o que já existe. A última linha faz toda sessão abrir em modo somente leitura:

   ```ini
   [<nome>]
   host=<host>
   port=5432
   dbname=<banco>
   user=<usuario>
   sslmode=require
   options=-c default_transaction_read_only=on
   ```

4. **Senha.** Fica em `~/.pgpass`, uma linha por banco: `<host>:<porta>:<banco>:<usuario>:<senha>`. Crie o arquivo vazio com permissão fechada, sem a senha, e peça para a pessoa abrir no editor dela, fora do Claude Code, e escrever a linha:

   ```bash
   touch ~/.pgpass && chmod 600 ~/.pgpass
   ```

   Sem o `chmod 600`, o `psql` ignora o arquivo. Com `pgpass-permissao-aberta`, rode só o `chmod`.
5. **Teste:** `psql "service=<nome>" -c "SELECT 1"`, com o caminho completo do `psql` se ele estiver fora do `PATH`.

#### Chatwoot (para a sustentacao-appstore)

São dois MCPs, `chatwoot-hubmax` e `chatwoot-appstore`, do mesmo servidor (`${CLAUDE_PLUGIN_ROOT}/mcp/chatwoot`). Eles só leem conversas, contatos, caixas de entrada e etiquetas. Cada um lê o próprio arquivo: `~/.chatwoot-hubmax-mcp.env` e `~/.chatwoot-appstore-mcp.env`.

- `CHATWOOT_BASE_URL`: o endereço da instância, que está na wiki do time e não fica neste repositório, que é público;
- `CHATWOOT_API_TOKEN`: o token de acesso do perfil da pessoa naquela instância (*Perfil > Token de acesso*), que dá o mesmo acesso dela;
- `CHATWOOT_ACCOUNT_ID`: o número da conta, que aparece nos links (`/app/accounts/<conta>/...`). O modelo vem com `1`.

Só ofereça a instância em que a pessoa tem usuário. Instale com o instalador abaixo.

#### MCPs com travas: o instalador

O `mcps.py` instala os MCPs do plugin. Ele copia cada servidor para `<pasta pessoal>/mcp/<nome>/` e registra no Claude Code com escopo user. Ele também cria o `.env` que falta, vazio e com permissão `600`. Nunca imprime credenciais.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/mcps.py" checar [nome ...]
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/mcps.py" instalar [--substituir] [nome ...]
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/mcps.py" abrir <nome>
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/mcps.py" testar [nome ...]
```

Os nomes são `dbeaver-db`, `elasticsearch`, `chatwoot-hubmax` e `chatwoot-appstore`.

1. **Estado.** Rode o `checar` e explique o que falta. A linha `conflito` aponta um MCP de mesmo papel registrado só numa pasta, como o `elasticsearch` do Docker no escopo local. Ele vence o do plugin naquela pasta. Pergunte qual a pessoa quer manter e só remova o outro com o aceite dela (`claude mcp remove elasticsearch -s local`, rodado na pasta).
2. **Instalar.** Peça o aceite e rode o `instalar` só com os nomes escolhidos. Antes de usar `--substituir` num arquivo `diferente`, mostre a diferença.
3. **Credenciais.** Rode o `abrir` com o nome do MCP. Ele abre o `.env` no editor da pessoa, e ela preenche sozinha, fora da conversa. Espere o aviso de que salvou.
4. **Testar.** Rode o `testar` com o nome. Ele faz uma leitura real e devolve uma linha `teste ok` ou `teste erro` com o motivo, sem nenhum dado. Repasse o motivo e volte ao item 3 se for credencial.
5. Os MCPs novos só aparecem numa sessão nova do Claude Code.

#### Wiki e outras fontes

- **Wiki do time.** A skill procura um clone do `wiki-llm` na pasta pessoal e oferece clonar quando não acha. Quem quiser deixar pronto pode clonar em `~/projects/wiki-llm`. O endereço está com o time e não fica neste repositório. Precisa de acesso ao GitLab da empresa.
- **Outras fontes.** A skill usa qualquer outro MCP de leitura que a pessoa configurar (Slack, Sentry, Grafana, GitLab, um MCP de banco). O setup não configura esses.

### 7. Ofereça o kit de orquestração

O kit é opcional e é para quem desenvolve. Não ofereça a quem só vai refinar tarefas ou gerar PRD: para essa pessoa, diga em uma frase que ele existe e siga para o resumo.

Ele muda o jeito de o Claude Code trabalhar em todos os projetos da pessoa: a sessão principal passa a coordenar, e o trabalho mecânico vai para subagentes com modelos mais baratos (`jornada:varredor`, `jornada:pesquisador`, `jornada:executor` e `jornada:revisor`, que vêm no plugin). Além dos agents, o kit instala:

- uma regra em `rules/orquestracao.md`, que diz o que delegar e para quem;
- quatro hooks em `hooks/`. Um deles impede o Claude de encerrar a resposta, uma vez, quando um subagente editou arquivos e nenhum `revisor` conferiu;
- quatro entradas de hook e duas variáveis de ambiente no `settings.json` da pessoa, que fazem os subagentes usarem o Sonnet por padrão e os impedem de criar outros subagentes.

Veja o estado atual com o comando abaixo. Ele só lê.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/orquestracao.py" checar
```

Trate estes casos antes de oferecer:

- **O `python3` não existe na máquina:** diga que o kit depende dele e pule este passo.
- **A saída traz `settings erro`:** o `settings.json` da pessoa está fora do formato esperado e o script não vai mexer nele. Mostre o erro, registre como pendência e pule este passo.
- **Tudo está `igual` e `ok`:** diga que o kit já está instalado e atualizado e siga.
- **O kit já estava instalado, mas algum arquivo está `diferente`:** pode ser a versão de antes do plugin, que não reconhece o `jornada:revisor`. Trate como atualização: mostre a diferença e siga para o `instalar`.

Explique o que muda com as palavras acima e pergunte se a pessoa quer instalar. Este é o único passo do setup que altera o `settings.json`, então o aceite precisa ser específico para ele: o aceite do passo 3 não vale aqui. Depois do aceite:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/orquestracao.py" instalar
```

O comando termina com código 0 quando instalou tudo, 2 quando instalou mas manteve algum arquivo que a pessoa já tinha, e 1 quando nada foi alterado por causa de um erro. O código 2 não é falha.

Leia a saída e repasse o que importa:

- **`arquivo mantido`:** a pessoa já tinha esse arquivo com outro conteúdo, e ele não foi trocado. Se for um hook, a linha `config pulado` avisa que ele também não foi registrado no `settings.json`. O `--substituir` troca todos os arquivos mantidos de uma vez, então antes mostre a diferença de cada um com `diff -u <pasta pessoal>/<arquivo> "${CLAUDE_PLUGIN_ROOT}"/skills/setup/orquestracao/<arquivo>` e peça o aceite. Se a pessoa quiser manter algum deles, não rode o `--substituir`: diga que o kit ficou parcial e quais partes ficaram de fora.
- **`env mantido`:** a variável já existia com outro valor e não foi alterada. Diga qual valor ficou e qual o kit sugere, e deixe a decisão com a pessoa.
- **`copia`:** o caminho da cópia do `settings.json` feita antes da alteração. Informe no resumo.
- **`settings erro`:** nada foi alterado. Mostre o erro e registre como pendência.

Não edite o `settings.json` à mão para completar o que o script não fez. Para desfazer a instalação, o comando é `python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/orquestracao.py" remover`.

### 8. Diga como ficou

Feche com um resumo curto:

- quais cópias antigas foram apagadas e quais a pessoa preferiu manter;
- como ficou o MCP do Jira;
- quais fontes da investigação ficaram prontas (Docker, `~/.es-mcp.env`, MCP do Elasticsearch, login-paths do MySQL, serviços do PostgreSQL, MCPs com travas e Chatwoot) e quais ficaram para depois;
- se o kit de orquestração foi instalado, recusado ou não oferecido e, quando instalado, onde está a cópia do `settings.json` e como desfazer;
- o que ainda depende dela, como o login no navegador, um MCP com falha ou reabrir o Claude Code;
- para quem desenvolve, que o Kibana, a réplica do banco por MCP, o GitLab, o Slack e os sandboxes se configuram à parte, com `/jornada:configurar-acessos`, que aproveita o `elasticsearch` e o `~/.es-mcp.env` deste setup;
- um exemplo de uso para testar, escolhido entre as skills que ficaram instaladas.

Se algum passo falhou, mostre o erro e diga o que não foi feito. Não descreva como concluído o que não foi.

## Regras

- **Nada fora do combinado.** O setup só apaga cópias antigas em `agents/` e `skills/` da pasta pessoal e mexe na configuração de MCP do Claude Code. Não instala programas e não mexe nos arquivos do plugin. No passo 6, com o aceite da pessoa, também cria `~/.es-mcp.env` e `~/.pgpass` vazios com permissão `600`, acrescenta blocos ao `~/.pg_service.conf` e registra o MCP `elasticsearch` no escopo local do projeto. Com o aceite, o `mcps.py` também copia os MCPs do plugin para `<pasta pessoal>/mcp/`, cria os `.env` deles vazios com permissão `600` e os registra no escopo user. O `settings.json`, `rules/` e `hooks/` só são alterados pelo script do kit de orquestração, no passo 7, com aceite próprio. O script deixa uma cópia do `settings.json` ao lado do original, e os hooks, quando rodam, guardam um marcador por sessão em `state/`.
- **Nunca apague nem substitua sem mostrar.** Arquivo diferente só é apagado ou trocado depois de a pessoa ver a diferença e aceitar.
- **Sem credenciais.** Não peça, não leia e não grave token, senha, API key ou e-mail de ninguém. Do `~/.es-mcp.env`, do `~/.pgpass`, do `~/.mylogin.cnf` e dos `.env` do Chatwoot, só o `checar.sh` e o `mcps.py` olham, e só para saber se estão preenchidos. Os valores a pessoa digita ou cola sozinha, no editor ou no prompt do terminal. Não rode comandos que imprimam a configuração dos servidores MCP, como `claude mcp get`, porque ela pode conter tokens.
