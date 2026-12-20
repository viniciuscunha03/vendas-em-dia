"""Servidor HTTP local do painel. Escuta só em 127.0.0.1.

Serve a interface (web/) e a API (/api/...). Confere a sessão em toda rota da API, o CSRF e a origem em toda
requisição que muda algo, e manda os cabeçalhos de segurança em toda resposta.
"""
import json
import os
import re
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from . import api

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTATICOS = {
    "/": ("web/index.html", "text/html; charset=utf-8"),
    "/web/estilo.css": ("web/estilo.css", "text/css; charset=utf-8"),
    "/web/app.js": ("web/app.js", "text/javascript; charset=utf-8"),
    "/web/icone.svg": ("web/icone.svg", "image/svg+xml"),
    "/docs/conexoes.md": ("docs/conexoes.md", "text/plain; charset=utf-8"),
}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
COOKIE = "painel_sessao"
LIMITE_CORPO = 64 * 1024
# só a rota que recebe a transcrição aceita mais (arquivo de até 1 MB em base64), e só depois de conferir sessão e CSRF
LIMITE_TRANSCRICAO = 1536 * 1024
ROTA_TRANSCRICAO = re.compile(r"^/api/reunioes/\d+/transcricao$")
SO_LOCAL = "127.0.0.1"


class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, painel, guarda, host=SO_LOCAL, porta=0):
        if host != SO_LOCAL:
            raise ValueError("O painel só escuta em 127.0.0.1.")
        self.painel = painel
        self.guarda = guarda
        super().__init__((host, porta), Manipulador)

    @property
    def porta(self):
        return self.server_address[1]

    @property
    def origem(self):
        return "http://127.0.0.1:%d" % self.porta


class Manipulador(BaseHTTPRequestHandler):
    server_version = "Painel"
    sys_version = ""

    def log_message(self, fmt, *args):  # sem registro de acesso no terminal (pode ter nome de cliente na URL de busca)
        pass

    # ------------------------------------------------------------ respostas
    def _cabecalhos(self, status, tipo, tamanho, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(tamanho))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()

    def _json(self, status, obj, extra=None):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._cabecalhos(status, "application/json; charset=utf-8", len(corpo), extra)
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _erro(self, status, texto):
        self._json(status, {"ok": False, "erro": texto})

    # ------------------------------------------------------------ conferências
    def _host_ok(self):
        porta = self.server.porta
        return self.headers.get("Host", "") in ("127.0.0.1:%d" % porta, "localhost:%d" % porta)

    def _origem_ok(self):
        o = self.headers.get("Origin")
        if o is not None:
            return o in (self.server.origem, "http://localhost:%d" % self.server.porta)
        return self.headers.get("Sec-Fetch-Site", "") == "same-origin"

    def _token(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get("Cookie", ""))
        except Exception:
            return None
        m = c.get(COOKIE)
        return m.value if m else None

    def _corpo(self, limite=LIMITE_CORPO):
        n = int(self.headers.get("Content-Length") or 0)
        if n > limite:
            raise ValueError("grande")
        if n and not self.headers.get("Content-Type", "").startswith("application/json"):
            raise ValueError("tipo")
        dados = self.rfile.read(n) if n else b"{}"
        obj = json.loads(dados.decode("utf-8") or "{}")
        if not isinstance(obj, dict):
            raise ValueError("formato")
        return obj

    def _cookie(self, token, apagar=False):
        v = "%s=%s; Path=/; HttpOnly; SameSite=Strict" % (COOKIE, "" if apagar else token)
        return [("Set-Cookie", v + ("; Max-Age=0" if apagar else ""))]

    # ------------------------------------------------------------ métodos
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._erro(400, "Endereço não permitido.")
        url = urlsplit(self.path)
        if url.path in ESTATICOS:
            arq, tipo = ESTATICOS[url.path]
            caminho = os.path.join(RAIZ, arq)
            if not os.path.isfile(caminho):
                return self._erro(404, "Ainda não existe.")
            with open(caminho, "rb") as f:
                dados = f.read()
            self._cabecalhos(200, tipo, len(dados))
            if self.command != "HEAD":
                self.wfile.write(dados)
            return
        if not url.path.startswith("/api/"):
            return self._erro(404, "Não encontrado.")
        g = self.server.guarda
        csrf = g.sessao(self._token())
        if url.path == "/api/sessao":
            return self._json(200, {"senha_definida": g.senha_definida(), "logado": bool(csrf), "csrf": csrf or ""})
        if not csrf:
            return self._erro(401, "Entre com a sua senha.")
        consulta = dict(parse_qsl(url.query))
        status, obj = api.tratar(self.server.painel, "GET", url.path, consulta, None)
        self._json(status, obj)

    def do_POST(self):
        if not self._host_ok():
            return self._erro(400, "Endereço não permitido.")
        if not self._origem_ok():
            return self._erro(403, "Origem não permitida.")
        url = urlsplit(self.path)
        g = self.server.guarda
        grande = bool(ROTA_TRANSCRICAO.match(url.path))
        if grande:  # o corpo maior só é lido de quem já entrou e mandou o CSRF certo
            csrf = g.sessao(self._token())
            if not csrf:
                return self._erro(401, "Entre com a sua senha.")
            if not _iguais(self.headers.get("X-CSRF", ""), csrf) or not self.headers.get("X-CSRF"):
                return self._erro(403, "Pedido recusado. Recarregue a página.")
        try:
            corpo = self._corpo(LIMITE_TRANSCRICAO if grande else LIMITE_CORPO)
        except (ValueError, UnicodeDecodeError):
            return self._erro(400, "Pedido inválido.")
        if url.path == "/api/senha":
            try:
                g.definir_senha(corpo.get("senha"))
            except PermissionError as e:
                return self._erro(403, str(e))
            except ValueError as e:
                return self._erro(400, str(e))
            token, csrf = g.abrir_sessao()
            return self._json(200, {"ok": True, "csrf": csrf}, self._cookie(token))
        if url.path == "/api/entrar":
            if not g.conferir(corpo.get("senha")):
                return self._erro(401, "Senha não confere.")
            token, csrf = g.abrir_sessao()
            return self._json(200, {"ok": True, "csrf": csrf}, self._cookie(token))
        token = self._token()
        csrf = g.sessao(token)
        if not csrf:
            return self._erro(401, "Entre com a sua senha.")
        enviado = self.headers.get("X-CSRF", "")
        if not enviado or not _iguais(enviado, csrf):
            return self._erro(403, "Pedido recusado. Recarregue a página.")
        if url.path == "/api/sair":
            g.fechar(token)
            return self._json(200, {"ok": True}, self._cookie("", True))
        status, obj = api.tratar(self.server.painel, "POST", url.path, {}, corpo)
        self._json(status, obj)

    def do_PUT(self):
        self._erro(405, "Método não permitido.")

    do_DELETE = do_PATCH = do_OPTIONS = do_PUT


def _iguais(a, b):
    import hmac
    return hmac.compare_digest(str(a), str(b))
