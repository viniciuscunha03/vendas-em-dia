"""Tarefa 12, etapa 6: bloco "Antes de ligar" no topo da ficha (último pedido com itens e giro ao lado).

Confere que o app.js gerado e a demonstração têm o bloco, que o servidor devolve os dados da Marta que ele mostra e,
se o Chromium estiver disponível, que a ficha da Marta em 390 px mostra o bloco antes das ações, sem rolar para o lado.
"""
import os
import unittest

from testes import apoio

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ler(*caminho):
    with open(os.path.join(RAIZ, *caminho), encoding="utf-8") as f:
        return f.read()


class TestAntesDeLigarNoCodigo(unittest.TestCase):
    def test_app_js_e_demo_tem_o_bloco(self):
        for texto in (ler("web", "app.js"), ler("demo", "painel-demo.html")):
            self.assertIn("function blocoAntesDeLigar", texto)
            self.assertIn('"Antes de ligar"', texto)
            self.assertIn("blocoAntesDeLigar(f), proximo", texto)

    def test_sem_travessao(self):
        js = ler("web", "js", "04-clientes.js")
        self.assertNotIn("\u2014", js)
        self.assertNotIn("\u2013", js)


class TestDadosDaMarta(unittest.TestCase):
    def test_ultimo_pedido_tem_itens_e_giro_para_cada_um(self):
        p = apoio.painel()
        st, f = apoio.chamar(p, "GET", "/api/clientes/1")
        self.assertEqual(st, 200)
        giros = {g["produto"]: g for g in f["pedidos"]["giro"]}
        itens = f["pedidos"]["ultimo"]["itens"]
        self.assertEqual(len(itens), 3)
        for i in itens:
            self.assertIn(i["produto"], giros)
            self.assertIsNotNone(giros[i["produto"]]["por_mes"])
        self.assertEqual(giros["Caixa para presente"]["por_mes"], 100)
        self.assertEqual(f["pedidos"]["lista"][0]["data_rotulo"], f["pedidos"]["ultimo"]["data_rotulo"])


class TestNavegador390(unittest.TestCase):
    def test_ficha_da_marta_em_390(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("sem playwright")
        demo = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                pg = nav.new_page(viewport={"width": 390, "height": 844})
                erros = []
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.goto(demo + "#/clientes/1")
                bloco = pg.locator("[data-k=f-antes]")
                bloco.wait_for(state="visible", timeout=8000)
                texto = bloco.inner_text()
                self.assertIn("Antes de ligar", texto)
                self.assertIn("Caixa para presente", texto)
                self.assertIn("100 por mês", texto)
                self.assertNotIn("contou", texto)  # o que a pessoa contou espera a tarefa 8
                # o bloco vem antes do botão principal, e o botão continua na primeira tela
                caixa_b = bloco.bounding_box()
                caixa_r = pg.locator("[data-k=f-registrar]").bounding_box()
                self.assertLess(caixa_b["y"], caixa_r["y"])
                self.assertLess(caixa_r["y"] + caixa_r["height"], 844)
                self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), 390)
                saida = os.environ.get("CAPTURA_ANTES")
                if saida:
                    pg.screenshot(path=saida, full_page=False)
                self.assertEqual(erros, [])
                nav.close()
        except Exception as e:  # sem Chromium instalado
            if "Executable doesn't exist" in str(e) or "playwright install" in str(e):
                self.skipTest("sem Chromium")
            raise


JS_BLOCO = """(f) => { const b = blocoAntesDeLigar(f); return b ? {texto: b.innerText || b.textContent,
  tabela: !!b.querySelector('table'), linhas: b.querySelectorAll('tbody tr').length} : null; }"""


class TestAjustesDoBloco(unittest.TestCase):
    """Ajustes do revisor e da vendedora: 1,5 vez não avisa, pedido antigo sem quantidade não mostra tabela,
    item nulo não quebra, palavras da Bia e quando deve precisar de novo."""

    def rodar(self, fichas):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("sem playwright")
        demo = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                pg = nav.new_page(viewport={"width": 390, "height": 844})
                pg.goto(demo + "#/hoje")
                pg.wait_for_function("typeof blocoAntesDeLigar === 'function'", timeout=8000)
                saida = [pg.evaluate(JS_BLOCO, f) for f in fichas]
                nav.close()
                return saida
        except Exception as e:
            if "Executable doesn't exist" in str(e) or "playwright install" in str(e):
                self.skipTest("sem Chromium")
            raise

    @staticmethod
    def ficha(itens, giro, dias=10):
        return {"pedidos": {"ultimo": {"data": "2026-11-28", "data_rotulo": "28/11/2026", "dias": dias, "itens": itens},
                            "giro": giro, "lista": [{"situacao": "Atendido"}]}}

    def test_ajustes(self):
        g = [{"produto": "Caixa", "por_mes": 100}]
        um_e_meio, cinco, antigo, nulo, passou = self.rodar([
            self.ficha([{"produto": "Caixa", "quantidade": 150}], g),
            self.ficha([{"produto": "Caixa", "quantidade": 500}], g),
            self.ficha([{"produto": "Caixa"}, {"produto": "Fita", "quantidade": 0}], g),
            self.ficha([None, {"produto": "Caixa", "quantidade": 100}], [None] + g),
            self.ficha([{"produto": "Caixa", "quantidade": 100}], g, dias=40),
        ])
        # (1) 1,5 vez a média não avisa
        self.assertNotIn("vezes", um_e_meio["texto"])
        self.assertNotIn("acima", um_e_meio["texto"])
        # (4) palavras da Bia, sem "gira"
        self.assertIn("Costuma pedir", um_e_meio["texto"])
        self.assertNotIn("Gira", um_e_meio["texto"])
        self.assertNotIn("giro", um_e_meio["texto"])
        # (5) acima de 2 vezes: aviso neutro que diz o que fazer
        self.assertIn("Bem acima do normal (5 vezes). Vale perguntar se é para estoque ou para uma ocasião.", cinco["texto"])
        # (6) 500 / 100 por mês = 152 dias depois de 28/11/2026, conta feita em Python
        import datetime
        esperado = (datetime.date(2026, 11, 28) + datetime.timedelta(days=round(5 * 30.4375))).strftime("%d/%m")
        self.assertIn("Deve precisar de novo por volta de " + esperado + ".", cinco["texto"])
        # (2) pedido antigo sem quantidade: sem tabela (e, sem mais nada, o bloco some)
        self.assertIsNone(antigo)
        # (3) item nulo é ignorado
        self.assertTrue(nulo["tabela"])
        self.assertEqual(nulo["linhas"], 1)
        self.assertNotIn("acima", nulo["texto"])
        # média já passou: diz que já deve estar precisando
        self.assertIn("já deve estar precisando de novo", passou["texto"])

    def test_pedido_antigo_com_combinado_mostra_so_o_combinado(self):
        f = self.ficha([{"produto": "Caixa", "quantidade": None}], [])
        f["ultimo_combinado"] = {"texto": "Mandar catálogo", "quando_rotulo": "ontem"}
        (r,) = self.rodar([f])
        self.assertFalse(r["tabela"])
        self.assertIn("Mandar catálogo", r["texto"])
        self.assertNotIn("Último pedido", r["texto"])


if __name__ == "__main__":
    unittest.main()
