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


if __name__ == "__main__":
    unittest.main()
