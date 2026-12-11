# Funções usadas pelos lançadores dos servidores MCP desta pasta.
#
# O Claude Code sobe os servidores sem passar pelo seu terminal: o PATH vem
# mínimo, sem o Node do nvm, e qualquer texto em stdout quebra o protocolo MCP.
# Por isso toda mensagem daqui vai para stderr, que aparece no /mcp e no
# testar.py.

CREDENCIAIS="${APPMAX_MCP_DIR:-$HOME/.config/appmax-mcp}"
# Endereços internos: vêm da wiki do time, e não do repositório, que é público.
ENDERECOS="$CREDENCIAIS/enderecos.env"
# Endereço e credencial do Elastic, no mesmo arquivo que o /jornada:setup usa.
ES_ENV="${ES_MCP_ENV:-$HOME/.es-mcp.env}"
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"

falhar() {
  echo "[configurar-acessos] $*" >&2
  exit 1
}

# carregar <arquivo>: exporta as variáveis definidas no arquivo.
carregar() {
  [ -f "$1" ] || falhar "Arquivo não encontrado: $1. Rode /jornada:configurar-acessos."
  set -a
  . "$1"
  set +a
}

# enderecos: carrega o enderecos.env da pessoa, que a skill preenche com os
# endereços da wiki do time.
enderecos() {
  [ -f "$ENDERECOS" ] || falhar "Falta $ENDERECOS. Rode /jornada:configurar-acessos: os endereços vêm da wiki do time."
  carregar "$ENDERECOS"
}

# exigir <variável>...: para quando um endereço do enderecos.env está vazio.
exigir() {
  local nome
  for nome in "$@"; do
    [ -n "${!nome:-}" ] || falhar "$nome vazio em $ENDERECOS. Rode /jornada:configurar-acessos para copiar da wiki."
  done
}

# permissao <arquivo>: avisa quando outras pessoas da máquina podem ler.
permissao() {
  local modo
  modo="$(stat -L -f %Lp "$1" 2>/dev/null || stat -L -c %a "$1" 2>/dev/null)"
  case "$modo" in
    600 | 400) ;;
    # Só avisa: o servidor sobe, mas a pessoa precisa saber.
    *) echo "[configurar-acessos] Aviso: $1 está com permissão $modo. Rode: chmod 600 \"$1\"" >&2 ;;
  esac
}

# credencial <arquivo>: carrega um arquivo da pasta de credenciais da pessoa.
credencial() {
  carregar "$CREDENCIAIS/$1"
  permissao "$CREDENCIAIS/$1"
}

# ler_es_env: lê o ES_URL e a credencial do ~/.es-mcp.env sem executar o
# arquivo. O Docker lê esse arquivo ao pé da letra (--env-file), então ele não
# tem aspas nem export, e uma senha com caractere especial quebraria o source.
ler_es_env() {
  [ -f "$ES_ENV" ] || falhar "Falta $ES_ENV. Rode /jornada:configurar-acessos elastic."
  local linha nome valor
  ES_URL="" ES_API_KEY="" ES_USERNAME="" ES_PASSWORD=""
  while IFS= read -r linha || [ -n "$linha" ]; do
    case "$linha" in
      ES_URL=* | ES_API_KEY=* | ES_USERNAME=* | ES_PASSWORD=*)
        nome="${linha%%=*}"
        valor="${linha#*=}"
        case "$valor" in
          \'* | \"*) falhar "$ES_ENV: $nome está entre aspas. O Docker lê o arquivo ao pé da letra: tire as aspas." ;;
        esac
        printf -v "$nome" '%s' "$valor"
        ;;
    esac
  done <"$ES_ENV"
  permissao "$ES_ENV"
  [ -n "$ES_URL" ] || falhar "$ES_ENV sem ES_URL. Rode /jornada:configurar-acessos elastic: o endereço vem da wiki do time."
}

# exigir_chave_elastic: para com uma mensagem útil quando falta a API key.
exigir_chave_elastic() {
  [ -n "${ES_API_KEY:-}" ] && return 0
  if [ -n "${ES_USERNAME:-}" ]; then
    falhar "O login do Elastic com usuário e senha acabou em 27/11/2026 (agora é Keycloak). Crie uma API key e grave com /jornada:configurar-acessos elastic."
  fi
  falhar "$ES_ENV sem ES_API_KEY. Crie uma API key e grave com /jornada:configurar-acessos elastic."
}

# usar_node: garante npx no PATH, com Node 18 ou mais novo.
usar_node() {
  if ! command -v npx >/dev/null 2>&1; then
    export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
    # Carregar o nvm.sh ativa a versão padrão (nvm alias default).
    if [ -s "$NVM_DIR/nvm.sh" ]; then
      . "$NVM_DIR/nvm.sh" >/dev/null 2>&1
    fi
  fi
  if ! command -v npx >/dev/null 2>&1; then
    for d in "$HOME/.volta/bin" "$HOME/.local/share/fnm/aliases/default/bin" "$HOME/.asdf/shims"; do
      if [ -x "$d/npx" ]; then
        export PATH="$d:$PATH"
        break
      fi
    done
  fi
  command -v npx >/dev/null 2>&1 || falhar "npx não encontrado. Instale o Node.js 18 ou mais novo (nvm, Homebrew ou volta)."
  node -e 'process.exit(+process.versions.node.split(".")[0] < 18 ? 1 : 0)' 2>/dev/null ||
    falhar "Node.js $(node -v 2>/dev/null) é antigo demais. Use o 18 ou mais novo."
}

# usar_docker: garante o Docker de pé, abrindo o OrbStack ou o Docker Desktop.
usar_docker() {
  export PATH="$PATH:$HOME/.orbstack/bin:/Applications/Docker.app/Contents/Resources/bin"
  command -v docker >/dev/null 2>&1 || falhar "Docker não encontrado. Instale o OrbStack ou o Docker Desktop."
  docker info >/dev/null 2>&1 && return 0
  if command -v orb >/dev/null 2>&1; then
    orb start >/dev/null 2>&1
  elif [ -d /Applications/OrbStack.app ]; then
    open -ga OrbStack
  elif [ -d /Applications/Docker.app ]; then
    open -ga Docker
  fi
  # Espera no máximo 25 segundos: mais que isso estoura o tempo que o Claude
  # Code dá para o servidor subir.
  for _ in $(seq 1 25); do
    docker info >/dev/null 2>&1 && return 0
    sleep 1
  done
  falhar "O Docker não respondeu. Abra o OrbStack ou o Docker Desktop e abra uma sessão nova do Claude Code."
}
