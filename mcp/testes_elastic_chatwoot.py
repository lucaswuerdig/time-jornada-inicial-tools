"""Testes das correções de segurança dos MCPs do Elasticsearch e do Chatwoot. Não acessam rede.

Rodar com:  python3 mcp/testes_elastic_chatwoot.py

O shell pode ter CHATWOOT_* e ES_* exportados (com token de verdade). Por isso este arquivo
tira essas variáveis do ambiente antes de carregar os servidores, aponta ES_MCP_ENV_FILE e
CHATWOOT_ENV_FILE para arquivos temporários e troca o opener HTTP por um que falha se for usado.
"""
import atexit
import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

for _chave in list(os.environ):
    if _chave.startswith(("CHATWOOT_", "ES_")):
        os.environ.pop(_chave)

TMP = tempfile.mkdtemp(prefix="mcp-testes-")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
_contador = [0]


def arquivo(conteudo):
    """Grava um .env temporário (str ou bytes) e devolve o caminho."""
    _contador[0] += 1
    caminho = os.path.join(TMP, f"env{_contador[0]}")
    with open(caminho, "wb") as handle:
        handle.write(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))
    return caminho


def carregar(nome, caminho, env=None, argv=()):
    base_env, base_argv = dict(os.environ), list(sys.argv)
    os.environ.update(env or {})
    sys.argv = ["server.py", *argv]
    try:
        spec = importlib.util.spec_from_file_location(nome, os.path.join(AQUI, caminho))
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        return modulo
    finally:
        os.environ.clear()
        os.environ.update(base_env)
        sys.argv = base_argv


def carregar_es(conteudo="ES_URL=https://es.exemplo.test\nES_API_KEY=chave-do-arquivo\n", env=None):
    return carregar("es_server_t", "elasticsearch/server.py", dict(env or {}, ES_MCP_ENV_FILE=arquivo(conteudo)))


def carregar_cw(conteudo="CHATWOOT_API_TOKEN=token-do-arquivo\n", env=None, argv=("--instancia=appstore",)):
    return carregar("cw_server_t", "chatwoot/server.py", dict(env or {}, CHATWOOT_ENV_FILE=arquivo(conteudo)), argv)


es = carregar_es()
cw = carregar_cw()


def chamar(modulo, ferramenta, argumentos=None):
    return modulo.handle({"method": "tools/call", "params": {"name": ferramenta, "arguments": argumentos or {}}})


def texto(resposta):
    return resposta["content"][0]["text"]


class FluxoFalso(io.StringIO):
    def __init__(self):
        super().__init__("")
        self.chamadas = []

    def reconfigure(self, **kwargs):
        self.chamadas.append(kwargs)


class RespostaFalsa:
    def __init__(self, corpo=b"{}"):
        self.corpo = corpo

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.corpo


# --- Chatwoot ------------------------------------------------------------------

class Chatwoot(unittest.TestCase):
    def test_01_credenciais_so_do_arquivo(self):
        # Ambiente com token falso e arquivo sem token: a ferramenta recusa e não faz requisição.
        modulo = carregar_cw("CHATWOOT_ACCOUNT_ID=7\n", env={
            "CHATWOOT_API_TOKEN": "token-falso-do-shell", "CHATWOOT_BASE_URL": "https://outro.test",
            "CHATWOOT_ACCOUNT_ID": "99"})
        self.assertEqual(modulo.TOKEN, "")
        with mock.patch.object(modulo.OPENER, "open", side_effect=AssertionError("fez requisição")):
            resposta = chamar(modulo, "list_inboxes")
        self.assertTrue(resposta.get("isError"))
        self.assertIn("CHATWOOT_API_TOKEN não configurado", texto(resposta))
        self.assertNotIn("token-falso-do-shell", texto(resposta))
        # URL e conta: só o arquivo, nunca o ambiente. Não há endereço padrão (o repositório é público).
        self.assertEqual(modulo.BASE_URL, "")
        self.assertEqual(modulo.ACCOUNT_ID, "7")

    def test_01_credenciais_do_arquivo_sem_gravar_no_ambiente(self):
        modulo = carregar_cw("CHATWOOT_API_TOKEN=tok-arquivo\nCHATWOOT_BASE_URL=https://meu.chatwoot.test/\n"
                             "CHATWOOT_ACCOUNT_ID=3\n", env={"CHATWOOT_API_TOKEN": "tok-shell"})
        self.assertEqual(modulo.TOKEN, "tok-arquivo")
        self.assertEqual(modulo.BASE_URL, "https://meu.chatwoot.test")
        self.assertNotIn("CHATWOOT_API_TOKEN", os.environ)
        capturado = {}

        def falso(requisicao, timeout=None):
            capturado["url"] = requisicao.full_url
            capturado["token"] = requisicao.get_header("Api_access_token")
            return RespostaFalsa(b'{"payload": []}')

        with mock.patch.object(modulo.OPENER, "open", side_effect=falso):
            self.assertFalse(chamar(modulo, "list_inboxes").get("isError"))
        self.assertEqual(capturado["token"], "tok-arquivo")
        self.assertEqual(capturado["url"], "https://meu.chatwoot.test/api/v1/accounts/3/inboxes")

    def test_02_argumentos(self):
        for argv, esperado in ((["--instancia=appstore"], "appstore"), (["--instancia", "appstore"], "appstore"),
                               (["--instancia=hubmax"], "hubmax"), ([], "hubmax")):
            self.assertEqual(cw.instancia_escolhida(argv), esperado, argv)
        self.assertEqual(carregar_cw(argv=("--instancia=appstore",)).INSTANCIA, "appstore")
        self.assertEqual(carregar_cw(argv=("--instancia", "appstore")).NOME, "chatwoot-appstore")
        with mock.patch.dict(os.environ, {"CHATWOOT_INSTANCE": "appstore"}):
            self.assertEqual(cw.instancia_escolhida([]), "appstore")
        for ruim in (["--foo"], ["--instancia=appstore", "extra"], ["--instancia"], ["--instancia="],
                     ["--instancia", "--outra"], ["--instancia=nao-existe"], ["appstore"]):
            erro = io.StringIO()
            with contextlib.redirect_stderr(erro), self.assertRaises(SystemExit, msg=str(ruim)) as ctx:
                cw.instancia_escolhida(ruim)
            self.assertEqual(ctx.exception.code, 2, ruim)
            self.assertTrue(erro.getvalue().strip(), ruim)
        # No carregamento do módulo também: erro no stderr e código 2.
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ctx:
            carregar_cw(argv=("--desconhecido",))
        self.assertEqual(ctx.exception.code, 2)

    def test_03_env_file_com_til(self):
        casa = os.path.join(TMP, "casa")
        os.makedirs(casa, exist_ok=True)
        with open(os.path.join(casa, "chatwoot.env"), "w", encoding="utf-8") as handle:
            handle.write("CHATWOOT_API_TOKEN=tok-da-casa\n")
        with mock.patch.dict(os.environ, {"HOME": casa, "USERPROFILE": casa}):
            modulo = carregar("cw_server_til", "chatwoot/server.py",
                              {"CHATWOOT_ENV_FILE": "~/chatwoot.env", "HOME": casa, "USERPROFILE": casa},
                              ("--instancia=appstore",))
        self.assertEqual(modulo.ENV_FILE, os.path.join(casa, "chatwoot.env"))
        self.assertEqual(modulo.TOKEN, "tok-da-casa")

    def test_04_parser_do_env(self):
        conteudo = (b"\xef\xbb\xbfexport CHATWOOT_API_TOKEN=\"tok-bom\"\r\n"
                    b"# comentario\r\n"
                    b"export CHATWOOT_ACCOUNT_ID='5'\r\n"
                    b"CHATWOOT_BASE_URL=https://x.test\r\n")
        modulo = carregar_cw(conteudo)
        self.assertEqual(modulo.TOKEN, "tok-bom")
        self.assertEqual(modulo.ACCOUNT_ID, "5")
        self.assertEqual(modulo.BASE_URL, "https://x.test")
        self.assertEqual(set(modulo.ENV), {"CHATWOOT_API_TOKEN", "CHATWOOT_ACCOUNT_ID", "CHATWOOT_BASE_URL"})

    def test_05_get_messages_trunca_nas_mais_recentes(self):
        mensagens = [{"id": i, "message_type": 0, "created_at": 1700000000 + i, "content": f"msg{i:04d} " + "x" * 992,
                      "sender": {"name": "Cliente"}} for i in range(1, 201)]

        def falso(caminho, params=None):
            return {"payload": mensagens if not (params or {}).get("before") else []}

        with mock.patch.object(cw, "api", side_effect=falso):
            saida = cw.tool_get_messages({"conversation_id": 10})
        self.assertLessEqual(len(saida), 60000)
        primeira, _, resto = saida.partition("\n")
        self.assertIn("mais antigas omitidas", primeira)
        omitidas = int(primeira.strip("[").split(" ")[0])
        self.assertGreater(omitidas, 100)
        self.assertIn("msg0200", saida)
        self.assertNotIn("msg0001 ", saida)
        mantidas = [l for l in resto.splitlines() if "(cliente)" in l]
        self.assertEqual(len(mantidas), 200 - omitidas)
        self.assertIn(f"msg{omitidas + 1:04d}", mantidas[0])  # contíguas: a mais antiga mantida vem logo após as omitidas
        # Conversa pequena: sem corte e com o cabeçalho de sempre.
        with mock.patch.object(cw, "api", side_effect=lambda c, p=None: {"payload": mensagens[:3] if not (p or {}).get("before") else []}):
            curta = cw.tool_get_messages({"conversation_id": 10})
        self.assertTrue(curta.startswith("3 mensagens (horário de Brasília)\n"))
        self.assertNotIn("omitidas", curta)
        # Uma única mensagem gigante também cabe.
        gigante = [{"id": 1, "message_type": 0, "created_at": 1700000000, "content": "y" * 200000}]
        with mock.patch.object(cw, "api", side_effect=lambda c, p=None: {"payload": gigante if not (p or {}).get("before") else []}):
            self.assertLessEqual(len(cw.tool_get_messages({"conversation_id": 10})), 60000)

    def test_05b_sem_endereco_nao_faz_requisicao(self):
        modulo = carregar_cw("CHATWOOT_API_TOKEN=tok\n")
        with mock.patch.object(modulo.OPENER, "open", side_effect=AssertionError("fez requisição")):
            resposta = chamar(modulo, "list_inboxes")
        self.assertTrue(resposta["isError"])
        self.assertIn("CHATWOOT_BASE_URL não configurado", texto(resposta))
        self.assertNotIn("tok", texto(resposta).replace("CHATWOOT_API_TOKEN", "").replace("token", ""))

    def test_06_sem_seguir_redirect(self):
        self.assertTrue(any(isinstance(h, cw.RecusaRedirect) for h in cw.OPENER.handlers))
        import urllib.request
        requisicao = urllib.request.Request("https://chatw.exemplo.test/api", headers={"api_access_token": "t"})
        for codigo in (301, 302, 307, 308):
            with self.assertRaises(cw.ChatwootError) as ctx:
                cw.RecusaRedirect().redirect_request(requisicao, None, codigo, "x", {}, "https://outro.test/")
            self.assertIn("redirecionamento", str(ctx.exception))
        # Pelo caminho completo do api(): o erro chega como mensagem clara, sem o token.
        modulo = carregar_cw("CHATWOOT_API_TOKEN=tok-redirect\nCHATWOOT_BASE_URL=https://chat.exemplo.test\n")
        with mock.patch.object(modulo.OPENER, "open", side_effect=modulo.ChatwootError("redirecionamento (HTTP 302)")):
            resposta = chamar(modulo, "list_inboxes")
        self.assertTrue(resposta["isError"])
        self.assertIn("redirecionamento", texto(resposta))

    def test_07_qualquer_excecao_vira_erro_sem_o_token(self):
        modulo = carregar_cw("CHATWOOT_API_TOKEN=tok-secreto-123\n")
        for excecao in (RuntimeError("falhou com tok-secreto-123 no meio"), OSError("tok-secreto-123"),
                        AttributeError("x"), UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid")):
            with mock.patch.object(modulo, "api", side_effect=excecao):
                resposta = chamar(modulo, "list_inboxes")
            self.assertTrue(resposta["isError"], excecao)
            self.assertNotIn("tok-secreto-123", texto(resposta))
        with mock.patch.object(modulo, "api", side_effect=RuntimeError("tok-secreto-123")):
            self.assertIn("***", texto(chamar(modulo, "list_inboxes")))
        # Argumento ausente continua sendo erro tratado, não exceção.
        self.assertTrue(chamar(modulo, "get_conversation", {})["isError"])

    def test_08_main_reconfigura_utf8(self):
        entrada, saida = FluxoFalso(), FluxoFalso()
        with mock.patch.object(sys, "stdin", entrada), mock.patch.object(sys, "stdout", saida):
            cw.main()
        self.assertEqual(entrada.chamadas, [{"encoding": "utf-8"}])
        self.assertEqual(saida.chamadas, [{"encoding": "utf-8"}])
        # Fluxo sem reconfigure (ex.: arquivo) segue funcionando.
        with mock.patch.object(sys, "stdin", io.StringIO('{"jsonrpc":"2.0","id":1,"method":"ping"}\n')), \
                mock.patch.object(sys, "stdout", io.StringIO()) as saida2:
            cw.main()
        self.assertIn('"result": {}', saida2.getvalue())


# --- Elasticsearch -------------------------------------------------------------

def aggs_ok(modulo, aggs, janela=3600):
    modulo.scan_forbidden(aggs, "aggs")
    modulo.check_aggs(aggs, janela)


class Elastic(unittest.TestCase):
    def recusa(self, funcao, *args):
        with self.assertRaises(es.EsError, msg=str(args)):
            funcao(*args)

    def test_09_parser_ambiente_e_redirect(self):
        modulo = carregar_es(b"\xef\xbb\xbfexport ES_URL=\"https://es.test\"\r\nexport ES_API_KEY='k123'\r\n")
        valores = modulo.load_env()
        self.assertEqual((valores["ES_URL"], valores["ES_API_KEY"]), ("https://es.test", "k123"))
        self.assertEqual(modulo.parse_env_file(modulo.ENV_FILE), {"ES_URL": "https://es.test", "ES_API_KEY": "k123"})
        # Aqui, ao contrário do Chatwoot, o ambiente continua valendo.
        with mock.patch.dict(os.environ, {"ES_URL": "https://do-ambiente.test", "ES_API_KEY": "k-ambiente"}):
            valores = modulo.load_env()
        self.assertEqual((valores["ES_URL"], valores["ES_API_KEY"]), ("https://do-ambiente.test", "k-ambiente"))
        # Redirect desligado.
        self.assertTrue(any(isinstance(h, es.RecusaRedirect) for h in es.OPENER.handlers))
        import urllib.request
        with self.assertRaises(es.EsError) as ctx:
            es.RecusaRedirect().redirect_request(urllib.request.Request("https://es.test"), None, 302, "x", {},
                                                 "https://outro.test/")
        self.assertIn("redirecionamento", str(ctx.exception))
        # request() usa o opener (e não faz rede aqui).
        with mock.patch.object(es.OPENER, "open", return_value=RespostaFalsa(b'{"ok": 1}')) as aberto:
            self.assertEqual(es.request("GET", "/x"), {"ok": 1})
        self.assertEqual(aberto.call_args[0][0].get_header("Authorization"), "ApiKey chave-do-arquivo")
        # main reconfigura.
        entrada, saida = FluxoFalso(), FluxoFalso()
        with mock.patch.object(sys, "stdin", entrada), mock.patch.object(sys, "stdout", saida):
            es.main()
        self.assertEqual((entrada.chamadas, saida.chamadas), ([{"encoding": "utf-8"}], [{"encoding": "utf-8"}]))

    def test_10_deny_padrao(self):
        self.assertEqual(es.DENY, [".*", "auth-*", "*-auth-*", "*sudo*", "*ossec*", "secure-*", "*-secure-*",
                                   "audit-*", "*-audit-*", "logs-system.auth*"])
        for ruim in ("asg-auth-app-logstash", "api-sudo-app-x", "wazuh-ossec-alerts-2026", "ossec-archives",
                     "linux-secure-app-logstash", "x-audit-app-y", "logs-system.auth-default",
                     "auth-app-producao-*", "wazuh-ossec-*"):
            self.recusa(es.check_index, ruim)
        saida = es.check_index("nginx-servico-*").split(",")
        self.assertEqual(saida[0], "nginx-servico-*")
        self.assertEqual(saida[1:], ["-" + d for d in es.DENY])
        self.assertEqual(es.check_index("laravel-app-logstash"), "laravel-app-logstash")  # sem curinga, sem exclusão

    def test_11_indice_curinga_e_limites(self):
        for bom in ("laravel-app-logstash", "api-servico-php-producao-filebeat-8.10.4",
                    "api-servico-*", "api-pagamento-php-*", "nginx-servico-*", "api-servico-*,nginx-servico-*",
                    "abc"):
            es.check_index(bom)
        for ruim in ("ab*", "abcdefg*", "api-*", "*", "*servico*", "ab", "api-servico-*,nginx-servico-*,laravel-app-*",
                     "api-servico-*,nginx-servico-*,laravel-app-logstash,x*,"):
            self.recusa(es.check_index, ruim)
        es.check_index("abcdefgh*")  # 8 fixos: passa
        # Dois curingas + exatos: o limite conta só os com curinga.
        es.check_index("api-servico-*,nginx-servico-*,laravel-app-logstash")

    def test_12_wildcard_value_e_wildcard(self):
        for ruim in ({"wildcard": {"message": {"value": "abc*", "wildcard": "abc*"}}},
                     {"wildcard": {"message": {"value": "*abc"}}},
                     {"wildcard": {"message": {"wildcard": "*abc"}}},
                     {"wildcard": {"message": {"wildcard": "?abc"}}},
                     {"wildcard": {"message": "*abc"}}):
            self.recusa(es.check_query, ruim)
        for bom in ({"wildcard": {"message": {"value": "abc*"}}}, {"wildcard": {"message": {"wildcard": "abc*"}}},
                    {"wildcard": {"message": "abc*"}}):
            es.check_query(bom)

    def test_13_barras_invertidas_no_query_string(self):
        for ruim in (r"a \\/ b", r"message:\\/foo/", r"a\\~2", "erro~2", "message:/ab.*/", r"x \\\\/y", "a/b"):
            self.recusa(es.check_query, {"query_string": {"query": ruim}})
        for bom in (r"a \/ b", r"a\~2", r"x \\\/y", r"x \\\~y", 'message:"/api/v3/order"', 'message:"a\\\\/b"'):
            es.check_query({"query_string": {"query": bom}})
        self.recusa(es.check_query, {"simple_query_string": {"query": r"a \\/ b"}})

    def test_14_curinga_em_field_fields_default_field(self):
        for ruim in ({"multi_match": {"query": "x", "fields": ["*"]}},
                     {"multi_match": {"query": "x", "fields": ["message", "user.*"]}},
                     {"exists": {"field": "pass*"}},
                     {"query_string": {"query": "x", "default_field": "*"}},
                     {"query_string": {"query": "x", "fields": ["pass*"]}},
                     {"bool": {"must": [{"bool": {"filter": [{"exists": {"field": "*"}}]}}]}},
                     {"nested": {"path": "a", "query": {"multi_match": {"query": "x", "fields": ["a.*"]}}}}):
            self.recusa(es.check_query, ruim)
            self.recusa(es.build_query, {"query": ruim})
        for ruim in ({"x": {"terms": {"field": "a*"}}}, {"x": {"cardinality": {"field": "*"}}},
                     {"x": {"filter": {"exists": {"field": "a*"}}}},
                     {"x": {"filters": {"filters": {"a": {"multi_match": {"query": "x", "fields": ["*"]}}}}}},
                     {"x": {"terms": {"field": "url.keyword"}, "aggs": {"y": {"min": {"field": "a*"}}}}}):
            self.recusa(aggs_ok, es, ruim)
        for bom in ({"multi_match": {"query": "x", "fields": ["message", "error.message^2"]}},
                    {"exists": {"field": "message"}}, {"query_string": {"query": "x", "default_field": "message"}}):
            es.check_query(bom)

    def test_15_aggs(self):
        data = lambda **extra: {"x": {"date_histogram": dict({"field": "@timestamp", "fixed_interval": "1h"}, **extra)}}  # noqa: E731
        aggs_ok(es, data(), 86400)
        for campo in ("extended_bounds", "hard_bounds"):
            self.recusa(aggs_ok, es, data(**{campo: {"min": 0, "max": 99999999999}}), 86400)
        # terms.size de 1 a 50.
        for ruim in (0, -1, -100, "abc", None):
            self.recusa(aggs_ok, es, {"x": {"terms": {"field": "url.keyword", "size": ruim}}})
        aggs = {"x": {"terms": {"field": "url.keyword", "size": 1}}}
        aggs_ok(es, aggs)
        aggs = {"x": {"terms": {"field": "url.keyword", "size": 50}}}
        aggs_ok(es, aggs)
        self.assertEqual(aggs["x"]["terms"]["size"], 50)
        # include e exclude.
        for chave in ("include", "exclude"):
            self.recusa(aggs_ok, es, {"x": {"terms": {"field": "url.keyword", chave: ".*"}}})
            self.recusa(aggs_ok, es, {"x": {"terms": {"field": "url.keyword", chave: ["a"]}}})
        # Produto dos terms aninhados: até 1000.
        terms = lambda size, sub=None: dict({"terms": {"field": "url.keyword", "size": size}}, **({"aggs": {"n": sub}} if sub else {}))  # noqa: E731
        aggs_ok(es, {"a": terms(10, terms(10, terms(10)))})
        aggs_ok(es, {"a": terms(50, terms(20))})
        aggs_ok(es, {"a": terms(50), "b": terms(50)})  # irmãos não se multiplicam
        for ruim in (terms(11, terms(10, terms(10))), terms(50, terms(50)), terms(50, terms(21))):
            self.recusa(aggs_ok, es, {"a": ruim})
        # top_hits dentro de buckets: produto dos terms vezes o size do top_hits até MAX_DOCS.
        self.assertEqual(es.MAX_DOCS, 100)
        top = lambda size: {"top_hits": {"size": size}}  # noqa: E731
        aggs_ok(es, {"a": top(5)})
        aggs_ok(es, {"a": terms(20, top(5))})
        aggs_ok(es, {"a": terms(10, terms(10, top(1)))})
        for ruim in (terms(21, top(5)), terms(10, terms(10, top(2))), terms(50, top(3)), terms(50, terms(20, top(1)))):
            self.recusa(aggs_ok, es, {"a": ruim})
        # Pelo caminho da ferramenta, sem rede.
        with mock.patch.object(es, "request", side_effect=AssertionError("fez requisição")):
            self.recusa(es.tool_search, {"index": "laravel-app-logstash", "aggs": {"a": terms(50, terms(50))}})

    def test_16_proibido_sem_nomes_de_campo_comuns(self):
        for chave in ("index", "routing", "include", "exclude"):
            self.assertNotIn(chave, es.PROIBIDO)
            es.build_query({"query": {"term": {chave: "valor"}}})  # campo com esse nome é aceito
        for chave in ("script", "regexp", "fuzzy", "runtime_mappings", "docvalue_fields", "stored_fields"):
            self.assertIn(chave, es.PROIBIDO)
        # Terms lookup continua barrado pela regra de lista.
        self.recusa(es.build_query, {"query": {"terms": {"user": {"index": "x-auth-app-1", "id": "1", "path": "p"}}}})
        self.recusa(es.build_query, {"query": {"terms": {"user": {"index": "idx", "id": "1", "path": "p"}}}})
        # include/exclude em terms de agregação: regra específica.
        self.recusa(aggs_ok, es, {"x": {"terms": {"field": "url.keyword", "include": "a.*"}}})

    def test_17_sort_em_campo_sensivel(self):
        for ruim in ("password", "customer.email:asc", {"user.name.keyword": "desc"}, [{"cpf": {"order": "asc"}}],
                     ["@timestamp:desc", "authCode"]):
            self.recusa(es.check_sort, ruim, "@timestamp")
        self.assertEqual(es.check_sort(None, "@timestamp"), [{"@timestamp": {"order": "desc"}}])
        self.assertEqual(es.check_sort(["@timestamp:asc"], "@timestamp"), [{"@timestamp": {"order": "asc"}}])
        self.assertEqual(es.check_sort([{"status": "desc"}, {"company_id": {"order": "asc"}}], "@timestamp"),
                         [{"status": {"order": "desc"}}, {"company_id": {"order": "asc"}}])
        with mock.patch.object(es, "request", side_effect=AssertionError("fez requisição")):
            self.recusa(es.tool_search, {"index": "laravel-app-logstash", "sort": ["password"]})

    def test_18_timeout_minimo_e_mensagem_da_janela(self):
        for valor, esperado in (("0", 1), ("-5", 1), ("0.4", 1), ("1", 1), ("15", 15)):
            self.assertEqual(carregar_es(env={"ES_MCP_TIMEOUT_S": valor}).TIMEOUT_S, esperado, valor)
        self.assertEqual(es.TIMEOUT_S, 15)
        modulo = carregar_es(env={"ES_MCP_MAX_WINDOW_H": "0.5"})
        with self.assertRaises(modulo.EsError) as ctx:
            modulo.time_filter({"from": "now-1h"})
        self.assertIn("1.0 h", str(ctx.exception))
        self.assertIn("0.5 h", str(ctx.exception))


if __name__ == "__main__":
    unittest.main(verbosity=1)
