#!/usr/bin/env bash
# Servidor MCP "kibana-read": saved objects, dashboards e busca pelo Kibana de
# produção, com a mesma API key do Elastic.
#
# Duas travas contra escrita: a própria chave, criada só de leitura, e as
# regras de deny que o permissoes.py aplica no settings.json (integração
# kibana-read), porque o pacote não tem modo só leitura.
#
# A versão é fixa de propósito: uma versão nova só entra depois de alguém
# conferir se ela trouxe ferramenta de escrita nova e atualizar o
# permissoes.json junto.
PACOTE="@tocharianou/mcp-server-kibana@0.11.1"

. "$(dirname "$0")/comum.sh"
enderecos
exigir ELASTIC_KIBANA_URL ELASTIC_KIBANA_SPACE
ler_es_env
exigir_chave_elastic

export KIBANA_URL="$ELASTIC_KIBANA_URL"
export KIBANA_API_KEY="$ES_API_KEY"
# Sem space, o Kibana abre o Default, que a engenharia não acessa. Um space
# inválido dá erro 500, então o formato é conferido antes. O valor nunca é
# impresso: já aconteceu de a chave parar nessa variável.
export KIBANA_DEFAULT_SPACE="$ELASTIC_KIBANA_SPACE"
printf '%s' "$KIBANA_DEFAULT_SPACE" | grep -qE '^[a-z0-9_-]{1,40}$' ||
  falhar "ELASTIC_KIBANA_SPACE em $ENDERECOS não parece um id de space (letras minúsculas, números, _ e -)."
unset ES_API_KEY ES_USERNAME ES_PASSWORD KIBANA_USERNAME KIBANA_PASSWORD

usar_node
exec npx -y "$PACOTE"
