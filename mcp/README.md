# MCPs de sustentação

Quatro servidores MCP só de leitura, usados pelas skills [`sustentacao-appstore`](../skills/sustentacao-appstore/SKILL.md) e [`investigar-sus`](../skills/investigar-sus/SKILL.md). Quem instala é o `/jornada:setup`. Para fazer na mão, a partir da pasta do plugin:

```bash
python3 skills/setup/mcps.py checar
python3 skills/setup/mcps.py instalar
python3 skills/setup/mcps.py abrir elasticsearch   # cria e abre o .env no editor
python3 skills/setup/mcps.py testar                 # leitura real com cada MCP instalado
```

O instalador copia o servidor (e o `protecao.py`, quando ele usa) para `<pasta pessoal do Claude Code>/mcp/<nome>/` (`CLAUDE_CONFIG_DIR` ou, se a variável não existir, `~/.claude`), cria o arquivo de credenciais vazio quando falta e registra o servidor com escopo `user`. Depois de um `git pull`, rode o `instalar --substituir` para atualizar.

## `dbeaver-db`

Consulta os bancos da pessoa, inclusive produção. As conexões vêm de duas fontes, lidas a cada chamada: o DBeaver e os login-paths do `mysql_config_editor`. As senhas ficam só em memória e nunca voltam nas respostas. Precisa do [uv](https://docs.astral.sh/uv/), que baixa sozinho as dependências do script. O instalador procura as conexões em `<workspace>/General/.dbeaver/data-sources.json` (ou `data-sources-*.json`), com o workspace em `DBEAVER_WORKSPACE` ou, se a variável não existir, no padrão do sistema: `~/Library/DBeaverData/workspace6` no macOS, `~/.local/share/DBeaverData/workspace6` no Linux e `%APPDATA%\DBeaverData\workspace6` no Windows. 

**Sem DBeaver.** Para quem não usa DBeaver, o MCP também lê os login-paths do `mysql_config_editor` (`~/.mylogin.cnf`, o mesmo arquivo do `mysql` CLI). Cada login-path vira uma conexão com o mesmo nome, com as mesmas travas. Crie com `mysql_config_editor set --login-path=app_prod --host=<host> --user=<usuário somente leitura> -p` (a senha é digitada no terminal, nunca na conversa). O arquivo não guarda o banco padrão: defina `DB_MCP_DATABASES` (ex. `app_prod=app`) no registro do MCP ou qualifique as tabelas como `banco.tabela`. O nome da conexão diz o ambiente, como no DBeaver: `app_prod` é produção.

Sem DBeaver nem login-path, o `dbeaver-db` não é instalado.

| Regra | Como funciona |
| --- | --- |
| Só leitura | Aceita uma instrução por chamada, começando com `SELECT`, `WITH`, `SHOW`, `DESCRIBE` ou `EXPLAIN`, e roda dentro de transação `READ ONLY`. O SQL passa por um analisador que respeita aspas e comentários e precisa passar nos dois modos de escape (com e sem barra invertida). |
| Produção | Produção é o padrão. Só é tratada como não-produção a conexão que tem `local`, `hml`, `homolog`, `dev`, `develop`, `staging`, `qa` ou `test` como palavra inteira no nome ou no host. Se `prod` aparecer, é produção. |
| Timeout | 15 s em produção e 30 s fora dela. |
| Custo | Em produção, roda `EXPLAIN` antes e recusa varredura completa de tabela com mais de 200 mil linhas, ou plano que estima mais de 5 milhões de linhas lidas. Não aceita `EXPLAIN ANALYZE`. |
| Limite | 200 linhas por padrão e 1.000 no máximo, lidas sem trazer o resto do resultado. |
| Máscara | Usa a coluna de origem que o MySQL informa, e não o rótulo: coluna sensível é mascarada mesmo renomeada. Coluna calculada (função, `CAST`, JSON) é mascarada inteira quando a consulta cita coluna sensível. Por fim, todo valor passa pela máscara por conteúdo (veja abaixo). |
| Segredo | Coluna de segredo (senha, token, hash...) só pode ser selecionada direto ou testada com `IS NULL`; coluna de hash também aceita `= 'valor exato'`. Filtro, função ou `JOIN` sobre ela permitiria adivinhar o valor e é recusado, assim como extrair `$.password` de JSON. |
| Contorno | Recusa alias de coluna sensível (inclusive entre aspas), lista de colunas em CTE ou tabela derivada e `UNION` quando a consulta cita coluna sensível. Também recusa funções que transformam o valor ou o levam para a mensagem de erro (`HEX`, `TO_BASE64`, `AES_DECRYPT`, `EXTRACTVALUE`, `*_to_xml`, `row_to_json`...). |
| Erros | O erro do banco volta só com o código, salvo erro de sintaxe ou de nome de coluna ou tabela, porque o texto pode trazer o valor de uma linha. |
| PostgreSQL | Só fora de produção. |

Variáveis opcionais: `DB_MCP_TIMEOUT_S`, `DB_MCP_TIMEOUT_PROD_S`, `DB_MCP_MAX_ROWS`, `DB_MCP_MAX_SCAN_ROWS`, `DB_MCP_MAX_EXAMINE_ROWS` e `DB_MCP_EXPLAIN_GUARD` (`prod`, `all` ou `off`).

## `elasticsearch`

Busca nos logs. Substitui a imagem `docker.elastic.co/mcp/elasticsearch`, que não deixa configurar timeout nem esconder dados. Usa só a biblioteca padrão do Python 3.9 ou mais novo.

As credenciais ficam em `~/.es-mcp.env`, que só a própria pessoa lê:

```
ES_URL=https://...
ES_API_KEY=...
```

| Regra | Como funciona |
| --- | --- |
| Janela de tempo | Obrigatória em toda busca, de no máximo 72 h. O padrão é a última hora. |
| Timeout | 15 s no Elasticsearch e no cliente. Quando o cliente fecha a conexão, o Elasticsearch cancela a busca. |
| Janela | Sem arredondamento (`now/d`), que alargaria a janela, e só nos campos `@timestamp`, `timestamp`, `event.created` e `event.ingested`. |
| Consultas aceitas | `bool`, `match`, `match_phrase`, `term`, `terms`, `range`, `exists`, `prefix`, `wildcard` e `query_string`, entre outras de uma lista fechada. Sem `script`, `regexp` (nem `/.../` dentro de `query_string`), `fuzzy`/`fuzziness`/`~`, `runtime_mappings`, terms lookup, curinga em `fields` nem curinga no começo do termo. Caminhos de URL vão entre aspas: `message:"/api/v3/order"`. |
| Limites | Até 100 documentos por busca e paginação até 500. Agregações: `terms` com até 50 buckets e sem `include`/`exclude`, `date_histogram` com até 500 barras na janela, `filters` com até 10 cláusulas, `top_hits` só com `size`, `sort` e `_source`, e até 3 níveis de aninhamento. Agregação sobre campo sensível é recusada, inclusive via `.keyword`. |
| Índices | Até 5 índices por busca, no máximo 2 com curinga. Índice exato precisa de 3 caracteres; padrão com curinga precisa de 8 caracteres fixos antes do `*` (`nginx-servico-*`). Recusa `*`, `_all` e esconde os índices de sistema e os de segurança (auth, sudo, ossec, secure, audit). |
| Máscara | Pelo nome do campo e pelo conteúdo, inclusive no meio do `message`. |

Variáveis opcionais: `ES_MCP_ENV_FILE`, `ES_MCP_TIMEOUT_S`, `ES_MCP_MAX_WINDOW_H`, `ES_MCP_MAX_DOCS`, `ES_MCP_MAX_FIELD_CHARS` e `ES_MCP_DENY`.

### API key recomendada

Crie a chave no Kibana (*Stack Management > API keys*, ou *Dev Tools*) só com leitura nos índices de que a sustentação precisa e com prazo de validade:

```json
POST /_security/api_key
{
  "name": "mcp-sustentacao",
  "expiration": "90d",
  "role_descriptors": {
    "leitura_logs": {
      "cluster": [],
      "indices": [
        {
          "names": ["<padrões de índice de log da wiki>"],
          "privileges": ["read", "view_index_metadata"],
          "field_security": { "grant": ["*"], "except": ["*password*", "*token*", "*secret*", "*authorization*", "*cookie*"] }
        }
      ]
    }
  }
}
```

O `field_security` tira os campos estruturados do resultado já no Elasticsearch. Ele não alcança o texto dentro do `message`, que continua dependendo da máscara do MCP.

## `chatwoot-hubmax` e `chatwoot-appstore`

Leem as conversas do Chatwoot: transcrição completa (com notas internas), dados da conversa, contatos, caixas de entrada, etiquetas e times. O código é um só, `chatwoot/server.py`, e a instância é escolhida por `--instancia hubmax` ou `--instancia appstore`.

| Instância | Host | Credenciais |
| --- | --- | --- |
| `hubmax` | o do Hubmax (na wiki do time) | `~/.chatwoot-hubmax-mcp.env` |
| `appstore` | o da AppStore (na wiki do time) | `~/.chatwoot-appstore-mcp.env` |

```
CHATWOOT_BASE_URL=https://<endereço da instância>
CHATWOOT_ACCOUNT_ID=1
CHATWOOT_API_TOKEN=...
```

As credenciais vêm só desse arquivo: variáveis `CHATWOOT_*` exportadas no shell são ignoradas, para o token de uma instância nunca ir para a outra. `CHATWOOT_ENV_FILE` troca o caminho do arquivo. O servidor não segue redirect, e conversas muito longas voltam com as mensagens mais recentes (até 60 mil caracteres).

O token é o *Token de acesso* do perfil de quem usa e dá o mesmo acesso dessa pessoa. O servidor só chama rotas de leitura. As conversas não passam pela máscara, porque o atendimento precisa do nome e do contato para achar a conta. A skill de sustentação é quem cuida de não repetir esses dados na resposta.

## A máscara (`protecao.py`)

É a mesma nos dois servidores e funciona em duas camadas:

1. **Pelo nome.** Coluna, campo ou chave de JSON com nome de segredo (`password`, `token`, `secret`, `client_key`, `hash`, `authorizationCode`, `authCode`...) vira `***`. Com nome de dado pessoal (`cpf`, `email`, `telephone`, `firstname`, `ownerName`, `postcode`, `address_*`, `ip`...), fica só com o começo e o fim (`ma***za`). O nome é lido em snake_case, camelCase e kebab-case, sufixos de multi-campo como `.keyword` e `.raw` são ignorados, e `_id`, `_at` e `_type` no fim tiram o campo da lista (`payment_token_id` não é segredo). Também vale para listas `{"name": "billing_address", "value": "..."}`.
2. **Pelo conteúdo.** Qualquer texto passa por regras que reconhecem e-mail, CPF e CNPJ válidos (com dígito verificador), cartão (Luhn), celular, JWT, `Bearer`, hash de senha, chave AWS, chave `sk_`, chave privada, credencial em URL e sequências aleatórias longas. Isso vale também para JSON escapado várias vezes dentro de um log, `var_export` e `print_r` do PHP.

A máscara é uma proteção do lado de quem consulta, feita no melhor esforço. Dado pessoal ainda pode ser usado como filtro (`WHERE email = '...'`), porque a sustentação precisa achar o cliente pelo que vem no chamado; em consequência, quem já sabe um pedaço do valor consegue testar o resto por tentativa. A garantia forte está na origem: um usuário de banco sem `SELECT` nas colunas sensíveis (ou com acesso só a views) e uma API key com `field_security`.

## Testes

```bash
python3 mcp/testes.py
python3 mcp/testes_elastic_chatwoot.py
```

Os testes não acessam rede nem banco. Eles cobrem a máscara, inclusive com um log real de integração com os valores trocados por dados inventados, a validação de SQL e as regras de índice, janela e consulta do Elastic. Ao mexer na máscara, acrescente o formato novo como teste.
