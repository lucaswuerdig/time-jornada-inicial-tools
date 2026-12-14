#!/usr/bin/env python3
"""Mantém no ~/.ssh/config os atalhos dos sandboxes listados no sandboxes.tsv da pessoa.

A lista fica em ~/.config/appmax-mcp/sandboxes.tsv (ou na pasta de
APPMAX_MCP_DIR), e não no repositório, que é público: os IPs vêm da wiki do
time, e a skill copia de lá.

Uso:
  ssh_sandboxes.py checar
  ssh_sandboxes.py aplicar [--usuario <usuário>] [--chave <chave privada>]
  ssh_sandboxes.py testar [atalho ...]

O aplicar grava um bloco entre marcadores no fim do ~/.ssh/config, com um Host
por sandbox. Rodar de novo atualiza o bloco, por exemplo quando um IP muda, e
mantém o usuário e a chave que já estavam nele, a menos que outros sejam
informados. Nada fora do bloco é alterado. Antes de gravar, faz uma cópia do
arquivo ao lado dele. A chave privada nunca é lida: só o caminho vai para o
arquivo.

O testar conecta em cada sandbox sem pedir senha (BatchMode) e roda "true".
Na primeira conexão, aceita a chave do servidor (StrictHostKeyChecking=accept-new).

Saída:
  ssh sandboxes <ok|faltando|desatualizado> [usuario=<usuário>]
  ssh sandboxes sem-lista <caminho>                     falta copiar a lista da wiki
  ssh sobrescrito <atalho> usuario-efetivo=<usuário>   outra regra do arquivo vence
  ssh <atalho> <ok|falhou> [motivo]                     no testar
  copia <caminho da cópia>
Código de saída: 0 deu certo, 1 erro ou teste com falha.
"""
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import time

CREDENCIAIS = os.path.expanduser(os.environ.get("APPMAX_MCP_DIR") or "~/.config/appmax-mcp")
LISTA = os.path.join(CREDENCIAIS, "sandboxes.tsv")
CONFIG = os.path.realpath(os.path.expanduser("~/.ssh/config"))
INICIO = "# >>> sandboxes appmax (configurar-acessos) >>>"
FIM = "# <<< sandboxes appmax (configurar-acessos) <<<"


def sandboxes():
    """[(atalho, ip)] do sandboxes.tsv da pessoa, ou None quando ele não existe ou está vazio."""
    if not os.path.exists(LISTA):
        return None
    lista = []
    with open(LISTA, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue
            partes = linha.split("\t")
            if len(partes) < 2:
                raise SystemExit("Linha sem TAB em %s: %s" % (LISTA, linha))
            lista.append((partes[0].strip(), partes[1].strip()))
    return lista or None


def ler_config():
    if not os.path.exists(CONFIG):
        return ""
    with open(CONFIG, encoding="utf-8") as f:
        return f.read()


def bloco_atual(texto):
    """(hosts {atalho: ip}, usuário, chave) do bloco gerenciado, ou None."""
    if INICIO not in texto or FIM not in texto:
        return None
    trecho = texto.split(INICIO, 1)[1].split(FIM, 1)[0]
    hosts, atual, usuario, chave = {}, None, None, None
    for linha in trecho.splitlines():
        partes = linha.strip().split(None, 1)
        if len(partes) != 2 or partes[0].startswith("#"):
            continue
        chave_ssh, valor = partes[0].lower(), partes[1].strip()
        if chave_ssh == "host":
            atual = valor
        elif chave_ssh == "hostname" and atual:
            hosts[atual] = valor
        elif chave_ssh == "user":
            usuario = valor
        elif chave_ssh == "identityfile":
            chave = valor
    return hosts, usuario, chave


def montar_bloco(usuario, chave):
    linhas = [
        INICIO,
        "# Gerado pela skill configurar-acessos a partir de " + LISTA + ".",
        "# Não edite à mão: rode /jornada:configurar-acessos sandbox para atualizar.",
    ]
    for atalho, ip in sandboxes():
        linhas += ["Host " + atalho, "  HostName " + ip, "  User " + usuario]
        if chave:
            linhas += ["  IdentityFile " + chave, "  IdentitiesOnly yes"]
        linhas += ["  ConnectTimeout 8"]
    linhas.append(FIM)
    return "\n".join(linhas) + "\n"


def usuario_efetivo(atalho):
    try:
        saida = subprocess.run(["ssh", "-G", "-F", CONFIG, atalho], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for linha in saida.splitlines():
        if linha.startswith("user "):
            return linha.split(" ", 1)[1].strip()
    return None


def checar():
    if sandboxes() is None:
        print("ssh sandboxes sem-lista " + LISTA)
        return 0
    atual = bloco_atual(ler_config())
    if atual is None:
        print("ssh sandboxes faltando")
        return 0
    hosts, usuario, _ = atual
    esperado = dict(sandboxes())
    nome = "ok" if hosts == esperado else "desatualizado"
    print("ssh sandboxes %s usuario=%s" % (nome, usuario or "?"))
    for atalho in esperado:
        efetivo = usuario_efetivo(atalho)
        if usuario and efetivo and efetivo != usuario:
            print("ssh sobrescrito %s usuario-efetivo=%s" % (atalho, efetivo))
    return 0


def aplicar(argv):
    if sandboxes() is None:
        print("Falta a lista de sandboxes em %s: copie da wiki do time antes." % LISTA, file=sys.stderr)
        return 1
    usuario = chave = None
    i = 0
    while i < len(argv):
        if argv[i] in ("--usuario", "--chave") and i + 1 < len(argv):
            if argv[i] == "--usuario":
                usuario = argv[i + 1]
            else:
                chave = argv[i + 1]
            i += 2
        else:
            print("Argumento desconhecido: " + argv[i], file=sys.stderr)
            return 1
    texto = ler_config()
    atual = bloco_atual(texto)
    if atual:
        usuario = usuario or atual[1]
        chave = chave or atual[2]
    if not usuario:
        print("Informe o usuário SSH dos sandboxes com --usuario.", file=sys.stderr)
        return 1
    if not re.match(r"^[a-z_][a-z0-9_.-]*$", usuario):
        print("Usuário SSH inválido: " + usuario, file=sys.stderr)
        return 1
    if chave:
        if chave.endswith(".pub"):
            print("Use a chave privada (sem .pub) em --chave.", file=sys.stderr)
            return 1
        if not os.path.exists(os.path.expanduser(chave)):
            print("Chave não encontrada: " + chave, file=sys.stderr)
            return 1

    bloco = montar_bloco(usuario, chave)
    if atual:
        antes = texto.split(INICIO, 1)[0]
        depois = texto.split(FIM, 1)[1].lstrip("\n")
        novo = antes + bloco + depois
    else:
        separador = "" if not texto or texto.endswith("\n\n") else ("\n" if texto.endswith("\n") else "\n\n")
        novo = texto + separador + bloco
    if novo == texto:
        print("ssh sandboxes ok usuario=%s" % usuario)
        return 0

    pasta = os.path.dirname(CONFIG)
    if not os.path.isdir(pasta):
        os.makedirs(pasta, mode=0o700)
    if os.path.exists(CONFIG):
        copia = CONFIG + ".antes-dos-acessos-" + time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(CONFIG, copia)
        print("copia " + copia)
    temporario = CONFIG + ".tmp"
    with open(temporario, "w", encoding="utf-8") as f:
        f.write(novo)
    os.chmod(temporario, 0o600)
    os.replace(temporario, CONFIG)
    print("ssh sandboxes ok usuario=%s" % usuario)
    return 0


def testar_um(atalho):
    comando = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new",
               "-o", "ConnectTimeout=8", atalho, "true"]
    try:
        r = subprocess.run(comando, capture_output=True, text=True, timeout=25)
    except subprocess.TimeoutExpired:
        return atalho, "falhou", "sem resposta em 25s"
    if r.returncode == 0:
        return atalho, "ok", ""
    motivo = (r.stderr.strip().splitlines() or ["código %d" % r.returncode])[-1]
    return atalho, "falhou", motivo


def testar(atalhos):
    atalhos = atalhos or [a for a, _ in sandboxes() or []]
    if not atalhos:
        print("Falta a lista de sandboxes em %s: copie da wiki do time antes." % LISTA, file=sys.stderr)
        return 1
    falhou = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for atalho, nome, motivo in ex.map(testar_um, atalhos):
            falhou |= nome != "ok"
            print(("ssh %s %s %s" % (atalho, nome, motivo)).rstrip())
    return 1 if falhou else 0


def main(argv):
    if not argv or argv[0] not in ("checar", "aplicar", "testar"):
        print(__doc__.strip(), file=sys.stderr)
        return 1
    if argv[0] == "checar":
        return checar()
    if argv[0] == "aplicar":
        return aplicar(argv[1:])
    return testar(argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
