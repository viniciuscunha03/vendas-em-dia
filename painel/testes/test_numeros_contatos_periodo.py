"""Números do mês: "Contatos registrados" compara com o MESMO período do mês anterior (do dia 1 até o mesmo dia),
como "Compraram no mês". Antes de 10/12 comparava 7 dias de dezembro com novembro inteiro ("Novembro inteiro: 9")."""
import unittest

from testes import apoio
from testes.test_numeros_periodo import painel_em


def contatos_reg(p):
    _, nums = apoio.chamar(p, "GET", "/api/numeros")
    return [n for n in nums["numeros"] if n["nome"] == "Contatos registrados"][0]


def contar(reg, a, b):
    return sum(1 for x in reg.todos("atividades", "tipo IN ('ligacao','whatsapp','email','reuniao','anotacao') AND feito=1")
               if a <= x["quando"][:10] <= b and x["titulo"][:6] != "Etapa:" and x["origem"] != "bling")


class TestContatosMesmoPeriodo(unittest.TestCase):
    def test_dia_ficticio_compara_1_a_7_de_novembro(self):
        p = apoio.painel()   # relógio em 07/12/2026
        n = contatos_reg(p)
        self.assertNotIn("inteiro", n["comparacao"])
        periodo = contar(p.reg, "2026-11-01", "2026-11-07")
        inteiro = contar(p.reg, "2026-11-01", "2026-11-30")
        self.assertNotEqual(periodo, inteiro)   # o dado fictício distingue as duas contas
        dif = n["valor"] - periodo
        self.assertEqual(n["comparacao"], "1 a 7 de novembro: %d %s. %s" % (periodo, "contato" if periodo == 1 else "contatos",
                                                                            "Igual." if not dif else "%d a %s." % (abs(dif), "mais" if dif > 0 else "menos")))

    def test_mes_anterior_mais_curto_para_no_ultimo_dia(self):
        n = contatos_reg(painel_em((2027, 3, 31)))
        self.assertTrue(n["comparacao"].startswith("1 a 28 de fevereiro: "), n["comparacao"])

    def test_dia_1_compara_so_o_dia_1(self):
        n = contatos_reg(painel_em((2027, 1, 1)))
        self.assertTrue(n["comparacao"].startswith("1 de dezembro: "), n["comparacao"])


if __name__ == "__main__":
    unittest.main()
