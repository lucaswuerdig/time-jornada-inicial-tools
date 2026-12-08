#!/usr/bin/env bash
# Mostra o que o plugin "jornada" ainda precisa na máquina: cópias antigas
# dos agents e das skills na pasta pessoal do Claude Code, que o setup de antes
# do plugin copiava e que agora duplicam o que o plugin entrega, e se o MCP do
# Jira está configurado. Não instala nem altera nada. O "claude mcp list"
# inicia os servidores MCP já configurados para testar a conexão, então pode
# levar alguns segundos.
#
# Saída, uma linha por item:
#   agent copia-antiga <igual|diferente> <arquivo>
#   skill copia-antiga <igual|diferente> <pasta>
#   skill aposentada <pasta>
#   mcp   <oficial|outro|faltando|erro|sem-cli> [linha do "claude mcp list"]
#   docker <ok|parado|faltando>
#   es-env <ok|incompleto|faltando> [permissao-aberta]
#   es-mcp <configurado|faltando>
#   mysql <ok|sem-editor|faltando> <quantidade de login-paths>
#   psql  <ok|faltando> <quantidade de serviços> [pgpass-ok|pgpass-faltando|pgpass-permissao-aberta]
#
# As linhas docker, es-env, es-mcp, mysql e psql são das fontes da skill
# investigar-sus. Nenhuma delas lê ou mostra senha, token ou API key: do
# ~/.es-mcp.env só se confere se as variáveis têm valor, e dos login-paths e
# serviços só se contam os nomes. Sem o comando "claude" ou com erro na
# listagem, a linha es-mcp não aparece: o estado do MCP fica desconhecido.
#
# Agents e skills sem cópia antiga não aparecem: o plugin já os entrega.
set -u

# A raiz do plugin, duas pastas acima de skills/setup/.
raiz="$(cd "$(dirname "$0")/../.." && pwd)"
destino="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

estado() {
  if diff -rq -x .DS_Store -x .skill-meta.json -x __pycache__ "$1" "$2" >/dev/null 2>&1; then
    echo igual
  else
    echo diferente
  fi
}

for agent in "$raiz"/agents/*.md; do
  [ -e "$agent" ] || continue
  nome="$(basename "$agent")"
  [ -e "$destino/agents/$nome" ] || continue
  echo "agent copia-antiga $(estado "$agent" "$destino/agents/$nome") $nome"
done

for skill in "$raiz"/skills/*/; do
  [ -e "$skill" ] || continue
  nome="$(basename "$skill")"
  # A skill setup nunca foi copiada para a pasta pessoal.
  [ "$nome" = "setup" ] && continue
  [ -e "$destino/skills/$nome" ] || continue
  echo "skill copia-antiga $(estado "${skill%/}" "$destino/skills/$nome") $nome"
done

# Skills que já estiveram neste repositório e saíram. O plugin não as entrega,
# mas a cópia antiga continua na pasta pessoal de quem instalou antes.
for nome in tlc-spec-driven; do
  if [ -e "$destino/skills/$nome" ]; then
    echo "skill aposentada $nome"
  fi
done

# Permissão do arquivo em octal, no macOS e no Linux.
# O -c vem primeiro: no Linux, o -f do GNU stat imprime dados do sistema de
# arquivos antes de falhar. No macOS, o -c falha sem imprimir nada.
permissao() { stat -c '%a' "$1" 2>/dev/null || stat -f '%Lp' "$1" 2>/dev/null; }
# 600 e 400 só deixam o dono ler.
fechado() { case "$(permissao "$1")" in 600|400) return 0 ;; *) return 1 ;; esac; }

if ! command -v docker >/dev/null 2>&1; then
  echo "docker faltando"
elif docker info >/dev/null 2>&1; then
  echo "docker ok"
else
  echo "docker parado"
fi

es_env="$HOME/.es-mcp.env"
if [ ! -f "$es_env" ]; then
  echo "es-env faltando"
else
  # Credencial completa: API key, ou usuário e senha.
  preenchido() { grep -Eq "^$1=[^[:space:]\"]" "$es_env"; }
  if preenchido ES_URL && { preenchido ES_API_KEY || { preenchido ES_USERNAME && preenchido ES_PASSWORD; }; }; then
    linha="es-env ok"
  else
    linha="es-env incompleto"
  fi
  fechado "$es_env" || linha="$linha permissao-aberta"
  echo "$linha"
fi

mysql_bin="$(command -v mysql || ls /usr/local/opt/mysql-client/bin/mysql /opt/homebrew/opt/mysql-client/bin/mysql 2>/dev/null | head -1)"
if [ -n "$mysql_bin" ] && [ -x "${mysql_bin%/mysql}/mysql_config_editor" ]; then
  n="$("${mysql_bin%/mysql}/mysql_config_editor" print --all 2>/dev/null | grep -c '^\[')"
  echo "mysql ok $n"
elif [ -n "$mysql_bin" ]; then
  echo "mysql sem-editor 0"
else
  echo "mysql faltando 0"
fi

psql_bin="$(command -v psql || ls /usr/local/opt/libpq/bin/psql /opt/homebrew/opt/libpq/bin/psql 2>/dev/null | head -1)"
n="$(grep -c '^\[' "$HOME/.pg_service.conf" 2>/dev/null)" || n=0
if [ ! -f "$HOME/.pgpass" ]; then
  pgpass="pgpass-faltando"
elif fechado "$HOME/.pgpass"; then
  pgpass="pgpass-ok"
else
  pgpass="pgpass-permissao-aberta"
fi
if [ -n "$psql_bin" ]; then
  echo "psql ok $n $pgpass"
else
  echo "psql faltando $n $pgpass"
fi

if ! command -v claude >/dev/null 2>&1; then
  echo "mcp sem-cli"
  exit 0
fi

# Se a listagem falhar, não dá para afirmar que o MCP está faltando.
if ! lista="$(claude mcp list 2>&1)" || [ -z "$lista" ]; then
  echo "mcp erro $(echo "$lista" | tail -1)"
  exit 0
fi

oficial="$(echo "$lista" | grep -i 'mcp\.atlassian\.com' | head -1)"
outro="$(echo "$lista" | grep -i -E 'atlassian|jira' | head -1)"

if [ -n "$oficial" ]; then
  echo "mcp oficial $oficial"
elif [ -n "$outro" ]; then
  echo "mcp outro $outro"
else
  echo "mcp faltando"
fi

es_mcp="$(echo "$lista" | grep -i -E 'elasticsearch|kibana' | head -1)"
# Só o estado: a linha do "claude mcp list" pode trazer a API key nos args.
if [ -n "$es_mcp" ]; then
  echo "es-mcp configurado"
else
  echo "es-mcp faltando"
fi
