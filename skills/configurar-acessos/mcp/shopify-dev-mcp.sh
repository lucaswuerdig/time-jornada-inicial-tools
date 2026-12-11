#!/usr/bin/env bash
# Servidor MCP "shopify-dev-mcp": documentação da Shopify e validação de
# GraphQL, Liquid e extensões. Não precisa de credencial e não acessa loja.
#
# A versão é fixa de propósito. Para atualizar, troque aqui e teste com
# python3 testar.py shopify-dev-mcp.
PACOTE="@shopify/dev-mcp@1.19.0"

. "$(dirname "$0")/comum.sh"
usar_node
export OPT_OUT_INSTRUMENTATION=true
exec npx -y "$PACOTE"
