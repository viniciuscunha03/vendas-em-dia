#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Servidor falso da API v3 do Bling, só para testes. Roda no próprio computador (127.0.0.1), com HTTPS.

Não é o Bling. Imita o que a documentação pública descreve e o que o conector mostrou:
  POST /Api/v3/oauth/token       troca o código e renova o token (Basic com client_id:client_secret)
  GET  /Api/v3/pedidos/vendas    lista pedidos, com pagina, limite (até 100), dataInicial e dataFinal
  GET  /Api/v3/contatos/<id>     dados de um contato

Gera na hora uma autoridade certificadora de teste e um certificado para 127.0.0.1 e localhost.
O cliente só confia nele se receber esse arquivo de autoridade. Todos os dados são fictícios.
"""
from __future__ import annotations

import base64
import datetime
import ipaddress
import json
import os
import ssl
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CLIENT_ID, CLIENT_SECRET = "id-de-teste", "segredo-de-teste"
CODIGO_BOM = "codigo-de-teste"


def gerar_certificados(pasta: str, nomes=("localhost",), ips=("127.0.0.1",), autoridade=None) -> dict:
    """Cria uma autoridade de teste e um certificado de servidor assinado por ela. Devolve os caminhos."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    agora = datetime.datetime.now(datetime.timezone.utc)
    os.makedirs(pasta, exist_ok=True)
    if autoridade is None:
        chave_ca = ec.generate_private_key(ec.SECP256R1())
        nome_ca = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Autoridade de teste do Vendas em Dia")])
        ca = (x509.CertificateBuilder().subject_name(nome_ca).issuer_name(nome_ca).public_key(chave_ca.public_key())
              .serial_number(x509.random_serial_number()).not_valid_before(agora - datetime.timedelta(days=1))
              .not_valid_after(agora + datetime.timedelta(days=2))
              .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
              .add_extension(x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False,
                                           data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                                           encipher_only=False, decipher_only=False), critical=True)
              .add_extension(x509.SubjectKeyIdentifier.from_public_key(chave_ca.public_key()), critical=False)
              .sign(chave_ca, hashes.SHA256()))
    else:
        chave_ca, ca = autoridade
    chave = ec.generate_private_key(ec.SECP256R1())
    alternativos = [x509.DNSName(n) for n in nomes] + [x509.IPAddress(ipaddress.ip_address(i)) for i in ips]
    cert = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, (nomes or ["teste"])[0])]))
            .issuer_name(ca.subject).public_key(chave.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(agora - datetime.timedelta(days=1)).not_valid_after(agora + datetime.timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName(alternativos), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(chave_ca.public_key()), critical=False)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(chave.public_key()), critical=False)
            .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(chave_ca, hashes.SHA256()))
    caminhos = {"ca": os.path.join(pasta, "ca.pem"), "cert": os.path.join(pasta, "servidor.pem"),
                "chave": os.path.join(pasta, "servidor-chave.pem")}
    with open(caminhos["ca"], "wb") as f:
        f.write(ca.public_bytes(serialization.Encoding.PEM))
    with open(caminhos["cert"], "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    with open(caminhos["chave"], "wb") as f:
        f.write(chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
    caminhos["_autoridade"] = (chave_ca, ca)
    return caminhos


class EstadoFalso:
    def __init__(self, pedidos=None, contatos=None):
        self.pedidos = list(pedidos or [])
        self.contatos = dict(contatos or {})
        self.tokens = {}               # access_token -> valido (bool)
        self.refresh = {}              # refresh_token -> valido (bool)
        self.contador = 0
        self.responder_429 = 0         # quantas respostas 429 dar antes de responder normal
        self.retry_after = "0"
        self.sempre_429 = False
        self.erro_500 = 0
        self.expires_in = 21600
        self.requisicoes = []          # (método, caminho, parâmetros)
        self.trava = threading.Lock()

    def novo_par(self):
        self.contador += 1
        acesso, renovar = f"acesso-{self.contador}", f"renovar-{self.contador}"
        self.tokens[acesso] = True
        self.refresh[renovar] = True
        return {"access_token": acesso, "expires_in": self.expires_in, "token_type": "Bearer",
                "scope": "pedidos contatos", "refresh_token": renovar}

    def invalidar_acessos(self):
        for k in self.tokens:
            self.tokens[k] = False


class _Tratador(BaseHTTPRequestHandler):
    estado: EstadoFalso = None

    def log_message(self, *a):
        pass

    def _responder(self, status, obj, extra=None):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def _limite(self):
        e = self.estado
        with e.trava:
            if e.sempre_429 or e.responder_429 > 0:
                e.responder_429 = max(0, e.responder_429 - 1)
                self._responder(429, {"error": {"type": "TOO_MANY_REQUESTS", "message": "limite"}}, {"Retry-After": e.retry_after})
                return True
            if e.erro_500 > 0:
                e.erro_500 -= 1
                self._responder(500, {"error": {"type": "ERRO"}})
                return True
        return False

    def do_POST(self):
        e = self.estado
        url = urllib.parse.urlsplit(self.path)
        tamanho = int(self.headers.get("Content-Length") or 0)
        campos = dict(urllib.parse.parse_qsl(self.rfile.read(tamanho).decode("ascii")))
        e.requisicoes.append(("POST", url.path, {"grant_type": campos.get("grant_type")}))
        if url.path != "/Api/v3/oauth/token":
            return self._responder(404, {"error": {"type": "RESOURCE_NOT_FOUND"}})
        if self._limite():
            return
        esperado = "Basic " + base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        if self.headers.get("Authorization") != esperado or "client_secret" in campos:
            return self._responder(401, {"error": {"type": "invalid_client"}})
        with e.trava:
            if campos.get("grant_type") == "authorization_code" and campos.get("code") == CODIGO_BOM:
                return self._responder(200, e.novo_par())
            if campos.get("grant_type") == "refresh_token" and e.refresh.get(campos.get("refresh_token")):
                e.refresh[campos["refresh_token"]] = False      # o refresh token é trocado a cada renovação
                return self._responder(200, e.novo_par())
        return self._responder(400, {"error": {"type": "invalid_grant"}})

    def do_GET(self):
        e = self.estado
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        e.requisicoes.append(("GET", url.path, q))
        if self._limite():
            return
        auth = self.headers.get("Authorization") or ""
        if not auth.startswith("Bearer ") or not e.tokens.get(auth[7:]):
            return self._responder(401, {"error": {"type": "invalid_token", "message": "invalid_token"}})
        if url.path == "/Api/v3/pedidos/vendas":
            pagina, limite = int(q.get("pagina", 1)), int(q.get("limite", 100))
            if limite > 100:
                return self._responder(400, {"error": {"type": "VALIDATION_ERROR"}})
            ini, fim = q.get("dataInicial", "0000-00-00"), q.get("dataFinal", "9999-99-99")
            filtrados = [p for p in e.pedidos if ini <= p["data"] <= fim]
            if q.get("idLoja"):
                filtrados = [p for p in filtrados if str(p.get("loja", {}).get("id")) == q["idLoja"]]
            filtrados.sort(key=lambda p: (p["data"], p["id"]), reverse=True)
            fatia = filtrados[(pagina - 1) * limite: pagina * limite]
            return self._responder(200, {"data": fatia})
        if url.path.startswith("/Api/v3/contatos/"):
            cid = url.path.rsplit("/", 1)[-1]
            if cid not in e.contatos:
                return self._responder(404, {"error": {"type": "RESOURCE_NOT_FOUND"}})
            return self._responder(200, {"data": e.contatos[cid]})
        return self._responder(404, {"error": {"type": "RESOURCE_NOT_FOUND"}})


class ServidorFalso:
    """Uso: with ServidorFalso(pasta, pedidos, contatos) as s: s.url_api, s.url_token, s.ca"""

    def __init__(self, pasta: str, pedidos=None, contatos=None, nomes=("localhost",), ips=("127.0.0.1",)):
        self.certs = gerar_certificados(pasta, nomes, ips)
        self.estado = EstadoFalso(pedidos, contatos)
        tratador = type("Tratador", (_Tratador,), {"estado": self.estado})
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), tratador)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.certs["cert"], self.certs["chave"])
        self.http.socket = ctx.wrap_socket(self.http.socket, server_side=True)
        self.porta = self.http.server_address[1]
        self.ca = self.certs["ca"]
        self.url_api = f"https://127.0.0.1:{self.porta}/Api/v3"
        self.url_token = f"https://127.0.0.1:{self.porta}/Api/v3/oauth/token"
        self._fio = threading.Thread(target=self.http.serve_forever, daemon=True)

    def __enter__(self):
        self._fio.start()
        return self

    def __exit__(self, *a):
        self.http.shutdown()
        self.http.server_close()

    def credenciais(self, valido=True) -> dict:
        """Credenciais como o conectar_bling.py grava, já com um par de tokens deste servidor."""
        par = self.estado.novo_par()
        return {"client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "access_token": par["access_token"],
                "refresh_token": par["refresh_token"], "expira_em": 4102444800 if valido else 0,
                "api_url": self.url_api, "token_url": self.url_token}
