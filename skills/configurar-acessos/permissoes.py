#!/usr/bin/env python3
"""Confere ou aplica as regras de permissão dos acessos no settings.json pessoal.

Uso:
  permissoes.py checar                  estado das regras de cada integração
  permissoes.py listar <integração>     mostra as regras e o motivo, sem alterar nada
  permissoes.py aplicar <integração>    adiciona as regras que faltam

As regras e o motivo de cada grupo ficam em permissoes.json, ao lado deste
arquivo. O script só adiciona regras: nunca remove nem muda uma que já existe.
Quando a pessoa já deixou uma dessas ferramentas em allow ou em ask, a escolha
dela é mantida, e a saída avisa. Antes de gravar, faz uma cópia do
settings.json ao lado dele.

Saída:
  permissoes <integração> <aplicadas|parciais|faltando> <ok>/<total> [pessoa=<n>]
  regra <deny|ask> <ferramenta> <adicionada|existente|mantida-em-allow|mantida-em-ask>
  copia <caminho da cópia>
  settings erro <mensagem>

"pessoa=<n>" conta as regras que a pessoa decidiu deixar mais abertas.
Código de saída: 0 deu certo, 1 erro (nada alterado).
"""
import json
import os
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
PADRAO = os.path.expanduser("~/.claude")
DESTINO = os.path.abspath(os.environ.get("CLAUDE_CONFIG_DIR") or PADRAO)
# Se o settings.json for um link (dotfiles), a escrita vai para o arquivo real.
SETTINGS = os.path.realpath(os.path.join(DESTINO, "settings.json"))
# Do mais fechado para o mais aberto.
ORDEM = ["deny", "ask", "allow"]


def regras():
    with open(os.path.join(AQUI, "permissoes.json"), encoding="utf-8") as f:
        return json.load(f)


def ler_settings():
    if not os.path.exists(SETTINGS):
        return {}
    with open(SETTINGS, encoding="utf-8") as f:
        dados = json.load(f)
    if not isinstance(dados, dict):
        raise ValueError("o settings.json não é um objeto JSON")
    permissoes = dados.get("permissions", {})
    if not isinstance(permissoes, dict):
        raise ValueError("'permissions' no settings.json não é um objeto")
    for lista in ORDEM:
        if not isinstance(permissoes.get(lista, []), list):
            raise ValueError("'permissions.%s' no settings.json não é uma lista" % lista)
    return dados


def gravar_settings(dados):
    existia = os.path.exists(SETTINGS)
    if existia:
        base = SETTINGS + ".antes-dos-acessos-" + time.strftime("%Y%m%d-%H%M%S")
        copia, n = base, 1
        while os.path.exists(copia):
            n += 1
            copia = "%s-%d" % (base, n)
        shutil.copy2(SETTINGS, copia)
        print("copia " + copia)
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    temporario = SETTINGS + ".tmp"
    with open(temporario, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)
        f.write("\n")
    if existia:
        shutil.copymode(SETTINGS, temporario)
    os.replace(temporario, SETTINGS)


def servidor(ferramenta):
    """mcp__servidor__ferramenta -> regras que valem para o servidor inteiro."""
    partes = ferramenta.split("__")
    if len(partes) < 3:
        return []
    prefixo = "__".join(partes[:2])
    return [prefixo, prefixo + "__*"]


def situacao(permissoes, lista, ferramenta):
    """ok, pessoa-<lista> ou falta, para uma regra desejada."""
    desejada = ORDEM.index(lista)
    for i, nome in enumerate(ORDEM):
        if ferramenta in permissoes.get(nome, []):
            return "ok" if i <= desejada else "pessoa-" + nome
    # Uma regra mais fechada para o servidor inteiro também cobre a ferramenta.
    for i, nome in enumerate(ORDEM[: desejada + 1]):
        if any(r in permissoes.get(nome, []) for r in servidor(ferramenta)):
            return "ok"
    return "falta"


def estado(permissoes, grupo):
    total = ok = pessoa = 0
    for lista in ("deny", "ask"):
        for ferramenta in grupo.get(lista, []):
            total += 1
            s = situacao(permissoes, lista, ferramenta)
            ok += s == "ok"
            pessoa += s.startswith("pessoa-")
    if ok + pessoa == total:
        nome = "aplicadas"
    elif ok + pessoa == 0:
        nome = "faltando"
    else:
        nome = "parciais"
    linha = "%s %d/%d" % (nome, ok, total)
    return linha + (" pessoa=%d" % pessoa if pessoa else "")


def main(argv):
    if not argv or argv[0] not in ("checar", "listar", "aplicar"):
        print(__doc__.strip(), file=sys.stderr)
        return 1
    todas = regras()
    comando = argv[0]
    if comando != "checar" and (len(argv) < 2 or argv[1] not in todas):
        print("Integração desconhecida. Opções: " + ", ".join(sorted(todas)), file=sys.stderr)
        return 1
    try:
        dados = ler_settings()
    except (ValueError, OSError) as e:
        print("settings erro %s: %s" % (SETTINGS, e))
        return 1
    permissoes = dados.get("permissions", {})

    if comando == "checar":
        for nome, grupo in todas.items():
            print("permissoes %s %s" % (nome, estado(permissoes, grupo)))
        return 0

    nome = argv[1]
    grupo = todas[nome]
    if comando == "listar":
        print("motivo " + grupo["motivo"])
        for lista in ("deny", "ask"):
            for ferramenta in grupo.get(lista, []):
                print("regra %s %s %s" % (lista, ferramenta, situacao(permissoes, lista, ferramenta)))
        return 0

    alterou = False
    for lista in ("deny", "ask"):
        for ferramenta in grupo.get(lista, []):
            s = situacao(permissoes, lista, ferramenta)
            if s == "falta":
                permissoes.setdefault(lista, []).append(ferramenta)
                alterou = True
                s = "adicionada"
            elif s == "ok":
                s = "existente"
            else:
                s = "mantida-em-" + s.split("-", 1)[1]
            print("regra %s %s %s" % (lista, ferramenta, s))
    if alterou:
        dados["permissions"] = permissoes
        gravar_settings(dados)
    print("permissoes %s %s" % (nome, estado(permissoes, grupo)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
