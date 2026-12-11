#!/usr/bin/env bash
# Mostra o estado de cada acesso nesta máquina. Não instala nem altera nada, e
# nunca imprime o valor de uma credencial: dos arquivos da pessoa, diz só se
# estão preenchidos. O "claude mcp list" inicia os servidores MCP já
# configurados para testar a conexão, então pode levar alguns segundos.
#
# Saída, uma linha por item:
#   ferramenta netbird <conectada|desconectada|ausente>
#   ferramenta docker <rodando|parado|ausente>
#   ferramenta node <ok|ausente>
#   ferramenta claude <ok <caminho>|ausente>
#   enderecos <ok|faltando|incompleto> <arquivo> [faltam=<VAR,...>]
#   credencial elastic <ok|faltando|sem-url|vazia|aspas|senha-antiga|formato-invalido|permissao-aberta>
#   credencial mysql-readonly <ok|faltando|vazia|permissao-aberta>
#   lancadores <ok|faltando|desatualizado> <pasta>
#   mcp <servidor> <nosso|setup|antigo|outro|faltando> [status do claude mcp list]
#   mcp sem-cli | mcp lista-erro <mensagem>
#   conector slack <conectado|autenticar|falha|faltando> [status]
#   permissoes <integração> <aplicadas|parciais|faltando> <ok>/<total> [pessoa=<n>]
#   ssh sandboxes <ok|faltando|desatualizado|sem-lista> [usuario=<usuário>|<arquivo>]
#   ssh sobrescrito <atalho> usuario-efetivo=<usuário>
#   alcance <elastic|gitlab|mysql> <ok|sem-rota|sem-endereco>
#
# Os endereços não estão no repositório, que é público: vêm da wiki do time,
# e a skill copia para o enderecos.env e o sandboxes.tsv da pessoa. Eles não
# são segredo e podem ser lidos. O ~/.es-mcp.env, que tem a API key, não: dele
# só sai o estado, pelo chave_elastic.py, e o host do ES_URL para o alcance.
set -u

S="$(cd "$(dirname "$0")" && pwd)"
CREDENCIAIS="${APPMAX_MCP_DIR:-$HOME/.config/appmax-mcp}"
ENDERECOS="$CREDENCIAIS/enderecos.env"
ES_ENV="${ES_MCP_ENV:-$HOME/.es-mcp.env}"
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.orbstack/bin"

# --- Ferramentas ---------------------------------------------------------
netbird_bin="$(command -v netbird || true)"
[ -z "$netbird_bin" ] && [ -x /Applications/NetBird.app/Contents/MacOS/netbird ] &&
  netbird_bin=/Applications/NetBird.app/Contents/MacOS/netbird
if [ -z "$netbird_bin" ]; then
  echo "ferramenta netbird ausente"
elif "$netbird_bin" status 2>/dev/null | grep -q '^Management: Connected'; then
  echo "ferramenta netbird conectada"
else
  echo "ferramenta netbird desconectada"
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "ferramenta docker ausente"
elif docker info >/dev/null 2>&1; then
  echo "ferramenta docker rodando"
else
  echo "ferramenta docker parado"
fi

if (. "$S/mcp/comum.sh"; usar_node) >/dev/null 2>&1; then
  echo "ferramenta node ok"
else
  echo "ferramenta node ausente"
fi

# O comando claude pode estar fora do PATH: instalador nativo em ~/.local/bin,
# instalação antiga em ~/.claude/local ou npm numa versão do nvm que não é a
# padrão. Vale o primeiro que existir, na versão mais nova do Node.
claude_bin="$(command -v claude || true)"
if [ -z "$claude_bin" ]; then
  for candidato in "$HOME/.local/bin/claude" "$HOME/.claude/local/claude" \
    $(ls -d "$HOME"/.nvm/versions/node/*/bin/claude 2>/dev/null | sort -V -r); do
    if [ -x "$candidato" ]; then
      claude_bin="$candidato"
      break
    fi
  done
fi
if [ -z "$claude_bin" ]; then
  echo "ferramenta claude ausente"
else
  # O claude instalado pelo npm é um script do Node: ele precisa do node que
  # está na mesma pasta.
  if head -1 "$claude_bin" 2>/dev/null | grep -q node; then
    export PATH="$(dirname "$claude_bin"):$PATH"
  fi
  echo "ferramenta claude ok $claude_bin"
fi

# --- Endereços (copiados da wiki) -------------------------------------------
if [ ! -f "$ENDERECOS" ]; then
  echo "enderecos faltando $ENDERECOS"
else
  # shellcheck disable=SC1090
  . "$ENDERECOS"
  faltam=""
  for nome in ELASTIC_KIBANA_URL ELASTIC_KIBANA_SPACE ELASTIC_INDICE_LOG \
    MYSQL_REPLICA_HOST MYSQL_REPLICA_PORT MYSQL_REPLICA_DB GITLAB_URL; do
    [ -n "${!nome:-}" ] || faltam="$faltam,$nome"
  done
  if [ -z "$faltam" ]; then
    echo "enderecos ok $ENDERECOS"
  else
    echo "enderecos incompleto $ENDERECOS faltam=${faltam#,}"
  fi
fi

# --- Credenciais (só preenchida ou não) ----------------------------------
# preenchido <arquivo> <teste>: carrega o arquivo num subshell e avalia o teste.
preenchido() (
  set -a
  . "$1" >/dev/null 2>&1
  set +a
  eval "$2"
)

# O teste sai com 0 quando o arquivo está preenchido.
credencial() {
  local arquivo="$CREDENCIAIS/$1" nome="${1%.env}" modo
  if [ ! -f "$arquivo" ]; then
    echo "credencial $nome faltando"
    return
  fi
  if ! preenchido "$arquivo" "$2"; then
    echo "credencial $nome vazia"
    return
  fi
  modo="$(stat -L -f %Lp "$arquivo" 2>/dev/null || stat -L -c %a "$arquivo" 2>/dev/null)"
  case "$modo" in
    600 | 400) echo "credencial $nome ok" ;;
    *) echo "credencial $nome permissao-aberta" ;;
  esac
}

# O ~/.es-mcp.env é o do /jornada:setup e é lido ao pé da letra pelo Docker:
# o chave_elastic.py lê sem executar o arquivo e só diz o estado.
PYTHONDONTWRITEBYTECODE=1 python3 "$S/chave_elastic.py" estado 2>/dev/null ||
  echo "credencial elastic sem-python"
credencial mysql-readonly.env '[ -n "${MYSQL_USER:-}" ] && [ -n "${MYSQL_PASS:-}" ]'

# --- Lançadores, servidores MCP e conector do Slack ----------------------
python3 "$S/lancadores.py" checar 2>/dev/null || echo "lancadores sem-python"
if [ -z "$claude_bin" ]; then
  echo "mcp sem-cli"
elif ! lista="$("$claude_bin" mcp list 2>&1)" || [ -z "$lista" ]; then
  echo "mcp lista-erro $(echo "$lista" | tail -1)"
else
  # Do "claude mcp list" só sai o nome e o status: o comando de um servidor
  # pode ter token, então nunca é impresso.
  for nome in elasticsearch kibana-read mysql-readonly gitlab shopify-dev-mcp; do
    linha="$(echo "$lista" | grep -E "^$nome: " | head -1)"
    if [ -z "$linha" ]; then
      echo "mcp $nome faltando"
      continue
    fi
    status="${linha##* - }"
    case "$linha" in
      # O servidor aponta para a cópia fixa dos lançadores (lancadores.py).
      *"/lancadores/mcp/$nome.sh"*) dono=nosso ;;
      # Aponta para dentro de uma cópia da skill, que muda de lugar quando o
      # plugin atualiza ou quando o setup apaga as cópias antigas.
      *"configurar-acessos/mcp/$nome.sh"*) dono=antigo ;;
      # O que o /jornada:setup registra: a mesma imagem e o mesmo ~/.es-mcp.env.
      *"docker.elastic.co/mcp/elasticsearch"*".es-mcp.env"* | *".es-mcp.env"*"docker.elastic.co/mcp/elasticsearch"*)
        [ "$nome" = elasticsearch ] && dono=setup || dono=outro ;;
      *"${GITLAB_URL:-sem-endereco}/api/v4/mcp"*) [ "$nome" = gitlab ] && dono=nosso || dono=outro ;;
      *) dono=outro ;;
    esac
    echo "mcp $nome $dono $status"
  done

  slack="$(echo "$lista" | grep -i -E '^claude\.ai Slack: ' | head -1)"
  if [ -z "$slack" ]; then
    echo "conector slack faltando"
  else
    status="${slack##* - }"
    case "$status" in
      *Connected*) echo "conector slack conectado $status" ;;
      *uthentication*) echo "conector slack autenticar $status" ;;
      *) echo "conector slack falha $status" ;;
    esac
  fi
fi

# --- Permissões e SSH -------------------------------------------------------
if command -v python3 >/dev/null 2>&1; then
  python3 "$S/permissoes.py" checar
  python3 "$S/ssh_sandboxes.py" checar
else
  echo "permissoes sem-python"
  echo "ssh sem-python"
fi

# --- Alcance de rede ---------------------------------------------------------
# Só nc -z: em host da AWS, teste com /dev/tcp dispara alerta de reverse shell.
# No nc do macOS, o -w não limita a conexão: sem a NetBird, um IP privado deixa
# o teste parado. O -G é o prazo de conexão de lá; o nc do Linux não tem -G e
# respeita o -w.
prazo_nc="-w 4"
nc -h 2>&1 | grep -q -- '-G conntim' && prazo_nc="-G 4 -w 4"
alcance() {
  if [ -z "$2" ] || [ -z "$3" ]; then
    echo "alcance $1 sem-endereco"
    return
  fi
  # shellcheck disable=SC2086
  if nc -z $prazo_nc "$2" "$3" >/dev/null 2>&1; then
    echo "alcance $1 ok"
  else
    echo "alcance $1 sem-rota"
  fi
}
host() {
  [ -n "$1" ] || return 0
  local h="${1#*://}"
  echo "${h%%[:/]*}"
}
# Do ~/.es-mcp.env só sai a linha do ES_URL, que não é segredo.
es_url="$(sed -n 's/^ES_URL=//p' "$ES_ENV" 2>/dev/null | tail -1)"
alcance elastic "$(host "$es_url")" 443
alcance gitlab "$(host "${GITLAB_URL:-}")" 443
alcance mysql "${MYSQL_REPLICA_HOST:-}" "${MYSQL_REPLICA_PORT:-}"
