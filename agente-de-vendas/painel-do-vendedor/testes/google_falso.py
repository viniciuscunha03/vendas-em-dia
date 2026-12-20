"""Servidor falso do Google, só para testes. Roda em 127.0.0.1 com HTTPS e certificado de teste gerado na hora.
Não é o Google: imita o mínimo que os adaptadores usam. Todos os dados são fictícios.
  POST /token                                       renova o token (grant_type=refresh_token)
  GET/POST /calendar/v3/calendars/primary/events    listar (paginado) e criar
  PATCH/DELETE /calendar/v3/calendars/primary/events/<id>
  POST /gmail/v1/users/me/messages/send             envio
"""
import base64
import datetime
import ipaddress
import itertools
import json
import os
import ssl
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CLIENT_ID = "id-de-teste.apps.example"
REFRESH_BOM = "refresh-de-teste"
CODIGO_BOM = "codigo-de-teste"


def gerar_certificados(pasta):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    agora = datetime.datetime.now(datetime.timezone.utc)
    validade = (agora - datetime.timedelta(days=1), agora + datetime.timedelta(days=2))
    chave_ca = ec.generate_private_key(ec.SECP256R1())
    nome_ca = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Autoridade de teste do Vendas em Dia")])
    ca = (x509.CertificateBuilder().subject_name(nome_ca).issuer_name(nome_ca).public_key(chave_ca.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(validade[0]).not_valid_after(validade[1])
          .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
          .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                       data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                                       encipher_only=False, decipher_only=False), critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(chave_ca.public_key()), critical=False)
          .sign(chave_ca, hashes.SHA256()))
    chave = ec.generate_private_key(ec.SECP256R1())
    cert = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
            .issuer_name(ca.subject).public_key(chave.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(validade[0]).not_valid_after(validade[1])
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"),
                                                        x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(chave_ca.public_key()), critical=False)
            .sign(chave_ca, hashes.SHA256()))
    caminhos = {n: os.path.join(pasta, n + ".pem") for n in ("ca", "cert", "chave")}
    with open(caminhos["ca"], "wb") as f:
        f.write(ca.public_bytes(serialization.Encoding.PEM))
    with open(caminhos["cert"], "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    with open(caminhos["chave"], "wb") as f:
        f.write(chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
    return caminhos


class Estado:
    def __init__(self, eventos):
        self.seq = itertools.count(1)
        self.tokens = set()
        self.refresh_valido = True
        self.eventos = {e["id"]: e for e in eventos}
        self.requisicoes = []
        self.enviados = []
        self.limite_vezes = 0       # quantas respostas 429 dar antes de atender
        self.fora_vezes = 0         # quantas respostas 503 dar (fora do token) antes de atender
        self.por_pagina = 2
        self.verificador_esperado = None

    def novo_token(self):
        t = "acesso-%d" % next(self.seq)
        self.tokens.add(t)
        return t


class _Tratador(BaseHTTPRequestHandler):
    estado = None

    def log_message(self, *a):
        pass

    def _responder(self, status, corpo=None, cab=None):
        dados = json.dumps(corpo).encode() if corpo is not None else b""
        self.send_response(status)
        for k, v in (cab or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _corpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def _tratar(self, metodo):
        e = self.estado
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        bruto = self._corpo()
        e.requisicoes.append((metodo, url.path, q, bruto))
        if e.limite_vezes > 0:
            e.limite_vezes -= 1
            return self._responder(429, {"error": {"code": 429}}, {"Retry-After": "0"})
        if url.path == "/token" and metodo == "POST":
            campos = dict(urllib.parse.parse_qsl(bruto.decode()))
            if campos.get("grant_type") == "refresh_token" and campos.get("refresh_token") == REFRESH_BOM \
                    and campos.get("client_id") == CLIENT_ID and e.refresh_valido:
                return self._responder(200, {"access_token": e.novo_token(), "expires_in": 3599, "token_type": "Bearer"})
            if campos.get("grant_type") == "authorization_code" and campos.get("code") == CODIGO_BOM \
                    and campos.get("client_id") == CLIENT_ID and campos.get("code_verifier") == e.verificador_esperado:
                return self._responder(200, {"access_token": e.novo_token(), "expires_in": 3599, "token_type": "Bearer",
                                             "refresh_token": REFRESH_BOM, "scope": "escopos-de-teste"})
            return self._responder(400, {"error": "invalid_grant"})
        auth = self.headers.get("Authorization") or ""
        if not auth.startswith("Bearer ") or auth[7:] not in e.tokens:
            return self._responder(401, {"error": {"code": 401}})
        if e.fora_vezes > 0:
            e.fora_vezes -= 1
            return self._responder(503, {"error": {"code": 503}})
        base = "/calendar/v3/calendars/primary/events"
        if url.path == base and metodo == "GET":
            itens = sorted((v for v in e.eventos.values()
                            if v["start"]["dateTime"] < q["timeMax"] and v["end"]["dateTime"] > q["timeMin"]),
                           key=lambda v: v["start"]["dateTime"])
            ini = int(q.get("pageToken", 0))
            fatia = itens[ini:ini + e.por_pagina]
            resp = {"items": fatia}
            if ini + e.por_pagina < len(itens):
                resp["nextPageToken"] = str(ini + e.por_pagina)
            return self._responder(200, resp)
        if url.path == base and metodo == "POST":
            ev = json.loads(bruto)
            ev["id"] = "falso%d" % next(e.seq)
            e.eventos[ev["id"]] = ev
            return self._responder(200, ev)
        if url.path.startswith(base + "/"):
            eid = urllib.parse.unquote(url.path[len(base) + 1:])
            if eid not in e.eventos:
                return self._responder(404, {"error": {"code": 404}})
            if metodo == "PATCH":
                e.eventos[eid].update(json.loads(bruto))
                return self._responder(200, e.eventos[eid])
            if metodo == "DELETE":
                del e.eventos[eid]
                return self._responder(204)
        if url.path == "/gmail/v1/users/me/messages/send" and metodo == "POST":
            msg = json.loads(bruto)
            texto = base64.urlsafe_b64decode(msg["raw"]).decode("utf-8")
            e.enviados.append({"texto": texto, "threadId": msg.get("threadId")})
            return self._responder(200, {"id": "msg%d" % next(e.seq), "threadId": msg.get("threadId") or "th1"})
        return self._responder(404, {"error": {"code": 404}})

    def do_GET(self):
        self._tratar("GET")

    def do_POST(self):
        self._tratar("POST")

    def do_PATCH(self):
        self._tratar("PATCH")

    def do_DELETE(self):
        self._tratar("DELETE")


class ServidorFalso:
    def __init__(self, pasta, eventos=()):
        self.certs = gerar_certificados(pasta)
        self.estado = Estado(list(eventos))
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), type("T", (_Tratador,), {"estado": self.estado}))
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.certs["cert"], self.certs["chave"])
        self.http.socket = ctx.wrap_socket(self.http.socket, server_side=True)
        self.base = "https://127.0.0.1:%d" % self.http.server_address[1]
        self._fio = threading.Thread(target=self.http.serve_forever, daemon=True)

    def __enter__(self):
        self._fio.start()
        return self

    def __exit__(self, *a):
        self.http.shutdown()
        self.http.server_close()

    def credenciais(self):
        return {"client_id": CLIENT_ID, "client_secret": "nao-e-segredo-de-teste", "refresh_token": REFRESH_BOM,
                "access_token": "", "expira_em": 0, "token_url": self.base + "/token",
                "calendar_url": self.base + "/calendar/v3", "gmail_url": self.base + "/gmail/v1",
                "cafile": self.certs["ca"]}
