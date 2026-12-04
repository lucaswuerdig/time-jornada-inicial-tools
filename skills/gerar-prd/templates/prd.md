# PRD <CHAVE>: <título curto da entrega>

> **Card:** [<CHAVE>](<link da tarefa>) · **Data:** AAAA-MM-DD · **Prazo de produção:** DD/MM/AAAA (se informado) · **Substitui:** versão de AAAA-MM-DD (se houver PRD anterior)

## O que mudou desde a versão anterior

Só quando existe PRD anterior. Um item por mudança, citando o número: "R4 alterado: o histórico passa a trazer a data", "R7 removido", "R13 novo", "P2 respondida: sandbox". Na primeira versão, esta seção não existe.

## Problema

O que acontece hoje, quem sente e por que vale resolver agora, de um a três parágrafos. Traga o número que dimensiona o problema quando ele veio da tarefa ou da conversa (por exemplo, "cerca de 3 mil casos por mês"). Em bug, o comportamento de hoje e o esperado. Em tarefa técnica ou de segurança, o risco ou o custo de hoje e onde ele está.

**Onde acontece hoje:** os sistemas, serviços, telas ou rotas onde o problema aparece, como localização e não como proposta de solução. Deixe de fora quando ninguém souber ou quando o projeto ainda não existe.

## Objetivo

O resultado esperado, em uma ou duas frases, do ponto de vista de quem é afetado. Em investigação, a pergunta a responder.

## Quem é afetado

- **<Perfil ou sistema>:** o que muda para ele.
- **<Perfil ou sistema>:** o que muda para ele. Diga também o que não muda, quando alguém já depende do comportamento atual.

## Glossário

Só quando a tarefa usa termos do domínio que podem ser lidos de mais de um jeito ou que não aparecem com esse nome no sistema.

- **<Termo>:** o que ele significa nesta entrega, em uma frase.

## Escopo

- Uma entrega por linha, como frase nominal curta.

## Fora de escopo

- O que alguém poderia esperar e não entra. O motivo vai na mesma linha, só quando alguém deu um.

## Requisitos

- **R1.** Um comportamento verificável por item, com os dados, os perfis e os casos de erro definidos na conversa.
- **R2.** Requisito com regra (mapeamento, limite, cálculo, permissão) traz os exemplos logo abaixo, incluindo o caso de limite:
  - <entrada ou situação> → <resultado esperado>
  - <caso de limite> → <resultado esperado>
- **R3.** O que já existe e não pode mudar também é requisito: "Os campos que o webhook já envia continuam iguais." Em entrega nova, não há.
- **R4.** (depende de P1) Só se houver: requisito proposto e ainda não confirmado por quem decide.
- **R5.** (removido: motivo) Só em nova versão: requisito retirado. O número não é reaproveitado.

## Critérios de aceite

- Um critério por linha, escrito como algo que dá para conferir na entrega, terminando com os requisitos que ele verifica (R1, R2).
- (depende de P1) Critério de requisito proposto leva a mesma marca do requisito (R4).

## Riscos, dependências e restrições

- **<Rótulo curto, como Prazo, Dependência ou Volume>:** o fato e, quando houver, a consequência. Restrição que dá para verificar na entrega vai em Requisitos, não aqui.

## Referências

- [<Nome do documento, tarefa ou protótipo>](<link>): para que serve nesta entrega.
- [<Tela ou protótipo>](<link>): **obrigatório** (a entrega precisa ficar igual) ou **inspiração** (só referência de estilo).

## Perguntas em aberto

- **P1.** A pergunta, com o contexto mínimo para entender por que ela importa. Bloqueia: R4 (omita quando nenhum requisito depende dela). Quem responde: <nome ou papel>.
