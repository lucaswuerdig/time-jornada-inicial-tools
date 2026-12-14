#!/usr/bin/env python3
"""Mantém a cópia dos lançadores dos servidores MCP numa pasta fixa.

O plugin fica numa pasta que muda a cada atualização, porque a versão faz parte
do caminho, e o Claude Code guarda o caminho absoluto do comando de cada
servidor MCP. Um servidor apontando para dentro do plugin quebraria na primeira
atualização. Por isso os servidores apontam para uma cópia de mcp/ em
~/.config/appmax-mcp/lancadores/, ou na pasta de APPMAX_MCP_DIR. A cópia é
desta skill: não edite, porque o instalar substitui. Os endereços não entram
na cópia: ficam no enderecos.env da pessoa, preenchido a partir da wiki.

Uso:
  lancadores.py checar      só lê
  lancadores.py instalar    cria a cópia ou atualiza o que mudou no plugin

Saída, uma linha por item:
  lancadores <ok|faltando|desatualizado> <pasta>
  lancadores <novo|atualizado> <arquivo>     (só no instalar)
"""
import filecmp
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CREDENCIAIS = os.path.expanduser(os.environ.get("APPMAX_MCP_DIR") or "~/.config/appmax-mcp")
DESTINO = os.path.join(CREDENCIAIS, "lancadores")


def arquivos():
    nomes = sorted(f for f in os.listdir(os.path.join(AQUI, "mcp")) if f.endswith(".sh"))
    return ["mcp/" + f for f in nomes]


def igual(rel):
    alvo = os.path.join(DESTINO, rel)
    return os.path.isfile(alvo) and filecmp.cmp(os.path.join(AQUI, rel), alvo, shallow=False)


def estado():
    if not os.path.isdir(DESTINO):
        return "faltando"
    return "ok" if all(igual(rel) for rel in arquivos()) else "desatualizado"


def instalar():
    # A pasta das credenciais nasce fechada (700). Se já existir, fica como está.
    os.makedirs(CREDENCIAIS, mode=0o700, exist_ok=True)
    os.makedirs(os.path.join(DESTINO, "mcp"), exist_ok=True)
    for rel in arquivos():
        if igual(rel):
            continue
        alvo = os.path.join(DESTINO, rel)
        acao = "atualizado" if os.path.exists(alvo) else "novo"
        shutil.copyfile(os.path.join(AQUI, rel), alvo)
        os.chmod(alvo, 0o644)
        print("lancadores %s %s" % (acao, rel))


def main(argv):
    if argv == ["checar"]:
        pass
    elif argv == ["instalar"]:
        instalar()
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 1
    print("lancadores %s %s" % (estado(), DESTINO))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
