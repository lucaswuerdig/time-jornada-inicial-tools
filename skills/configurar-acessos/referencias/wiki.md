# Endereços: da wiki do time

Os endereços dos acessos (Elastic, Kibana, réplica, GitLab e os IPs dos sandboxes) não são segredo, mas são internos. Por isso ficam na wiki do time, que é privada, e não no repositório do plugin, que é público. Esta skill copia os valores da wiki para arquivos da pessoa, em `~/.config/appmax-mcp/` (ou na pasta de `APPMAX_MCP_DIR`):

| Arquivo | O que tem | Quem lê |
| --- | --- | --- |
| `enderecos.env` | Kibana, space, índice principal de log, réplica e GitLab | Lançadores, `checar.sh`, `testar.py` e `chave_elastic.py` |
| `sandboxes.tsv` | Atalho SSH e IP de cada sandbox | `ssh_sandboxes.py` |
| `~/.es-mcp.env` (só a linha `ES_URL`) | Endereço do Elasticsearch, junto da API key, como o `/jornada:setup` espera | Servidor `elasticsearch` e `chave_elastic.py` |

Endereços podem ser lidos e mostrados. Credenciais, não: nada daqui entra no `~/.es-mcp.env` além do `ES_URL`, e só pelo `chave_elastic.py url`.

## 1. Ache a wiki

A wiki (`wiki-llm`) é um repositório Git. As fontes ficam em `kb/`, e as páginas geradas a partir delas em `template-okf/wiki/`.

```bash
[ -n "${WIKI_LLM_DIR:-}" ] && ls "$WIKI_LLM_DIR/template-okf/wiki/index.md"
find ~ -maxdepth 4 -path '*/Library' -prune -o -type f -path '*/template-okf/wiki/index.md' -print 2>/dev/null | head
```

- **Achou:** se a árvore estiver limpa (`git status --porcelain` vazio), atualize com `git -C <pasta> pull --ff-only`. Com mudança local ou falha no pull, leia como está e avise que pode estar desatualizada.
- **Não achou:** pergunte se pode clonar, sugerindo `~/projects/wiki-llm`. O endereço do repositório não fica aqui, porque este repositório é público: use `WIKI_LLM_URL`, se estiver definida, ou peça à pessoa. O clone precisa da NetBird e de acesso ao projeto no GitLab; um `403` quer dizer que a pessoa ainda não tem acesso e precisa pedir a quem mantém a wiki. Diga que, para as próximas vezes, dá para definir `WIKI_LLM_DIR` com o caminho do clone.

## 2. Ache os endereços

```bash
grep -ril -E "ELASTIC_KIBANA_URL|MYSQL_REPLICA_HOST|configurar-acessos|sandbox" <wiki>/kb <wiki>/template-okf/wiki
```

A fonte esperada tem um bloco `env` com as variáveis do `enderecos.env` mais o `ES_URL`, e um bloco `tsv` com os sandboxes, no formato do modelo abaixo. Prefira a fonte em `kb/`, que é a de verdade; a página gerada pode ter reescrito o bloco.

O que a wiki marca como `TODO`, lacuna ou divergência não é fato: pergunte antes de usar.

## 3. Mostre e grave

Mostre à pessoa os valores que vai gravar, de onde vieram (arquivo e data do último commit da wiki) e, com o aceite:

1. **`enderecos.env`:** se não existir, crie a partir de `$S/modelos/enderecos.env`, com a pasta em 700. Preencha cada variável com o valor da wiki, entre aspas simples. Ao atualizar, troque só as linhas que mudaram.
2. **`sandboxes.tsv`:** se não existir, crie a partir de `$S/modelos/sandboxes.tsv` e acrescente as linhas do bloco `tsv`, com TAB entre o atalho e o IP. Ao atualizar, substitua as linhas e mantenha o cabeçalho.
3. **`ES_URL`:** `python3 "$S/chave_elastic.py" url <ES_URL da wiki>`. O script cria o `~/.es-mcp.env` com permissão 600 se ele não existir e troca só a linha do `ES_URL`, sem ler nem mostrar a chave.

Rode o `checar.sh` de novo e confira que a linha virou `enderecos ok`.

## Quando a wiki não tem

Pergunte à pessoa. Se ela não souber, quem sabe é alguém do time ou o SRE (os IPs dos sandboxes saem nos chamados do SRE). Não invente endereço e não copie de outro lugar sem a pessoa confirmar.

No fim, sugira registrar na wiki o que faltou, pelo fluxo dela: escrever a fonte em `kb/time-jornada-inicial/`, rodar o `INGEST` e abrir um MR. Ofereça escrever o texto da fonte, com este modelo:

````markdown
# Acessos de desenvolvimento: endereços

Usado pela skill `/jornada:configurar-acessos` do plugin `jornada`. Não são segredo, mas são internos, por isso ficam aqui e não no repositório do plugin, que é público. Credenciais nunca entram aqui.

## Endereços

Conferidos em <data>.

```env
ES_URL=https://<host do Elasticsearch>
ELASTIC_KIBANA_URL=https://<host do Kibana>
ELASTIC_KIBANA_SPACE=<id do space do time>
ELASTIC_INDICE_LOG=<padrão do índice principal de log>
MYSQL_REPLICA_HOST=<host da réplica de leitura>
MYSQL_REPLICA_PORT=<porta>
MYSQL_REPLICA_DB=<banco>
GITLAB_URL=https://<host do GitLab da Plataforma>
```

## Sandboxes

Atalho SSH e IP privado, separados por TAB. Os IPs mudam quando um ambiente é recriado: conferidos em <data>.

```tsv
sandbox-<nome>	<ip>
```

| Ambiente | Atalho | Painel | Pasta da aplicação | Banco |
| --- | --- | --- | --- | --- |
| <nome> | `sandbox-<nome>` | <url do painel> | <pasta> | <banco> |

## Índices de log

| Índice | O que tem |
| --- | --- |
| <padrão> | <o que tem> |

## GitLab

| Projeto | Caminho no GitLab |
| --- | --- |
| <projeto> | <grupo>/<projeto> |
````
