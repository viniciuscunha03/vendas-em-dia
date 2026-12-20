"""Senha, sessão, CSRF, cabeçalhos de segurança e servidor só em 127.0.0.1."""
import unittest

from testes import apoio  # noqa: F401
from servidor.http_local import Servidor, CSP
from servidor.registro import Registro
from servidor.seguranca import Guarda, DURACAO_PARADO, ITERACOES


class TestSenha(unittest.TestCase):
    def test_guarda_so_hash_com_sal_e_pbkdf2(self):
        reg = Registro()
        g = Guarda(reg, iteracoes=1000)
        self.assertFalse(g.senha_definida())
        g.definir_senha("senha-forte-1")
        linha = dict(reg.db.execute("SELECT * FROM usuario").fetchone())
        self.assertNotIn("senha-forte-1", str(linha))
        self.assertEqual(len(linha["sal"]), 32)
        self.assertEqual(len(linha["hash"]), 64)
        self.assertTrue(g.conferir("senha-forte-1"))
        self.assertFalse(g.conferir("outra-senha"))

    def test_iteracoes_padrao_altas(self):
        self.assertGreaterEqual(ITERACOES, 600000)

    def test_sal_diferente_a_cada_senha(self):
        a, b = Registro(), Registro()
        Guarda(a, iteracoes=1000).definir_senha("mesma-senha")
        Guarda(b, iteracoes=1000).definir_senha("mesma-senha")
        ha = a.db.execute("SELECT hash, sal FROM usuario").fetchone()
        hb = b.db.execute("SELECT hash, sal FROM usuario").fetchone()
        self.assertNotEqual(tuple(ha), tuple(hb))

    def test_senha_curta_e_redefinir(self):
        g = Guarda(Registro(), iteracoes=1000)
        with self.assertRaises(ValueError):
            g.definir_senha("curta")
        g.definir_senha("senha-forte-1")
        with self.assertRaises(PermissionError):
            g.definir_senha("outra-senha-2")

    def test_freio_contra_tentativas(self):
        g = Guarda(Registro(), iteracoes=1000)
        g.definir_senha("senha-forte-1")
        for _ in range(5):
            g.conferir("errada")
        self.assertFalse(g.conferir("senha-forte-1"))

    def test_sessao_expira_parada(self):
        t = [1000.0]
        g = Guarda(Registro(), iteracoes=1000, relogio=lambda: t[0])
        g.definir_senha("senha-forte-1")
        token, csrf = g.abrir_sessao()
        self.assertEqual(g.sessao(token), csrf)
        t[0] += DURACAO_PARADO + 1
        self.assertIsNone(g.sessao(token))
        self.assertIsNone(g.sessao("token-inventado"))

    def test_sessao_tem_limite_total(self):
        t = [0.0]
        g = Guarda(Registro(), iteracoes=1000, relogio=lambda: t[0])
        g.definir_senha("senha-forte-1")
        token, _ = g.abrir_sessao()
        for _ in range(20):  # usa sempre, mas passa de 8 horas
            t[0] += 25 * 60
            g.sessao(token)
        self.assertIsNone(g.sessao(token))


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = apoio.servidor()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def entrar(self):
        h = {"Origin": self.s.origem}
        r = apoio.http(self.s, "GET", "/api/sessao")
        if not r.json()["senha_definida"]:
            r = apoio.http(self.s, "POST", "/api/senha", {"senha": "senha-de-teste"}, h)
        else:
            r = apoio.http(self.s, "POST", "/api/entrar", {"senha": "senha-de-teste"}, h)
        self.assertEqual(r.status, 200)
        cookie = r.cabecalhos["Set-Cookie"].split(";")[0]
        return cookie, r.json()["csrf"]

    def test_so_127_0_0_1(self):
        self.assertEqual(self.s.server_address[0], "127.0.0.1")
        with self.assertRaises(ValueError):
            Servidor(None, None, host="0.0.0.0", porta=0)
        with self.assertRaises(ValueError):
            Servidor(None, None, host="", porta=0)

    def test_host_estranho_recusado(self):
        r = apoio.http(self.s, "GET", "/api/sessao", cabecalhos={"Host": "malicioso.example:%d" % self.s.porta})
        self.assertEqual(r.status, 400)

    def test_api_sem_sessao_recusa(self):
        self.assertEqual(apoio.http(self.s, "GET", "/api/hoje").status, 401)
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", {}, {"Origin": self.s.origem}).status, 401)

    def test_cookie_seguro(self):
        h = {"Origin": self.s.origem}
        apoio.http(self.s, "POST", "/api/senha", {"senha": "senha-de-teste"}, h)
        r = apoio.http(self.s, "POST", "/api/entrar", {"senha": "senha-de-teste"}, h)
        c = r.cabecalhos["Set-Cookie"]
        self.assertIn("HttpOnly", c)
        self.assertIn("SameSite=Strict", c)
        self.assertEqual(apoio.http(self.s, "POST", "/api/entrar", {"senha": "errada-errada"}, h).status, 401)

    def test_csrf(self):
        cookie, csrf = self.entrar()
        ok = {"Origin": self.s.origem, "X-CSRF": csrf}
        corpo = {"estados": {}, "rotulo": "teste"}
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", corpo, {"Origin": self.s.origem}, cookie).status, 403)
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", corpo, {"Origin": self.s.origem, "X-CSRF": "inventado"}, cookie).status, 403)
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", corpo, {"Origin": "http://malicioso.example", "X-CSRF": csrf}, cookie).status, 403)
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", corpo, {"X-CSRF": csrf}, cookie).status, 403)  # sem Origin
        self.assertEqual(apoio.http(self.s, "POST", "/api/hoje", corpo, ok, cookie).status, 200)
        self.assertEqual(apoio.http(self.s, "GET", "/api/hoje", cookie=cookie).status, 200)

    def test_corpo_que_nao_e_json(self):
        cookie, csrf = self.entrar()
        r = apoio.http(self.s, "POST", "/api/desfazer", None, {"Origin": self.s.origem, "X-CSRF": csrf, "Content-Type": "text/plain", "Content-Length": "0"}, cookie)
        self.assertIn(r.status, (200, 400))

    def test_cabecalhos_de_seguranca(self):
        for caminho in ("/", "/web/app.js", "/web/estilo.css", "/api/sessao"):
            r = apoio.http(self.s, "GET", caminho)
            self.assertEqual(r.status, 200, caminho)
            self.assertEqual(r.cabecalhos["Content-Security-Policy"], CSP)
            self.assertEqual(r.cabecalhos["X-Content-Type-Options"], "nosniff")
            self.assertEqual(r.cabecalhos["X-Frame-Options"], "DENY")
            self.assertEqual(r.cabecalhos["Referrer-Policy"], "no-referrer")
            self.assertEqual(r.cabecalhos["Cache-Control"], "no-store")
        self.assertIn("connect-src 'self'", CSP)
        self.assertIn("default-src 'none'", CSP)
        self.assertNotIn("unsafe", CSP)

    def test_arquivo_fora_da_lista_nao_e_servido(self):
        for caminho in ("/dados/painel.db", "/privado/LEIA-ME.md", "/../app.py", "/web/js/01-base.js", "/config/conectores.json"):
            self.assertEqual(apoio.http(self.s, "GET", caminho).status, 404, caminho)

    def test_metodos_nao_permitidos(self):
        self.assertEqual(apoio.http(self.s, "PUT", "/api/hoje", {}).status, 405)
        self.assertEqual(apoio.http(self.s, "DELETE", "/api/hoje").status, 405)


class TestPedidosAoMesmoTempo(unittest.TestCase):
    def test_sessao_conferida_enquanto_outro_pedido_grava(self):
        """15/12: a tela faz dois pedidos juntos e um caía, porque a sessão era lida sem a trava do banco."""
        from concurrent.futures import ThreadPoolExecutor
        g = Guarda(apoio.painel().reg, iteracoes=1000)
        token, csrf = g.abrir_sessao()
        with ThreadPoolExecutor(12) as fila:
            lidas = list(fila.map(lambda _: g.sessao(token), range(4000)))
        self.assertEqual(set(lidas), {csrf})


if __name__ == "__main__":
    unittest.main()
