# Casos conhecidos

> Uso interno, para a análise. Nomes de tabela, classe, serviço, gateway e ferramenta (Pagar.me, Transaction Manager, Tinker, Rancher...) nunca vão literais para a resposta ao parceiro; veja [resposta.md](resposta.md).

Resumo dos casos já documentados pelo time. A versão atual de cada um está no Confluence (ids em [fontes.md](fontes.md)). Se o sintoma bater, releia a página antes de responder: ela pode ter mudado. Quando a página traz um procedimento em produção (Tinker, Rancher, comando artisan), apresente-o como proposta para quem tem acesso. Não o execute.

## Pagamentos e credenciais

| Sintoma | O que verificar | Causa e saída | Fonte |
| --- | --- | --- | --- |
| Token de cartão não pode ser reaproveitado em um segundo pagamento | Gateway de cartão da payment setting do site: consulte o pedido em `orders`, depois o site e a payment setting dele | Com o Pagar.me, o token vale para uma cobrança só. Para reutilizar o token, o site precisa usar o Transaction Manager, e a payment setting vinculada ao site precisa ser a correta. | Resolução de tarefas (JIMEA-145) |
| Sandbox: Pix devolve 400 "No momento não conseguimos processar..." e cartão devolve 500 "Order Payment error" | Empresa no Breaking Code: existe CPF ou CNPJ? (`select * from company where id = ...` na conexão do Breaking Code) | Empresa de teste sem documento. É preciso cadastrar o documento, e a alteração é feita por quem tem acesso. Acontece mais com o cliente do que nos testes internos. | Resolução de tarefas (SUS-5383) |
| Credenciais do app não aparecem na tela (sandbox e produção) | `users.sandbox_password` do usuário do app | Senha de sandbox inconsistente. O procedimento de regenerar no Tinker está na página. Confirme o `user_id` antes de propor. | Resolução de tarefas |
| Tokenização devolve `404 Merchant not found` | Script e `external_id` são do mesmo ambiente? | Ambiente misturado: o script de sandbox foi usado com dados de produção, ou o contrário. | Doc pública (ambientes) |
| 401, 403 ou 500 ao autenticar ou gerar credencial | Endpoint, credencial e etapa do fluxo | 401: credencial errada ou token expirado (1 h). 403 em `/oauth2/token`: endpoint errado. 500 em `/app/client/generate`: o fluxo de instalação foi pulado. | Doc pública (autenticação, FAQ) |
| Instalação do app da Bling falha por falta de permissão | Plano da conta Bling | A conta Bling precisa estar no plano Titânio. | Resolução de tarefas |

## Apps, instalação e bloqueios

| Sintoma | O que verificar | Causa e saída | Fonte |
| --- | --- | --- | --- |
| App publicado não aparece onde deveria na homologação | Visibilidade do app | A homologação só vale para app público. Com o app privado, ele não aparece. | Resolução de tarefas (JIMEA-220) |
| Os três pontinhos (editar, desinstalar) do app instalado sumiram | `appstore_company_blocked_list` e `appstore_site_blocked_list`, e o `status_monitoring_id` em `companies_accreditation_status` | Bloqueio por fraude confirmada, tentativa de fraude, bloqueio operacional ou de saque. Não remova o registro na mão: o desbloqueio é com o time de risco. No mobile os pontinhos podem aparecer mesmo bloqueado (bug conhecido). | Resolução de tarefas (SUS-6202) |
| Site arquivado não volta a ficar ativo | Integrações do site (`SiteIntegration` com `withTrashed`) | Falta a integração padrão arquivada. O script de correção no Tinker está na página. | Resolução de tarefas (SUS-6159) |
| Onboarding Unificado travado, código de WhatsApp não chega | Configurações e permissões da conta no painel admin | Flags incompatíveis: Produtor, Produtor parceiro, Novo Saque, Intercom Onboarding e Fast Onboarding. A combinação que funcionou está na página. | Resolução de tarefas (JIMEA-973) |
| E-mails de um domínio fraudulento criando clientes | Regras de bloqueio de e-mail | Bloqueio por padrão de e-mail (`BlockingRule`). O comando está na página e é executado por quem tem acesso. | Resolução de tarefas |

## Webhooks

| Sintoma | O que verificar | Causa e saída | Fonte |
| --- | --- | --- | --- |
| Webhooks pararam de chegar para vários parceiros | Logs do api-apphook e da api-appstore, e a fila no RabbitMQ | Caso real: a senha do banco do consumer tinha expirado (`SQLSTATE[HY000] [1862]`), e mensagens se acumularam na fila. É incidente de infraestrutura: escale. | Resolução de tarefas (JIMEA-972) |
| Webhook não chega para um parceiro | Status HTTP que o destino devolveu, permissão do app para o evento e URL cadastrada | Na maioria dos casos o endpoint do parceiro está fora do ar ou recusa a chamada. 502 costuma ser URL de webhook cadastrada errada (FAQ). | Doc pública (webhooks, FAQ) |

Existem dois envios de webhook em paralelo: o legado do sistema e o Apphook (RabbitMQ). Descubra qual o parceiro usa antes de concluir.

## Split de pagamento

Página: Split de Pagamento (2912419874), que tem respostas-modelo prontas.

- **Base do cálculo:** o split é calculado sobre o valor líquido. A taxa Appmax fica toda com a loja.
- **Dois caminhos:**
  - Regra no painel, por escopo de loja, produto ou local de entrega. É automática e é o único caminho para assinatura.
  - API pedido a pedido (`POST /v1/orders/{orderId}/split-order`). Só funciona com o pedido pendente e com valores em centavos.
- **Assinatura:** não existe API para mudar o split de uma assinatura. Edita-se a regra no painel antes da próxima cobrança. Split em assinatura não é funcionalidade nativa: é liberado sob avaliação.
- **403 ao criar recebedor:** falta marcar a permissão "Split de pagamentos" no app. Reinstalar o app troca as credenciais, então avise o parceiro antes.
- **Pedido pago sem split:** confira se há regra no escopo, se o pedido já tinha split por API e se o líquido era zero. A falha na aplicação do split só aparece no log.
- **"already exists":** já existe regra naquele escopo, e é ela que se edita.
- **`refund_charge_percentage`:** incide sobre o líquido do pedido inteiro. Num split 50/50, o valor é 50, não 100. Sem o campo, no estorno total cada parte devolve o que recebeu, e no estorno parcial o débito vai todo para a loja.
- **Estorno de boleto:** pela API é bloqueado. Só pelo painel.
- **Ainda não verificado:** o que acontece quando o saldo do recebedor não cobre o estorno. Confirme com o time antes de responder.

## Apple Pay

Página: Resolução de problemas com Apple Pay (2688352257).

- **Registro de domínio com "Requisição malformada ou comerciante não registrado":** a causa mais comum é o `.well-known/apple-developer-merchantid-domain-association` não devolver HTTP 200 direto no domínio exato. A Apple não segue redirect (raiz para `www`). Teste com `curl -sSI` e `-A 'oslopartner Client 1.0'`. Registre o host onde o botão aparece.
- **Timeout no Checkout (`cURL error 28`):** o Checkout corta em 15 s, e a Apple demora cerca de 22 s para desistir. Normalmente é a borda, o WAF ou o load balancer do parceiro segurando os IPs de verificação da Apple. A lista de faixas a liberar está na página.
- **Conferências no banco:** `app_site_client` (pelo `client_id`) e `app_sites` (`domains`, `merchant_identifier_apple_pay`).
- **Cuidados:** aspas tipográficas em comandos colados quebram o `client_id`. Envie só o hostname, sem `https://` e sem barra no fim. O pspId é diferente por ambiente.

## Regra de prazo do time

Quando o caso depende de retorno do parceiro (por e-mail ou na task) e nada chega em 7 dias, a task é atualizada informando que o prazo expirou e é concluída. Se o parceiro voltar depois, abre-se nova demanda ou retoma-se a anterior.
