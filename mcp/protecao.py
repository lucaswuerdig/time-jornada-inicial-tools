"""Máscara de dados sensíveis compartilhada pelos MCPs de sustentação.

Duas camadas, aplicadas a tudo que um MCP devolve:

1. Pelo nome: coluna ou campo com nome de segredo (senha, token, chave...) vira
   "***"; com nome de dado pessoal (cpf, email, telefone, nome, endereço...)
   fica só com o começo e o fim. O mesmo classificador vale para colunas do
   banco, campos do Elasticsearch e chaves achadas no meio de um log (JSON,
   JSON escapado, query string, var_export e print_r do PHP).
2. Pelo conteúdo: qualquer texto passa por expressões que reconhecem e-mail,
   CPF e CNPJ válidos, cartão (Luhn), telefone, JWT, Bearer, hash de senha,
   chave AWS, chave privada, credencial em URL e sequências longas aleatórias.

É uma proteção de melhor esforço do lado do cliente. A garantia forte é o
usuário do banco ou a chave do Elastic não terem acesso ao dado.

Compatível com Python 3.9 (o python3 que vem no macOS).
"""
import re

MASCARA = "***"
MAX_TEXTO = 200_000

# --- classificação de nomes -------------------------------------------------

# Última palavra que indica que o campo só referencia ou descreve o dado.
_SEGURO_FIM = {
    "id", "ids", "at", "type", "types", "count", "status", "expires", "expiration", "length", "len",
    "exists", "verified", "enabled", "required", "masked", "last4", "bin", "first6", "brand", "flag",
    "valid", "validated", "confirmed", "sent", "updated", "created", "format", "source", "origin",
}
_SEGREDO_SUB = re.compile(
    r"password|passwd|senha|secret|token|api_?key|apikey|authorization|auth_?code|private_?key|cvv|cvc|"
    r"card_?number|card_?no|cc_?number|numero_?cartao|credential|credencial|cookie|passcode|passphrase|authkey|"
    r"accesskey|clientkey|secretkey|totp|recovery_code|encrypted|authentication_string|session_?id"
)
_SEGREDO_PALAVRA = {"hash", "salt", "otp", "pin", "pincode", "pan", "pwd", "pass", "senha", "cvv"}
_SEGREDO_CHAVE = re.compile(
    r"(^|_)(client|external|access|secret|private|merchant|integration|signing|encryption|app|webhook|hmac|"
    r"public|user_secret|consumer|license)_key$"
)
_PESSOAL_SUB = re.compile(
    r"cpf|cnpj|document(?!ation)|documento|email|e_mail|phone|telefone|celular|whatsapp|birth|nascimento|"
    r"address|endereco|street|logradouro|remote_addr|client_ip|ip_address|holder|bank_account|"
    r"account_number|conta_corrente|pix_key|chave_pix|nome_mae|firstname|lastname|fullname|surname|sobrenome|"
    r"zipcode|postcode|postal_code|passport|passaporte|iban|ssn|endereco|apelido"
)
_PESSOAL_PALAVRA = {"ip", "rg", "cep", "zip", "name", "nome", "mae", "mother", "agencia", "bairro", "neighborhood",
                    "complemento", "complement", "addr", "rua", "dob", "contato", "contact", "customer", "cliente",
                    "buyer", "comprador", "titular", "recipient", "destinatario", "cartao", "card"}
# Quando "name" vem junto de uma destas palavras, é nome de coisa, não de pessoa.
_NOME_DE_COISA = {
    "product", "produto", "store", "loja", "company", "empresa", "plan", "plano", "file", "arquivo", "table",
    "route", "queue", "event", "class", "method", "bank", "banco", "app", "gateway", "host", "service", "job",
    "column", "field", "display", "domain", "dominio", "tag", "category", "categoria", "group", "grupo",
    "template", "channel", "canal", "variant", "sku", "offer", "oferta", "campaign", "utm", "bucket", "index",
    "sheet", "exchange", "topic", "connection", "server", "device", "os", "browser", "platform", "integration",
    "module", "config", "setting", "permission", "role", "menu", "label", "attribute", "option", "shipping",
    "carrier", "acquirer", "feature", "tenant", "schema", "database", "db", "key", "log", "level", "fantasy",
    "fantasia", "trade", "business", "social", "razao", "merchant", "seller", "shop", "site", "page", "step",
    "status", "type", "brand", "bandeira", "city", "cidade", "state", "estado", "country", "pais", "nick",
    "nickname", "username", "login", "screen", "short",
}


# Sufixos de multi-campo do Elasticsearch: user.name.keyword é o mesmo dado de user.name.
_MULTI_CAMPO = {"keyword", "raw", "text", "search", "sort", "lowercase", "normalized", "english", "ngram", "exact"}


def _palavras(segmento):
    base = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", segmento)
    base = base.lower().replace("-", "_")
    return base, [p for p in base.split("_") if p]


_PAI_DE_COISA = {
    "host", "service", "container", "agent", "pod", "node", "namespace", "deployment", "cluster", "kubernetes",
    "cloud", "os", "process", "observer", "orchestrator", "file", "log", "event", "app", "image", "instance",
    "machine", "project", "account", "region", "availability_zone", "queue", "job", "user_agent", "browser",
    "device", "network", "interface", "dataset", "module", "index", "table", "database", "db", "server",
}


def tipo_do_nome(nome):
    """Devolve 'segredo', 'pessoal' ou None para um nome de coluna, campo ou chave."""
    if not nome:
        return None
    segmentos = [p for p in str(nome).strip("`\"'\\ ").split(".") if p]
    while len(segmentos) > 1 and segmentos[-1].lower() in _MULTI_CAMPO:
        segmentos.pop()
    if not segmentos:
        return None
    # Campos de infraestrutura dos logs (ECS/Filebeat): host.name, service.name,
    # kubernetes.pod.name... são nomes de máquina ou serviço, não de pessoa.
    if len(segmentos) > 1 and segmentos[-1].lower() == "name" and segmentos[-2].lower() in _PAI_DE_COISA:
        return None
    tipo = _tipo_segmento(segmentos[-1])
    if tipo is None and any(_tipo_segmento(p) == "segredo" for p in segmentos[:-1]):
        return "segredo"
    return tipo


def _tipo_segmento(segmento):
    base, palavras = _palavras(segmento)
    if re.fullmatch(r"session_?id|sessid|phpsessid", base):
        return "segredo"
    if not palavras or palavras[-1] in _SEGURO_FIM:
        return None
    if _SEGREDO_SUB.search(base) or _SEGREDO_CHAVE.search(base) or set(palavras) & _SEGREDO_PALAVRA \
            or palavras[-1] in ("signature", "assinatura"):
        return "segredo"
    if _PESSOAL_SUB.search(base):
        return "pessoal"
    comuns = set(palavras) & _PESSOAL_PALAVRA
    if comuns:
        if comuns <= {"name", "nome"} and set(palavras) & _NOME_DE_COISA:
            return None
        return "pessoal"
    return None


# --- reconhecimento por conteúdo ----------------------------------------------

_ASPA = r"(?:\\{1,15})?[\"']"
# O valor fica num lookahead: assim um par não sensível ("message": "...") não
# consome o texto, e os pares dentro dele também são examinados.
PAR_TEXTO = re.compile(
    r"(?<![A-Za-z0-9_\\-])(?P<aspas>" + _ASPA + r"|)(?P<chave>[A-Za-z][A-Za-z0-9_-]{0,60})(?P=aspas)"
    r"\s*(?:=>|:|=)\s*"
    r"(?=(?P<valor>(?P<q>\\{1,15}[\"'])(?:(?!(?P=q)).){0,2000}?(?P=q)|\"(?:[^\"\\]|\\.){0,2000}\"|"
    r"'(?:[^'\\]|\\.){0,2000}'|[^\s,&;{}\[\])\"'\\]{1,500}))",
    re.S,
)
# Lista de campos no formato {"name": "billing_address", "value": "Rua ..."}:
# o rótulo diz se o valor é sensível.
ROTULO_VALOR = re.compile(
    r"(?P<q>\\{0,15}\")(?:name|key|field|label|campo|nome)(?P=q)\s*:\s*(?P=q)(?P<rotulo>[A-Za-z][\w -]{0,60}?)(?P=q)"
    r"\s*,\s*(?P=q)(?:value|valor|val)(?P=q)\s*:\s*(?P=q)(?P<valor>(?:(?!(?P=q)).){1,1000}?)(?P=q)",
    re.S,
)
PRINT_R = re.compile(r"\[(?P<chave>[A-Za-z][A-Za-z0-9_-]{0,60})\](?P<sep>\s*=>\s*)(?P<valor>[^\n]+)")
EMAIL = re.compile(r"(?<![\w.+-])([A-Za-z0-9._%+-]{1,64})@([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){0,6}\.[A-Za-z]{2,24})(?![A-Za-z0-9-])")
CPF_FORMATADO = re.compile(r"(?<!\d)(\d{3})\.\d{3}\.\d{3}-(\d{2})(?!\d)")
CNPJ_FORMATADO = re.compile(r"(?<!\d)(\d{2}\.\d{3})\.\d{3}/\d{4}-(\d{2})(?!\d)")
DIGITOS = re.compile(r"(?<![\d.,/-])\d(?:[ -]?\d){10,18}(?!\d)")
TELEFONE = re.compile(r"(?:\+55\s?)?\(\d{2}\)\s?9?\d{4}-?\d{4}|\+55\s?\d{2}\s?9?\d{4}-?\d{4}")
JWT = re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{5,4000}\.eyJ[A-Za-z0-9_-]{5,8000}\.[A-Za-z0-9_-]{0,4000}")
BEARER = re.compile(r"\b(Bearer|Basic|ApiKey|Token)\s+[A-Za-z0-9._~+/=-]{8,}", re.I)
HASH_SENHA = re.compile(r"\$2[abxy]?\$\d{2}\$[./A-Za-z0-9]{53}|\$argon2[a-z]*\$[^\s\"',]+")
AWS = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
CHAVE_PRIVADA = re.compile(r"-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----.{0,10000}?(?:-----END [A-Z ]{0,20}PRIVATE KEY-----|$)", re.S)
URL_CREDENCIAL = re.compile(r"(\b[a-z][a-z0-9+.-]{0,30}://)[^/\s:@]{1,256}:[^/\s@]{1,256}@", re.I)
SEGREDO_PREFIXO = re.compile(r"\b(?:sk|pk|rk)_(?:live_|test_)?[A-Za-z0-9]{16,}\b")
ALEATORIO_LONGO = re.compile(
    r"(?<![A-Za-z0-9_/.-])(?=[A-Za-z0-9_-]*[A-Z])(?=[A-Za-z0-9_-]*[a-z])(?=[A-Za-z0-9_-]*\d)"
    r"[A-Za-z0-9_-]{32,}(?![A-Za-z0-9_/.-])"
)


def parcial(texto):
    texto = str(texto)
    if "@" in texto:
        usuario, _, dominio = texto.partition("@")
        return f"{usuario[:2]}***@{dominio}"
    if len(texto) <= 6:
        return MASCARA
    return f"{texto[:2]}***{texto[-2:]}"


def cpf_valido(d):
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def cnpj_valido(d):
    if len(d) != 14 or d == d[0] * 14:
        return False
    pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for n in (12, 13):
        soma = sum(int(d[i]) * pesos[i + 13 - n] for i in range(n))
        dv = 11 - soma % 11
        if (0 if dv >= 10 else dv) != int(d[n]):
            return False
    return True


def luhn_valido(d):
    if not 13 <= len(d) <= 19 or d == d[0] * len(d):
        return False
    total = 0
    for i, c in enumerate(reversed(d)):
        n = int(c)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _digitos(m):
    bruto = m.group(0)
    d = re.sub(r"\D", "", bruto)
    if len(d) == 11 and cpf_valido(d):
        return f"{d[:3]}.***.***-{d[-2:]}"
    if len(d) == 11 and re.fullmatch(r"[1-9]{2}9\d{8}", d):
        return f"({d[:2]}) 9****-{d[-4:]}"
    if len(d) == 14 and cnpj_valido(d):
        return f"{d[:2]}.{d[2:5]}.***/****-{d[-2:]}"
    if luhn_valido(d) and re.match(r"[2-6]", d):
        return f"{d[:4]}********{d[-4:]}"
    return bruto


def _novo_valor(tipo, miolo):
    if not miolo or miolo == MASCARA or miolo.lower() in ("null", "none", "true", "false", "[]", "{}"):
        return None
    return parcial(miolo) if tipo == "pessoal" else MASCARA


def _pares(texto):
    partes, pos = [], 0
    for m in PAR_TEXTO.finditer(texto):
        if m.start() < pos:
            continue
        tipo = tipo_do_nome(m.group("chave"))
        if tipo is None:
            continue
        valor = m.group("valor")
        aspa = re.match(r"\\*[\"']", valor)
        aspas = aspa.group(0) if aspa else ""
        miolo = valor[len(aspas):len(valor) - len(aspas)] if aspas else valor
        novo = _novo_valor(tipo, miolo)
        if novo is None:
            continue
        inicio, fim = m.span("valor")
        partes.append(texto[pos:inicio])
        partes.append(f"{aspas}{novo}{aspas}")
        pos = fim
    partes.append(texto[pos:])
    return "".join(partes)


def _rotulo_valor(m):
    tipo = tipo_do_nome(m.group("rotulo").replace(" ", "_"))
    novo = _novo_valor(tipo, m.group("valor")) if tipo else None
    if novo is None:
        return m.group(0)
    inicio, fim = m.span("valor")
    base = m.start()
    return m.group(0)[:inicio - base] + novo + m.group(0)[fim - base:]


def _print_r(m):
    tipo = tipo_do_nome(m.group("chave"))
    novo = _novo_valor(tipo, m.group("valor").strip()) if tipo else None
    return m.group(0) if novo is None else f"[{m.group('chave')}]{m.group('sep')}{novo}"


def mascarar_texto(texto):
    """Mascara dado sensível reconhecível dentro de um texto qualquer."""
    if not texto or not isinstance(texto, str):
        return texto
    t = texto if len(texto) <= MAX_TEXTO else texto[:MAX_TEXTO] + " <cortado>"
    t = CHAVE_PRIVADA.sub("<chave privada>", t)
    t = URL_CREDENCIAL.sub(r"\1***:***@", t)
    t = JWT.sub("<jwt>", t)
    t = BEARER.sub(lambda m: f"{m.group(1)} {MASCARA}", t)
    t = HASH_SENHA.sub("<hash>", t)
    t = AWS.sub("<aws key>", t)
    t = SEGREDO_PREFIXO.sub("<chave>", t)
    t = ROTULO_VALOR.sub(_rotulo_valor, t)
    t = PRINT_R.sub(_print_r, t)
    t = _pares(t)
    t = ALEATORIO_LONGO.sub("<segredo?>", t)
    t = EMAIL.sub(lambda m: f"{m.group(1)[:2]}***@{m.group(2)}", t)
    t = CPF_FORMATADO.sub(r"\1.***.***-\2", t)
    t = CNPJ_FORMATADO.sub(r"\1.***/****-\2", t)
    t = TELEFONE.sub(lambda m: re.sub(r"\d", "*", m.group(0)[:-4]) + m.group(0)[-4:], t)
    t = DIGITOS.sub(_digitos, t)
    return t


# --- estruturas ------------------------------------------------------------------

def mascarar_por_nome(nome, valor):
    tipo = tipo_do_nome(nome)
    if tipo is None or valor is None or valor == "" or isinstance(valor, (dict, list, bool)):
        return valor, False
    if tipo == "segredo":
        return MASCARA, True
    return parcial(valor), True


def mascarar(valor, nome=None):
    """Mascara recursivamente dicts, listas e textos. `nome` é a chave do valor."""
    if nome is not None:
        novo, mudou = mascarar_por_nome(nome, valor)
        if mudou:
            return novo
    if isinstance(valor, dict):
        rotulo = next((valor[k] for k in ("name", "key", "field", "label") if isinstance(valor.get(k), str)), None)
        if rotulo and tipo_do_nome(rotulo.replace(" ", "_")) and "value" in valor:
            valor = dict(valor, value=mascarar_por_nome(rotulo.replace(" ", "_"), valor["value"])[0])
        return {k: mascarar(v, k) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [mascarar(v, nome) for v in valor]
    if isinstance(valor, str):
        return mascarar_texto(valor)
    if isinstance(valor, int) and not isinstance(valor, bool) and abs(valor) >= 10 ** 10:
        texto = str(valor)
        novo = mascarar_texto(texto)
        return novo if novo != texto else valor
    return valor
