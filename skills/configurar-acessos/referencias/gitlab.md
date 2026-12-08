# GitLab da Plataforma (gitlab)

O GitLab da Plataforma tem o servidor MCP oficial ligado. A autenticação é por OAuth no navegador, com a conta GitLab da pessoa: não existe token para guardar. O endereço está em `GITLAB_URL`, no `enderecos.env` da pessoa, copiado da wiki do time ([wiki.md](wiki.md)).

O servidor age como a pessoa e tem ferramentas que fazem merge, rodam pipeline e commitam pela API. Por isso as travas do `permissoes.json` fazem parte da configuração.

## Pré-requisitos

- **NetBird conectada.** O GitLab só responde pela VPN. Confira com a linha `alcance gitlab` do `checar.sh`.
- **Conta no GitLab da Plataforma.** Se a pessoa nunca entrou, ela precisa pedir acesso ao time de Plataforma.

## Passos

1. **Servidor**, se estiver `faltando`, com o endereço do `enderecos.env`:

   ```bash
   . "${APPMAX_MCP_DIR:-$HOME/.config/appmax-mcp}/enderecos.env"
   claude mcp add --transport http --scope user gitlab "$GITLAB_URL/api/v4/mcp"
   ```

2. **Travas.** Mostre o que muda com `python3 "$S/permissoes.py" listar gitlab` e explique em duas frases:
   - Ficam **bloqueados** merge, rodar, repetir, cancelar ou apagar pipeline e job, commit pela API, fork, configuração de projeto e sessões do Duo. No fluxo do time, merge depende da aprovação humana por risco, o merge na `main` publica em homolog e a produção sai de uma release.
   - Pedem **confirmação a cada vez** criar ou editar MR, comentar, revisar, aplicar sugestão, criar branch e mexer em issue.

   Com o aceite:

   ```bash
   python3 "$S/permissoes.py" aplicar gitlab
   ```

3. **Login.** Feito pela própria pessoa:
   1. abrir o `claude` num terminal;
   2. digitar `/mcp`, escolher `gitlab` e seguir para a autenticação;
   3. entrar no navegador com a conta do GitLab e autorizar.

4. **Teste,** na sessão nova: peça para o Claude listar os MRs abertos da pessoa. A ferramenta `get_mcp_server_version` também serve para confirmar a conexão.

## Git por HTTPS

O MCP não substitui o git. Para clonar e empurrar branches do GitLab, a porta 22 não abre, então o git vai por HTTPS, com um Personal Access Token da pessoa guardado pelo gerenciador de credenciais do sistema (no macOS, o `osxkeychain`). Os detalhes estão na skill `usar-gitlab`. Esta skill não cria nem guarda esse token.
