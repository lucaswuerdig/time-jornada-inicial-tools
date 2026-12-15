#!/usr/bin/env python3
"""Grava e confere o endereço e a API key do Elastic, no ~/.es-mcp.env.

O arquivo é o mesmo que o /jornada:setup cria para o servidor elasticsearch, e
os servidores elasticsearch e kibana-read desta skill também leem dele. O
Docker lê o arquivo ao pé da letra (--env-file): sem aspas e sem export.

Uso:
  chave_elastic.py estado         diz se o arquivo está pronto, sem mostrar valores
  chave_elastic.py url <ES_URL>   grava o endereço do Elasticsearch, que vem da wiki
  chave_elastic.py gravar         lê a chave da área de transferência e grava
  chave_elastic.py checar         confere a chave: se autentica, validade, leitura, escrita e space

Desde 27/11/2026 o login no Kibana é pelo Keycloak e não existe mais usuário com
senha. Cada pessoa cria a própria API key (veja referencias/elastic.md).

A chave nunca entra na linha de comando e nunca aparece na saída. No gravar, ela
sai da área de transferência (pbpaste no macOS; wl-paste ou xclip no Linux), é
validada, vai para o arquivo com permissão 600, e a área de transferência é
limpa. O arquivo anterior fica numa cópia na pasta de credenciais.

Saída do estado:
  credencial elastic <ok|faltando|sem-url|vazia|aspas|senha-antiga|formato-invalido|permissao-aberta>
Saída do url:
  endereco gravado <host>
  endereco invalido <motivo>
Saída do gravar:
  chave gravada <n> caracteres
  chave invalida <motivo>
  copia <caminho da cópia>
Saída do checar:
  chave autenticada nome=<nome da chave>
  chave recusada <status> <motivo>
  chave validade <AAAA-MM-DD> dias=<n> | chave validade nenhuma | chave validade desconhecida
  chave leitura <ok|faltando>
  chave escrita <bloqueada|liberada>                  nos índices de log
  kibana escrita <bloqueada|liberada> space=<space>   dashboards e buscas salvas
  kibana space <space> <ok|sem-acesso>
  kibana space desconhecido                           falta o space no enderecos.env
Código de saída: 0 deu certo; 1 erro, chave recusada, sem leitura ou com escrita.
"""
import base64
import datetime
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
CREDENCIAIS = os.path.expanduser(os.environ.get("APPMAX_MCP_DIR") or "~/.config/appmax-mcp")
ENDERECOS = os.path.join(CREDENCIAIS, "enderecos.env")
ARQUIVO = os.path.expanduser(os.environ.get("ES_MCP_ENV") or "~/.es-mcp.env")
NOME_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=")


def ler_literal(caminho):
    """KEY=valor como o Docker lê no --env-file: o valor vai ao pé da letra."""
    valores = {}
    if not os.path.exists(caminho):
        return valores
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            m = NOME_RE.match(linha)
            if m and not linha.startswith("#"):
                valores[m.group(1)] = linha[m.end():]
    return valores


def ler_env(caminho):
    """KEY=valor de um arquivo de variáveis, com ou sem aspas. Ignora comentários."""
    valores = {}
    if not os.path.exists(caminho):
        return valores
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", linha.rstrip("\n"))
            if not m:
                continue
            valor = m.group(2).strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
                valor = valor[1:-1]
            valores[m.group(1)] = valor
    return valores


def validar(chave):
    """Motivo do problema, ou None quando a chave tem o formato Encoded."""
    if not chave:
        return "vazia: copie o valor Encoded da chave antes"
    if chave[0] in "'\"":
        return "está entre aspas: o Docker lê o arquivo ao pé da letra"
    if chave.startswith("{"):
        return "é o formato JSON: copie o valor Encoded"
    if re.search(r"\s", chave):
        return "tem espaço ou quebra de linha: copie só o valor Encoded"
    if ":" in chave:
        return "é o formato Beats ou Logstash (id:chave): copie o valor Encoded"
    try:
        decodificada = base64.b64decode(chave, validate=True).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return "não é base64: copie o valor Encoded"
    if not re.match(r"^[A-Za-z0-9_-]{10,}:[A-Za-z0-9_-]{10,}$", decodificada):
        return "não tem o formato de uma API key do Elastic"
    return None


def area_de_transferencia():
    for comando in (["pbpaste"], ["wl-paste", "-n"], ["xclip", "-o", "-selection", "clipboard"]):
        if shutil.which(comando[0]):
            return subprocess.run(comando, capture_output=True, text=True).stdout.strip(), comando[0]
    return None, None


def limpar_area(origem):
    comandos = {"pbpaste": ["pbcopy"], "wl-paste": ["wl-copy", "--clear"],
                "xclip": ["xclip", "-selection", "clipboard"]}
    comando = comandos.get(origem)
    if comando and shutil.which(comando[0]):
        subprocess.run(comando, input="", text=True)


def modo(caminho):
    return os.stat(caminho).st_mode & 0o777


def estado():
    if not os.path.exists(ARQUIVO):
        return "faltando"
    valores = ler_literal(ARQUIVO)
    if not valores.get("ES_URL"):
        return "sem-url"
    chave = valores.get("ES_API_KEY", "")
    if not chave:
        return "senha-antiga" if valores.get("ES_USERNAME") else "vazia"
    if chave[0] in "'\"" or valores["ES_URL"][0] in "'\"":
        return "aspas"
    if validar(chave):
        return "formato-invalido"
    if modo(ARQUIVO) not in (0o600, 0o400):
        return "permissao-aberta"
    return "ok"


def regravar(trocas, remover=()):
    """Troca ou acrescenta variáveis no arquivo, mantendo o resto, com permissão 600."""
    if os.path.exists(ARQUIVO):
        with open(ARQUIVO, encoding="utf-8") as f:
            linhas = f.read().splitlines()
    else:
        with open(os.path.join(AQUI, "modelos", "es-mcp.env"), encoding="utf-8") as f:
            linhas = f.read().splitlines()
    pendentes, novas = dict(trocas), []
    for linha in linhas:
        m = NOME_RE.match(linha)
        nome = m.group(1) if m and not linha.startswith("#") else None
        if nome in remover:
            continue
        if nome in trocas:
            if nome in pendentes:
                novas.append("%s=%s" % (nome, pendentes.pop(nome)))
            continue
        novas.append(linha)
    novas += ["%s=%s" % item for item in pendentes.items()]
    pasta = os.path.dirname(ARQUIVO)
    temporario = os.path.join(pasta, ".es-mcp.env.tmp")
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w", encoding="utf-8") as f:
        f.write("\n".join(novas) + "\n")
    os.chmod(temporario, 0o600)
    os.replace(temporario, ARQUIVO)


def gravar_url(url):
    url = url.strip().rstrip("/")
    if not re.match(r"^https://[A-Za-z0-9.-]+(:[0-9]{1,5})?$", url):
        print("endereco invalido use https://<host>[:porta], sem caminho, como está na wiki")
        return 1
    regravar({"ES_URL": url})
    print("endereco gravado " + url.split("://", 1)[1])
    return 0


def gravar():
    chave, origem = area_de_transferencia()
    if origem is None:
        print("chave invalida sem acesso à área de transferência: cole a chave à mão em " + ARQUIVO)
        return 1
    motivo = validar(chave)
    if motivo:
        print("chave invalida " + motivo)
        return 1

    os.makedirs(CREDENCIAIS, mode=0o700, exist_ok=True)
    os.chmod(CREDENCIAIS, 0o700)
    if os.path.exists(ARQUIVO):
        copia = os.path.join(CREDENCIAIS, "es-mcp.env.antes-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(ARQUIVO, copia)
        os.chmod(copia, 0o600)
        print("copia " + copia)
    # O login com usuário e senha acabou: essas linhas só confundem.
    regravar({"ES_API_KEY": chave}, remover=("ES_USERNAME", "ES_PASSWORD"))
    limpar_area(origem)
    print("chave gravada %d caracteres" % len(chave))
    return 0


def requisicao(url, chave, corpo=None):
    """(status, json) de uma chamada autenticada pela chave."""
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(url, data=dados, method="POST" if dados else "GET")
    pedido.add_header("Authorization", "ApiKey " + chave)
    if dados:
        pedido.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(pedido, timeout=20, context=ssl.create_default_context()) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def checar():
    enderecos = ler_env(ENDERECOS)
    pessoais = ler_literal(ARQUIVO)
    chave = pessoais.get("ES_API_KEY", "")
    motivo = validar(chave)
    if motivo:
        print("chave invalida " + motivo)
        return 1
    es = pessoais.get("ES_URL", "").rstrip("/")
    if not es:
        print("chave erro falta ES_URL em " + ARQUIVO)
        return 1
    kibana = enderecos.get("ELASTIC_KIBANA_URL", "").rstrip("/")
    space = enderecos.get("ELASTIC_KIBANA_SPACE", "")
    # O índice principal de log, que vem da wiki. Sem ele, confere em todos.
    indice_teste = enderecos.get("ELASTIC_INDICE_LOG") or "*"
    falhou = False

    try:
        status, d = requisicao(es + "/_security/_authenticate", chave)
        if status != 200:
            print("chave recusada %d inválida, invalidada ou expirada" % status)
            return 1
        nome = (d.get("api_key") or {}).get("name", "?")
        print("chave autenticada nome=%s" % nome)

        identificador = base64.b64decode(chave).decode().split(":", 1)[0]
        status, d = requisicao(es + "/_security/api_key?id=" + identificador, chave)
        chaves = d.get("api_keys") or []
        if status != 200 or not chaves:
            print("chave validade desconhecida")
        elif not chaves[0].get("expiration"):
            print("chave validade nenhuma")
        else:
            fim = datetime.datetime.fromtimestamp(chaves[0]["expiration"] / 1000)
            print("chave validade %s dias=%d" % (fim.strftime("%Y-%m-%d"), (fim - datetime.datetime.now()).days))

        pedido = {
            "cluster": ["manage", "manage_security"],
            "index": [{"names": [indice_teste],
                       "privileges": ["read", "write", "delete", "create_index", "manage"]}],
        }
        if space:
            pedido["application"] = [{
                "application": "kibana-.kibana", "resources": ["space:" + space],
                "privileges": ["space_all", "feature_dashboard.all", "feature_discover.all",
                               "feature_visualize.all", "feature_savedObjectsManagement.all"]}]
        status, d = requisicao(es + "/_security/user/_has_privileges", chave, pedido)
        if status != 200:
            print("chave recusada %d ao conferir privilégios" % status)
            return 1
        indice = d.get("index", {}).get(indice_teste, {})
        le = indice.get("read") is True
        print("chave leitura " + ("ok" if le else "faltando"))
        escreve = any(indice.get(p) for p in ("write", "delete", "create_index", "manage"))
        escreve = escreve or any(d.get("cluster", {}).values())
        print("chave escrita " + ("liberada" if escreve else "bloqueada"))
        falhou = not le or escreve
        if not space or not kibana:
            print("kibana space desconhecido")
            return 1 if falhou else 0
        app = d.get("application", {}).get("kibana-.kibana", {}).get("space:" + space, {})
        kibana_escreve = any(app.values())
        print("kibana escrita %s space=%s" % ("liberada" if kibana_escreve else "bloqueada", space))
        falhou = falhou or kibana_escreve

        status, _ = requisicao(kibana + "/api/spaces/space/" + space, chave)
        print("kibana space %s %s" % (space, "ok" if status == 200 else "sem-acesso"))
        falhou = falhou or status != 200
    except (urllib.error.URLError, OSError, ValueError) as e:
        print("chave erro rede %s" % type(e).__name__)
        return 1
    return 1 if falhou else 0


def main(argv):
    if argv == ["estado"]:
        print("credencial elastic " + estado())
        return 0
    if len(argv) == 2 and argv[0] == "url":
        return gravar_url(argv[1])
    if argv == ["gravar"]:
        return gravar()
    if argv == ["checar"]:
        return checar()
    if argv == ["formato"]:
        # Uso interno do checar.sh: confere o formato da chave que está na
        # variável de ambiente ES_API_KEY, sem imprimir nada.
        return 1 if validar(os.environ.get("ES_API_KEY", "")) else 0
    print(__doc__.strip(), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
