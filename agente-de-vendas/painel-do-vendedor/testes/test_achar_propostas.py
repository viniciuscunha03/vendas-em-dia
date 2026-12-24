"""24/12 (sobra da usuária de teste, 23/12 às 06h58): no celular, Propostas ficava escondida no menu Mais.
A barra de baixo segue com 7 abas (decisão do Vini em 18/12); no Início ganha um atalho, como Bem-estar e Números,
só no celular (no computador a lateral já mostra Propostas)."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "web")


def ler(*p):
    return open(os.path.join(WEB, *p), encoding="utf-8").read()


class TestAcharPropostas(unittest.TestCase):
    def test_atalho_no_inicio(self):
        ini = ler("js", "02a-inicio.js")
        self.assertIn('k: "w-propostas"', ini)
        self.assertIn('href: "#/propostas"', ini)
        self.assertIn('"Propostas"', ini)

    def test_so_no_celular(self):
        ini = ler("js", "02a-inicio.js")
        linha = [l for l in ini.splitlines() if 'k: "w-propostas"' in l][0]
        self.assertIn("w-bem", linha)   # a mesma regra que esconde os atalhos no computador
        self.assertIn("@media (min-width:900px){ .w-dia .w-bem{display:none} }", ler("estilo.css"))

    def test_barra_de_baixo_segue_com_7_abas(self):
        base = ler("js", "01-base.js")
        nav = base.split("var NAV = [", 1)[1].split("];", 1)[0]
        self.assertEqual(nav.count("{ r:"), 7)
        self.assertNotIn('"propostas"', nav)

    def test_esta_no_app_montado(self):
        self.assertIn('k: "w-propostas"', ler("app.js"))


if __name__ == "__main__":
    unittest.main()
