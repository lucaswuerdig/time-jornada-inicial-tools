---
name: usar-gitlab
description: Como trabalhar com o GitLab da Plataforma: o servidor MCP gitlab para ler MRs, pipelines, logs de job, arquivos e issues, o git por HTTPS e o fluxo dos apps Shopify, que desde 30/11/2026 vivem só no GitLab. Use quando for abrir ou acompanhar um MR, ver o log de um job ou de um pipeline, empurrar branch para o GitLab ou trabalhar em shopify-companion, shopify-boleto-on-site, shopify-creditcard-on-site, shopify-pix-on-site ou appconverte-shopify.
---

# Usar o GitLab da Plataforma

O GitLab da Plataforma só responde com a NetBird conectada, e só na porta 443. A porta 22 não abre, então o git vai por HTTPS. O endereço não fica aqui, porque este repositório é público: está na wiki do time e no `GITLAB_URL` do `~/.config/appmax-mcp/enderecos.env`, que a `configurar-acessos` copia de lá.

## Servidor MCP

As ferramentas `mcp__gitlab__*` vêm do MCP oficial do GitLab, autenticado pela conta da pessoa. Se não existirem na sessão, use `/jornada:configurar-acessos gitlab`.

- **Leitura, livre:** `get_merge_request`, `list_merge_requests`, `get_merge_request_diffs`, `get_merge_request_notes`, `get_merge_request_pipelines`, `list_pipelines`, `get_pipeline`, `get_pipeline_jobs`, `get_job` (que traz o log do job), `get_repository_file`, `list_repository_tree`, `list_commits`, `search`, `get_issue` e os de work item.
- **Escrita com confirmação a cada vez:** criar ou editar MR, comentar, revisar, aplicar sugestão, criar branch e mexer em issue. Mostre o texto antes.
- **Bloqueado:** merge, rodar, repetir, cancelar ou apagar pipeline e job, commit pela API, fork, configuração de projeto e sessões do Duo. No fluxo do time, merge depende da aprovação humana por risco, o merge na `main` publica em homolog e a produção sai de uma release. Não procure outro caminho, como a API com o token da pessoa.

## Git por HTTPS

- Remote: `git remote add gitlab <GITLAB_URL>/<grupo>/<projeto>.git`.
- Autenticação: o usuário do GitLab e um Personal Access Token com `read_repository` e `write_repository`, guardados pelo gerenciador de credenciais do sistema (no macOS, `git config --global credential.helper osxkeychain`). No primeiro `git fetch`, o git pede usuário e token: quem digita é a pessoa, no terminal. O token nunca passa pelo chat.
- **Push sempre com os dois lados explícitos:** `git push <remote> <branch>:<branch>`. Uma branch criada com `git checkout -b <nome> origin/main` (ou `origin/develop`) herda esse upstream, e um `git push` sem refspec já atualizou a branch base no remoto. Depois de criar a branch, rode `git branch --unset-upstream`.
- **MR direto no push:**

  ```bash
  git push -o merge_request.create -o merge_request.target=main \
    -o merge_request.title="<título>" gitlab <branch>:<branch>
  ```

  As opções só chegam ao GitLab quando o push atualiza a branch. Com a branch já em dia, sai `Everything up-to-date` e nenhum MR é criado: mande as opções já no primeiro push. Para uma descrição com várias linhas, use `-o "merge_request.description=..."` com `\n` no lugar de cada quebra, porque o valor não aceita quebra de linha de verdade.

## Apps Shopify

Vale para `shopify-companion`, `shopify-boleto-on-site`, `shopify-creditcard-on-site`, `shopify-pix-on-site` e `appconverte-shopify`. O caminho de cada um no GitLab está na wiki do time.

Desde 30/11/2026, homolog e produção desses apps saem do GitLab. O Bitbucket deles está congelado, com push e pipelines desligados, e fica só como histórico.

- **Use sempre o remote do GitLab.** Num clone antigo, o `origin` ainda aponta para o Bitbucket. Adicione o remote `gitlab` e use ele para tudo: fetch, base da branch, sincronização, push e MR. Nunca compare com a `origin/main`, que parou no dia da virada.
- **Branch nova sai da `main` do GitLab:** `git fetch gitlab` e `git checkout --no-track -b <branch> gitlab/main`. O `--no-track` evita que a branch herde a `main` como upstream.
- **A `main` é homolog:** o merge exige pipeline verde e publica sozinho.
- **Produção sai de uma release com tag `v*`.** Não crie tag `v*` nem release, nem pela API nem com `git push` de tag: é deploy de produção, e quem dispara é a pessoa.
- **Hotfix vai só para a `main` do GitLab.** Não existem mais duas `main`.
- **Branch antiga, criada a partir do Bitbucket:** não tem o `.gitlab-ci.yml`, e o MR trava na regra de pipeline obrigatório. Faça rebase na `gitlab/main` antes de abrir o MR.
- **A migração copiou as branches que estavam no Bitbucket.** Um commit que só existia na máquina de alguém não foi junto.
- Variáveis de ambiente e segredos ficam no Infisical, e não mais em configmap ou nas variáveis do Bitbucket. Dúvidas sobre o deploy desses apps vão para o time de Plataforma.
