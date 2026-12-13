"""Usuária de teste (13/12, sessão das 10h, duas vezes): marcar na caixa de Tarefas um retorno como "Mandar a tabela e
marcar uma visita" avisava "Respondeu: Ateliê Margarida", e ela não tinha respondido nada. O aviso diz "Feito: "."""
import os
import re
import unittest

from testes import apoio


class TestAvisoMarcarRetorno(unittest.TestCase):
    def test_caixa_de_marcar_nao_diz_respondeu(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "02-hoje.js"), encoding="utf-8") as f:
            corpo = f.read()
        caixa = re.search(r"function caixaMarca\(it, fixo\) \{(.*?)\n\}", corpo, re.S).group(1)
        self.assertNotIn('"Respondeu: "', caixa)
        self.assertIn('"Feito: "', caixa)


if __name__ == "__main__":
    unittest.main()
