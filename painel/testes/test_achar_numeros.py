"""10/12 15h (sobra da vendedora): Números do mês ficava escondido no menu do celular. Agora há um atalho no Início,
igual ao da Bem-estar, só no celular (no computador a lateral já mostra Números do mês)."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "web")


def ler(*p):
    return open(os.path.join(WEB, *p), encoding="utf-8").read()


class TestAcharNumeros(unittest.TestCase):
    def test_atalho_no_inicio(self):
        ini = ler("js", "02a-inicio.js")
        self.assertIn('k: "w-numeros"', ini)
        self.assertIn('href: "#/numeros"', ini)
        self.assertIn('"Números do mês"', ini)

    def test_so_no_celular(self):
        ini = ler("js", "02a-inicio.js")
        linha = [l for l in ini.splitlines() if 'k: "w-numeros"' in l][0]
        self.assertIn("w-bem", linha)   # usa a mesma regra que esconde o atalho no computador
        self.assertIn("@media (min-width:900px){ .w-dia .w-bem{display:none} }", ler("estilo.css"))

    def test_esta_no_app_montado(self):
        self.assertIn('k: "w-numeros"', ler("app.js"))


if __name__ == "__main__":
    unittest.main()
