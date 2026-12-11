"""Testes das proteções dos MCPs de sustentação. Não acessam rede nem banco.

Rodar com:  python3 mcp/testes.py
"""
import importlib.util
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from protecao import cnpj_valido, cpf_valido, mascarar, mascarar_texto, tipo_do_nome  # noqa: E402


def carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, os.path.join(AQUI, caminho))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


db = carregar("db_server", "dbeaver-db/server.py")
es = carregar("es_server", "elasticsearch/server.py")

CPF = "52998224725"
CARTAO = "4111111111111111"
CNPJ = "11222333000181"


class Mascara(unittest.TestCase):
    def test_validadores(self):
        self.assertTrue(cpf_valido(CPF))
        self.assertFalse(cpf_valido("12345678900"))
        self.assertTrue(cnpj_valido(CNPJ))

    def test_nomes(self):
        self.assertEqual(tipo_do_nome("password"), "segredo")
        self.assertEqual(tipo_do_nome("users.api_token"), "segredo")
        self.assertEqual(tipo_do_nome("payment_token_id"), None)
        self.assertEqual(tipo_do_nome("customer_email"), "pessoal")
        self.assertEqual(tipo_do_nome("document_type"), None)
        self.assertEqual(tipo_do_nome("total"), None)
        self.assertEqual(tipo_do_nome("company_id"), None)
        for pessoal in ("firstname", "ownerName", "customer_lastname", "zipcode", "fullName", "name", "user_name", "ip"):
            self.assertEqual(tipo_do_nome(pessoal), "pessoal", pessoal)
        for segredo in ("authCode", "client_key", "external_key", "authorizationCode", "user-secret-key", "password_confirmation"):
            self.assertEqual(tipo_do_nome(segredo), "segredo", segredo)
        for neutro in ("routing_key", "product_name", "companyName", "description", "name_id", "zip_code_type", "shipping"):
            self.assertEqual(tipo_do_nome(neutro), None, neutro)

    def test_texto_de_log(self):
        linha = (f'[2026-11-30] payload {{"cpf":"{CPF}","email":"fulano.silva@gmail.com","password":"abc123"}} '
                 f'card {CARTAO} Authorization: Bearer abcdefghijklmnop123 phone (11) 98765-4321 '
                 'token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.sig pedido 123456789 company 900001')
        saida = mascarar_texto(linha)
        for vazado in (CPF, "fulano.silva", "abc123", CARTAO, "abcdefghijklmnop123", "98765-4321", "eyJzdWIi"):
            self.assertNotIn(vazado, saida, saida)
        self.assertIn("123456789", saida)
        self.assertIn("900001", saida)

    def test_log_de_integracao(self):
        # Formato real de um log do laravel-app-logstash, com valores inventados.
        linha = ('production.INFO: YampiRequest.request.error {"request":{"headers":{"user-token":"abcDEF123",'
                 '"user-secret-key":"sk_Abcdefghij1234567890KLMNOPqrstuv","content-type":"application/json"},'
                 '"json":{"type":"f","name":"Maria Souza","email":"maria@x.com","cpf":"' + CPF + '",'
                 '"homephone":"11987654321","ip":"203.0.113.53","password":"troque123",'
                 '"password_confirmation":"troque123"}},"message":"resulted in 422:\\n{\\"errors\\":'
                 '{\\"cpf\\":[\\"Campo obrigat\\\\u00f3rio.\\"]},\\"customer_name\\":\\"Joao Lima\\"}",'
                 '"response":{"errors":{"cpf":["Campo obrigatório."]}},"company_id":900002,"name_id":12}')
        saida = mascarar_texto(linha)
        for vazado in ("abcDEF123", "sk_Abc", "Maria Souza", "maria@", CPF, "987654", "203.0.113", "troque123", "Joao Lima"):
            self.assertNotIn(vazado, saida, saida)
        self.assertIn('"cpf":["Campo obrigatório."]', saida)
        self.assertIn('"company_id":900002', saida)
        self.assertIn('"name_id":12', saida)
        self.assertIn('"content-type":"application/json"', saida)

    def test_formatos_php_e_escapado(self):
        saida = mascarar_texto("array (\n  'firstname' => 'Beltrano',\n  'zipcode' => '01001000',\n)")
        self.assertNotIn("Beltrano", saida)
        self.assertNotIn("01001000", saida)
        saida = mascarar_texto(r'{\"firstname\":\"Beltrano\",\"ownerName\":\"Maria Lima\",\"product_name\":\"Kit\"}')
        self.assertNotIn("Beltrano", saida)
        self.assertNotIn("Maria Lima", saida)
        self.assertIn("Kit", saida)
        self.assertNotIn("Ana Paula", mascarar_texto("[customer_name] => Ana Paula"))

    def test_rotulo_valor(self):
        texto = r'{\"fields\":[{\"name\":\"billing_address\",\"value\":\"Rua das Flores 10\"},{\"name\":\"plan\",\"value\":\"gold\"}]}'
        saida = mascarar_texto(texto)
        self.assertNotIn("Flores", saida)
        self.assertIn("gold", saida)
        doc = mascarar({"fields": [{"name": "customer_phone", "value": "11 3333 4444"}, {"name": "plan", "value": "gold"}]})
        self.assertNotIn("3333", str(doc))
        self.assertIn("gold", str(doc))

    def test_formatos(self):
        self.assertNotIn("982.247", mascarar_texto("cpf 529.982.247-25"))
        self.assertNotIn("333/0001", mascarar_texto("cnpj 11.222.333/0001-81"))
        self.assertNotIn(CNPJ[2:12], mascarar_texto(f"doc {CNPJ}"))
        self.assertIn("<hash>", mascarar_texto("$2y$10$" + "a" * 53))
        self.assertIn("***:***@", mascarar_texto("mysql://root:segredo@host/db"))
        self.assertIn("[senha] => ***", mascarar_texto("[senha] => minhasenha"))

    def test_nao_mascara_id_comum(self):
        self.assertEqual(mascarar_texto("order 12345678901234567 id"), "order 12345678901234567 id")
        self.assertEqual(mascarar_texto("2026-11-30 14:00:00"), "2026-11-30 14:00:00")

    def test_recursivo(self):
        doc = {"user": {"email": "a@b.com", "password": "x", "id": 5}, "valor": int(CPF), "obs": ["cpf " + CPF]}
        out = mascarar(doc)
        self.assertEqual(out["user"]["password"], "***")
        self.assertEqual(out["user"]["id"], 5)
        self.assertNotIn(CPF, str(out))


class Sql(unittest.TestCase):
    def ok(self, sql, provider="mysql"):
        return db.validate(sql, provider)

    def recusa(self, sql, provider="mysql"):
        with self.assertRaises(db.DbError, msg=sql):
            db.validate(sql, provider)

    def test_leitura_permitida(self):
        for sql in ("SELECT id, email, cpf FROM customers WHERE id = 1 LIMIT 1",
                    "SELECT * FROM orders WHERE id = 1",
                    "SELECT COUNT(DISTINCT email) AS total FROM customers",
                    "SELECT c.email AS email FROM customers c",
                    "SELECT o.id FROM orders o JOIN customers c ON c.id = o.customer_id WHERE c.email = 'x@y.com'",
                    "SELECT CASE WHEN status = 1 THEN 'a' ELSE 'b' END AS s FROM orders",
                    "SELECT REPLACE(description, 'a', 'b') FROM products",
                    "SELECT id, customer_id FROM customers_cards_tokens WHERE customer_id = 1",
                    "SELECT id, hash FROM customers WHERE id = 1",
                    "SELECT id FROM users WHERE password IS NULL",
                    "SELECT 'a#b', 1",
                    "SELECT id FROM t -- comentário\nWHERE id = 1"):
            self.ok(sql)
        self.assertEqual(self.ok("SELECT 'a#b', 1")[0], "SELECT 'a#b', 1")

    def test_escrita_recusada(self):
        for sql in ("UPDATE orders SET total = 0", "SELECT 1; DROP TABLE x", "SELECT * FROM t FOR UPDATE",
                    "SELECT SLEEP(10)", "EXPLAIN ANALYZE SELECT 1", "EXPLAIN (VERBOSE, ANALYZE) SELECT 1",
                    "SELECT * INTO OUTFILE '/tmp/x' FROM t", "SELECT 1 INTO @x"):
            self.recusa(sql)
        # Barra invertida: num modo é escape, no outro não; os dois precisam passar.
        self.recusa("select '\\'; delete from t; select ''", "postgresql")
        self.recusa("select '\\'; delete from t; select ''", "mysql")
        self.recusa("SELECT pg_terminate_backend(123)", "postgresql")

    def test_contorno_da_mascara_recusado(self):
        for sql in ("SELECT cpf AS doc FROM customers",
                    "SELECT email x FROM customers",
                    "SELECT password AS 'p' FROM users",
                    "SELECT password 'p' FROM users",
                    "SELECT nome AS \"x\" FROM users",
                    "SELECT HEX(cpf) FROM customers",
                    "SELECT TO_BASE64(password) FROM users",
                    "SELECT CONCAT(LEFT(cpf, 3), RIGHT(cpf, 8)) AS a FROM customers",
                    "SELECT id FROM orders UNION SELECT cpf FROM customers",
                    "SELECT (SELECT password FROM users LIMIT 1) AS p",
                    "SELECT x FROM (SELECT email AS x FROM customers) t",
                    "WITH t(x) AS (SELECT nome FROM c) SELECT x FROM t",
                    "SELECT x FROM (SELECT nome FROM c) AS t(x)",
                    "SELECT extractvalue(1, concat(0x7e, (select password from users limit 1)))",
                    "SELECT id FROM users WHERE SUBSTRING(password, 1, 1) = 'a'",
                    "SELECT id FROM users WHERE password = 'x'",
                    "SELECT data->>'$.password' AS x FROM users",
                    "SELECT ASCII(SUBSTRING(token, 1, 1)) FROM users"):
            self.recusa(sql)
        for sql in ("SELECT \"password\" AS p FROM users",
                    "SELECT x FROM (SELECT \"nome\" AS x FROM c) d",
                    "SELECT query_to_xml('select password from users', true, false, '')",
                    "SELECT to_jsonb(u)->>'nome' FROM users u",
                    "SELECT row_to_json(u) FROM users u"):
            self.recusa(sql, "postgresql")

    def test_coluna_calculada_mascarada(self):
        _, mencoes, contagens = self.ok("SELECT UPPER(nome), LENGTH(nome), id FROM users")
        kinds = db.column_kinds([("UPPER(nome)", None, False), ("LENGTH(nome)", None, True), ("id", "id", True)],
                                mencoes, contagens)
        self.assertEqual(kinds, ["calculada", "calculada", None])
        self.assertEqual(db.mask_cell("calculada", "Maria da Silva"), "***")
        _, mencoes, contagens = self.ok("SELECT COUNT(*) AS n FROM customers WHERE firstname IS NOT NULL")
        self.assertEqual(db.column_kinds([("n", None, True)], mencoes, contagens), [None])
        _, mencoes, contagens = self.ok("SELECT COUNT(DISTINCT email) AS total, MAX(created_at) FROM customers")
        self.assertEqual(db.column_kinds([("total", None, True), ("MAX(created_at)", None, False)], mencoes, contagens),
                         [None, "calculada"])
        _, mencoes, contagens = self.ok("SELECT payload->>'$.status' FROM logs WHERE id = 1")
        self.assertEqual(db.column_kinds([("payload->>'$.status'", None, False)], mencoes, contagens), [None])
        _, mencoes, contagens = self.ok("SELECT payload->>'$.customer.nome' FROM logs WHERE id = 1")
        self.assertEqual(db.column_kinds([("x", None, False)], mencoes, contagens), ["calculada"])
        # Sem nada sensível na consulta, coluna calculada fica livre.
        _, mencoes, contagens = self.ok("SELECT SUM(total), status FROM orders WHERE id = 1 GROUP BY status")
        self.assertEqual(db.column_kinds([("SUM(total)", None, True)], mencoes, contagens), [None])
        # Coluna real: a origem decide, mesmo com rótulo neutro.
        self.assertEqual(db.column_kinds([("x", "email", False)], {"pessoal"}), ["pessoal"])

    def test_segunda_revisao(self):
        for sql in ("SELECT NULL a, NULL b UNION ALL SELECT * FROM users",
                    "SELECT id FROM users WHERE (SELECT password FROM users u2 WHERE u2.id = users.id) LIKE 'a%'",
                    "SELECT id FROM users ORDER BY (SELECT password)",
                    "SELECT id FROM users WHERE 'abc' IN (SELECT password FROM users)",
                    "SELECT TRIM(LEADING '$' FROM password) AS x FROM users WHERE id = 1",
                    "SELECT TRIM(BOTH FROM password) pw FROM users",
                    "SELECT FIELD(SUBSTRING(nome, 1, 1), 'a', 'b') FROM clientes WHERE id = 1",
                    "SELECT LOCATE('a', name) FROM clientes WHERE id = 1",
                    "SELECT JSON_EXTRACT(payload, '$.pass' 'word') FROM log WHERE id = 1",
                    "SELECT payload->>CONCAT('$.pass', 'word') FROM log WHERE id = 1",
                    "SELECT JSON_EXTRACT(payload, '$.*') FROM log",
                    "SELECT JSON_EXTRACT(payload, '$**.password') FROM log",
                    "SELECT jt.x FROM c, JSON_TABLE(c.extra, '$' COLUMNS (x VARCHAR(200) PATH '$.nome')) jt",
                    "SHOW FULL PROCESSLIST", "SHOW ENGINE INNODB STATUS", "SHOW BINLOG EVENTS",
                    "SELECT sql_text FROM performance_schema.events_statements_history",
                    "SELECT trx_query FROM information_schema.innodb_trx",
                    "SELECT user, authentication_string FROM mysql.user",
                    "SELECT 1 AS having_x, CONCAT(nome, '') AS y FROM c",
                    "SELECT id FROM u WHERE \"password\" LIKE 'a%'"):
            self.recusa(sql)
        for sql in ("SELECT password FROM users WHERE id = 1",
                    "SELECT x.id FROM (SELECT id, password FROM users) x",
                    "SELECT payload->>'$.status', JSON_EXTRACT(payload, '$.items[0].sku') FROM log WHERE id = 1",
                    "SHOW COLUMNS FROM customers", "SHOW CREATE TABLE customers", "SHOW CREATE TABLE customers_cards_tokens",
                    "DESCRIBE customers_cards_tokens",
                    "SELECT table_name FROM information_schema.tables"):
            self.ok(sql)
        for nome in ("pwd", "authentication_string", "card_no", "session_id", "signature"):
            self.assertEqual(tipo_do_nome(nome), "segredo", nome)
        for nome in ("passport", "iban", "customer", "dob", "addr"):
            self.assertEqual(tipo_do_nome(nome), "pessoal", nome)

    def test_producao_padrao(self):
        self.assertTrue(db.is_prod("app", {"host": "10.0.0.5"}))
        self.assertFalse(db.is_prod("app_local", {"host": "localhost"}))
        self.assertFalse(db.is_prod("checkout_hml", {"host": "x"}))
        self.assertTrue(db.is_prod("app", {"host": "db-producao.abc7qwyqa.exemplo.com"}))
        self.assertTrue(db.is_prod("app", {"host": "db.abctestxyz.rds.amazonaws.com"}))
        self.assertFalse(db.is_prod("squads", {"host": "db-homologacao.exemplo.rds.amazonaws.com"}))
        self.assertFalse(db.is_prod("checkout", {"host": "db-develop.exemplo.rds.amazonaws.com"}))
        self.assertFalse(db.is_prod("local", {"host": "127.0.0.1"}))

    def test_plano_mysql(self):
        cols = ["id", "select_type", "table", "type", "rows"]
        db.check_mysql_plan(cols, [(1, "SIMPLE", "orders", "const", 1)])
        with self.assertRaises(db.DbError):
            db.check_mysql_plan(cols, [(1, "SIMPLE", "orders", "ALL", 120_000_000)])
        with self.assertRaises(db.DbError):
            db.check_mysql_plan(cols, [(1, "SIMPLE", "a", "range", 50_000), (1, "SIMPLE", "b", "ref", 500)])


class TerceiraRevisao(unittest.TestCase):
    def ok(self, sql, provider="mysql"):
        return db.validate(sql, provider)

    def recusa(self, sql, provider="mysql"):
        with self.assertRaises(db.DbError, msg=sql):
            db.validate(sql, provider)

    def test_lista_de_colunas_sempre_recusada(self):
        self.recusa("SELECT id FROM (SELECT * FROM users) t(a,b,c) WHERE SUBSTRING(c,1,1)='$'")
        self.recusa("WITH t(a,b,c,d) AS (SELECT * FROM customers) SELECT d, SUBSTRING(c,1,3) s FROM t")
        self.recusa("WITH x AS (SELECT 1), t(a) AS (SELECT * FROM users) SELECT a FROM t")

    def test_sem_falso_positivo_de_parenteses(self):
        self.ok("SELECT o.id FROM orders o JOIN customers c ON c.id = o.customer_id WHERE (o.id = 1) AND (c.email = 'x')")
        self.ok("SELECT id FROM orders WHERE (status = 1) OR (status = 2)")
        self.ok("SELECT id, ROW_NUMBER() OVER (PARTITION BY site_id ORDER BY id) AS n FROM orders WHERE id = 1")

    def test_postgres_aspas_dolar_e_distinct_from(self):
        self.recusa("SELECT id FROM users WHERE $$'$$ IS NOT NULL AND substring(password from 1 for 1) > chr(97) "
                    "AND $$'$$ IS NOT NULL", "postgresql")
        self.recusa("SELECT $tag$'$tag$, row_to_json(u), $tag$'$tag$ FROM users u", "postgresql")
        self.recusa("SELECT id FROM users WHERE 'x' IS DISTINCT FROM password", "postgresql")

    def test_mencoes_so_da_projecao(self):
        _, mencoes, contagens = self.ok(
            "SELECT DATE(created_at) d, SUM(total) s FROM orders o JOIN customers c ON c.id = o.customer_id "
            "WHERE c.email = 'x' GROUP BY d")
        self.assertEqual(db.column_kinds([("d", None, False), ("s", None, True)], mencoes, contagens), [None, None])
        for sql in ("SHOW COLUMNS FROM customer", "SELECT MAX(id) FROM customer",
                    "SELECT SUM(total) FROM orders WHERE note LIKE '%cpf%'"):
            self.assertEqual(self.ok(sql)[1], set(), sql)

    def test_hash_por_igualdade(self):
        self.ok("SELECT id, status FROM orders WHERE hash = 'abc123'")
        self.ok("SELECT id FROM orders o WHERE 'abc123' = o.hash")
        self.recusa("SELECT id FROM orders WHERE hash LIKE 'ab%'")
        self.recusa("SELECT id FROM users WHERE password = 'x' OR password LIKE 'a%'")

    def test_linha_composta(self):
        self.assertEqual(db.column_kinds([("u", None, False, True)], set()), ["calculada"])

    def test_nomes(self):
        for neutro in ("host.name", "service.name", "kubernetes.pod.name", "container.name", "agent.name",
                       "documentation", "signature_method"):
            self.assertEqual(tipo_do_nome(neutro), None, neutro)
        self.assertEqual(tipo_do_nome("user.name"), "pessoal")
        self.assertEqual(tipo_do_nome("customer.name.keyword"), "pessoal")
        self.assertEqual(tipo_do_nome("signature"), "segredo")

    def test_conexoes_do_dbeaver(self):
        import json as _json
        import tempfile
        with tempfile.TemporaryDirectory() as ws:
            pasta = os.path.join(ws, "General", ".dbeaver")
            os.makedirs(pasta)
            _json.dump({"connections": {"a": {"name": "app", "provider": "mysql", "configuration": {
                "url": "jdbc:mysql://db.exemplo.com:3307/app", "type": "dev"}}}},
                open(os.path.join(pasta, "data-sources.json"), "w"))
            _json.dump({"connections": {"b": {"name": "outro", "provider": "mysql", "configuration": {
                "host": "db-hml.exemplo.com", "type": "prod"}}}},
                open(os.path.join(pasta, "data-sources-2.json"), "w"))
            antigo = db.CONFIG_DIR
            db.CONFIG_DIR = pasta
            try:
                conns = db.load_connections()
            finally:
                db.CONFIG_DIR = antigo
        self.assertEqual((conns["app"]["host"], conns["app"]["port"], conns["app"]["database"]),
                         ("db.exemplo.com", 3307, "app"))
        self.assertTrue(db.is_prod("app", conns["app"]))
        self.assertTrue(db.is_prod("outro", conns["outro"]))


class RevisaoFinal(unittest.TestCase):
    def test_top_hits_sort_sensivel(self):
        with self.assertRaises(es.EsError):
            es.check_aggs({"h": {"top_hits": {"size": 5, "sort": [{"password": "asc"}]}}}, 3600)
        es.check_aggs({"h": {"top_hits": {"size": 5, "sort": [{"@timestamp": "desc"}]}}}, 3600)

    def test_lista_de_colunas_em_tabela_real(self):
        for sql in ("SELECT * FROM users AS t(a,b,c)", "SELECT * FROM users t(a,b,c)",
                    "SELECT x.a FROM orders o JOIN users AS x(a, b) ON x.a = o.id"):
            with self.assertRaises(db.DbError, msg=sql):
                db.validate(sql, "postgresql")
        db.validate("SELECT t.id FROM orders AS t WHERE t.id = 1", "postgresql")

    def test_instalador_env_e_dbeaver(self):
        import importlib.util as _u
        import tempfile
        spec = _u.spec_from_file_location("mcps", os.path.join(AQUI, "..", "skills", "setup", "mcps.py"))
        mcps = _u.module_from_spec(spec)
        spec.loader.exec_module(mcps)
        with tempfile.TemporaryDirectory() as d:
            env = os.path.join(d, "x.env")
            open(env, "w", encoding="utf-8-sig").write("export ES_URL=https://x\r\nES_API_KEY='abc'\r\n")
            antigo = mcps.MCPS["elasticsearch"]["env"]["arquivo"]
            mcps.MCPS["elasticsearch"]["env"]["arquivo"] = env
            try:
                self.assertEqual(mcps.estado_env("elasticsearch")[0], "ok")
            finally:
                mcps.MCPS["elasticsearch"]["env"]["arquivo"] = antigo
            pasta = os.path.join(d, "General", ".dbeaver")
            os.makedirs(pasta)
            alvo = os.path.join(pasta, "data-sources.json")
            self.assertFalse(mcps.requisito_ok(alvo))
            open(os.path.join(pasta, "data-sources-2.json"), "w").write("{}")
            self.assertTrue(mcps.requisito_ok(alvo))
            # Sem DBeaver, um ~/.mylogin.cnf basta.
            login = os.path.join(d, "mylogin.cnf")
            self.assertFalse(mcps.requisito_ok([os.path.join(d, "nada", "data-sources.json"), login]))
            open(login, "wb").write(b"x" * 24)
            self.assertTrue(mcps.requisito_ok([os.path.join(d, "nada", "data-sources.json"), login]))


class InstaladorTestar(unittest.TestCase):
    """Comandos testar e abrir do skills/setup/mcps.py, sem rede e sem abrir janelas."""

    @classmethod
    def setUpClass(cls):
        import importlib.util as _u
        spec = _u.spec_from_file_location("mcps_t", os.path.join(AQUI, "..", "skills", "setup", "mcps.py"))
        cls.mcps = _u.module_from_spec(spec)
        spec.loader.exec_module(cls.mcps)

    def servidor_falso(self, pasta, resposta):
        """Script que responde ao tools/call com o JSON dado, como um MCP faria."""
        caminho = os.path.join(pasta, "falso.py")
        open(caminho, "w").write(
            "import sys, json\n"
            "for l in sys.stdin:\n"
            "    r = json.loads(l)\n"
            "    if r.get('id') == 2:\n"
            "        print(json.dumps({'jsonrpc': '2.0', 'id': 2, 'result': %r}))\n" % resposta)
        return [sys.executable, caminho]

    def test_chamar_mcp_e_resumo(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            cmd = self.servidor_falso(d, {"content": [{"type": "text", "text": '[{"id": 1}, {"id": 2}]'}]})
            ok, texto = self.mcps.chamar_mcp(cmd, "list_inboxes", {}, timeout=20)
        self.assertTrue(ok)
        self.assertEqual(self.mcps.resumo_teste("chatwoot-hubmax", texto), "2 caixas de entrada")
        self.assertEqual(self.mcps.resumo_teste("chatwoot-hubmax", "[{}]"), "1 caixa de entrada")
        dbeaver = '[{"suportado": true, "producao": true}, {"suportado": false, "producao": true}]'
        self.assertEqual(self.mcps.resumo_teste("dbeaver-db", dbeaver),
                         "2 conexões (DBeaver e login-paths), 1 utilizável, 1 de produção")
        self.assertIsNone(self.mcps.resumo_teste("elasticsearch", '{"total": 0, "indices": []}'))

    def test_chamar_mcp_com_erro(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            cmd = self.servidor_falso(d, {"isError": True, "content": [{"type": "text",
                                          "text": "Erro: Chatwoot respondeu HTTP 401 em /inboxes"}]})
            ok, texto = self.mcps.chamar_mcp(cmd, "list_inboxes", {}, timeout=20)
            self.assertFalse(ok)
            self.assertIn("credencial recusada", self.mcps.motivo("chatwoot-hubmax", texto))
            ok, texto = self.mcps.chamar_mcp([sys.executable, "-c", "import sys; sys.exit(3)"], "x", {}, timeout=20)
            self.assertFalse(ok)
            self.assertIn("encerrou sem responder", texto)

    def test_motivos(self):
        m = self.mcps.motivo
        self.assertIn("credencial vazia", m("elasticsearch", "Erro: ES_URL não configurado. Crie ..."))
        self.assertIn("credencial recusada", m("elasticsearch", "Erro: Elasticsearch respondeu 401 (security_exception): x"))
        self.assertIn("rede e a VPN", m("elasticsearch", "Erro: Não consegui conectar ao Elasticsearch: timed out"))
        self.assertIn("nenhuma conexão encontrada", m("dbeaver-db", "Erro: Nenhuma conexão encontrada: nem DBeaver em /x nem login-paths em /y."))
        self.assertIn("nenhuma conexão encontrada", m("dbeaver-db", "Erro: Não achei as conexões do DBeaver em /x."))
        self.assertNotIn("SEGREDO", m("elasticsearch", "Erro: falhou com Bearer SEGREDO1234567890abc"))

    def test_abrir_cria_env_e_chama_editor(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            env = os.path.join(d, "x.env")
            antigo = self.mcps.MCPS["elasticsearch"]["env"]["arquivo"]
            self.mcps.MCPS["elasticsearch"]["env"]["arquivo"] = env
            try:
                with mock.patch.object(self.mcps.subprocess, "Popen") as popen:
                    self.assertEqual(self.mcps.abrir("elasticsearch"), 0)
            finally:
                self.mcps.MCPS["elasticsearch"]["env"]["arquivo"] = antigo
            self.assertTrue(os.path.isfile(env))
            if os.name != "nt":
                self.assertEqual(os.stat(env).st_mode & 0o077, 0)
            self.assertIn(env, popen.call_args[0][0])
        self.assertEqual(self.mcps.abrir("dbeaver-db"), 1)
        self.assertEqual(self.mcps.main(["abrir", "elasticsearch", "chatwoot-hubmax"]), 1)


class LoginPath(unittest.TestCase):
    """Conexões vindas do ~/.mylogin.cnf (mysql_config_editor)."""

    @staticmethod
    def gravar(caminho, texto):
        # Mesmo formato do mysql_config_editor: 4 bytes livres, chave de 20 bytes e
        # blocos AES-128-ECB com o tamanho em int32 little-endian na frente.
        import struct
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        chave20 = bytes(range(1, 21))
        chave = bytearray(16)
        for i, b in enumerate(chave20):
            chave[i % 16] ^= b
        saida = b"\0\0\0\0" + chave20
        for linha in texto.splitlines(keepends=True):
            dado = linha.encode()
            pad = 16 - len(dado) % 16
            dado += bytes([pad]) * pad
            cifra = Cipher(algorithms.AES(bytes(chave)), modes.ECB()).encryptor()
            bloco = cifra.update(dado) + cifra.finalize()
            saida += struct.pack("<i", len(bloco)) + bloco
        with open(caminho, "wb") as f:
            f.write(saida)

    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.arquivo = os.path.join(self.dir, "mylogin.cnf")
        self.antes = (db.MYLOGIN, db.CONFIG_DIR, os.environ.get("DB_MCP_DATABASES"))
        db.MYLOGIN = self.arquivo
        db.CONFIG_DIR = os.path.join(self.dir, "sem-dbeaver")

    def tearDown(self):
        db.MYLOGIN, db.CONFIG_DIR, banco = self.antes
        if banco is None:
            os.environ.pop("DB_MCP_DATABASES", None)
        else:
            os.environ["DB_MCP_DATABASES"] = banco

    def test_decifra_e_lista_sem_senha(self):
        self.gravar(self.arquivo, '[client]\nuser = "x"\n[app_prod]\nuser = "leitura"\n'
                                  'password = "s3nh@#\'segredo"\nhost = "db.prod.local"\nport = 3307\n'
                                  '[app_local]\nuser = "root"\nsocket = "/tmp/mysql.sock"\n')
        os.environ["DB_MCP_DATABASES"] = "app_prod=app"
        conns = db.load_connections()
        self.assertEqual(set(conns), {"app_prod", "app_local"})
        self.assertEqual(conns["app_prod"]["password"], "s3nh@#'segredo")
        self.assertEqual(conns["app_prod"]["port"], 3307)
        self.assertEqual(conns["app_prod"]["database"], "app")
        self.assertEqual(conns["app_local"]["socket"], "/tmp/mysql.sock")
        listagem = db.tool_list_connections({})
        self.assertNotIn("s3nh", str(listagem))
        self.assertNotIn("leitura", str(listagem))
        prod = {c["nome"]: c["producao"] for c in listagem}
        self.assertEqual(prod, {"app_prod": True, "app_local": False})

    def test_conflito_com_dbeaver(self):
        self.gravar(self.arquivo, '[app]\nuser = "leitura"\nhost = "db.prod.local"\n')
        original = db.load_dbeaver_connections
        db.load_dbeaver_connections = lambda: {"app": {"provider": "mysql", "host": "h", "ssh": False}}
        try:
            self.assertEqual(set(db.load_connections()), {"app", "app (login-path)"})
        finally:
            db.load_dbeaver_connections = original

    def test_sem_nenhuma_fonte(self):
        with self.assertRaises(db.DbError):
            db.load_connections()

    def test_valor_como_o_cliente_mysql(self):
        # Formato real do mysql_config_editor: aspas duplas, \\" para aspa, barra solta.
        # Como o cliente mysql: \" vira aspa e \b vira backspace (a barra não é escapada ao gravar).
        self.assertEqual(db.valor_opcao('"a\\b\\"c"'), 'a\b"c')
        self.assertEqual(db.valor_opcao('"s3nh@\\"x"'), 's3nh@"x')
        self.assertEqual(db.valor_opcao('ab"'), 'ab"')
        self.assertEqual(db.valor_opcao("'x'"), "x")
        self.assertEqual(db.valor_opcao('"a\\\\b"'), "a\\b")
        self.assertIsNone(db.valor_opcao(None))

    def test_login_path_com_defeito_nao_derruba_o_resto(self):
        self.gravar(self.arquivo, '[ruim]\nuser = "x"\nport = abc\nskip-ssl\n[bom]\nuser = "y"\nhost = "db.prod.local"\n')
        self.assertEqual(set(db.load_connections()), {"bom"})
        # Arquivo ilegível com DBeaver funcionando: o DBeaver segue disponível.
        with open(self.arquivo, "wb") as f:
            f.write(b"\0" * 24 + b"\x10\0\0\0" + b"curto")
        original = db.load_dbeaver_connections
        db.load_dbeaver_connections = lambda: {"app": {"provider": "mysql", "host": "h", "ssh": False}}
        try:
            self.assertEqual(set(db.load_connections()), {"app"})
        finally:
            db.load_dbeaver_connections = original

    def test_tunel_local_continua_producao(self):
        base = {"origem": "login-path", "host": "127.0.0.1"}
        self.assertTrue(db.is_prod("app", base))
        self.assertTrue(db.is_prod("tunel", base))
        self.assertFalse(db.is_prod("app_local", base))
        self.assertFalse(db.is_prod("servico_hml", dict(base, host="db.x.rds.amazonaws.com")))
        self.assertTrue(db.is_prod("onboarding_prod", base))

    def test_socket_com_localhost(self):
        self.gravar(self.arquivo, '[a]\nuser = "r"\nhost = "localhost"\nsocket = "/tmp/m.sock"\n'
                                  '[b]\nuser = "r"\nhost = "db.x"\nsocket = "/tmp/m.sock"\n')
        conns = db.load_login_paths()
        self.assertEqual(conns["a"]["socket"], "/tmp/m.sock")
        self.assertIsNone(conns["b"]["socket"])

    def test_acesso_negado_sem_usuario(self):
        class Erro(Exception):
            pass
        erro = Erro(1045, "Access denied for user 'leitura_prod'@'10.0.3.7' (using password: YES)")
        texto = str(db.mysql_error(erro, 15))
        self.assertNotIn("leitura_prod", texto)
        self.assertNotIn("10.0.3.7", texto)
        import importlib.util as iu
        spec = iu.spec_from_file_location("mcps_t", os.path.join(AQUI, "..", "skills", "setup", "mcps.py"))
        mcps_t = iu.module_from_spec(spec)
        spec.loader.exec_module(mcps_t)
        motivo = mcps_t.motivo("dbeaver-db", "Erro: Access denied for user 'leitura_prod'@'10.0.3.7'")
        self.assertNotIn("leitura_prod", motivo)
        self.assertNotIn("10.0.3.7", motivo)

    def test_arquivo_corrompido(self):
        with open(self.arquivo, "wb") as f:
            f.write(b"\0" * 24 + b"\x10\0\0\0" + b"curto")
        with self.assertRaises(db.DbError):
            db.decrypt_mylogin()


class EnvAlternativo(unittest.TestCase):
    def test_elastic_aceita_usuario_e_senha(self):
        import importlib.util as iu
        import tempfile
        spec = iu.spec_from_file_location("mcps_env", os.path.join(AQUI, "..", "skills", "setup", "mcps.py"))
        mcps_env = iu.module_from_spec(spec)
        spec.loader.exec_module(mcps_env)
        cfg = mcps_env.MCPS["elasticsearch"]["env"]
        antigo = cfg["arquivo"]
        with tempfile.TemporaryDirectory() as d:
            arquivo = os.path.join(d, "es.env")
            cfg["arquivo"] = arquivo
            try:
                for conteudo, esperado in (("ES_URL=https://x\nES_API_KEY=k\n", "ok"),
                                           ("ES_URL=https://x\nES_USERNAME=u\nES_PASSWORD=p\n", "ok"),
                                           ("ES_URL=https://x\nES_USERNAME=u\n", "faltando"),
                                           ("ES_API_KEY=k\n", "faltando")):
                    with open(arquivo, "w") as f:
                        f.write(conteudo)
                    self.assertEqual(mcps_env.estado_env("elasticsearch")[0], esperado, conteudo)
            finally:
                cfg["arquivo"] = antigo


class Elastic(unittest.TestCase):
    def test_indice(self):
        self.assertEqual(es.check_index("laravel-app-logstash"), "laravel-app-logstash")
        self.assertIn("-.*", es.check_index("nginx-servico-*"))
        for ruim in ("*", "_all", "*servico*", "ab*", "asg-auth-app-logstash", ".security", "a,-b"):
            with self.assertRaises(es.EsError, msg=ruim):
                es.check_index(ruim)

    def test_janela(self):
        es.time_filter({"from": "now-2h"})
        es.time_filter({"from": "2026-11-30T10:00:00-03:00", "to": "2026-11-30T12:00:00-03:00"})
        for ruim in ({"from": "now-30d"}, {"from": "ontem"}, {"from": "now-72h/d"}, {"to": "now/d"},
                     {"from": "now-1h", "time_field": "updated_at"}):
            with self.assertRaises(es.EsError, msg=str(ruim)):
                es.time_filter(ruim)

    def test_consulta(self):
        es.build_query({"query": 'message:"123456789" AND env:producao'})
        es.build_query({"query": 'message:"/api/v3/order/1"'})
        es.build_query({"query": {"bool": {"must": [{"match_phrase": {"message": "Order"}}],
                                           "filter": [{"term": {"env": "producao"}}]}}})
        es.build_query({"query": {"nested": {"path": "items", "query": {"term": {"items.sku": "x"}}}}})
        for ruim in ({"script": {"script": "1"}}, {"regexp": {"message": ".*"}}, {"wildcard": {"message": "*abc"}},
                     {"bool": {"must": [{"function_score": {}}]}}, "*erro", "message:/ab.*/", {"fuzzy": {"m": "x"}},
                     "+/.*timeout.*/", "-/foo.*/ AND x", "erro~2",
                     {"match": {"message": {"query": "x", "fuzziness": "AUTO"}}},
                     {"query_string": {"query": "foo", "fields": ["*"]}},
                     {"terms": {"user": {"index": "x-auth-app-1", "id": "1", "path": "p"}}}):
            with self.assertRaises(es.EsError, msg=str(ruim)):
                es.build_query({"query": ruim})

    def test_aggs(self):
        aggs = {"rotas": {"terms": {"field": "url.keyword", "size": 1000}}}
        es.check_aggs(aggs, 3600)
        self.assertEqual(aggs["rotas"]["terms"]["size"], es.MAX_TERMS)
        es.check_aggs({"t": {"date_histogram": {"field": "@timestamp", "fixed_interval": "1m"}}}, 3600)
        for ruim in ({"x": {"terms": {"field": "customer.email"}}},
                     {"x": {"terms": {"field": "customer.name.keyword"}}},
                     {"x": {"terms": {"field": "password.keyword"}}},
                     {"x": {"scripted_metric": {}}},
                     {"x": {"histogram": {"field": "n", "interval": 1}}},
                     {"x": {"date_histogram": {"field": "@timestamp", "fixed_interval": "1ms"}}},
                     {"x": {"top_hits": {"size": 1, "docvalue_fields": ["user.name.keyword"]}}}):
            with self.assertRaises(es.EsError, msg=str(ruim)):
                es.scan_forbidden(ruim, "aggs")
                es.check_aggs(ruim, 3600)

    def test_nomes_multicampo(self):
        self.assertEqual(tipo_do_nome("user.name.keyword"), "pessoal")
        self.assertEqual(tipo_do_nome("password.keyword"), "segredo")
        self.assertEqual(tipo_do_nome("cpf.raw"), "pessoal")
        self.assertEqual(tipo_do_nome("url.keyword"), None)


class Desempenho(unittest.TestCase):
    def test_textos_patologicos(self):
        import time
        casos = ["eyJ" * 66666, "-----BEGIN PRIVATE KEY-----" * 7400, "a" * 100000 + "@" + "b." * 40000,
                 "name=" * 40000, "http://" + "a:" * 90000]
        for texto in casos:
            inicio = time.time()
            mascarar_texto(texto)
            self.assertLess(time.time() - inicio, 2, texto[:30])


if __name__ == "__main__":
    unittest.main(verbosity=1)
