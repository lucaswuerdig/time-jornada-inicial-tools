# Quando um acesso não funciona

Comece pelo `checar.sh` e, para os servidores locais, pelo `testar.py`. O teste mostra a mensagem do lançador, que é a forma mais rápida de achar a causa.

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| A ferramenta não aparece na sessão | O servidor foi configurado depois que a sessão abriu, ou não subiu na abertura. O Claude Code só conecta os servidores ao iniciar a sessão. | Rodar o `testar.py` e, se passar, abrir uma sessão nova. Pedir para "tentar reconectar" na mesma sessão não resolve. |
| `/mcp` mostra falha ou `CONNECTION_CLOSED` | O lançador morreu antes do handshake. | `python3 "$S/testar.py" <servidor>`. O motivo aparece na linha `falhou`. |
| `/mcp` mostra falha depois de atualizar o plugin, e o `checar.sh` diz `mcp <servidor> antigo` | O servidor aponta para dentro de uma cópia da skill, que muda de lugar a cada atualização ou foi apagada pelo `/jornada:setup`. | Instalar os lançadores com `lancadores.py instalar`, remover o servidor com `claude mcp remove <servidor>` e adicionar de novo com o comando da referência, no escopo que a remoção informar. |
| `npx não encontrado` ou Node antigo | O Claude Code sobe os servidores com um PATH mínimo. O lançador procura o Node no nvm, no Homebrew, no volta e no fnm. | Instalar o Node 18 ou mais novo, ou definir a versão padrão do nvm com `nvm alias default 22`. |
| `elasticsearch` não sobe e o Docker estava fechado | O Docker Desktop pode levar mais que os 25 segundos que o lançador espera. | Abrir o Docker antes do Claude Code e abrir uma sessão nova. |
| `401` no Elastic ou no Kibana | A API key expirou, foi invalidada ou está errada. Desde 27/11/2026, usuário e senha também dão 401. | `python3 "$S/chave_elastic.py" checar` mostra a causa. Para renovar, siga [elastic.md](elastic.md) e depois `/mcp` → Reconnect. |
| `kibana-read` com erro 500 ou "no permission" | Space errado: sem space, o Kibana abre o Default, que a engenharia não acessa. Ou a chave foi criada pela receita do `/jornada:setup`, que não inclui o Kibana. | Conferir `ELASTIC_KIBANA_SPACE` no `enderecos.env` e a linha `kibana space` do `chave_elastic.py checar`. Com `sem-acesso`, criar a chave pela receita do [elastic.md](elastic.md). |
| `credencial elastic aspas` ou o `elasticsearch` dá 401 logo depois de a pessoa colar a chave | O valor foi colado entre aspas. O Docker lê o `~/.es-mcp.env` ao pé da letra, e as aspas viram parte da chave. | Pedir para a pessoa tirar as aspas no editor, ou gravar de novo com `chave_elastic.py gravar`. |
| `enderecos faltando` ou `incompleto`, `ssh sandboxes sem-lista`, `credencial elastic sem-url` ou um lançador dizendo que falta endereço | Os endereços ainda não foram copiados da wiki. | Seguir o [wiki.md](wiki.md). |
| `403` no `list_indices` ou no `get_shards` | O usuário não tem o privilégio de cluster `monitor`. É o normal. | Para descobrir índices, a skill `consultar-logs` mostra uma busca alternativa. |
| Timeout no GitLab, na réplica ou nos sandboxes | NetBird desconectada ou sem a rota. | `netbird status`. Se estiver conectada e o `alcance` der `sem-rota`, pedir a rota ao SRE. |
| Sandbox dá timeout e os outros respondem | O IP mudou: os ambientes são recriados de tempos em tempos. | Copiar de novo a lista da wiki ([wiki.md](wiki.md)) e rodar o `ssh_sandboxes.py aplicar`. Se a wiki também estiver velha, confirmar o IP com o SRE e sugerir a correção na wiki. |
| O servidor funciona num repositório e some em outro, e o `checar.sh` diz `mcp <servidor> faltando` | O `elasticsearch`, o `kibana-read` e o `mysql-readonly` ficam no escopo local, que vale só no repositório em que foram adicionados. | Adicionar de novo nesse repositório com o comando da referência. Se a pessoa quiser em todos, usar `-s user`. |
| Servidor do time ignorado num projeto | Existe um servidor com o mesmo nome no escopo local ou de projeto, que vence o de usuário. | Ver com `/mcp` no projeto e decidir com a pessoa qual manter. |
| Slack ou GitLab pedindo autenticação | O login do OAuth expirou. | `/mcp`, escolher o servidor e autenticar de novo. |
