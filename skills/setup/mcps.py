#!/usr/bin/env python3
"""Instala ou verifica os MCPs de sustentação.

Os servidores ficam em mcp/ na raiz do repositório. A instalação copia cada um
para <pasta pessoal>/mcp/<nome>/ e registra no Claude Code com escopo user
(vale para todos os projetos).

  dbeaver-db         bancos MySQL/PostgreSQL, só leitura (precisa do uv e de conexões:
                     do DBeaver ou login-paths do mysql_config_editor; sem nenhuma
                     das duas, não é instalado)
  elasticsearch      logs, só leitura (credenciais em ~/.es-mcp.env)
  chatwoot-hubmax    Chatwoot do Hubmax, só leitura (~/.chatwoot-hubmax-mcp.env)
  chatwoot-appstore  Chatwoot da AppStore, só leitura (~/.chatwoot-appstore-mcp.env)

Uso:
  mcps.py checar [nome ...]                   só lê e mostra o estado
  mcps.py instalar [--substituir] [nome ...]  instala o que falta (padrão: todos)
  mcps.py abrir <nome>                        cria o .env do MCP, se faltar, e abre no editor
  mcps.py testar [nome ...]                   faz uma leitura real com o servidor instalado

Sem --substituir, um arquivo que já existe com conteúdo diferente não é trocado,
e um registro com outro comando não é refeito.

O DBeaver é procurado em <workspace>/General/.dbeaver/data-sources.json, com o
workspace em DBEAVER_WORKSPACE ou, se a variável não existir, no caminho padrão do
sistema: ~/Library/DBeaverData/workspace6 (macOS), ~/.local/share/DBeaverData/workspace6
(Linux) ou %APPDATA%\\DBeaverData\\workspace6 (Windows). Os login-paths, em
~/.mylogin.cnf ou no caminho de MYSQL_TEST_LOGIN_FILE. Basta uma das duas fontes.

Nunca imprime credenciais: dos arquivos .env só confere se as chaves exigidas
têm valor, e do .claude.json mostra só o comando. Argumento com "=" vira chave=***,
o argumento que segue uma flag de credencial (key, token, secret, pass, auth, cred,
header, -e, --env) vira *** e o resto passa pela máscara do mcp/protecao.py.

Saída, uma linha por item:
  requisito <ok|faltando> <programa ou nome-env> [detalhe]
  arquivo   <faltando|igual|diferente> <nome>/<arquivo>
  registro  <ok|faltando|diferente|sem-cli> <nome> [comando atual]
  conflito  <nome> <pasta> <nome-do-servidor-conflitante> <comando>
            MCP de mesmo papel ligado só numa pasta
  env aberto <caminho> (recomendado: chmod 600 <caminho>)
            .env já existente com permissão de grupo ou de outros; não é alterado

O instalar também imprime: arquivo copiado/mantido, env criado, registro
adicionado/ok/mantido/erro/restaurado/perdido e requisito faltando <programa>.

O abrir imprime "editor <caminho>" quando abriu o arquivo, ou "editor indisponivel
<caminho>" quando não achou um editor (a pessoa abre o caminho por conta própria).

O testar roda o servidor já instalado em <pasta pessoal>/mcp/<nome>/, como o Claude
Code rodaria, e chama uma ferramenta que só lê: list_connections no dbeaver-db (lê
o DBeaver, sem conectar em banco), list_indices no elasticsearch e list_inboxes no
Chatwoot. Imprime, uma linha por MCP:
  teste ok <nome> (<resumo sem dados>)
  teste erro <nome> <motivo>       motivo: credencial vazia, credencial recusada,
                                   sem conexão (rede ou VPN), DBeaver não encontrado
                                   ou o erro do servidor, mascarado
  teste pulado <nome> (não instalado)
  aviso variáveis exportadas no shell: ...   credenciais no ambiente que o teste ignora

Código de saída: 0 quando deu certo, 1 quando algo falhou, 2 quando instalou mas
manteve algum arquivo ou registro diferente. No testar, 1 se algum teste deu erro.
"""
import json
import os
import re
import shutil
import stat
import subprocess
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ORIGEM = os.path.join(RAIZ, "mcp")
DESTINO = os.path.abspath(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"))
CLAUDE_JSON = os.path.join(DESTINO, ".claude.json") if os.environ.get("CLAUDE_CONFIG_DIR") \
    else os.path.expanduser("~/.claude.json")
sys.path.insert(0, ORIGEM)
from protecao import mascarar_texto  # noqa: E402


def dbeaver_fontes():
    """Caminho do data-sources.json do DBeaver: DBEAVER_WORKSPACE ou o padrão do sistema."""
    workspace = os.environ.get("DBEAVER_WORKSPACE")
    if workspace:
        workspace = os.path.expanduser(workspace)
    elif sys.platform == "darwin":
        workspace = os.path.expanduser("~/Library/DBeaverData/workspace6")
    elif sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming")
        workspace = os.path.join(base, "DBeaverData", "workspace6")
    else:
        workspace = os.path.expanduser("~/.local/share/DBeaverData/workspace6")
    return os.path.join(workspace, "General", ".dbeaver", "data-sources.json")


def mylogin_fonte():
    """Arquivo de login-paths do mysql_config_editor (o mesmo que o cliente mysql lê)."""
    return os.path.expanduser(os.environ.get("MYSQL_TEST_LOGIN_FILE") or "~/.mylogin.cnf")


def requisito_ok(caminho):
    """Uma lista vale se qualquer caminho valer. O DBeaver guarda conexões em
    data-sources.json ou data-sources-*.json; vale qualquer um."""
    if isinstance(caminho, (list, tuple)):
        return any(requisito_ok(c) for c in caminho)
    if os.path.isfile(caminho):
        return True
    pasta = os.path.dirname(caminho)
    if os.path.basename(caminho) == "data-sources.json" and os.path.isdir(pasta):
        return any(re.fullmatch(r"data-sources(-.+)?\.json", f) for f in os.listdir(pasta))
    return False


def _chatwoot(instancia):
    return {
        "arquivos": [("chatwoot/server.py", "server.py")],
        "programa": "python3",
        "args": ["{servidor}", "--instancia", instancia],
        "env": {
            "arquivo": "~/.chatwoot-%s-mcp.env" % instancia,
            "chaves": ["CHATWOOT_BASE_URL", "CHATWOOT_API_TOKEN"],
            "modelo": "# CHATWOOT_BASE_URL: o endereço do Chatwoot (%s), que está na wiki do time.\n"
                      "# CHATWOOT_API_TOKEN: o token de acesso do seu perfil nesse Chatwoot (Perfil > Token de acesso).\n"
                      "# Não compartilhe este arquivo nem cole o token em conversas.\n"
                      "CHATWOOT_BASE_URL=\nCHATWOOT_ACCOUNT_ID=1\nCHATWOOT_API_TOKEN=\n" % instancia,
        },
        "papel": "chatwoot-" + instancia,
    }


MCPS = {
    "dbeaver-db": {
        "arquivos": [("dbeaver-db/server.py", "server.py"), ("protecao.py", "protecao.py")],
        "programa": "uv",
        "args": ["run", "-q", "--script", "{servidor}"],
        "requisito": ("dbeaver-ou-login-path", [dbeaver_fontes(), mylogin_fonte()]),
        "papel": "dbeaver",
    },
    "elasticsearch": {
        "arquivos": [("elasticsearch/server.py", "server.py"), ("protecao.py", "protecao.py")],
        "programa": "python3",
        "args": ["{servidor}"],
        "env": {
            "arquivo": "~/.es-mcp.env",
            "chaves": ["ES_URL", "ES_API_KEY|ES_USERNAME+ES_PASSWORD"],
            "modelo": "# Preencha com a URL do Elasticsearch e a sua API key (só leitura).\n"
                      "# Não compartilhe este arquivo nem cole a chave em conversas.\n"
                      "ES_URL=\nES_API_KEY=\n",
        },
        "papel": "elastic",
    },
    "chatwoot-hubmax": _chatwoot("hubmax"),
    "chatwoot-appstore": _chatwoot("appstore"),
}


def comando(nome):
    cfg = MCPS[nome]
    servidor = os.path.join(DESTINO, "mcp", nome, "server.py")
    return [shutil.which(cfg["programa"]) or cfg["programa"]] + [a.replace("{servidor}", servidor) for a in cfg["args"]]


def estado_arquivo(origem, destino):
    if not os.path.exists(destino):
        return "faltando"
    with open(origem, "rb") as a, open(destino, "rb") as b:
        return "igual" if a.read() == b.read() else "diferente"


def pares(nome):
    return [(os.path.join(ORIGEM, o), os.path.join(DESTINO, "mcp", nome, d)) for o, d in MCPS[nome]["arquivos"]]


def ler_registros():
    """(servidores do escopo user, [(pasta, nome, servidor)] dos escopos de projeto)."""
    try:
        with open(CLAUDE_JSON, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return {}, []
    projetos = []
    for pasta, proj in (dados.get("projects") or {}).items():
        for nome, srv in ((proj or {}).get("mcpServers") or {}).items():
            projetos.append((pasta, nome, srv))
    return dados.get("mcpServers") or {}, projetos


FLAGS_SECRETAS = ("key", "token", "secret", "pass", "auth", "cred", "header")


def resumo(srv):
    """Comando sem valor que possa ser credencial.

    Argumento com "=" vira chave=***; o argumento que segue uma flag de credencial
    (nome com key, token, secret, pass, auth, cred ou header, ou -e/--env) vira ***.
    O que sobra passa pela máscara do protecao.py.
    """
    partes = [srv.get("command") or (srv.get("url") or "?").split("?")[0]]
    esconder = False
    for arg in srv.get("args") or []:
        arg = str(arg)
        if esconder:
            partes.append("***")
            esconder = False
        elif "=" in arg:
            partes.append(arg.split("=", 1)[0] + "=***")
        else:
            partes.append(arg)
            nome = arg.lower()
            esconder = arg in ("-e", "--env") or (arg.startswith("-") and any(p in nome for p in FLAGS_SECRETAS))
    texto = mascarar_texto(" ".join(partes))
    return texto if len(texto) <= 160 else texto[:157] + "..."


def mesmo_papel(nome, srv):
    return MCPS[nome]["papel"] in resumo(srv).lower()


def estado_env(nome):
    cfg = MCPS[nome].get("env")
    if not cfg:
        return None
    caminho = os.path.expanduser(cfg["arquivo"])
    if not os.path.isfile(caminho):
        return "faltando", caminho
    chaves = {}
    with open(caminho, encoding="utf-8-sig") as arquivo:
        linhas = arquivo.read().splitlines()
    for linha in linhas:
        linha = linha.strip()
        if linha.startswith("export "):
            linha = linha[len("export "):].strip()
        if "=" in linha and not linha.startswith("#"):
            chave, _, valor = linha.partition("=")
            chaves[chave.strip()] = bool(valor.strip().strip("\"'"))
    # Cada item de "chaves" é uma chave ou alternativas separadas por "|", cada uma com chaves unidas por "+".
    vazias = [c for c in cfg["chaves"]
              if not any(all(chaves.get(k) for k in alt.split("+")) for alt in c.split("|"))]
    if vazias:
        return "faltando", "%s sem %s" % (caminho, ", ".join(vazias))
    return "ok", caminho


def env_aberto(nome):
    """Aviso quando o .env já existe e outros usuários da máquina podem ler."""
    cfg = MCPS[nome].get("env")
    caminho = os.path.expanduser(cfg["arquivo"]) if cfg else ""
    if caminho and os.name != "nt" and os.path.isfile(caminho) and os.stat(caminho).st_mode & 0o077:
        print("env aberto %s (recomendado: chmod 600 %s)" % (caminho, caminho))


def requisitos(nomes):
    linhas = []
    programas = ["claude"] + sorted({MCPS[n]["programa"] for n in nomes})
    for prog in programas:
        caminho = shutil.which(prog)
        linhas.append(("ok" if caminho else "faltando", prog, caminho or ""))
    for nome in nomes:
        req = MCPS[nome].get("requisito")
        if req:
            detalhe = " ou ".join(req[1]) if isinstance(req[1], (list, tuple)) else req[1]
            linhas.append(("ok" if requisito_ok(req[1]) else "faltando", req[0], detalhe))
        env = estado_env(nome)
        if env:
            linhas.append((env[0], "env-" + nome, env[1]))
    return linhas


def estado_registro(nome, user):
    if not shutil.which("claude"):
        return "sem-cli", ""
    srv = user.get(nome)
    if not srv:
        return "faltando", ""
    atual = [srv.get("command")] + list(srv.get("args") or [])
    return ("ok" if atual == comando(nome) else "diferente"), resumo(srv)


def checar(nomes):
    for estado, prog, detalhe in requisitos(nomes):
        print(("requisito %s %s %s" % (estado, prog, detalhe)).rstrip())
    user, projetos = ler_registros()
    for nome in nomes:
        env_aberto(nome)
        for origem, destino in pares(nome):
            print("arquivo %s %s/%s" % (estado_arquivo(origem, destino), nome, os.path.basename(destino)))
        estado, atual = estado_registro(nome, user)
        print(("registro %s %s %s" % (estado, nome, atual)).rstrip())
        for pasta, outro, srv in projetos:
            if outro == nome or mesmo_papel(nome, srv):
                print("conflito %s %s %s %s" % (nome, pasta, outro, resumo(srv)))
    return 0


def claude(*args):
    r = subprocess.run(["claude", *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]


def criar_env(nome):
    cfg = MCPS[nome].get("env")
    if not cfg:
        return
    caminho = os.path.expanduser(cfg["arquivo"])
    if os.path.lexists(caminho):
        if not os.path.exists(caminho):
            print("env quebrado %s (é um link para um arquivo que não existe; corrija ou apague o link)" % caminho)
        env_aberto(nome)
        return
    try:
        fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IRUSR | stat.S_IWUSR)
    except FileExistsError:
        return
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(cfg["modelo"])
    print("env criado %s (preencha %s)" % (caminho, ", ".join(cfg["chaves"])))


def instalar(nomes, substituir):
    mantidos, falhou = False, False
    user, _ = ler_registros()
    for nome in nomes:
        programa = MCPS[nome]["programa"]
        if not shutil.which(programa):
            print("requisito faltando %s: %s não instalado" % (programa, nome))
            falhou = True
            continue
        req = MCPS[nome].get("requisito")
        if req and not requisito_ok(req[1]):
            # Só aviso: quem não tem DBeaver nem login-path não precisa do dbeaver-db.
            print("requisito faltando %s: %s não instalado" % (req[0], nome))
            continue
        for origem, destino in pares(nome):
            estado = estado_arquivo(origem, destino)
            rel = "%s/%s" % (nome, os.path.basename(destino))
            if estado == "diferente" and not substituir:
                print("arquivo mantido %s (diferente do repositório; use --substituir para trocar)" % rel)
                mantidos = True
                continue
            if estado != "igual":
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                shutil.copyfile(origem, destino)
                print("arquivo copiado " + rel)
        criar_env(nome)
        estado, atual = estado_registro(nome, user)
        if estado == "sem-cli":
            print("registro sem-cli %s: adicione pelo aplicativo com o comando %s" % (nome, " ".join(comando(nome))))
            continue
        if estado == "diferente":
            if not substituir:
                print("registro mantido %s (comando atual: %s)" % (nome, atual))
                mantidos = True
                continue
            claude("mcp", "remove", "--scope", "user", nome)
        if estado == "ok":
            print("registro ok %s" % nome)
        if estado in ("faltando", "diferente"):
            # Mantém as variáveis do registro antigo (ex. DB_MCP_DATABASES), que o comando novo não traz.
            env_antigo = (user.get(nome) or {}).get("env") or {}
            extras = [arg for k, v in sorted(env_antigo.items()) for arg in ("-e", "%s=%s" % (k, v))]
            codigo, saida = claude("mcp", "add", "--scope", "user", *extras, nome, "--", *comando(nome))
            if codigo:
                print("registro erro %s %s" % (nome, mascarar_texto(saida[0])))
                falhou = True
                if estado == "diferente":
                    # Devolve o registro antigo, com env e tudo, para não perder a configuração.
                    volta, _ = claude("mcp", "add-json", "--scope", "user", nome, json.dumps(user[nome]))
                    print("registro %s %s" % ("restaurado" if volta == 0 else "perdido", nome))
            else:
                print("registro adicionado %s" % nome)
    return 1 if falhou else 2 if mantidos else 0


TESTES = {
    "dbeaver-db": ("list_connections", {}),
    "elasticsearch": ("list_indices", {"pattern": "*"}),
    "chatwoot-hubmax": ("list_inboxes", {}),
    "chatwoot-appstore": ("list_inboxes", {}),
}
TIMEOUT_TESTE = 120  # o primeiro uso do dbeaver-db baixa as dependências pelo uv
VARIAVEIS_DE_CREDENCIAL = ("ES_URL", "ES_API_KEY", "ES_USERNAME", "ES_PASSWORD",
                           "CHATWOOT_BASE_URL", "CHATWOOT_ACCOUNT_ID", "CHATWOOT_API_TOKEN")


def chamar_mcp(cmd, ferramenta, argumentos, timeout=TIMEOUT_TESTE):
    """Fala JSON-RPC com o servidor: initialize e uma chamada. Devolve (ok, texto)."""
    pedidos = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "mcps.py"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": ferramenta, "arguments": argumentos}},
    ]
    # Testa o que está no .env: variáveis de credencial do shell teriam prioridade no servidor.
    ambiente = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DE_CREDENCIAL}
    try:
        r = subprocess.run(cmd, input="\n".join(json.dumps(p) for p in pedidos) + "\n",
                           capture_output=True, text=True, timeout=timeout, encoding="utf-8", env=ambiente)
    except subprocess.TimeoutExpired:
        return False, "o servidor não respondeu em %ds" % timeout
    except OSError as erro:
        return False, "não consegui iniciar o servidor: %s" % erro
    for linha in r.stdout.splitlines():
        try:
            resposta = json.loads(linha)
        except ValueError:
            continue
        if isinstance(resposta, dict) and resposta.get("id") == 2:
            if "error" in resposta:
                erro = resposta["error"]
                return False, str(erro.get("message") if isinstance(erro, dict) else erro)
            resultado = resposta.get("result") or {}
            texto = "".join(c.get("text", "") for c in resultado.get("content") or [])
            return not resultado.get("isError"), texto
    final = (r.stderr.strip().splitlines() or ["sem resposta"])[-1]
    return False, "o servidor encerrou sem responder (%s)" % final


def motivo(nome, texto):
    """Traduz o erro do servidor num motivo curto, sem credencial nem dado."""
    t = texto.lower()
    cfg = MCPS[nome].get("env")
    arquivo = cfg["arquivo"] if cfg else ""
    if "não configurado" in t or "nao configurado" in t:
        return "credencial vazia: preencha %s" % arquivo
    if re.search(r"\b403\b|forbidden", t):
        return "credencial sem permissão: o serviço aceitou a credencial, mas ela não tem acesso de leitura (%s)" % arquivo
    if re.search(r"\b401\b|security_exception|unauthori[sz]ed|invalid.{0,20}(token|api.?key|credential)", t):
        return "credencial recusada: confira se copiou o valor inteiro e se é da instância certa (%s)" % arquivo
    if re.search(r"não consegui conectar|nao consegui conectar|falha de conexão|connection|timed out|timeout|"
                 r"name or service|nodename|resolve|unreachable|passou de \d+s|não respondeu em", t):
        return "sem conexão com o serviço: confira a rede e a VPN"
    if "nenhuma conexão encontrada" in t or "achei as conexões do dbeaver" in t or "data-sources" in t:
        return ("nenhuma conexão encontrada: cadastre as conexões no DBeaver (ou defina DBEAVER_WORKSPACE) ou crie "
                "um login-path com mysql_config_editor, com usuário somente leitura")
    if "mylogin" in t or "login-path" in t:
        return "não consegui ler os login-paths: confira o ~/.mylogin.cnf com mysql_config_editor print --all"
    if "senha mestra" in t:
        return "o DBeaver usa senha mestra; desative em Preferências > Segurança para o MCP ler as conexões"
    # Mensagem crua pode trazer pedaço de URL com usuário e senha: tudo antes de um @ some.
    limpo = re.sub(r"'[^']*'@'[^']*'", "'***'@'***'", texto.replace("Erro:", "").strip())
    limpo = re.sub(r"[^\s'\"/@]+@", "***@", limpo)
    return "erro: " + mascarar_texto(limpo)[:200]


def plural(n, um, varios):
    return "%d %s" % (n, um if n == 1 else varios)


def resumo_teste(nome, texto):
    """Resumo do resultado sem nenhum dado: só contagens. None quando o resultado não serve."""
    try:
        dados = json.loads(texto)
    except ValueError:
        return None
    if nome == "dbeaver-db" and isinstance(dados, list):
        uteis = sum(1 for c in dados if c.get("suportado"))
        prod = sum(1 for c in dados if c.get("producao") and c.get("suportado"))
        if not uteis:
            return None
        return "%s (DBeaver e login-paths), %d utilizáve%s, %d de produção" % (
            plural(len(dados), "conexão", "conexões"), uteis, "l" if uteis == 1 else "is", prod)
    if nome == "elasticsearch" and isinstance(dados, dict):
        total = int(dados.get("total") or 0)
        return plural(total, "índice visível", "índices visíveis") if total else None
    if nome.startswith("chatwoot") and isinstance(dados, list):
        return plural(len(dados), "caixa de entrada", "caixas de entrada")
    return None


def testar(nomes):
    falhou = False
    no_shell = sorted(v for v in VARIAVEIS_DE_CREDENCIAL if os.environ.get(v))
    if no_shell:
        print("aviso variáveis exportadas no shell: %s. O teste usa só os arquivos .env; no Claude Code, as do "
              "Elasticsearch exportadas no shell têm prioridade sobre o .env." % ", ".join(no_shell))
    for nome in nomes:
        servidor = os.path.join(DESTINO, "mcp", nome, "server.py")
        if not os.path.isfile(servidor):
            print("teste pulado %s (não instalado)" % nome)
            continue
        ferramenta, argumentos = TESTES[nome]
        ok, texto = chamar_mcp(comando(nome), ferramenta, argumentos)
        resumo_ok = resumo_teste(nome, texto) if ok else None
        if resumo_ok:
            print("teste ok %s (%s)" % (nome, resumo_ok))
            continue
        falhou = True
        if ok and nome == "elasticsearch":
            print("teste erro %s a chave conecta, mas não enxerga nenhum índice: peça uma chave com leitura nos "
                  "índices de log" % nome)
        elif ok and nome == "dbeaver-db":
            print("teste erro %s nenhuma conexão utilizável: cadastre no DBeaver ou num login-path uma conexão MySQL "
                  "sem túnel SSH (ou PostgreSQL fora de produção)" % nome)
        else:
            print("teste erro %s %s" % (nome, motivo(nome, texto)))
    return 1 if falhou else 0


def abrir(nome):
    cfg = MCPS[nome].get("env")
    if not cfg:
        print("%s não usa arquivo de credenciais" % nome)
        return 1
    criar_env(nome)
    caminho = os.path.expanduser(cfg["arquivo"])
    if sys.platform == "darwin":
        cmd = ["open", "-e", caminho]
    elif sys.platform.startswith("win"):
        cmd = ["notepad", caminho]
    else:
        cmd = ["xdg-open", caminho] if shutil.which("xdg-open") else None
    try:
        if not cmd:
            raise OSError
        processo = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            # open e xdg-open voltam logo; o notepad fica aberto até a pessoa fechar.
            if processo.wait(timeout=5) != 0:
                raise OSError
        except subprocess.TimeoutExpired:
            pass
        print("editor %s" % caminho)
    except OSError:
        print("editor indisponivel %s" % caminho)
    return 0


def main(argv):
    if not argv or argv[0] not in ("checar", "instalar", "testar", "abrir"):
        print(__doc__)
        return 1
    desconhecidas = [a for a in argv[1:] if a.startswith("--") and a != "--substituir"]
    if desconhecidas:
        print("Opção desconhecida: %s" % ", ".join(desconhecidas))
        return 1
    substituir = "--substituir" in argv
    nomes = [a for a in argv[1:] if not a.startswith("--")] or list(MCPS)
    invalidos = [n for n in nomes if n not in MCPS]
    if invalidos:
        print("MCP desconhecido: %s. Disponíveis: %s" % (", ".join(invalidos), ", ".join(MCPS)))
        return 1
    if argv[0] == "abrir":
        if len(nomes) != 1 or len(argv) != 2:
            print("Uso: mcps.py abrir <nome>")
            return 1
        return abrir(nomes[0])
    if argv[0] == "testar":
        return testar(nomes)
    return checar(nomes) if argv[0] == "checar" else instalar(nomes, substituir)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
