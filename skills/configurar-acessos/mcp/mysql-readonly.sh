#!/usr/bin/env bash
# Servidor MCP "mysql-readonly": consultas na réplica de leitura do MySQL de
# produção, com o usuário de leitura de mysql-readonly.env.
#
# Três travas de escrita, da mais forte para a mais fraca:
#   1. o servidor é uma réplica com read_only=1;
#   2. as flags ALLOW_*_OPERATION=false abaixo, definidas depois de carregar o
#      arquivo da pessoa, para ele não conseguir ligá-las;
#   3. o endereço vem do enderecos.env, copiado da wiki do time, e não do
#      arquivo da credencial; e o testar.py confere o read_only=1.
#
# A versão é fixa de propósito. Cuidado com pacotes de nome parecido: o certo é
# @benborla29, com o 29.
PACOTE="@benborla29/mcp-server-mysql@2.0.9"

. "$(dirname "$0")/comum.sh"
enderecos
exigir MYSQL_REPLICA_HOST MYSQL_REPLICA_PORT MYSQL_REPLICA_DB
credencial mysql-readonly.env

[ -n "${MYSQL_USER:-}" ] && [ -n "${MYSQL_PASS:-}" ] ||
  falhar "mysql-readonly.env sem credencial: preencha MYSQL_USER e MYSQL_PASS."

export MYSQL_HOST="$MYSQL_REPLICA_HOST"
export MYSQL_PORT="$MYSQL_REPLICA_PORT"
export MYSQL_DB="${MYSQL_DB:-$MYSQL_REPLICA_DB}"
export ALLOW_INSERT_OPERATION=false
export ALLOW_UPDATE_OPERATION=false
export ALLOW_DELETE_OPERATION=false

usar_node
exec npx -y "$PACOTE"
