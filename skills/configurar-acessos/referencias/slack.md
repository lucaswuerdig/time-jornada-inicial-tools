# Slack (conector do claude.ai)

O Slack entra pelo conector do claude.ai, e não por um servidor na máquina. Ele aparece no Claude Code quando a pessoa está logada com a conta do Claude da empresa e conectou o Slack no claude.ai. As ferramentas ficam com o prefixo `mcp__claude_ai_Slack__`.

O conector tem escopo de escrita: ele consegue postar, reagir e criar canvas em nome da pessoa. As travas do `permissoes.json` bloqueiam tudo isso e deixam a leitura livre.

## Passos

1. **Conector.** Pela linha `conector slack` do `checar.sh`:
   - **`conectado`:** siga para as travas.
   - **`autenticar`:** a pessoa abre o `claude` num terminal, digita `/mcp`, escolhe `claude.ai Slack` e faz o login.
   - **`faltando`:** a pessoa confere com `/status` se o Claude Code está logado com a conta do Claude da empresa. Depois, conecta o Slack em claude.ai, em Configurações > Conectores, autorizando o workspace da empresa, e abre uma sessão nova. Se o Slack não aparecer na lista de conectores, a organização ainda não liberou: quem resolve é quem administra o Claude na empresa.
   - **`falha`:** peça para a pessoa abrir `/mcp` e ver o erro.

2. **Travas.** Mostre o que muda com `python3 "$S/permissoes.py" listar slack`. São 15 ferramentas de escrita: enviar, agendar e rascunhar mensagem, reagir, criar e editar canvas, listas e conversas, e subir arquivo. Com o aceite:

   ```bash
   python3 "$S/permissoes.py" aplicar slack
   ```

   Se a pessoa já deixou alguma delas em `ask` ou `allow`, a escolha é mantida e a saída avisa.

3. **Teste,** na sessão nova: peça para o Claude resumir as últimas mensagens de um canal da pessoa.

Quando o Slack ganhar uma ferramenta de escrita nova, ela não estará na lista. Inclua no `permissoes.json` e peça para o time rodar `/jornada:configurar-acessos slack` de novo.
