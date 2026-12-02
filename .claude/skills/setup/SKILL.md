---
name: setup
description: Prepara a máquina de quem vai usar as ferramentas deste repositório. Verifica o que falta, copia os agents e as skills para a pasta pessoal do Claude Code, configura o MCP do Jira, oferece os MCPs de sustentação (banco, logs e Chatwoot, só leitura) e o kit de orquestração, que é opcional. Rode com /setup para instalar, configurar ou atualizar as ferramentas do time.
disable-model-invocation: true
---

# Setup

Quem roda esta skill pode ser de produto ou de projetos e não ter familiaridade com terminal. Explique cada passo em linguagem simples, diga o que vai mudar na máquina antes de mudar e não peça para a pessoa rodar comandos que você mesmo consegue rodar.

O setup pode ser rodado quantas vezes for preciso. Rodar de novo serve para atualizar as cópias depois de um `git pull`.

## Passo a passo

### 1. Confirme que está no repositório

Esta skill só funciona na raiz do `time-jornada-inicial-tools`, porque copia os arquivos a partir dele. Confira que `.claude/skills/setup/checar.sh` existe na pasta atual. Se não existir, avise que o Claude Code precisa ser aberto na pasta do repositório e pare.

### 2. Verifique o que falta

Rode o script de verificação. Ele não instala nem altera nada, mas pode levar alguns segundos: para testar a conexão, o Claude Code inicia os servidores MCP que a pessoa já tem configurados.

```bash
bash .claude/skills/setup/checar.sh
```

Cada linha da saída é um item:

| Linha | Significado |
| --- | --- |
| `agent faltando` ou `skill faltando` | Ainda não está na pasta pessoal. |
| `agent igual` ou `skill igual` | Já está instalado e atualizado. |
| `agent diferente` ou `skill diferente` | Existe na pasta pessoal, mas com conteúdo diferente do repositório. |
| `skill aposentada` | A skill saiu deste repositório, mas a cópia antiga continua na pasta pessoal. |
| `mcp oficial` | O MCP oficial da Atlassian já está configurado. |
| `mcp outro` | Existe outro servidor MCP com "atlassian" ou "jira" no nome ou no comando, como o `mcp-atlassian`. |
| `mcp faltando` | Não há MCP de Jira. |
| `mcp erro` | Não foi possível listar os servidores MCP. O resto da linha traz o erro. |
| `mcp sem-cli` | O comando `claude` não existe no terminal, então não dá para verificar nem configurar por aqui. |

Nas linhas `mcp oficial` e `mcp outro`, o resto da linha é o que o Claude Code informou sobre o servidor: conectado, pedindo autenticação ou com falha de conexão.

A pasta pessoal é a que estiver em `CLAUDE_CONFIG_DIR` ou, se a variável não existir, `~/.claude`. Descubra qual é com `echo "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"` e use esse caminho em todos os passos seguintes.

### 3. Mostre o resumo e peça o aceite

Mostre uma tabela curta com o que já está pronto e o que será feito.

Não há nada a fazer quando todos os agents e skills estão `igual`, não há nenhuma `skill aposentada` e o MCP é `oficial` conectado, `outro` conectado ou `sem-cli`. Nesse caso, diga isso e pule para o passo 6, que oferece os MCPs de sustentação. No `sem-cli`, o resumo do passo 8 precisa dizer que o MCP não foi verificado.

Nos outros casos, só siga depois que a pessoa aceitar. O setup grava fora do repositório, na pasta pessoal dela, e ela precisa saber disso antes.

### 4. Copie os agents e as skills

- **Faltando:** copie. Agents vão para `agents/` da pasta pessoal e cada pasta de skill vai inteira para `skills/`. Crie as pastas se não existirem.
- **Igual:** não faça nada.
- **Diferente:** mostre o que muda com `diff -ru -x .DS_Store -x .skill-meta.json -x __pycache__ <pasta pessoal> <repositório>` e explique que as linhas com `-` são as da cópia da pessoa e as com `+` são as do repositório. Pergunte, item por item, se pode substituir. A diferença pode ser uma versão antiga, mas também pode ser um ajuste que a pessoa fez de propósito, e substituir apaga esse ajuste.

Para substituir uma skill, copie por cima com `cp -R <repositório>/. <pasta pessoal>/`. Não apague a pasta antes: ela pode ter arquivos que a pessoa criou e que não existem no repositório.

Não copie a skill `setup`. Fora deste repositório ela não tem de onde copiar.

- **Aposentada:** hoje é só a `tlc-spec-driven`, que o time trocou pela `tlc-spec-lean`. Explique que a `/desenvolver-tarefa` não a usa mais e que, com as duas instaladas, o Claude pode escolher a antiga ao ouvir "especificar" ou "implementar". Ofereça apagar a pasta e só apague com o aceite da pessoa: ela pode ter instalado a skill por conta própria, de outra fonte, e querer manter.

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

### 6. Ofereça os MCPs de sustentação

São quatro servidores MCP, todos só leitura, que ficam em `mcp/` neste repositório e que a skill `sustentacao-appstore` usa:

- **`dbeaver-db`:** consulta, só leitura, os bancos cadastrados no DBeaver da pessoa, inclusive produção. Em produção o timeout é de 15 segundos, e um `EXPLAIN` antes de cada consulta recusa varredura de tabela grande.
- **`elasticsearch`:** busca nos logs, só leitura, sempre com janela de tempo (até 72 horas) e com timeout. Substitui a imagem Docker oficial, que não permite essas regras.
- **`chatwoot-hubmax` e `chatwoot-appstore`:** leem as conversas do Chatwoot do Hubmax e do da AppStore. São o mesmo servidor, registrado duas vezes.

O `dbeaver-db` e o `elasticsearch` mascaram dado pessoal e segredo na resposta e recusam consultas que tentam contornar a máscara. Os do Chatwoot mostram a conversa como ela é, porque o atendimento precisa dos dados do contato para achar a conta. São para quem faz sustentação ou desenvolve e tem acesso a esses dados. Para quem só refina tarefas ou gera PRD, diga em uma frase que eles existem e siga.

O script depende do `python3`. Se ele não existir na máquina, avise que os MCPs de sustentação não podem ser instalados por aqui, registre como pendência e pule este passo.

Veja o estado com o comando abaixo. Ele só lê e não mostra credenciais.

```bash
python3 .claude/skills/setup/mcps.py checar
```

O DBeaver é procurado no caminho padrão de cada sistema (`~/Library/DBeaverData/workspace6` no macOS, `~/.local/share/DBeaverData/workspace6` no Linux, `%APPDATA%\DBeaverData\workspace6` no Windows) ou na pasta da variável `DBEAVER_WORKSPACE`, quando ela existe. O arquivo procurado é `<workspace>/General/.dbeaver/data-sources.json` (ou `data-sources-*.json`).

| Linha | Significado |
| --- | --- |
| `requisito faltando claude` | O comando `claude` não existe no terminal. O script ainda copia os arquivos, mas não registra nenhum MCP (veja `registro sem-cli`). |
| `requisito faltando python3` | O `python3` não está no `PATH`. Avise, registre como pendência e pule este passo. |
| `requisito faltando uv` | O `dbeaver-db` precisa do [uv](https://docs.astral.sh/uv/). Não instale: diga que ele precisa ser instalado e ofereça só o `elasticsearch`. |
| `requisito faltando dbeaver` | Não há DBeaver configurado nesta máquina, no caminho padrão nem em `DBEAVER_WORKSPACE`. Não ofereça o `dbeaver-db`. |
| `requisito faltando env-<nome>` | O arquivo de credenciais do MCP não existe ou está sem a chave. O instalador cria o arquivo com permissão só do dono, e a pessoa preenche (veja abaixo). |
| `env aberto` | O arquivo de credenciais já existia com permissão de grupo ou de outros. O script não mexe nele: sugira à pessoa rodar o `chmod 600` que a linha traz. |
| `arquivo faltando` ou `registro faltando` | Ainda não instalado. |
| `arquivo diferente` | Existe outra versão em `mcp/` da pasta pessoal. |
| `registro diferente` | Já existe um MCP com esse nome no Claude Code, rodando outro comando. |
| `registro sem-cli` | Sem o `claude` no terminal não dá para ler nem criar o registro. O script mostra o comando para adicionar pelo aplicativo. |
| `conflito <nome> <pasta> <servidor> <comando>` | Um MCP de mesmo papel, de nome `<servidor>`, está ligado só na `<pasta>`, como a imagem Docker antiga do Elastic. |

Explique o que cada MCP faz e pergunte quais a pessoa quer instalar. O aceite do passo 3 não vale aqui. Antes de substituir um `arquivo diferente`, mostre a diferença com `diff -u <pasta pessoal>/mcp/<nome>/<arquivo> <origem>`. A origem de cada arquivo no repositório é:

| MCP | Arquivo | Origem |
| --- | --- | --- |
| `dbeaver-db` | `server.py` | `mcp/dbeaver-db/server.py` |
| `elasticsearch` | `server.py` | `mcp/elasticsearch/server.py` |
| `chatwoot-hubmax` e `chatwoot-appstore` | `server.py` | `mcp/chatwoot/server.py` |
| `dbeaver-db` e `elasticsearch` | `protecao.py` | `mcp/protecao.py` |

Por exemplo, `diff -u <pasta pessoal>/mcp/chatwoot-hubmax/server.py mcp/chatwoot/server.py`. Peça o aceite antes de substituir. Depois:

```bash
python3 .claude/skills/setup/mcps.py instalar [--substituir] [dbeaver-db] [elasticsearch] [chatwoot-hubmax] [chatwoot-appstore]
```

O `--substituir` também refaz o registro de um MCP que já existe com outro comando: o registro antigo é removido e criado de novo, e qualquer configuração própria dele, como variáveis de ambiente, é descartada. Isso precisa de um aceite específico, depois de dizer à pessoa o que ela perde. Se o registro novo falhar, o script tenta devolver o antigo.

Se o `requisito faltando dbeaver` ou o `requisito faltando uv` aparecer no `instalar`, aquele MCP não é instalado e os outros seguem.

O código de saída segue o do kit: 0 instalou tudo, 2 instalou mas manteve algo diferente, 1 falhou. A falta do DBeaver é só aviso e não muda o código.

Leia a saída do `instalar` e repasse o que importa:

| Linha | Significado |
| --- | --- |
| `arquivo copiado` | O servidor foi copiado para `<pasta pessoal>/mcp/<nome>/`. |
| `arquivo mantido` | Já existia com outro conteúdo e não foi trocado. Só troca com o `--substituir`, depois de a pessoa ver a diferença. |
| `env criado` | O arquivo de credenciais foi criado vazio, com permissão só do dono. A pessoa precisa preencher. |
| `env aberto` | Como no `checar`: o arquivo existente está legível por outros usuários. |
| `registro adicionado` | O MCP foi registrado no Claude Code com escopo user. |
| `registro ok` | O MCP já estava registrado com o comando certo. |
| `registro mantido` | Já existia um MCP com esse nome e outro comando, e ele não foi refeito. Só refaz com o `--substituir`. |
| `registro erro` | O `claude mcp add` falhou. O resto da linha traz o motivo, sem credenciais. |
| `registro restaurado` | Depois de um `registro erro` com o `--substituir`, o registro antigo foi devolvido. |
| `registro perdido` | Depois de um `registro erro` com o `--substituir`, não foi possível devolver o registro antigo. Diga à pessoa que o MCP precisa ser configurado de novo. |
| `registro sem-cli` | Sem o `claude` no terminal, nada foi registrado. Passe à pessoa o comando que a linha traz, para adicionar pelo aplicativo. |
| `requisito faltando <programa ou dbeaver>` | O MCP daquela linha não foi instalado. |

**Credenciais, um MCP por vez.** Nunca peça chave ou token na conversa nem leia os arquivos: a pessoa preenche no editor, e a credencial não passa pelo Claude. De onde vem cada valor:

| MCP | Arquivo | Chaves | De onde vem |
| --- | --- | --- | --- |
| `elasticsearch` | `~/.es-mcp.env` | `ES_URL`, `ES_API_KEY` | Kibana, *Stack Management > API keys*: uma chave só de leitura. O `mcp/README.md` traz um exemplo de permissões. A `ES_URL` é o endereço do Elasticsearch, que quem cria a chave informa. |
| `chatwoot-hubmax` | `~/.chatwoot-hubmax-mcp.env` | `CHATWOOT_API_TOKEN` | No Chatwoot do Hubmax: *Perfil > Token de acesso*. |
| `chatwoot-appstore` | `~/.chatwoot-appstore-mcp.env` | `CHATWOOT_API_TOKEN` | No Chatwoot da AppStore: *Perfil > Token de acesso*. |

O token do Chatwoot dá o mesmo acesso da pessoa. Se ela não tiver usuário numa das instâncias, não instale aquele MCP.

Para cada MCP instalado que tenha arquivo de credenciais, nesta ordem:

1. Abra o arquivo para a pessoa:

   ```bash
   python3 .claude/skills/setup/mcps.py abrir <nome>
   ```

   A linha `editor <caminho>` diz que o arquivo abriu no editor do sistema. `editor indisponivel <caminho>` diz que não havia editor: passe o caminho para a pessoa abrir.
2. Diga quais chaves preencher e de onde vem cada valor (tabela acima). Peça para salvar o arquivo e avisar quando terminar. **Pare aqui e espere a resposta.** Não siga para o próximo MCP nem para o próximo passo do setup.
3. Quando a pessoa avisar, teste aquele MCP:

   ```bash
   python3 .claude/skills/setup/mcps.py testar <nome>
   ```

   - `teste ok <nome> (...)`: diga que funcionou, com o resumo da linha, e siga para o próximo.
   - `teste erro <nome> <motivo>`: explique o motivo em linguagem simples, com a tabela abaixo, e faça o que a coluna "Próximo passo" diz. Depois de três testes sem sucesso para o mesmo MCP (o primeiro e mais duas tentativas), ofereça deixar como pendência e seguir.
   - `teste pulado <nome>`: o MCP não foi instalado. Volte ao `instalar` ou registre como pendência.
   - Linha `aviso variáveis exportadas no shell`: diga que o teste usou só o `.env`, mas que, no Claude Code, as variáveis do Elasticsearch exportadas no shell (como no `~/.zshrc`) passam na frente do arquivo. Sugira à pessoa remover a exportação, se ela não usar mais.
   - Se a pessoa disser que ainda não tem o acesso (sem usuário no Chatwoot, sem chave do Kibana), registre como pendência e siga.

O `dbeaver-db` não tem arquivo de credenciais: rode `testar dbeaver-db` direto e, no erro, siga a mesma tabela.

| Motivo no `teste erro` | O que dizer | Próximo passo |
| --- | --- | --- |
| `credencial vazia` | O arquivo foi salvo sem o valor, ou em outro lugar. | Abra o arquivo de novo (`abrir`) e volte ao item 2. |
| `credencial recusada` | O serviço não aceitou: valor incompleto, vencido ou de outra instância. | Peça um valor novo, abra o arquivo de novo e volte ao item 2. |
| `credencial sem permissão` | O serviço aceitou a credencial, mas ela não tem acesso de leitura. | A pessoa precisa de outra chave ou de mais permissão. Registre como pendência, a não ser que ela já tenha outra. |
| `sem conexão com o serviço` | Rede ou VPN. | Peça para conectar à VPN da empresa, espere o aviso e rode o `testar` de novo, sem abrir o arquivo. |
| `a chave conecta, mas não enxerga nenhum índice` | A chave do Elastic não tem leitura nos índices de log. | Precisa de outra chave: pendência ou volte ao item 2 com a chave nova. |
| `DBeaver não encontrado` | O DBeaver não está instalado ou usa outra pasta (`DBEAVER_WORKSPACE`). | Pendência, ou teste de novo depois de a pessoa abrir o DBeaver. |
| `o DBeaver não tem conexão utilizável` | Não há conexão MySQL sem túnel SSH nem PostgreSQL fora de produção. | Pendência, ou teste de novo depois de a pessoa cadastrar a conexão. |
| `o DBeaver usa senha mestra` | O MCP não lê conexões protegidas por senha mestra. | Desativar em *Preferências > Segurança* e testar de novo, ou pendência. |
| `erro: ...` | Mostre a linha como veio. Ela já sai sem credenciais. | Ofereça testar de novo ou deixar como pendência. |

**Conclusão dos MCPs.** No fim, rode o `testar` sem nomes e mostre uma tabela com cada MCP, `ok`, `erro` ou `pendência`, e o resumo. Só diga que os MCPs estão prontos quando cada um estiver `teste ok` ou marcado como pendência pela pessoa. Avise que eles só aparecem numa sessão nova do Claude Code.

**Conflitos.** Um MCP antigo ligado numa pasta vence o novo nessa pasta. Diga em quais pastas isso acontece e ofereça remover o antigo. Só remova com o aceite, rodando dentro de cada pasta listada:

```bash
claude mcp remove <servidor> -s local
```

Use o `<servidor>` que a linha `conflito` traz, que pode ter outro nome (como `es-antigo`).

Os MCPs novos só aparecem numa sessão nova do Claude Code.

### 7. Ofereça o kit de orquestração

O kit é opcional e é para quem desenvolve. Não ofereça a quem só vai refinar tarefas ou gerar PRD: para essa pessoa, diga em uma frase que ele existe e siga para o resumo.

Ele muda o jeito de o Claude Code trabalhar em todos os projetos da pessoa: a sessão principal passa a coordenar, e o trabalho mecânico vai para subagentes com modelos mais baratos (`varredor`, `pesquisador`, `executor` e `revisor`, copiados no passo 4). Além dos agents, o kit instala:

- uma regra em `rules/orquestracao.md`, que diz o que delegar e para quem;
- quatro hooks em `hooks/`. Um deles impede o Claude de encerrar a resposta, uma vez, quando um subagente editou arquivos e nenhum `revisor` conferiu;
- quatro entradas de hook e duas variáveis de ambiente no `settings.json` da pessoa, que fazem os subagentes usarem o Sonnet por padrão e os impedem de criar outros subagentes.

Veja o estado atual com o comando abaixo. Ele só lê.

```bash
python3 .claude/skills/setup/orquestracao.py checar
```

Trate estes casos antes de oferecer:

- **O `python3` não existe na máquina:** diga que o kit depende dele e pule este passo.
- **A saída traz `settings erro`:** o `settings.json` da pessoa está fora do formato esperado e o script não vai mexer nele. Mostre o erro, registre como pendência e pule este passo.
- **Tudo está `igual` e `ok`:** diga que o kit já está instalado e siga.
- **Algum dos agents `varredor`, `pesquisador`, `executor` ou `revisor` não ficou instalado no passo 4:** a regra e os hooks dependem deles. Diga isso e só ofereça o kit se a pessoa aceitar copiar os agents antes.

Explique o que muda com as palavras acima e pergunte se a pessoa quer instalar. Este é o único passo do setup que altera o `settings.json`, então o aceite precisa ser específico para ele: o aceite do passo 3 não vale aqui. Depois do aceite:

```bash
python3 .claude/skills/setup/orquestracao.py instalar
```

O comando termina com código 0 quando instalou tudo, 2 quando instalou mas manteve algum arquivo que a pessoa já tinha, e 1 quando nada foi alterado por causa de um erro. O código 2 não é falha.

Leia a saída e repasse o que importa:

- **`arquivo mantido`:** a pessoa já tinha esse arquivo com outro conteúdo, e ele não foi trocado. Se for um hook, a linha `config pulado` avisa que ele também não foi registrado no `settings.json`. O `--substituir` troca todos os arquivos mantidos de uma vez, então antes mostre a diferença de cada um com `diff -u <pasta pessoal>/<arquivo> .claude/skills/setup/orquestracao/<arquivo>` e peça o aceite. Se a pessoa quiser manter algum deles, não rode o `--substituir`: diga que o kit ficou parcial e quais partes ficaram de fora.
- **`env mantido`:** a variável já existia com outro valor e não foi alterada. Diga qual valor ficou e qual o kit sugere, e deixe a decisão com a pessoa.
- **`copia`:** o caminho da cópia do `settings.json` feita antes da alteração. Informe no resumo.
- **`settings erro`:** nada foi alterado. Mostre o erro e registre como pendência.

Não edite o `settings.json` à mão para completar o que o script não fez. Para desfazer a instalação, o comando é `python3 .claude/skills/setup/orquestracao.py remover`.

### 8. Diga como ficou

Feche com um resumo curto:

- o que foi copiado, o que já estava atualizado e o que a pessoa preferiu manter;
- como ficou o MCP do Jira;
- a tabela final dos MCPs de sustentação, com o resultado do último `testar` de cada um (`ok`, `erro` ou `pendência`). Para cada pendência, diga o arquivo que falta preencher (`~/.es-mcp.env`, `~/.chatwoot-hubmax-mcp.env` ou `~/.chatwoot-appstore-mcp.env`) e que, depois de preencher, basta rodar `python3 .claude/skills/setup/mcps.py testar <nome>` neste repositório ou `/setup` de novo;
- se o kit de orquestração foi instalado, recusado ou não oferecido e, quando instalado, onde está a cópia do `settings.json` e como desfazer;
- o que ainda depende dela, como o login no navegador, um MCP com falha ou reabrir o Claude Code;
- um exemplo de uso para testar, escolhido entre as skills que ficaram instaladas.

Se algum passo falhou, mostre o erro e diga o que não foi feito. Não descreva como concluído o que não foi.

## Regras

- **Nada fora do combinado.** O setup só mexe em `agents/` e `skills/` da pasta pessoal e na configuração de MCP do Claude Code. Não instala programas e não mexe no repositório. A pasta `mcp/` da pasta pessoal e os arquivos `.env` de credenciais (`~/.es-mcp.env` e `~/.chatwoot-*-mcp.env`) só são criados pelo script dos MCPs de sustentação, no passo 6, com aceite próprio. O `settings.json`, `rules/` e `hooks/` só são alterados pelo script do kit de orquestração, no passo 7, com aceite próprio. O script deixa uma cópia do `settings.json` ao lado do original, e os hooks, quando rodam, guardam um marcador por sessão em `state/`.
- **Nunca substitua sem mostrar.** Arquivo diferente só é trocado depois de a pessoa ver a diferença e aceitar.
- **Sem credenciais.** Não peça, não leia e não grave token, senha ou e-mail de ninguém. Não rode comandos que imprimam a configuração dos servidores MCP, como `claude mcp get`, porque ela pode conter tokens.
