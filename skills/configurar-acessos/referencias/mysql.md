# MySQL: réplica de leitura de produção (mysql-readonly)

O servidor `mysql-readonly` consulta a réplica de leitura do banco de produção. A escrita é barrada em três camadas: o servidor MySQL é uma réplica com `read_only=1`, o lançador desliga as operações de escrita do pacote e o endereço vem do `enderecos.env`, copiado da wiki do time, e não do arquivo da credencial. O teste ainda confere o `read_only=1` antes de liberar.

## Pré-requisitos

- **NetBird conectada, com rota para a réplica.** Confira com a linha `alcance mysql` do `checar.sh`. Se der `sem-rota` com a NetBird conectada, a pessoa precisa pedir ao SRE a rota para a réplica.
- **Node 18 ou mais novo.**
- **Endereço da réplica copiado da wiki:** `MYSQL_REPLICA_HOST`, `MYSQL_REPLICA_PORT` e `MYSQL_REPLICA_DB` no `enderecos.env` (linha `enderecos ok` no `checar.sh`). Se não, siga antes o [wiki.md](wiki.md).
- **Usuário de leitura da réplica,** o mesmo que a pessoa usa no MySQL Workbench ou no DBeaver. Se ela não tem, pede ao SRE. Nunca use uma credencial de escrita aqui.

## Passos

1. **Arquivo da credencial.** Se a linha for `credencial mysql-readonly faltando`:

   ```bash
   mkdir -p ~/.config/appmax-mcp && chmod 700 ~/.config/appmax-mcp
   cp -n "$S/modelos/mysql-readonly.env" ~/.config/appmax-mcp/mysql-readonly.env
   chmod 600 ~/.config/appmax-mcp/mysql-readonly.env
   ```

   Peça para a pessoa preencher `MYSQL_USER` e `MYSQL_PASS` no editor dela, entre aspas simples. Espere ela confirmar e rode o `checar.sh` de novo.

2. **Servidor**, se estiver `faltando`, com `<lancadores>` sendo a pasta que o `lancadores.py checar` informa:

   ```bash
   claude mcp add --scope user mysql-readonly -- bash "<lancadores>/mcp/mysql-readonly.sh"
   ```

3. **Teste:**

   ```bash
   python3 "$S/testar.py" mysql-readonly
   ```

   O teste roda `SELECT @@read_only` e só passa com `read_only=1`. Um `chamada alerta` quer dizer que o servidor aceita escrita: remova o servidor com `claude mcp remove mysql-readonly` e avise a pessoa, porque o endereço ou a rota estão errados. Confira o endereço na wiki.

As regras de uso, como o limite de 40 segundos por consulta e o cuidado com o fuso horário, estão na skill `consultar-banco`.
