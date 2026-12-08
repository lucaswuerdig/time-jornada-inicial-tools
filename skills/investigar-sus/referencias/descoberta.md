# Descobrir índices de log e o fuso dos bancos

Os índices, os bancos e o endereço do cluster de cada contexto ficam na wiki do time, que é privada, e não neste repositório, que é público. Procure na wiki antes de tudo:

```bash
grep -ril "logstash\|filebeat\|índice\|schema\|fuso" <wiki>/template-okf/wiki <wiki>/kb
```

Se a wiki não tiver o que você precisa, pergunte ao usuário. Se ele não souber, ele pode perguntar ao dono do contexto, que a wiki indica. Só então use os métodos abaixo. Registre o que descobrir como sugestão para a wiki (`kb/`).

## Índices de log

- Os índices costumam rotacionar (`-000698`, `-000699`...) e ter versão no nome: use o padrão com `*`.
- A credencial pode não ter o privilégio de cluster `monitor`. Nesse caso, `list_indices`, `get_shards` e `get_mappings` dão 403, mas `_search`, `_field_caps` e ES|QL funcionam com permissão de índice.
- Para listar os índices com volume numa janela de poucos minutos, sem os que começam com ponto, como `.kibana*`, use `_search`:

  ```json
  GET *,-.*/_search
  {
    "size": 0,
    "query": { "range": { "@timestamp": { "gte": "now-5m" } } },
    "aggs": { "indices": { "terms": { "field": "_index", "size": 50 } } }
  }
  ```

  Ou use ES|QL: `FROM *,-.* METADATA _index | WHERE @timestamp >= "<t0>" AND @timestamp < "<t0+5min>" | STATS c = COUNT(*) BY _index | SORT c DESC | LIMIT 50`
- Para ver os campos de um índice, busque um documento só (`size: 1`) numa janela curta, ou use `_field_caps`.
- `@timestamp` costuma ser o horário da ingestão, em UTC, e pode atrasar. O horário dentro da mensagem costuma ser o do app.

## Fuso de um banco

1. Veja o fuso da sessão (`SELECT @@time_zone` no MySQL, `SHOW timezone` no PostgreSQL), mas não confie só nele: o app pode gravar em outro fuso.
2. Escolha um evento que aparece no banco e no log, como a criação de um registro e a requisição que a criou.
3. Compare os horários. Colunas escritas pelo app costumam seguir o fuso do app. Colunas com default `CURRENT_TIMESTAMP` seguem o do servidor.
4. Declare no diagnóstico o fuso que você confirmou e sugira o registro na wiki.
