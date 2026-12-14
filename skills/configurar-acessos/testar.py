#!/usr/bin/env python3
"""Testa um servidor MCP desta skill do mesmo jeito que o Claude Code o sobe.

Uso:
  testar.py <servidor>    elasticsearch | kibana-read | mysql-readonly | shopify-dev-mcp

Sobe o lançador instalado em ~/.config/appmax-mcp/lancadores/mcp/, o mesmo que
o Claude Code usa (veja o lancadores.py), faz o handshake, lista as ferramentas
e, quando há uma chamada inofensiva para o servidor, executa para validar a
credencial e a rede.
Do resultado dessa chamada só sai "ok" ou a mensagem de erro, nunca os dados.

A primeira execução baixa o pacote ou a imagem e pode levar até dois minutos.
Por isso vale rodar antes de abrir a sessão nova do Claude Code: o download
não come o tempo que ele dá para o servidor subir.

O gitlab (HTTP com OAuth) e o Slack (conector do claude.ai) não passam por
aqui: teste os dois numa sessão nova.

Saída, uma linha por etapa:
  teste <servidor> handshake ok <nome> <versão>
  teste <servidor> ferramentas <quantidade>
  teste <servidor> chamada <ok|erro|alerta> [detalhe]
  teste <servidor> falhou <motivo>
Código de saída: 0 quando tudo passou, 1 quando alguma etapa falhou.
"""
import json
import os
import re
import select
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
CREDENCIAIS = os.path.expanduser(os.environ.get("APPMAX_MCP_DIR") or "~/.config/appmax-mcp")
LANCADORES = os.path.join(CREDENCIAIS, "lancadores", "mcp")


def indice_log():
    """O padrão do índice principal de log, do enderecos.env da pessoa (vem da wiki)."""
    caminho = os.path.join(CREDENCIAIS, "enderecos.env")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            for linha in f:
                m = re.match(r"^\s*ELASTIC_INDICE_LOG=(.*)$", linha.strip())
                if m:
                    return m.group(1).strip().strip("'\"")
    return ""


CHAMADAS = {
    # Conta os documentos do último minuto: janela mínima, sem trazer dados.
    "elasticsearch": ("search", {
        "index": None,
        "query_body": {"size": 0, "query": {"range": {"@timestamp": {"gte": "now-1m"}}}},
    }),
    "kibana-read": ("get_status", {}),
    "mysql-readonly": ("mysql_query", {
        "sql": "SELECT /*+ MAX_EXECUTION_TIME(10000) */ @@read_only AS somente_leitura",
    }),
}


def mascarar(texto):
    texto = re.sub(r"(://[^:/\s]+:)[^@\s]+@", r"\1***@", texto)
    return re.sub(r"(?i)(pass(word)?|senha|token|api[_-]?key|secret)(\s*[=:]\s*)\S+", r"\1\3***", texto)


class Servidor:
    def __init__(self, nome):
        self.erros = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(
            ["bash", os.path.join(LANCADORES, nome + ".sh")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.erros)
        self.proximo = 0

    def enviar(self, metodo, params=None, notificacao=False):
        msg = {"jsonrpc": "2.0", "method": metodo}
        if params is not None:
            msg["params"] = params
        if not notificacao:
            self.proximo += 1
            msg["id"] = self.proximo
        self.proc.stdin.write((json.dumps(msg) + "\n").encode())
        self.proc.stdin.flush()
        return msg.get("id")

    def resposta(self, ident, segundos):
        prazo = time.time() + segundos
        while time.time() < prazo:
            prontos, _, _ = select.select([self.proc.stdout], [], [], 0.5)
            if not prontos:
                if self.proc.poll() is not None:
                    return None
                continue
            linha = self.proc.stdout.readline()
            if not linha:
                return None
            try:
                msg = json.loads(linha)
            except ValueError:
                continue
            if msg.get("id") == ident:
                return msg
        return None

    def ultimas_linhas(self, n=4):
        self.erros.seek(0)
        linhas = self.erros.read().decode(errors="replace").strip().splitlines()
        return " | ".join(mascarar(l.strip()) for l in linhas[-n:]) or "sem mensagem"

    def fechar(self):
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def main(argv):
    if len(argv) != 1 or not os.path.exists(os.path.join(AQUI, "mcp", argv[0] + ".sh")) or argv[0] == "comum":
        print(__doc__.strip(), file=sys.stderr)
        return 1
    nome = argv[0]
    if not os.path.isfile(os.path.join(LANCADORES, nome + ".sh")):
        print("teste %s falhou lançador não instalado em %s: rode lancadores.py instalar" % (nome, LANCADORES))
        return 1
    s = Servidor(nome)
    try:
        ident = s.enviar("initialize", {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "configurar-acessos", "version": "1"}})
        r = s.resposta(ident, 150)
        if not r or "result" not in r:
            print("teste %s falhou %s" % (nome, s.ultimas_linhas()))
            return 1
        info = r["result"].get("serverInfo", {})
        print("teste %s handshake ok %s %s" % (nome, info.get("name", "?"), info.get("version", "?")))
        s.enviar("notifications/initialized", notificacao=True)

        r = s.resposta(s.enviar("tools/list", {}), 30)
        if not r or "result" not in r:
            print("teste %s falhou sem lista de ferramentas: %s" % (nome, s.ultimas_linhas()))
            return 1
        print("teste %s ferramentas %d" % (nome, len(r["result"].get("tools", []))))

        if nome not in CHAMADAS:
            return 0
        ferramenta, argumentos = CHAMADAS[nome]
        if nome == "elasticsearch":
            argumentos = dict(argumentos, index=indice_log())
            if not argumentos["index"]:
                print("teste %s chamada erro falta ELASTIC_INDICE_LOG no enderecos.env (vem da wiki)" % nome)
                return 1
        r = s.resposta(s.enviar("tools/call", {"name": ferramenta, "arguments": argumentos}), 45)
        if not r:
            print("teste %s chamada erro sem resposta em 45s: %s" % (nome, s.ultimas_linhas()))
            return 1
        if "error" in r:
            print("teste %s chamada erro %s" % (nome, mascarar(str(r["error"].get("message")))[:200]))
            return 1
        resultado = r.get("result", {})
        texto = " ".join(c.get("text", "") for c in resultado.get("content", []) if isinstance(c, dict))
        if resultado.get("isError"):
            print("teste %s chamada erro %s" % (nome, mascarar(texto)[:200]))
            return 1
        if nome == "mysql-readonly":
            # Uma réplica de verdade responde read_only=1. Qualquer outra coisa
            # quer dizer que o servidor aceita escrita: pare e avise.
            if not re.search(r'"somente_leitura"\s*:\s*1\b', texto):
                print("teste %s chamada alerta o servidor não respondeu read_only=1" % nome)
                return 1
            print("teste %s chamada ok read_only=1" % nome)
            return 0
        print("teste %s chamada ok" % nome)
        return 0
    finally:
        s.fechar()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
