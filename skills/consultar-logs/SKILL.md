---
name: consultar-logs
description: Regras e receitas para ler os logs de produção do sistema pelo Elasticsearch e pelo Kibana (servidores MCP elasticsearch e kibana-read): só leitura, janela de tempo curta, índices, formato do log e consultas prontas. Use sempre que for investigar um erro, um caso de cliente, o comportamento de produção ou a saúde de um deploy pelos logs, ou quando alguém pedir para olhar o Kibana ou o Elastic.
---

# Consultar logs de produção

O cluster de observabilidade é de produção e é compartilhado com outros times. A credencial é a API key pessoal da pessoa, criada só de leitura, então o Elastic e o Kibana recusam escrita. As regras abaixo continuam valendo, porque uma consulta pesada também prejudica os outros times.

As ferramentas costumam vir adiadas: carregue com ToolSearch (`select:mcp__elasticsearch__search`) antes de usar. Se elas não existirem na sessão, ou se derem 401 (chave expirada ou invalidada), use `/jornada:configurar-acessos elastic`. Depois de trocar a chave, os servidores só leem a nova com `/mcp` → Reconnect ou numa sessão nova.

## Regras

A versão combinada pelo time fica na wiki, na página de observabilidade e bancos ("Regras de uso combinadas", na seção do cluster de logs). Abaixo, o resumo que vale em toda consulta. Se os dois divergirem, vale a wiki, e esta skill precisa de correção.

1. **Só leitura.** Use `search`, `esql` e `get_mappings` do `elasticsearch`, e as ferramentas de leitura do `kibana-read`, como `vl_search_saved_objects`, `vl_get_saved_object` e `search_elasticsearch`. Nunca altere documento, índice, template, dashboard, visualização ou data view, nem nada em `.kibana*`. As ferramentas de escrita do Kibana estão bloqueadas por permissão: não procure outro caminho, como `curl` com a chave da pessoa. Se precisar de `curl` para ler, passe o cabeçalho pelo stdin (`-K -`) e nunca ponha a chave na linha de comando nem na saída.
2. **Janela curta.** Comece em `now-15m`. Uma janela aberta maior, como `now-1h`, `now-24h` ou `now-7d`, só com o aceite da pessoa. Um intervalo fechado, com `gte` e `lte` explícitos, pode rodar se começar nos últimos 3 meses; mais antigo que isso, pergunte. Agregação em janela larga consome CPU de um cluster com milhares de shards e atrapalha os outros times.
3. **Diga antes o que vai consultar** (índice, janela e filtro) e comece pequeno: `size: 0` para contar, `size` baixo e só os campos necessários para ler.
4. **Dados pessoais.** Os logs trazem CPF, e-mail, telefone, endereço e tokens. Não cole payload bruto na resposta, em arquivo versionado, PR, Jira ou Slack. Com resultado grande, salve num arquivo temporário e extraia só os campos que importam.
5. **Log antes do banco.** Feche o diagnóstico pelos logs sempre que der. Vá à réplica (skill `consultar-banco`) só para o estado atual de um registro ou para o que não é logado.

## Índices

Os nomes dos índices e o space do time ficam na wiki do time (busque por `logstash` e `filebeat`), e não aqui, porque este repositório é público. O principal também está no `ELASTIC_INDICE_LOG` do `~/.config/appmax-mcp/enderecos.env`, que a `configurar-acessos` copia da wiki, junto com o space em `ELASTIC_KIBANA_SPACE`. Os que mais aparecem:

- **Log da aplicação do sistema** (o `laravel.log`, pelo Filebeat). É o principal.
- **Access log do admin.** O primeiro IP da linha é o do load balancer interno, não o do cliente.
- **Log do load balancer interno.**

`list_indices` e `get_shards` dão 403 quando a chave não tem o privilégio de cluster `monitor`. A receita de chave da `configurar-acessos` não tem; a do `/jornada:setup` tem. Para descobrir outros índices, faça um `search` em `*` com `size: 0`, janela de 15 minutos e agregação `terms` em `_index`.

No `kibana-read`, tudo acontece no space do time (o `ELASTIC_KIBANA_SPACE` do `enderecos.env`), onde ficam os dashboards e as buscas salvas. O `search_elasticsearch` traz no máximo 100 documentos e não aceita o índice só como `*`. Para busca de verdade, prefira o `search` do `elasticsearch`.

## Formato do log

O contexto do `Log::info` não é separado em campos. O documento tem só o `message`, com a linha inteira:

```
[2026-11-20 10:00:00] production.INFO: tps.v {"authUserId":440747,"url":"https://..."}
```

- **Filtro:** `match_phrase` no `message`, com as aspas do JSON: `{"match_phrase": {"message": "\"site_id\":12345"}}`.
- **Agregação:** não dá para agregar por um campo do contexto. Para contar por usuário ou por site, traga os hits e conte do lado de cá.
- **Horário:** o `@timestamp` está em UTC. Brasília é UTC-3.

## Receitas

**Contar numa janela:**

```json
{"size": 0, "query": {"bool": {
  "must": [{"match_phrase": {"message": "<texto do log>"}}],
  "filter": [{"range": {"@timestamp": {"gte": "now-15m"}}}]}}}
```

**Comparar com o mesmo horário de ontem.** Rode a mesma busca com `"gte": "now-1d-15m", "lte": "now-1d"`. Em fluxo de volume baixo, o que importa é bater com ontem, e não um número fixo.

**Volume ao longo do tempo.** Some ao corpo `"aggs": {"volume": {"date_histogram": {"field": "@timestamp", "fixed_interval": "5m"}}}`. Use `5m` logo depois de um deploy, para ver queda gradual, e `1h` para confirmar a recuperação.

**Saúde dos apps Shopify on-site.** Todo pedido de boleto, cartão, Pix ou carteira passa por `/shopify-onsite/v1/payment` e gera o log `ShopifyController.onSite.response`, com `order_id`, `payment_type` e `errors`. Os valores de `payment_type` são `Boleto`, `CreditCard`, `Pix` e `AppmaxPay`, que é o das carteiras (Apple Pay e Google Pay). Erro é o mesmo log com `"must_not": [{"match_phrase": {"message": "\"errors\":[]"}}]`.

- O critério que o time usa depois de deploy: queda de mais de 50% em relação ao mesmo horário de ontem, mantida em mais de uma checagem seguida. Qualquer erro novo é prioridade, mesmo sem queda.
- Volume caindo sem nenhum erro logado costuma querer dizer que o problema acontece antes de chegar ao sistema, na extensão de checkout da Shopify.

**Achar o site de um parceiro pelo `user_id`.** Busque `"\"user_id\":<id>"` junto com `"site_id"`, nos últimos 90 dias, com `size` 2: os logs de comissão e saque trazem o objeto da empresa com `site_id`. Sem o segundo filtro, a busca estoura e traz dados pessoais. Para ir do `site_id` ao domínio `.myshopify.com`, busque `"\"external_site_id\":<site_id>"`: o log `Producer.publish` traz o `shop`.
