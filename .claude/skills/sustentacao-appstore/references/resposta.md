# Como escrever a resposta

A resposta é o que sai da sessão. Ela vai para um parceiro ou integrador da AppStore, ou para o atendente que abriu a task. Escreva como o suporte técnico da Appmax: profissional, cordial e direto, para que quem lê entenda o problema e saiba o que fazer.

## Nunca na resposta

- Dado pessoal ou sensível: CPF, CNPJ completo, e-mail, telefone, nome de comprador, endereço, dados de cartão, tokens, chaves, senhas. Nem mascarado. Se precisar apontar um registro, use o id do pedido ou o nome da loja que o próprio parceiro informou.
- Detalhe interno: nome de arquivo, classe, tabela, coluna, fila, job, repositório, serviço interno ("monolito", "sistema", "api-appbox", "Transaction Manager", "Breaking Code" como banco), ferramenta (Kibana, Rancher, Tinker, DBeaver), log ou consulta.
- Nome de pessoa do time, nem decisão interna ("liberado pelo fulano").
- Suposição apresentada como fato. Se a causa ainda é provável, diga o que está sendo verificado.
- Promessa de prazo ou de correção que ninguém confirmou.

O parceiro pode ler sobre o que ele mesmo vê: painel, tela, endpoint público, código HTTP, mensagem de erro que recebeu, campo da API documentado e página da documentação pública.

## Estrutura

1. **Contexto:** uma frase que mostra que o caso foi entendido.
2. **O que aconteceu:** a causa em termos de produto. Por exemplo: "o domínio redireciona para o endereço com www, e a Apple não aceita redirecionamento na verificação".
3. **O que fazer:** passos numerados, com o nome das telas e dos campos como aparecem para o parceiro, e o trecho de requisição quando ajudar.
4. **Referência:** o link da documentação pública que cobre o assunto, quando houver. Página oculta só quando necessária, e as de `/api-reference/p/` só depois de confirmar com o time.
5. **Fechamento:** uma frase colocando-se à disposição, ou dizendo o que se espera do parceiro (um print, o id do pedido, o retorno de um teste).

Use parágrafos curtos, sem cabeçalhos pesados nem emoji. Fale com o leitor como "você". Valores e campos de API vão em `código`.

## Para quem

| Origem do caso | Destinatário | Tom |
| --- | --- | --- |
| Conversa do Chatwoot | O parceiro, direto | Segunda pessoa, pronto para colar. |
| Task do Jira | O atendente que abriu | O que o atendente precisa saber, mais o texto que ele pode repassar ao parceiro, se fizer sentido. Ao atendente dá para explicar mais do fluxo, mas valem as mesmas proibições. |
| Conversa que mudou de rumo | Quem estiver esperando a resposta | Diga para quem escreveu. |

Se o caso não estiver resolvido, a resposta diz o que já foi verificado e o que falta, sem inventar prazo.

## Exemplos

O primeiro exemplo mostra a forma de uma resposta ao parceiro sobre split. Use o conteúdo da página de split, mas no tom acima:

> Olá! Entendi que você quer ajustar o valor de cada recebedor nas próximas cobranças das assinaturas.
>
> Hoje, o split em assinaturas funciona somente pelas regras configuradas no painel, na tela de Split. Não é possível alterar os valores por API. A regra vigente é aplicada automaticamente a cada cobrança, inclusive nas renovações.
>
> Para mudar recebedores ou valores:
> 1. Acesse a tela de Split no painel.
> 2. Edite a regra do escopo desejado (loja, produto ou local de entrega).
> 3. Salve antes da próxima cobrança. As cobranças anteriores permanecem como foram processadas.
>
> Mais detalhes em https://docs.appmax.com.br/guides/split-pagamentos. Qualquer dúvida, estamos à disposição.

O segundo exemplo é o que evitar:

> Verificamos na tabela `split_order_rules` do monolito que o job falhou...
