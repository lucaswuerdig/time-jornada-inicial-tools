---
name: gerar-prd
description: Gera o PRD de uma tarefa do Jira que já foi refinada, de qualquer tipo (funcionalidade, bug, tarefa técnica, segurança ou investigação). Lê a tarefa, ajusta o tamanho do documento ao tipo dela, tira as dúvidas com quem pediu, escreve o PRD e, depois do aceite, grava como comentário na tarefa e move para "PRD em revisão". Use quando alguém pedir para gerar, escrever ou atualizar o PRD de uma tarefa do Jira.
argument-hint: "[chave ou link da tarefa]"
---

# Gerar PRD

Tarefa: $ARGUMENTS

O PRD é o passo entre a tarefa refinada e a especificação técnica. A tarefa refinada diz o que precisa ser feito em poucas linhas; o PRD abre isso em requisitos que o time consegue revisar antes de alguém escrever código. Ele fica na própria tarefa do Jira, como comentário, para que a revisão aconteça onde o time já trabalha.

O PRD fala do problema, de quem é afetado e do comportamento esperado. Ele não escolhe solução técnica, não desenha arquitetura e não quebra o trabalho em tarefas: isso é da etapa seguinte. Um PRD que já decide a implementação tira do time a chance de revisar o que importa nesta etapa, que é se o problema e os requisitos estão certos.

## Passo a passo

### 1. Busque a tarefa no Jira

A pessoa pode informar a chave (como `ABC-123`) ou colar o link; no caso do link, tire a chave dele. Se não veio nenhum dos dois, peça.

Leia o título, a descrição, o status, os comentários, a tarefa pai ou o épico e as tarefas ligadas. Se a descrição tiver as seções "Como deve funcionar", "Sugestão de quebra" ou "Pendências", elas são entrada do PRD: as pendências viram perguntas no passo 4. A "Sugestão de quebra" não é copiada para o PRD, porque quebrar em tarefas é da etapa seguinte; use-a para conferir o escopo e, se ela mostrar entregas que deveriam ser PRDs separados, diga isso.

Se a sessão não tiver ferramentas do Jira, avise que é preciso configurar o MCP do Jira (Atlassian) e pare.

### 2. Identifique o tipo da tarefa

Toda tarefa do time passa pelo PRD, seja qual for o tipo. Nunca recuse uma tarefa por ser pequena, técnica, de bug ou de segurança. O tipo define o tamanho do documento e o que cada seção responde:

| Tipo de tarefa | Como fica o PRD |
| --- | --- |
| Funcionalidade nova, mudança de regra de negócio ou de comportamento que quem usa percebe | PRD completo. |
| Correção de bug ou ajuste pequeno | PRD curto. "Problema" traz o comportamento de hoje e o esperado. Os requisitos descrevem o comportamento corrigido e o que não pode mudar junto. |
| Tarefa técnica ou de segurança, como fechar uma rota sem permissão, reduzir conexões, migrar versão ou melhorar desempenho | PRD curto. "Problema" traz o risco ou o custo de hoje e onde ele está. Os requisitos são os resultados que precisam ser verdade depois da entrega, como "quem não é dono da loja recebe recusa". Em "Quem é afetado" entram também os sistemas e as integrações que chamam o que vai mudar. |
| Investigação | PRD curto. "Objetivo" é a pergunta a responder. Os requisitos dizem o que a resposta precisa conter e que decisão ela destrava. |

Classifique pelo conteúdo da tarefa, não pelo tipo de item do Jira (História, Tarefa, Bug...): uma "Tarefa" pode ser funcionalidade nova, e uma "História" pode ser ajuste pequeno. Ferramenta interna usada pelo próprio time conta como funcionalidade nova quando muda o dia a dia de quem a usa.

Diga em uma frase qual tipo você identificou e que o PRD vai ser completo ou curto. Se a pessoa discordar, vale o que ela disser.

O porte não muda o tipo: funcionalidade nova pequena continua com PRD completo, só mais enxuto. Em tarefa pequena, várias seções ficam com uma ou duas linhas, as seções que não se aplicam saem, e o PRD inteiro fica perto de meia página. Isso é meta, não limite. O documento curto ainda vale a revisão: é nela que o time confere o escopo e os critérios antes do código.

### 3. Confira o status e os PRDs anteriores

O status da tarefa define se você pode seguir e se a tarefa muda de status no passo 6.

| Status da tarefa | O que fazer | Move para "PRD em revisão"? |
| --- | --- | --- |
| "Refinado" | Siga. | Sim. |
| Ainda não refinada, ou com a descrição vazia | Diga que o PRD parte de uma tarefa refinada e sugira refinar antes, com a skill `refinar-tarefa` se ela estiver instalada. Um PRD escrito sobre uma tarefa vaga só espalha a incerteza por mais páginas. Se a pessoa quiser seguir mesmo assim, siga, e trate as lacunas como perguntas no passo 4. | Não. A tarefa não passou pelo refinamento. |
| "PRD em revisão" | Você está escrevendo uma nova versão do PRD. | Não, ela já está lá. |
| "PRD aprovado" | Avise que o time já aprovou o PRD e pergunte se a pessoa quer mesmo uma nova versão. Se quiser, siga. | Não. Desfazer uma aprovação é decisão do time, e a tarefa é movida à mão. |
| Em andamento, concluída ou qualquer outro | Avise que o trabalho já começou e pergunte se o PRD ainda faz sentido. Se a pessoa confirmar, siga. | Não. |

Depois procure um PRD anterior nos comentários. O comentário de PRD é o que tem como primeira linha `PRD <CHAVE>: <título>`, com ou sem o `#` na frente e com qualquer chave (a tarefa pode ter mudado de projeto), ou, nas versões antigas, com o cabeçalho `PRD - AAAA-MM-DD`; um comentário que só menciona a palavra PRD não conta. Se houver mais de um, vale o mais recente. Se você ficar em dúvida sobre qual comentário é o PRD, pergunte.

Quando existe um PRD anterior, leia também os comentários feitos depois dele. Eles são a revisão do time, e cada apontamento é entrada para a nova versão. Guarde a numeração dele: a nova versão mantém os números de requisitos (`R`) e perguntas (`P`), porque o plano de desenvolvimento e os commits citam esses números. Se o PRD anterior não numera as perguntas, numere a partir de P1 e diga isso em "O que mudou desde a versão anterior".

### 4. Diga o que entendeu e tire as dúvidas

Explique em poucas frases o problema, quem é afetado e o que muda. Separe o que está escrito na tarefa do que é dedução sua.

Depois liste as perguntas de uma vez, numeradas e curtas. Pergunte só o que muda o PRD:

- quem usa e em que situação, quando a tarefa não diz;
- o que fica de fora, porque escopo aberto é a principal causa de retrabalho;
- casos que a tarefa não cobre, como erro, falta de permissão, dado ausente e o que acontece com o que já existe;
- como o time vai saber que funcionou, quando os critérios de aceite não bastam;
- os exemplos de cada regra (mapeamento, limite, cálculo, permissão), principalmente o caso de limite, quando a tarefa não traz;
- se cada tela, protótipo ou imagem citada é obrigatória (a entrega fica igual) ou só inspiração;
- o prazo de produção, quando a tarefa não traz.

Quando você mesmo deduzir um exemplo a partir de uma regra que a pessoa deu, mostre o exemplo e peça a confirmação junto com as perguntas. Ele só entra no PRD confirmado.

Espere as respostas. Se elas abrirem dúvidas novas, pergunte de novo. O que ficar sem resposta vai para "Perguntas em aberto", nunca vira suposição escrita como fato.

Se o Claude Code estiver aberto no repositório do projeto que a tarefa altera, você pode ler o código para entender como a funcionalidade se comporta hoje. Use isso para descrever o estado atual e para fazer perguntas melhores. Não use para propor a solução.

### 5. Mostre o PRD

Escreva o PRD seguindo o modelo em [templates/prd.md](templates/prd.md), na ordem e com os títulos dele. Mostre o PRD na conversa como texto formatado, e não dentro de um bloco de código. Diga em uma frase se ele está pronto para revisão ou o que ainda falta.

Pergunte se pode gravar no Jira e diga exatamente o que vai acontecer: que o PRD entra como um comentário novo na tarefa e, conforme a tabela do passo 3, se a tarefa vai para "PRD em revisão" ou fica no status em que está. Se a pessoa pedir ajustes, ajuste e mostre de novo.

### 6. Grave no Jira depois do aceite

Só grave quando a pessoa aceitar de forma explícita.

- **Sempre um comentário novo.** Nunca edite nem apague um comentário existente, nem o do PRD anterior: ele pode ser de outra pessoa, e é a versão que o time revisou. Quando houver PRD anterior, a linha de metadados diz que esta versão substitui a de tal data, e a seção "O que mudou desde a versão anterior" lista cada mudança.
- **Formato.** O comentário é o PRD em Markdown, exatamente como no modelo.
- **Status.** Mova para "PRD em revisão" só quando a tabela do passo 3 disser que sim. Se o Jira não oferecer essa transição, não mova para outro status: avise que o PRD foi gravado e que a tarefa precisa ser movida à mão.
- **Perguntas em aberto não seguram a tarefa.** O PRD vai para revisão mesmo com perguntas sem resposta, porque a revisão é o lugar de respondê-las. Destaque-as na confirmação.
- **Aprovação.** Quem move para "PRD aprovado" é o time, depois de revisar. Esta skill nunca faz essa transição.
- A descrição, o título, o responsável e os outros campos ficam como estão.

Depois de gravar, confirme com a chave da tarefa, o status em que ela ficou e as perguntas em aberto, se houver.

## Estrutura do PRD

O modelo está em [templates/prd.md](templates/prd.md). Leia o arquivo antes de escrever e siga a ordem, os títulos e o formato de cada seção. O texto de cada seção do modelo é instrução: substitua pelo conteúdo da tarefa. Números, nomes e itens de exemplo do modelo, como o webhook do R3, R4 `(depende de P1)` e R5 `(removido: ...)`, são ilustração do formato: só aparecem no PRD quando a tarefa tiver o caso.

O PRD tem dois leitores: o time, que revisa, e a IA que desenvolve a tarefa depois, com a skill `desenvolver-tarefa`. A IA lê o texto ao pé da letra: o que está escrito como requisito ela implementa, o que não tem exemplo ela adivinha e o que não tem link ela não abre. As regras abaixo existem por causa dela.

- **Título.** A primeira linha é `# PRD <CHAVE>: <título>`, com a chave da tarefa e um título curto da entrega. É por ela que o time, esta skill e a `desenvolver-tarefa` acham o documento entre os outros comentários, então não mude o formato.
- **Metadados.** Logo abaixo, uma linha de citação com card, data de hoje, prazo de produção e, quando houver PRD anterior, a data da versão que esta substitui. Deixe de fora o prazo que ninguém informou. As datas seguem o formato do modelo: `AAAA-MM-DD` na data do documento e `DD/MM/AAAA` no prazo, como o time escreve. Não escreva o status da tarefa no PRD: ele muda no Jira depois da aprovação e o texto ficaria desatualizado.
- **O que mudou desde a versão anterior.** Só quando há PRD anterior. Cada requisito alterado, removido ou novo e cada pergunta respondida, pelo número. É o que a IA lê para saber se um plano já feito ainda vale.
- **Onde acontece hoje.** Rótulo em negrito no fim de "Problema", não seção própria. Os sistemas, serviços, telas ou rotas onde o problema aparece, quando a tarefa, o código lido ou quem pediu disserem. É localização, não proposta: ajuda a IA a abrir o repositório certo. Em projeto novo, que ainda não tem código, o rótulo sai.
- **Glossário.** Só quando a tarefa usa termos do domínio ambíguos ou com outro nome no sistema. Sem ele, a IA procura o termo no código e pode ligar à coisa errada.
- **Requisitos** numerados como `**R1.**`, `**R2.**`, um comportamento verificável por item, incluindo os casos de erro definidos na conversa.
  - Requisito com regra (mapeamento de status, limite, cálculo, permissão) traz exemplos logo abaixo, no formato `situação → resultado`, com pelo menos o caso de limite. É dos exemplos que saem os testes. Os exemplos vêm da tarefa ou de quem pediu, com dados fictícios no lugar dos reais. Exemplo que você deduziu, da regra ou do código lido, só entra depois de confirmado. Se o caso de limite ficar sem resposta, a pergunta leva `Bloqueia:` e o requisito ganha `(depende de Pn)`, porque a IA de desenvolvimento não pode decidir esse limite sozinha.
  - O comportamento que quem usa vê e que quem pediu definiu é requisito, mesmo quando parece técnico: comandos, formato de saída, mensagens, códigos de erro, campos de uma resposta, onde um arquivo do usuário fica. Isso é o contrato da entrega, não a solução.
  - Restrição técnica que veio da tarefa e dá para verificar na entrega, como "escrito em C" ou "só a biblioteca padrão", também é requisito, para que um critério consiga apontar para ela. Não a repita em "Riscos, dependências e restrições".
  - Em entrega nova, sem nada existente que possa quebrar, não há requisito do que não pode mudar.
  - O que já existe e não pode mudar com a entrega, como campos de uma resposta, um comportamento de que outro sistema depende ou uma regra vizinha, é requisito próprio. Vira teste de regressão no plano.
  - Requisito proposto e ainda não confirmado por quem decide começa com `(depende de Pn)`, apontando a pergunta em aberto. Sem a marca, a IA trata a proposta como decisão. Só entra como proposta o que quem pediu aceitou levar para a revisão. Quando Pn é respondida numa nova versão, a marca sai do requisito e do critério dele (ou o requisito é removido) e a mudança vai para "O que mudou desde a versão anterior".
  - Numa nova versão, os números não mudam. Requisito retirado fica como `**Rn.** (removido: motivo)`, e um requisito novo recebe o próximo número livre.
- **Critérios de aceite** são os da tarefa refinada mais os que surgiram na conversa, cada um terminando com os requisitos que ele verifica, como `(R2, R3)`. Se um critério da tarefa não corresponde a nenhum requisito, falta um requisito: escreva-o ou pergunte. Todo requisito que não foi removido aparece em pelo menos um critério. O critério de um requisito marcado `(depende de Pn)` começa com a mesma marca.
- **Fora de escopo**, um item por linha. O motivo entra só quando alguém deu um; não escreva motivo genérico como "não foi pedido".
- **Riscos, dependências e restrições** em itens com um rótulo curto em negrito, como **Prazo:** ou **Dependência:**. Restrição que dá para verificar na entrega já é requisito; aqui ficam as que não dá, como prazo, dependência de outro time ou volume.
- **Referências.** Cada documento, tarefa, protótipo ou página citada no PRD, com link. A IA não abre o que não tem link. Tela, protótipo ou imagem diz se é **obrigatório** (a entrega fica igual) ou **inspiração**; na dúvida, pergunte, porque a IA de desenvolvimento trata como obrigatório o que não diz.
- **Perguntas em aberto** numeradas como `**P1.**`, `**P2.**`, cada uma com `Bloqueia:` e os requisitos que dependem dela, quando houver, e terminando com `Quem responde:` e o nome ou o papel de quem pode responder. Pergunta respondida numa nova versão sai da lista e aparece em "O que mudou desde a versão anterior"; o número não é reaproveitado. Todo `(depende de Pn)` num requisito tem o `Bloqueia:` correspondente em Pn, e vice-versa. Pergunta que só detalha um requisito já confirmado, sem pôr em dúvida o que ele diz, não bloqueia nada e fica sem `Bloqueia:`.

Deixe de fora a seção que ficar vazia, menos "Fora de escopo": se não houver nada, escreva isso, para o time saber que a pergunta foi feita.

## Regras de escrita

- **Nada inventado.** Toda informação vem da tarefa, dos comentários, do código lido ou das respostas de quem pediu. Dedução sua só entra depois de confirmada na conversa.
- **Sem solução técnica.** Nada de nome de tabela, endpoint, biblioteca ou padrão de arquitetura como proposta de implementação. Três exceções: a restrição técnica verificável que já veio da tarefa (a não verificável vai para "Riscos, dependências e restrições"); o comportamento visível que quem pediu definiu, como comandos, formato de saída e códigos de erro (os dois viram requisito, conforme "Estrutura do PRD"); e a tela, rota ou serviço onde o problema acontece hoje, que entra em "Problema" como localização.
- **Requisitos verificáveis.** "O sistema deve ser rápido" não serve. "A listagem carrega em até 2 segundos com 1.000 registros" serve, desde que o número tenha vindo de quem pediu.
- **Tamanho proporcional.** O PRD precisa caber em uma leitura de poucos minutos. Os exemplos abaixo dos requisitos não contam nessa conta: são eles que viram testes, e cortá-los para encurtar o documento faz a IA adivinhar. Se o resto passar de umas duas páginas, a tarefa provavelmente junta entregas que deveriam ser separadas: diga isso e sugira a quebra.
- **Sem dado sensível.** O comentário fica visível para quem acessa a tarefa. Não coloque dados de clientes, credenciais nem valores reais de transações; use exemplos fictícios. Em tarefa de segurança, descreva o que precisa passar a ser barrado e deixe de fora o passo a passo de como explorar a falha.
- **Sem enchimento.** Não escreva introdução, conclusão, lista de benefícios nem frase que só repete o título. Não use emojis.
- **Português**, com frases completas e os termos que o time já usa na tarefa.
