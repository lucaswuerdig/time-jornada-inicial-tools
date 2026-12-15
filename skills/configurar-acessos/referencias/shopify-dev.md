# Shopify Dev (shopify-dev-mcp)

Servidor oficial da Shopify com a documentação das APIs e a validação de GraphQL, Liquid e extensões. Não precisa de credencial e não acessa nenhuma loja. Serve para quem mexe nos apps Shopify (boleto, cartão, Pix, companion e appconverte): use-o para confirmar um fato da Shopify antes de afirmar.

## Passos

1. **Servidor**, se estiver `faltando`, com `<lancadores>` sendo a pasta que o `lancadores.py checar` informa:

   ```bash
   claude mcp add --scope user shopify-dev-mcp -- bash "<lancadores>/mcp/shopify-dev-mcp.sh"
   ```

2. **Teste:**

   ```bash
   python3 "$S/testar.py" shopify-dev-mcp
   ```

O plugin oficial da Shopify para o Claude Code traz skills que também usam esse servidor. Os dois convivem.
