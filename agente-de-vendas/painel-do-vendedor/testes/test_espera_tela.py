"""Tarefa 10, tela: a linha do "Precisa de resposta" mostra a espera escrita e as mensagens seguidas (texto, não só cor)."""
import os
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class TestEsperaNaTela(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(RAIZ, "web", "js", "03-caixa-agenda.js"), encoding="utf-8") as f:
            self.js = f.read()
        with open(os.path.join(RAIZ, "web", "app.js"), encoding="utf-8") as f:
            self.app = f.read()

    def test_usa_o_rotulo_da_espera(self):
        self.assertIn("c.espera_real.rotulo", self.js)  # tarefa 14: a tela mostra o tempo de relógio
        self.assertIn("chipsConversa(c)", self.js)

    def test_mensagens_seguidas_so_a_partir_de_duas(self):
        self.assertIn('c.seguidas >= 2 ? c.seguidas + " mensagens seguidas"', self.js)

    def test_app_montado_tem_a_mudanca(self):
        self.assertIn("function chipsConversa", self.app)

    def test_nao_fala_de_chefe(self):
        trecho = self.js[self.js.index("function chipsConversa"):]
        trecho = trecho[:trecho.index("\n}\n")]
        for palavra in ("dono", "chefe", "gestor"):
            self.assertNotIn(palavra, trecho.lower())


if __name__ == "__main__":
    unittest.main()
