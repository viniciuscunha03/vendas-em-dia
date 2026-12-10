"""Números do mês: "Compraram no mês" compara com o MESMO período do mês anterior (do dia 1 até o mesmo dia),
e o texto diz qual período. Antes de 10/12 comparava 7 dias de dezembro com novembro inteiro ("Novembro inteiro: 7")."""
import unittest
from datetime import datetime

from testes import apoio
from servidor.montar import montar


def painel_em(dia):
    c = apoio.config()
    c.setdefault("pasta_reunioes", apoio.pasta_temporaria())
    c.setdefault("atraso_analise", 0)
    return montar(config=c, caminho_db=":memory:", relogio=lambda: datetime(*dia, 10, 40))


def compraram(p):
    _, nums = apoio.chamar(p, "GET", "/api/numeros")
    return [n for n in nums["numeros"] if n["nome"] == "Compraram no mês"][0]


class TestCompraramMesmoPeriodo(unittest.TestCase):
    def test_dia_ficticio_compara_1_a_7_de_novembro(self):
        p = apoio.painel()   # relógio em 07/12/2026
        n = compraram(p)
        self.assertNotIn("inteiro", n["comparacao"])
        self.assertTrue(n["comparacao"].startswith("1 a 7 de novembro: "), n["comparacao"])
        # o número é o de clientes diferentes com pedido de 01/11 a 07/11, contado aqui à parte
        reg = p.reg
        donos = {reg.primeiro("pedido", x["id"], "contato") for x in reg.todos("pedidos")
                 if "2026-11-01" <= x["data"] <= "2026-11-07"}
        donos.discard(None)
        inteiro = {reg.primeiro("pedido", x["id"], "contato") for x in reg.todos("pedidos")
                   if "2026-11-01" <= x["data"] <= "2026-11-30"}
        inteiro.discard(None)
        self.assertNotEqual(len(donos), len(inteiro))   # o dado fictício distingue as duas contas
        # 10/12 17h (vendedora): também diz Igual, a mais ou a menos, como Clientes ativos e Contatos
        d = n["valor"] - len(donos)
        dif = " Igual." if d == 0 else " %d a %s." % (abs(d), "mais" if d > 0 else "menos")
        self.assertEqual(n["comparacao"], "1 a 7 de novembro: %d %s.%s" % (len(donos), "cliente" if len(donos) == 1 else "clientes", dif))

    def test_mes_anterior_mais_curto_para_no_ultimo_dia(self):
        n = compraram(painel_em((2027, 3, 31)))
        self.assertTrue(n["comparacao"].startswith("1 a 28 de fevereiro: "), n["comparacao"])

    def test_dia_1_compara_so_o_dia_1(self):
        n = compraram(painel_em((2027, 1, 1)))
        self.assertTrue(n["comparacao"].startswith("1 de dezembro: "), n["comparacao"])

    def test_sem_travessao(self):
        n = compraram(apoio.painel())
        self.assertNotIn("—", n["comparacao"])
        self.assertNotIn("–", n["comparacao"])


if __name__ == "__main__":
    unittest.main()
