#!/usr/bin/env python3
"""Controle de estado da curadoria da Wiki LLM.

  pendentes.py listar [opções]            material novo ou alterado desde a última triagem
  pendentes.py marcar [opções] a.md b.md  registra que esses arquivos já foram triados

Para que um arquivo alterado durante a triagem não seja marcado com conteúdo que
ninguém leu, use o snapshot: `listar --snapshot <arq>` grava o hash de cada
arquivo listado no momento da listagem, e `marcar --snapshot <arq> [arquivos]`
marca com o hash do snapshot. Arquivo alterado depois volta a aparecer no `listar`.
Sem arquivos, o `marcar --snapshot` marca tudo o que o snapshot tem.

Opções (valem para os dois comandos):
  --mem <dir>      diretório de memórias do Claude Code; repetível.
                   Padrão: todos os ~/.claude/projects/*/memory que existirem.
  --estado <arq>   arquivo de estado. Padrão: ~/.claude/wiki-curadoria/estado.json
  --snapshot <arq> `listar`: grava o snapshot (caminho -> sha256). `marcar`: marca a partir dele.

O estado guarda caminho absoluto do arquivo -> sha256 do conteúdo triado.
Estado antigo, com só o nome do arquivo como chave, continua valendo para
qualquer arquivo com esse nome. Memórias que nunca viram candidato
(MEMORY.md, feedback-*, user-*) ficam de fora do `listar`.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ESTADO_PADRAO = Path.home() / ".claude" / "wiki-curadoria" / "estado.json"
IGNORAR = ("feedback-", "user-")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def diretorios(mem):
    if mem:
        return [Path(m).expanduser().resolve() for m in mem]
    base = Path.home() / ".claude" / "projects"
    return sorted(d.resolve() for d in base.glob("*/memory") if d.is_dir())


def carregar(estado):
    return json.loads(estado.read_text()) if estado.exists() else {}


def ja_triado(estado, p, h):
    # chave nova (caminho absoluto) ou formato antigo (só o nome do arquivo)
    return estado.get(str(p)) == h or estado.get(p.name) == h


def listar(args, estado):
    snap = {}
    for d in diretorios(args.mem):
        for p in sorted(d.glob("*.md")):
            if p.name == "MEMORY.md" or p.name.startswith(IGNORAR):
                continue
            if "\n" in p.name or "\r" in p.name:
                print(f"ignorado (quebra de linha no nome): {p.name!r}", file=sys.stderr)
                continue
            h = sha(p)
            if not ja_triado(estado, p, h):
                print(p)
                snap[str(p)] = h
    if args.snapshot:
        destino = Path(args.snapshot).expanduser()
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(snap, indent=1, sort_keys=True) + "\n")


def marcar(args, estado, caminho_estado):
    if args.snapshot:
        snap = carregar(Path(args.snapshot).expanduser())
        if args.arquivos:
            for arq in args.arquivos:
                chave = str(Path(arq).expanduser().resolve())
                if chave in snap:
                    estado[chave] = snap[chave]
                else:
                    print(f"fora do snapshot: {arq}", file=sys.stderr)
        else:
            estado.update(snap)
    elif args.arquivos:
        for arq in args.arquivos:
            p = Path(arq).expanduser()
            if p.is_file():
                estado[str(p.resolve())] = sha(p)
            else:
                print(f"nao encontrado: {arq}", file=sys.stderr)
    else:
        sys.exit("marcar: informe arquivos ou --snapshot")
    caminho_estado.parent.mkdir(parents=True, exist_ok=True)
    caminho_estado.write_text(json.dumps(estado, indent=1, sort_keys=True) + "\n")
    print(f"{len(estado)} arquivos marcados no total")


def main():
    ap = argparse.ArgumentParser(
        description="Controle de estado da curadoria da Wiki LLM.",
        epilog="Estado antigo com chaves só de nome de arquivo continua valendo.",
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome, ajuda in (
        ("listar", "lista o material novo ou alterado desde a última triagem"),
        ("marcar", "registra arquivos como já triados"),
    ):
        sp = sub.add_parser(nome, help=ajuda)
        sp.add_argument("--mem", action="append", metavar="DIR",
                        help="diretório de memórias (repetível; padrão: ~/.claude/projects/*/memory)")
        sp.add_argument("--estado", metavar="ARQ", default=str(ESTADO_PADRAO),
                        help="arquivo de estado (padrão: ~/.claude/wiki-curadoria/estado.json)")
        sp.add_argument("--snapshot", metavar="ARQ",
                        help="listar: grava o snapshot; marcar: marca com o hash do snapshot")
        if nome == "marcar":
            sp.add_argument("arquivos", nargs="*", help="caminho absoluto dos arquivos triados")
    args = ap.parse_args()

    caminho_estado = Path(args.estado).expanduser()
    estado = carregar(caminho_estado)
    if args.cmd == "listar":
        listar(args, estado)
    else:
        marcar(args, estado, caminho_estado)


if __name__ == "__main__":
    main()
