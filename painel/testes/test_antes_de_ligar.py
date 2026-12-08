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
                # o bloco vem antes do botão principal, e o botão continua inteiro na primeira tela, acima da
                # barra de baixo (que é fixa e cobre o fim da tela; comparar com 844 deixava passar o botão escondido)
                self.assertIn("Último combinado", texto)
                self.assertIn("Problema aberto", texto)
                caixa_b = bloco.bounding_box()
                caixa_r = pg.locator("[data-k=f-registrar]").bounding_box()
                barra = pg.locator("#abas").bounding_box()
                self.assertIsNotNone(barra)
                self.assertLess(caixa_b["y"], caixa_r["y"])
                self.assertGreaterEqual(caixa_r["height"], 44)
                self.assertLessEqual(caixa_r["y"] + caixa_r["height"], barra["y"])
                self.assertEqual(pg.evaluate("scrollY"), 0)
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
        um_e_meio, cinco, antigo, nulo, passou, cinco_velho = self.rodar([
            self.ficha([{"produto": "Caixa", "quantidade": 150}], g),
            self.ficha([{"produto": "Caixa", "quantidade": 500}], g),
            self.ficha([{"produto": "Caixa"}, {"produto": "Fita", "quantidade": 0}], g),
            self.ficha([None, {"produto": "Caixa", "quantidade": 100}], [None] + g),
            self.ficha([{"produto": "Caixa", "quantidade": 100}], g, dias=40),
            self.ficha([{"produto": "Caixa", "quantidade": 500}], g, dias=40),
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
        # (6) etapa 13: 500 com média de 100 daria 152 dias, longe demais; vira lembrete de 30 dias depois do pedido
        import datetime
        longe = (datetime.date(2026, 11, 28) + datetime.timedelta(days=round(5 * 30.4375))).strftime("%d/%m")
        trinta = (datetime.date(2026, 11, 28) + datetime.timedelta(days=30)).strftime("%d/%m")
        self.assertNotIn(longe, cinco["texto"])
        self.assertNotIn("Deve precisar", cinco["texto"])
        self.assertIn("Vale confirmar como está o estoque por volta de " + trinta + " (30 dias depois do pedido).", cinco["texto"])
        self.assertIn("Já passou de 30 dias: vale confirmar como está o estoque.", cinco_velho["texto"])
        # (2) pedido antigo sem quantidade: sem tabela (e, sem mais nada, o bloco some)
        self.assertIsNone(antigo)
        # (3) item nulo é ignorado
        self.assertTrue(nulo["tabela"])
        self.assertEqual(nulo["linhas"], 1)
        self.assertNotIn("acima", nulo["texto"])
        # média já passou: diz que já deve estar precisando
        self.assertIn("já deve estar precisando de novo", passou["texto"])

    def test_pedido_normal_continua_com_a_data(self):
        import datetime
        g = [{"produto": "Caixa", "quantidade": 0, "por_mes": 100}]
        (r,) = self.rodar([self.ficha([{"produto": "Caixa", "quantidade": 150}], g)])
        esperado = (datetime.date(2026, 11, 28) + datetime.timedelta(days=round(1.5 * 30.4375))).strftime("%d/%m")
        self.assertIn("Deve precisar de novo por volta de " + esperado + ".", r["texto"])

    def test_pedido_antigo_com_combinado_mostra_so_o_combinado(self):
        f = self.ficha([{"produto": "Caixa", "quantidade": None}], [])
        f["ultimo_combinado"] = {"texto": "Mandar catálogo", "quando_rotulo": "ontem"}
        (r,) = self.rodar([f])
        self.assertFalse(r["tabela"])
        self.assertIn("Mandar catálogo", r["texto"])
        self.assertNotIn("Último pedido", r["texto"])


class TestEtapas12e13NoNavegador(unittest.TestCase):
    """Etapas 12 e 13 em 390 e 1280 px: combinado da Marta, Resolvido com Desfazer e dica fora do Próximo passo."""

    def test_390_e_1280(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("sem playwright")
        demo = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
        try:
            with sync_playwright() as pw:
                nav = pw.chromium.launch()
                for largura, altura in ((390, 844), (1280, 800)):
                    with self.subTest(largura=largura):
                        self.conferir(nav, demo, largura, altura)
                nav.close()
        except Exception as e:
            if "Executable doesn't exist" in str(e) or "playwright install" in str(e):
                self.skipTest("sem Chromium")
            raise

    def conferir(self, nav, demo, largura, altura):
        pg = nav.new_page(viewport={"width": largura, "height": altura})
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        # começa no Hoje: a dica aparece
        pg.goto(demo + "#/hoje")
        pg.locator("#dica").wait_for(state="visible", timeout=8000)
        # abre a ficha da Marta: a dica sai da frente e o Próximo passo fica livre
        pg.evaluate("location.hash = '#/clientes/1'")
        bloco = pg.locator("[data-k=f-antes]")
        bloco.wait_for(state="visible", timeout=8000)
        pg.wait_for_timeout(500)
        self.assertFalse(pg.locator("#dica").is_visible())
        prox = pg.locator("section.proximo-f").bounding_box()
        self.assertIsNotNone(prox)
        # etapa 13a: o combinado do cenário dela aparece
        texto = bloco.inner_text()
        self.assertIn("Último combinado", texto)
        self.assertIn("Verificar a entrega atrasada e dar retorno", texto)
        self.assertIn("Último combinado: você deve, sem prazo", texto)
        # etapa 13b: pedido muito acima do normal não mostra data longe
        self.assertNotIn("Deve precisar de novo", texto) if "Bem acima do normal" in texto else None
        # etapa 7: Registrar contato inteiro na primeira tela, acima da barra de baixo quando ela aparece (celular)
        reg = pg.locator("[data-k=f-registrar]").bounding_box()
        barra = pg.locator("#abas")
        limite = barra.bounding_box()["y"] if barra.is_visible() else altura
        self.assertLessEqual(reg["y"] + reg["height"], limite)
        # etapa 12: Resolvido com Desfazer, um toque cada
        bt = pg.locator("[data-k=f-resolvido]")
        caixa = bt.bounding_box()
        self.assertGreaterEqual(caixa["height"], 44)
        self.assertLessEqual(caixa["x"] + caixa["width"], largura)
        bt.click()
        pg.locator("#torrada [data-k=desfazer]").wait_for(state="visible", timeout=5000)
        self.assertIn("Problema resolvido", pg.locator("#torrada").inner_text())
        pg.wait_for_function("!document.querySelector('[data-k=f-resolvido]')", timeout=5000)
        self.assertNotIn("Problema aberto", bloco.inner_text())
        pg.locator("#torrada [data-k=desfazer]").click()
        pg.locator("[data-k=f-resolvido]").wait_for(state="visible", timeout=5000)
        self.assertIn("Problema aberto", pg.locator("[data-k=f-antes]").inner_text())
        self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), largura)
        # volta ao Hoje: a dica guardada reaparece, sem ter sido contada como vista
        pg.evaluate("location.hash = '#/hoje'")
        pg.locator("#dica").wait_for(state="visible", timeout=8000)
        self.assertIn("Dica 1 de 3", pg.locator("#dica").inner_text())
        saida = os.environ.get("CAPTURA_ANTES")
        if saida:
            pg.evaluate("location.hash = '#/clientes/1'")
            pg.locator("[data-k=f-antes]").wait_for(state="visible", timeout=8000)
            pg.screenshot(path=saida.replace(".png", "-%d.png" % largura), full_page=False)
        self.assertEqual(erros, [])
        pg.close()


if __name__ == "__main__":
    unittest.main()
