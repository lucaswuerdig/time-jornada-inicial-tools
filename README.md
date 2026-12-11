# time-jornada-inicial-tools

Repositório do time Jornada Inicial para guardar e compartilhar **agents** e **skills** usados no dia a dia com o Claude Code.

A ideia é ter um lugar único, versionado e revisável, para que o que uma pessoa cria e funciona bem fique disponível para o time todo.

## O que fica aqui

| Tipo | O que é | Quando usar |
| --- | --- | --- |
| **Agent** | Um subagente com papel, instruções e ferramentas próprias. | Tarefas delegáveis com escopo fechado, como revisar um PR, investigar um bug ou escrever testes. |
| **Skill** | Um conjunto de instruções (e arquivos de apoio) que o Claude carrega quando a tarefa pede. | Procedimentos repetíveis do time, como passos de deploy, checklist de revisão ou padrões de um projeto. |

## Instalação

Este repositório é um plugin do Claude Code, o `jornada`, e também o marketplace que o distribui. Instale uma vez e as skills e os agents passam a valer em todos os seus projetos.

No Claude Code, adicione o marketplace e instale o plugin:

```
/plugin marketplace add lucaswuerdig/time-jornada-inicial-tools
/plugin install jornada@time-jornada-inicial
```

A partir da versão 2.1.275 do Claude Code, dá para fazer as duas coisas em um passo:

```
/plugin install jornada --marketplace lucaswuerdig/time-jornada-inicial-tools
```

Depois, rode `/jornada:setup`. Ele configura o MCP do Jira, orienta a conectar o Kibana e o banco para a `investigar-sus`, oferece o [kit de orquestração](#kit-de-orquestração) e apaga as cópias que o setup antigo deixava em `~/.claude`, que duplicariam o plugin. Veja [Setup](#setup).

As skills e os agents do plugin levam o prefixo `jornada:`. A skill `descricao-de-pr` é chamada com `/jornada:descricao-de-pr`, e o agent `revisor` aparece como `jornada:revisor`.

### Atualização

O plugin não tem número de versão no `plugin.json`, então cada commit na `main` é uma versão nova. Para receber o que mudou:

```
/plugin marketplace update time-jornada-inicial
```

Para receber sem precisar lembrar, ligue a atualização automática do marketplace no menu `/plugin`, na aba de marketplaces. Ela vem desligada para marketplaces que não são da Anthropic. Com ela ligada, o Claude Code confere o repositório ao abrir e avisa quando houver novidade.

Depois de uma atualização que mexa no kit de orquestração, rode `/jornada:setup` de novo: o kit é copiado para a sua pasta pessoal e não se atualiza com o plugin.

### Repositório privado

O plugin funciona igual a partir de um repositório privado. O Claude Code usa as credenciais do git da sua máquina, então quem tem acesso de leitura ao repositório consegue instalar, e quem não tem não consegue. Se o atalho `dono/repositório` falhar, adicione o marketplace pela URL SSH:

```
/plugin marketplace add git@github.com:lucaswuerdig/time-jornada-inicial-tools.git
```

A atualização automática roda em segundo plano e não consegue pedir login. Para ela funcionar com um repositório privado, defina `GITHUB_TOKEN` ou `GH_TOKEN` no ambiente em que o Claude Code roda, com um token que leia o repositório. A atualização manual não precisa disso.

### Para todo mundo de um projeto

Para que quem abrir um repositório do time receba a oferta de instalar o plugin, adicione ao `.claude/settings.json` desse repositório:

```json
{
  "extraKnownMarketplaces": {
    "time-jornada-inicial": {
      "source": { "source": "github", "repo": "lucaswuerdig/time-jornada-inicial-tools" }
    }
  },
  "enabledPlugins": {
    "jornada@time-jornada-inicial": true
  }
}
```

## Estrutura

```
.
├── .claude-plugin/
│   ├── plugin.json          o manifesto do plugin jornada
│   └── marketplace.json     o catálogo do marketplace, que lista o plugin
├── agents/
│   ├── executor.md
│   ├── pesquisador.md
│   ├── revisor-de-codigo.md
│   ├── revisor.md
│   └── varredor.md
├── skills/
│   ├── coding-guidelines/
│   ├── descricao-de-pr/
│   │   ├── SKILL.md
│   │   └── templates/
│   ├── desenvolver-tarefa/
│   ├── explicar-mudanca/
│   ├── gerar-prd/
│   │   ├── SKILL.md
│   │   └── templates/
│   ├── investigar-sus/
│   │   ├── SKILL.md
│   │   └── referencias/
│   ├── refinar-tarefa/
│   ├── revisar-pr/
│   ├── security-check/
│   ├── setup/
│   │   ├── SKILL.md
│   │   ├── checar.sh
│   │   ├── mcps.py
│   │   ├── orquestracao.py
│   │   └── orquestracao/
│   ├── sustentacao-appstore/
│   │   ├── SKILL.md
│   │   └── referencias/
│   └── tlc-spec-lean/
│       ├── SKILL.md
│       ├── references/
│       └── scripts/
├── mcp/                     servidores MCP só de leitura que o setup instala
│   ├── chatwoot/
│   ├── dbeaver-db/
│   ├── elasticsearch/
│   └── protecao.py          máscara de dado pessoal e segredo
└── docs/
    └── fluxo-de-desenvolvimento.md
```

O guia do fluxo fica em [docs/fluxo-de-desenvolvimento.md](docs/fluxo-de-desenvolvimento.md).

- Cada agent é um arquivo `.md` em `agents/`.
- Cada skill é uma pasta em `skills/` com um `SKILL.md` dentro, mais os arquivos de apoio que ela precisar.
- Nomes em `kebab-case`, descrevendo o que a ferramenta faz. O plugin acrescenta o prefixo `jornada:` sozinho: não o coloque no `name`.

## Disponíveis

| Nome | Tipo | O que faz |
| --- | --- | --- |
| [refinar-tarefa](skills/refinar-tarefa/SKILL.md) | Skill | Refina uma tarefa do Jira com pouca informação, de qualquer tipo (funcionalidade, bug, técnica, segurança ou investigação): diz o que entendeu, tira as dúvidas com quem pediu, reescreve a descrição e, depois do aceite, grava no Jira e move a tarefa para "Refinado". Precisa do MCP do Jira configurado. Uso: `/jornada:refinar-tarefa ABC-123` ou `/jornada:refinar-tarefa <link da tarefa>`. |
| [revisor-de-codigo](agents/revisor-de-codigo.md) | Agent | Revisa as alterações locais ou de uma branch em busca de bugs, riscos e pontos de melhoria. |
| [descricao-de-pr](skills/descricao-de-pr/SKILL.md) | Skill | Escreve a descrição de um pull request a partir das alterações da branch atual. |
| [gerar-prd](skills/gerar-prd/SKILL.md) | Skill | Gera o PRD de uma tarefa do Jira já refinada, de qualquer tipo: ajusta o tamanho do documento ao tipo da tarefa, tira as dúvidas, escreve o documento e, depois do aceite, grava como comentário na tarefa e move para "PRD em revisão". Precisa do MCP do Jira configurado. Uso: `/jornada:gerar-prd ABC-123` ou `/jornada:gerar-prd <link da tarefa>`. |
| [setup](skills/setup/SKILL.md) | Skill | Prepara a máquina depois de instalar o plugin: apaga as cópias antigas dos agents e das skills, configura o MCP do Jira, orienta a conectar o Kibana e o banco para a `investigar-sus` e oferece o kit de orquestração. Uso: `/jornada:setup`. |
| [desenvolver-tarefa](skills/desenvolver-tarefa/SKILL.md) | Skill | Desenvolve uma tarefa do Jira pelo fluxo spec-driven: lê a tarefa e o PRD, prepara o repositório do projeto e conduz o plano, a implementação em fatias e a revisão independente com o `tlc-spec-lean`, fechando com checagem de segurança, descrição do PR e a atualização do status da tarefa no Jira. Precisa do MCP do Jira configurado. Uso: `/jornada:desenvolver-tarefa ABC-123`, no repositório do projeto. |
| [investigar-sus](skills/investigar-sus/SKILL.md) | Skill | Investiga um card de sustentação, incidente ou bug de produção de qualquer contexto e entrega um diagnóstico com linha do tempo, causa provável com evidência e caminhos de solução, sem corrigir nada. Cruza o máximo de fontes disponíveis: Jira, Confluence, a wiki do time (wiki-llm), logs do Kibana, banco MySQL ou PostgreSQL, o código dos repositórios do contexto e qualquer outro MCP configurado. No fim, sugere o que registrar na base de conhecimento. O `/jornada:setup` orienta a conectar o Kibana e o banco. Uso: `/jornada:investigar-sus SUS-1234` ou `/jornada:investigar-sus "<título>" [descrição]`. |
| [sustentacao-appstore](skills/sustentacao-appstore/SKILL.md) | Skill | Braço da `investigar-sus` para a AppStore: atende um caso a partir de um link do Chatwoot (Hubmax ou AppStore) ou de uma tarefa do Jira, investiga pelo método da `investigar-sus` mostrando cada consulta executada, cruza com as páginas de sustentação da AppStore no Confluence e a documentação pública, entrega a resposta para o parceiro ou o atendente, sem dado sensível nem detalhe interno, e propõe atualização da documentação quando o caso ensina algo novo. Uso: `/jornada:sustentacao-appstore <link>`. |
| [tlc-spec-lean](skills/tlc-spec-lean/SKILL.md) | Skill | Framework de desenvolvimento spec-driven em três fases: um plano aprovado por uma pessoa, a construção em fatias com um commit cada e uma revisão por um subagente que não escreveu o código. Traz scripts em Python 3 que conferem o plano e a mensagem de commit. De terceiros, em inglês. |
| [revisar-pr](skills/revisar-pr/SKILL.md) | Skill | Revisa o PR de outra pessoa e entrega um relatório classificado em Blocking, High, Medium e Suggestions, com a regra de quando aprovar e o comentário pronto para o PR. |
| [security-check](skills/security-check/SKILL.md) | Skill | Checagem de segurança do projeto, de um caminho ou só das mudanças pendentes (`/jornada:security-check diff`): vulnerabilidades, segredos vazados, injeção e problemas de autenticação. |
| [coding-guidelines](skills/coding-guidelines/SKILL.md) | Skill | Diretrizes de comportamento para reduzir erros comuns de IA ao escrever código. De terceiros, em inglês. |
| [varredor](agents/varredor.md) | Agent | Trabalho mecânico com critério objetivo, no Haiku: varrer arquivos, contar, listar, extrair, resumir um log ou um documento longo. Só lê. |
| [pesquisador](agents/pesquisador.md) | Agent | Pesquisa em código e documentação, no Sonnet: onde algo mora, como um fluxo funciona, onde algo é usado. Só lê. |
| [executor](agents/executor.md) | Agent | Implementa uma mudança já delimitada, no Sonnet: código, testes, correção de bug com reprodução conhecida. |
| [revisor](agents/revisor.md) | Agent | Revisa um diff ou um conjunto de arquivos contra os critérios que recebe, no Sonnet. Só lê. É o revisor independente do kit de orquestração. |

O `revisor-de-codigo` e a `descricao-de-pr` servem de exemplo para quem for criar os próximos.

### Skills de terceiros

Estas skills não foram escritas pelo time. São cópias sem alteração, mantidas aqui para todo mundo usar a mesma versão.

| Skill | Origem | Licença |
| --- | --- | --- |
| `tlc-spec-lean` 3.2.0 | [Tech Lead's Club](https://github.com/tech-leads-club/agent-skills), derivada do `tlc-spec-driven` de Felipe Rodrigues | CC-BY-4.0 |
| `coding-guidelines` 1.0.0 | Catálogo do [Tech Lead's Club](https://github.com/tech-leads-club/agent-skills), autor "ale", com base nas diretrizes de Andrej Karpathy | CC-BY-4.0, que é o padrão do catálogo. A skill não declara licença própria. |

Para atualizar uma delas, substitua a pasta pela versão nova e ajuste a versão nesta tabela. Não edite os arquivos: uma cópia alterada deixa de bater com a original e complica a próxima atualização.

## Fluxo de desenvolvimento

O time trabalha no modelo spec-driven: a tarefa é refinada no Jira, ganha um PRD quando precisa e só então vai para o desenvolvimento, que usa o TLC Spec Lean para planejar, construir em fatias e revisar.

```
/refinar-tarefa  →  /gerar-prd  →  /desenvolver-tarefa  →  /revisar-pr
```

O passo a passo, com quem faz cada etapa e o que sai dela, está em [docs/fluxo-de-desenvolvimento.md](docs/fluxo-de-desenvolvimento.md).

## Kit de orquestração

Opcional, para quem desenvolve. Com o kit, a sessão principal do Claude Code passa a coordenar, e o trabalho mecânico ou volumoso vai para subagentes com modelos mais baratos. A regra pede que toda mudança de arquivo feita por um subagente passe por um revisor independente antes de chegar a você, e um hook lembra o Claude disso quando ele esquece.

| Parte | O que é |
| --- | --- |
| Agents | `jornada:varredor`, `jornada:pesquisador`, `jornada:executor` e `jornada:revisor`. Vêm no plugin e funcionam mesmo sem o resto do kit. |
| Regra | [regra.md](skills/setup/orquestracao/regra.md): o que a sessão principal delega, para quem, como escrever o pedido e como conferir o que volta. |
| Hooks | Um injeta em todo subagente, de qualquer projeto, o contrato de executor: fazer o que foi pedido e responder curto. Os outros três formam a trava da revisão: se um subagente editou arquivos com as ferramentas de edição e nenhum `revisor` rodou, o Claude é impedido de encerrar a resposta, uma vez, com o lembrete. Edição feita por comando de terminal não é detectada. |
| Configuração | Duas variáveis de ambiente: os subagentes usam o Sonnet por padrão e não podem criar outros subagentes. |

O `/jornada:setup` oferece o kit no fim e só instala com um aceite específico, porque ele altera o `settings.json` da sua pasta pessoal e vale para todos os seus projetos. Antes de alterar, o instalador grava uma cópia do arquivo. Ele nunca troca uma variável que você já tinha com outro valor, nem um arquivo seu com conteúdo diferente.

Para ver o estado, instalar ou desfazer fora do `/jornada:setup`, numa cópia local deste repositório:

```bash
python3 skills/setup/orquestracao.py checar
```

```bash
python3 skills/setup/orquestracao.py instalar
```

```bash
python3 skills/setup/orquestracao.py remover
```

O `revisor` e o `revisor-de-codigo` são diferentes. O `revisor` confere uma mudança contra os critérios que recebe e é chamado pela sessão principal durante o trabalho. O `revisor-de-codigo` você chama antes de abrir o PR, para uma revisão geral da sua mudança.

## Setup

Com o plugin instalado, rode `/jornada:setup` em qualquer pasta. A skill verifica o que falta na sua máquina, mostra o que vai fazer e, depois do seu aceite:

- apaga as cópias dos agents e das skills que o setup de antes do plugin deixava em `~/.claude`. Se alguma cópia for diferente da do plugin, a skill mostra a diferença e pergunta;
- configura o MCP oficial da Atlassian, se você ainda não tiver nenhum MCP de Jira. Skills que leem ou gravam no Jira dependem dele;
- se você atende sustentação, orienta a conectar as fontes da `investigar-sus`: o MCP do Elasticsearch (explica como criar uma API key somente leitura no Kibana, ou usar usuário e senha quando não der, cria o `~/.es-mcp.env` e registra o MCP no projeto) e o acesso de leitura ao banco, com login-path do `mysql-client` ou serviço do `psql`. Como opção, instala os [MCPs com travas](mcp/README.md) do plugin: um `elasticsearch` sem Docker, o `dbeaver-db`, que lê os login-paths e as conexões do DBeaver, e os do Chatwoot para a `sustentacao-appstore`. Eles impõem no código leitura, timeout, recusa de consulta cara e máscara de dado pessoal. Senhas e chaves você mesmo digita, fora da conversa;
- oferece o [kit de orquestração](#kit-de-orquestração), que é opcional.

O login no Jira é feito por você no navegador, com a sua conta Atlassian. O setup não pede token nem senha.

O que o setup não faz: instalar o Claude Code. Sem ele, siga antes a [documentação de instalação](https://code.claude.com/docs/pt/setup).

## Como contribuir

1. Crie uma branch a partir da `main`.
2. Adicione o agent ou a skill seguindo os modelos abaixo.
3. Teste em uma tarefa real antes de abrir o PR. Para testar sem publicar, abra o Claude Code com o plugin carregado da sua cópia local: `claude --plugin-dir <caminho deste repositório>`. Depois de editar, feche e abra o Claude Code de novo para recarregar.
4. Confira os manifestos com `claude plugin validate .`, na raiz do repositório.
5. Inclua a ferramenta na tabela [Disponíveis](#disponíveis).
6. Abra o PR explicando o que a ferramenta faz e em que situação você usou.

Quando o PR entra na `main`, a mudança chega a todo mundo na próxima atualização do plugin.

### Modelo de agent

`agents/nome-do-agent.md`

```markdown
---
name: nome-do-agent
description: O que o agent faz e quando deve ser usado.
tools: Read, Grep, Glob, Bash
---

Instruções do agent: papel, passos que deve seguir e formato da resposta.
```

O campo `tools` limita o que o agent pode usar. Sem ele, o agent herda todas as ferramentas da sessão, incluindo as de conectores como o Jira. Para herdar tudo e bloquear só algumas, use `disallowedTools` no lugar.

Um agent roda separado da conversa e devolve um resultado no fim. Se a ferramenta precisa perguntar, esperar resposta ou pedir aceite, faça uma skill, como a `refinar-tarefa`.

### Modelo de skill

`skills/nome-da-skill/SKILL.md`

```markdown
---
name: nome-da-skill
description: O que a skill faz e quando deve ser usada.
---

Instruções da skill: passo a passo, regras e exemplos.
```

A `description` é o que o Claude lê para decidir se usa a ferramenta, então escreva de forma específica: o que ela faz e em que situação se aplica.

## Boas práticas

- **Sem segredos.** Nada de tokens, senhas ou dados de clientes nos arquivos.
- **Uma responsabilidade por ferramenta.** É melhor ter duas skills pequenas do que uma que tenta fazer tudo.
- **Explique o porquê.** Instruções com o motivo junto funcionam melhor do que regras soltas.
- **Mantenha vivo.** Se algo parou de funcionar ou ficou obsoleto, atualize ou remova.
