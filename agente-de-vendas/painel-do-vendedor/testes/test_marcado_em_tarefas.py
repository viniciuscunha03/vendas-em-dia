"""Sobra do revisor (15/12): o histórico do cliente dizia "Marcado no Hoje", e a aba se chama Tarefas. Servidor e
demonstração iguais. Só dados fictícios."""
import shutil
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

# Casa Pimenta (cliente 4) está em Retornos atrasados
PASSOS = [["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Feito"}], ["GET", "/api/clientes/4"]]


class TestMarcadoEmTarefas(unittest.TestCase):
    def conferir(self, r):
        corpos = [a["corpo"] for a in r[1]["linha"] if a["titulo"] == "Respondeu"]
        self.assertEqual(len(corpos), 1, corpos)
        self.assertTrue(corpos[0].startswith("Marcado em Tarefas: "), corpos)

    def test_servidor(self):
        self.conferir(py_passos(PASSOS))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao(self):
        self.conferir(js_passos(PASSOS))


if __name__ == "__main__":
    unittest.main()
