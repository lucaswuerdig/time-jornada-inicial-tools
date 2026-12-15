---
name: consultar-banco
description: Regras para consultar a réplica de leitura do MySQL de produção pelo servidor MCP mysql-readonly: limite de 40 segundos por consulta, filtro por coluna indexada, fuso horário, atraso da réplica, dados pessoais e atalhos do schema do sistema. Use sempre que for rodar SQL em dados de produção, conferir o estado atual de um registro (pedido, site, carrinho, transação) ou quando alguém pedir para olhar o banco.
---

# Consultar a réplica de produção

O servidor `mysql-readonly` aponta para a réplica de leitura do banco de produção. O próprio MySQL recusa escrita (`read_only=1`), e o servidor também está com escrita desligada. Nunca tente `INSERT`, `UPDATE`, `DELETE` ou DDL por aqui. Uma correção em produção segue outro fluxo, com a pessoa, e nunca passa por esta conexão.

A ferramenta é `mcp__mysql-readonly__mysql_query` e costuma vir adiada: carregue com ToolSearch antes de usar. Se ela não existir na sessão, use `/jornada:configurar-acessos mysql`. A conexão depende da NetBird.

Antes de ir ao banco, veja se os logs já respondem (skill `consultar-logs`). O banco é para o estado atual de um registro ou para o que não é logado.

## Regras

1. **Limite de 40 segundos em toda consulta.** A ferramenta não tem timeout, e uma consulta pesada trava a sessão e carrega a réplica. Escreva sempre `SELECT /*+ MAX_EXECUTION_TIME(40000) */ ...`.
2. **Filtre por coluna indexada e use `LIMIT`.** Prefira `id`, `order_id`, `site_id` e afins. Nunca use `LIKE '%x%'` em tabela grande: a `orders` é a maior do banco, e a `shopify_carts` também é grande, principalmente na coluna `request`. Até um `COUNT` numa loja grande pode passar de 40 segundos.
3. **Só as colunas necessárias.** Nada de `SELECT *` em tabela com dado pessoal. Não cole CPF, e-mail ou telefone na resposta, em PR, Jira ou Slack.
4. **Diga antes qual consulta vai rodar.**

## Horário

- O `created_at` e os outros `DATETIME` estão gravados no horário de Brasília. **Na saída**, o servidor converte e mostra com `Z`, em UTC: um `20:58Z` foi às 17:58 em Brasília. Para cruzar com o Kibana, que também usa UTC, a saída já bate.
- **No filtro,** compare com o horário de Brasília escrito por extenso: `created_at >= '2026-11-20 14:00:00'`.
- **Nunca use `NOW()` para montar janela.** O `NOW()` da sessão está num fuso dos Estados Unidos, horas atrás de Brasília (3 horas em novembro de 2026). `created_at >= NOW() - INTERVAL 5 MINUTE` traz horas de dados. Use um horário escrito por extenso, tirado do `date` da máquina, ou ancore no `MAX(created_at)`.
- **A réplica pode atrasar.** Já ficou cerca de 16 minutos atrás. Para dado muito recente, compare o `MAX(created_at)` da tabela com o horário atual; os logs continuam em tempo real.

## Atalhos do schema (conferidos em novembro de 2026)

- A tabela de sites é `site`, no singular. `sites` não existe.
- **Loja Shopify:** `site_integrations` com `type = 18`; o domínio fica em `data.api_access_url`. A `shopify_carts.site_id` é indexada.
- **Apps de parceiro:** `app_sites` com `apps`. Loja Integrada é `apps.id = 55` e Magazord é `apps.id = 1075`. Para achar o site pelo domínio: `JSON_SEARCH(app_sites.domains, 'one', '%dominio%')`.
- **Pelo ID Appmax:** `company.user_id`, depois `site.company_id`.
- `orders.origin = 'API'` aparece em várias plataformas e não serve para distinguir uma da outra.
- **Adquirente:** `credit_card_transactions.acquirer_id`, com os nomes na tabela `acquirers` (8 é Adyen, 9 é Rede). Em pedido recusado, vem nulo: olhe `transactions.response_json`, em `$.movements[*].acquirer_name` e `$.movements[*].response_code`.
