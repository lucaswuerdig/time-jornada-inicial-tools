# Sandboxes do sistema (SSH)

Os sandboxes não usam MCP: o acesso é SSH direto pelo IP privado, pela NetBird, sem bastion. Esta parte cria no `~/.ssh/config` um atalho por sandbox, como `sandbox-dev`, a partir da lista da pessoa em `~/.config/appmax-mcp/sandboxes.tsv`, copiada da wiki do time. Assim, ninguém precisa decorar IP. Quando um IP muda, o conserto é na wiki; depois, basta copiar de novo e rodar esta parte.

## Pré-requisitos

- **NetBird conectada,** com os sandboxes liberados para o grupo da pessoa.
- **Lista copiada da wiki.** Com `ssh sandboxes sem-lista` no `checar.sh`, siga antes o [wiki.md](wiki.md).
- **Usuário SSH criado pelo SRE nos sandboxes,** com a chave pública da pessoa cadastrada. Sem isso, nada daqui funciona: a pessoa precisa pedir ao SRE e informar a chave pública.

## Passos

1. **Usuário.** Pergunte qual é o usuário SSH da pessoa nos sandboxes. Não deduza pelo nome ou pelo e-mail: o formato é definido pelo SRE.

2. **Chave.** Liste as chaves públicas com `ls ~/.ssh/*.pub` e pergunte qual foi cadastrada. Use o caminho da chave privada correspondente, sem o `.pub`. Nunca leia a chave privada. Se a pessoa usa o agente SSH ou uma chave padrão (`id_ed25519` ou `id_rsa`), o `--chave` é opcional.

3. **Atalhos.** Mostre os atalhos que vão entrar (os da lista) e diga que um bloco entre marcadores vai ser acrescentado no fim do `~/.ssh/config`, com cópia do arquivo antes. Com o aceite:

   ```bash
   python3 "$S/ssh_sandboxes.py" aplicar --usuario <usuário> --chave ~/.ssh/<chave>
   ```

   Rodar de novo atualiza os IPs e mantém o usuário e a chave do bloco. É o que resolve a linha `ssh sandboxes desatualizado`.

4. **Teste:**

   ```bash
   python3 "$S/ssh_sandboxes.py" testar
   ```

   Cada atalho responde `ok` ou `falhou` com o motivo:
   - `Permission denied (publickey)`: o usuário ou a chave não batem com o cadastro do SRE.
   - `Operation timed out` ou `sem resposta`: a NetBird está desconectada, o sandbox não está liberado para a pessoa ou o IP mudou e a lista está velha. Confira na wiki e, se ela também estiver velha, com o SRE.

   É normal a pessoa ter acesso só a alguns sandboxes.

Se o `checar.sh` mostrar `ssh sobrescrito <atalho>`, alguma regra anterior do `~/.ssh/config` (em geral um `Host *` com `User`) vence a do bloco. Mostre a linha à pessoa e deixe a decisão com ela: o script não mexe fora do bloco.
