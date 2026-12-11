---
name: acessar-sandbox
description: Como entrar e trabalhar nos sandboxes do sistema por SSH (dev-sandbox, dev-sandbox-2, thewalkingdevs, mortal-kombat, breakingcode e homolog): atalhos, pasta da aplicação de cada um, tinker e as armadilhas do Laravel 5.2 desses ambientes. Use quando for rodar um comando, um tinker, ler log, trocar de branch ou testar algo num sandbox ou em homolog.
---

# Acessar os sandboxes

O acesso é por SSH, com a NetBird conectada. Os atalhos abaixo são criados pelo `/jornada:configurar-acessos sandbox`. Se `ssh sandbox-dev` disser que o host não existe, falta essa configuração.

A lista de ambientes, com o atalho, o painel, a pasta da aplicação e o banco de cada um, fica na wiki do time, e não aqui, porque este repositório é público. Os atalhos (`sandbox-<nome>`) vêm do `~/.config/appmax-mcp/sandboxes.tsv`, que a `configurar-acessos` copia da wiki.

A pasta da aplicação muda de um ambiente para outro: confira na wiki antes de rodar algo, sem assumir a de outro ambiente. O `.env` de cada um é a fonte da verdade para o banco.

## Antes de mexer

- **Os ambientes são compartilhados.** Antes de trocar de branch, rodar migration, editar o `.env`, reiniciar worker ou consumidor ou alterar dados, diga o que vai rodar e espere o aceite. Se o ambiente for de outra squad, combine no canal antes.
- **Volume de dados.** Desde que foi recriado, em novembro de 2026, o dev-sandbox tem banco com volume de produção (conferido em 08/12/2026). Serve para medir desempenho e testar `EXPLAIN` com volume real, mas uma consulta sem índice varre a tabela de verdade e pode levar minutos: use sempre `MAX_EXECUTION_TIME` e `LIMIT`, e cancele com `KILL QUERY` se passar do tempo. Os outros sandboxes têm poucos dados, na casa das centenas de sites. Para o estado atual de um registro de produção, use a réplica (skill `consultar-banco`).
- **`APP_ENV=production` em todos.** Essa variável não diz em que ambiente você está.

## Comandos

- **Entrar:** `ssh sandbox-<nome>`.
- **Git no servidor** (fetch ou checkout de branch privada): carregue a chave no agente com `ssh-add` e entre com `ssh -A sandbox-<nome>`.
- **Tinker:** o `php artisan tinker --execute` não existe nessa versão. Rode na pasta da aplicação com `echo '<código>;' | php artisan tinker`. Para um script maior, copie para `/tmp` e rode `echo 'require "/tmp/script.php";' | php artisan tinker`.
- **Teste de porta:** só com `nc -z` ou `curl -sv --connect-timeout 6 telnet://<host>:<porta>`. No servidor, que é Linux, `nc -z -w 6 <host> <porta>`. No Mac, `nc -z -G 6 <host> <porta>`: lá o `-w` não limita o tempo de conexão, e o comando pode ficar parado. **Nunca** com `bash -c '</dev/tcp/<host>/<porta>'`: num host da AWS, isso dispara o alerta de reverse shell do GuardDuty, de severidade alta, e aciona o SOC.

## Armadilhas do Laravel 5.2 e do PHP 7.1

- `Model::refresh()` e `fresh()` não existem. Busque de novo com `Model::find($id)`.
- Não há cache de configuração: o `.env` vale direto, sem `config:clear`. Se uma chave aparece duas vezes no `.env`, vale a primeira.
- O model pode conhecer colunas que não existem no banco daquele ambiente, e o `save()` falha com `Column not found`. Para uma atualização pontual, use `DB::table('<tabela>')->where(...)->update([...])`.

## Quando não conecta

- **Timeout em todos:** a NetBird está desconectada (`netbird status`).
- **Timeout só num:** o IP mudou, porque os ambientes são recriados de tempos em tempos. Rode `/jornada:configurar-acessos sandbox`, que copia de novo a lista da wiki. Se a wiki também estiver velha, confirme o IP com o SRE e sugira a correção na wiki.
- **`Permission denied (publickey)`:** o usuário ou a chave não batem com o cadastro do SRE.
