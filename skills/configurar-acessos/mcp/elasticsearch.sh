#!/usr/bin/env bash
# Servidor MCP "elasticsearch": busca nos logs de produção do Elastic Cloud.
# Roda a imagem oficial do Elastic no Docker, com o endereço e a API key do
# ~/.es-mcp.env. É o mesmo comando que o /jornada:setup registra, com duas
# diferenças: abre o OrbStack ou o Docker Desktop quando estão parados e para
# com uma mensagem clara quando falta algo no arquivo.
#
# A versão é fixa de propósito, e igual à do /jornada:setup: uma imagem nova só
# entra depois de alguém testar e atualizar nos dois lugares.
IMAGEM="docker.elastic.co/mcp/elasticsearch:0.4.6"

. "$(dirname "$0")/comum.sh"
ler_es_env
exigir_chave_elastic
usar_docker
# O arquivo vai inteiro para o contêiner (--env-file), sem nenhum valor na
# linha de comando, para a chave não aparecer na lista de processos.
exec docker run -i --rm --env-file "$ES_ENV" "$IMAGEM" stdio
