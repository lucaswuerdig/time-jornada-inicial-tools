# Elastic: logs de produção (elasticsearch e kibana-read)

Dois servidores com a mesma credencial, os dois no cluster de observabilidade de produção, no Elastic Cloud:

- **`elasticsearch`:** busca direto nos índices. É o que resolve quase toda investigação. Roda a imagem oficial do Elastic no Docker, a mesma do `/jornada:setup`.
- **`kibana-read`:** saved objects, dashboards e busca pelo Kibana, sempre no space do time (`ELASTIC_KIBANA_SPACE`, no `enderecos.env`). Roda um pacote npm que não tem modo só leitura.

O Elastic Cloud abre sem VPN.

Os dois leem o endereço do Elasticsearch e a API key do `~/.es-mcp.env`, o mesmo arquivo que o `/jornada:setup` cria. O endereço do Kibana e o space vêm do `enderecos.env` da pessoa, copiado da wiki do time ([wiki.md](wiki.md)).

## Junto com o `/jornada:setup`

O passo de investigação de sustentação do `/jornada:setup` também configura um servidor `elasticsearch`, com a mesma imagem e o mesmo `~/.es-mcp.env`. As duas skills dividem o arquivo e o servidor:

- **`mcp elasticsearch setup`:** o servidor foi registrado pelo setup. Vale como pronto: não remova e não adicione de novo. Cuide só do que falta, como o `kibana-read`, as travas e o teste.
- **O setup registra no escopo local,** como esta skill: vale só no repositório em que foi rodado. Em outro repositório, o `checar.sh` mostra `mcp elasticsearch faltando`. Adicione o daqui no escopo local desse repositório: usa o mesmo arquivo e a mesma imagem, e no repositório do setup o registro dele continua valendo. Escopo de usuário, só se a pessoa pedir.
- **A receita de chave do setup é diferente da daqui.** A dele serve para o `elasticsearch`, mas não dá acesso ao space do Kibana, e o `chave_elastic.py checar` mostra `kibana space <space> sem-acesso`. Para usar o `kibana-read`, a pessoa cria uma chave com a receita abaixo, que serve para os dois servidores, e grava por cima da anterior no mesmo arquivo.

## Como é o acesso desde 27/11/2026

O login nos Kibanas da Elastic Cloud passou a ser pelo Keycloak, com a conta Google da empresa, e os usuários com senha foram removidos. As permissões vêm do time da pessoa no Keycloak. Para acesso programático, como estes servidores, **cada pessoa cria a própria API key** no Kibana.

Sem nenhuma restrição, a chave tem as mesmas permissões da pessoa e vale para o cluster inteiro, não só para o space onde foi criada. Por isso a chave daqui é criada com um bloco de privilégios que a deixa **só de leitura**: o Elastic e o Kibana recusam escrita mesmo que alguém tente.

Se o `~/.es-mcp.env` só tem `ES_USERNAME` e `ES_PASSWORD` (linha `credencial elastic senha-antiga` no `checar.sh`), aquele login não funciona mais: siga os passos abaixo para trocar pela chave.

## Pré-requisitos

- **Docker:** OrbStack ou Docker Desktop instalado. Não precisa estar aberto: o lançador abre e espera até 25 segundos.
- **Node 18 ou mais novo,** para o `kibana-read`.
- **Acesso ao Kibana de produção pelo Keycloak.** Se a pessoa não consegue entrar ou não vê o space do time, quem resolve é a SRE.
- **Endereços copiados da wiki:** `enderecos ok` e `credencial elastic` diferente de `faltando` e de `sem-url` no `checar.sh`. Se não, siga antes o [wiki.md](wiki.md).

## Criar ou renovar a chave

Monte os links com os valores do `enderecos.env` e passe para a pessoa. Quem cria a chave é ela, no navegador.

1. **Entrar** em `$ELASTIC_KIBANA_URL`, com "Log in with Keycloak".
2. **Abrir a tela de API keys já no space do time:** `$ELASTIC_KIBANA_URL/s/$ELASTIC_KIBANA_SPACE/app/management/security/api_keys`. Sem o `/s/<space>` no endereço, o Kibana abre o space Default, que a engenharia não acessa, e mostra "You do not have permission to access the requested page". Não é falta de permissão: é só o space errado. O seletor de spaces fica em `$ELASTIC_KIBANA_URL/spaces/space_selector`.
3. **Create API key,** com:
   - **Name:** `claude_api_key`. **Type:** Personal.
   - **Apply expiration date:** ligado, com **90 dias**. Sem validade, a chave vale até alguém invalidar.
   - **Control security privileges:** ligado, trocando o JSON por este, com o `ELASTIC_KIBANA_SPACE` do `enderecos.env` no lugar de `<space>`:

     ```json
     {"mcp-somente-leitura":{"cluster":[],"indices":[{"names":["*"],"privileges":["read","view_index_metadata"],"allow_restricted_indices":false}],"applications":[{"application":"kibana-.kibana","privileges":["space_read"],"resources":["space:<space>"]}]}}
     ```

     O `*` não amplia nada: a chave nunca passa das permissões da pessoa.
   - **Add metadata:** desligado.
4. **Copiar o valor "Encoded".** Não é o Beats, nem o Logstash, nem o JSON. Ele só aparece uma vez.
5. **Gravar a chave.** Com o valor na área de transferência, rode:

   ```bash
   python3 "$S/chave_elastic.py" gravar
   ```

   O script lê a chave da área de transferência, confere o formato, guarda uma cópia do arquivo anterior em `~/.config/appmax-mcp/`, grava no `~/.es-mcp.env` com permissão 600 mantendo o `ES_URL`, tira o usuário e a senha antigos e limpa a área de transferência. Ele não recebe a chave como argumento de propósito: **nunca passe a chave na linha de comando**, porque ela fica no histórico do shell. Se a área de transferência não estiver disponível, a pessoa cola à mão no arquivo, depois de `ES_API_KEY=`, **sem aspas**: o Docker lê o arquivo ao pé da letra.
6. **Conferir a chave:**

   ```bash
   python3 "$S/chave_elastic.py" checar
   ```

   | Linha | O que se espera |
   | --- | --- |
   | `chave autenticada nome=<nome>` | A chave funciona. `chave recusada 401` quer dizer inválida, invalidada ou expirada. |
   | `chave validade <data> dias=<n>` | A data de expiração. `validade nenhuma` quer dizer que a expiração ficou desligada: recomende recriar com 90 dias. |
   | `chave leitura ok` | Lê os índices de log. `faltando` quer dizer que o time da pessoa não tem leitura nesses índices: falar com a SRE. |
   | `chave escrita bloqueada` | Não escreve nos índices. `liberada` quer dizer que o JSON do passo 3 não foi aplicado: recriar a chave. |
   | `kibana escrita bloqueada` | Não altera dashboards nem buscas salvas no space. `liberada` também pede recriar a chave. |
   | `kibana space <space> ok` | Enxerga o space do time. `sem-acesso` quer dizer space errado, sem permissão ou uma chave criada pela receita do setup, que não inclui o Kibana. `desconhecido` quer dizer que falta o Kibana ou o space no `enderecos.env`. |

7. **Invalidar a chave anterior,** na mesma tela de API keys, quando for uma renovação.

## Configurar os servidores

1. **Servidores.** Para cada um que estiver `faltando`, com `<lancadores>` sendo a pasta que o `lancadores.py checar` informa. Com `mcp elasticsearch setup`, adicione só o `kibana-read`:

   ```bash
   claude mcp add -s local elasticsearch -- bash "<lancadores>/mcp/elasticsearch.sh"
   claude mcp add -s local kibana-read -- bash "<lancadores>/mcp/kibana-read.sh"
   ```

2. **Travas do Kibana.** A chave já é só de leitura, mas o pacote tem ferramentas que criam, alteram e apagam dashboards e chamam qualquer rota da API. As regras de deny bloqueiam essas ferramentas antes de chegar ao Kibana. Mostre o que muda com `python3 "$S/permissoes.py" listar kibana-read` e, com o aceite:

   ```bash
   python3 "$S/permissoes.py" aplicar kibana-read
   ```

3. **Teste:**

   ```bash
   python3 "$S/testar.py" elasticsearch
   python3 "$S/testar.py" kibana-read
   ```

4. **Sessão aberta:** os servidores só leem a chave quando sobem. Depois de gravar ou renovar a chave, a pessoa usa `/mcp` → Reconnect nos dois, ou abre uma sessão nova.

## Versões

As versões da imagem e do pacote são fixas nos lançadores. A imagem do `elasticsearch` é a mesma do `/jornada:setup`: atualize nos dois lugares no mesmo PR. Para atualizar o `kibana-read`, confira se a versão nova trouxe ferramenta de escrita e inclua no `permissoes.json` no mesmo PR.
