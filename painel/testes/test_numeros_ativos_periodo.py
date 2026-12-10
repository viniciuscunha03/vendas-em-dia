"""Números do mês (10/12 15h, sobra da vendedora): "Clientes ativos" compara com o MESMO dia do mês anterior, como os
outros números (antes comparava com 30/11 enquanto os outros comparavam com 1 a 7 de novembro), e toda comparação
diz a palavra junto do número ("9 clientes", não só "9")."""
import unittest

from testes import apoio
from testes.test_numeros_periodo import painel_em


def numeros(p):
    _, r = apoio.chamar(p, "GET", "/api/numeros")
    return {n["nome"]: n for n in r["numeros"]}


def ativos_em(p, dia):
    reg = p.reg
    donos = set()
    for x in reg.todos("pedidos"):
        dono = reg.primeiro("pedido", x["id"], "contato")
        dias = (apoio_data(dia) - apoio_data(x["data"])).days
        if dono and 0 <= dias <= p.regras["dias_parado"]:
            donos.add(dono)
    return len(donos)


def apoio_data(d):
    from datetime import date
    return date(int(d[:4]), int(d[5:7]), int(d[8:10]))


class TestAtivosMesmoPeriodo(unittest.TestCase):
    def test_compara_com_o_mesmo_dia_do_mes_anterior(self):
        p = apoio.painel()   # relógio em 07/12/2026
        n = numeros(p)["Clientes ativos"]
        esperado = ativos_em(p, "2026-11-07")
        self.assertTrue(n["comparacao"].startswith("Em 7 de novembro: %d %s." % (esperado, "cliente" if esperado == 1 else "clientes")),
                        n["comparacao"])
        self.assertNotIn("30/11", n["comparacao"])

    def test_mes_anterior_mais_curto(self):
        n = numeros(painel_em((2027, 3, 31)))["Clientes ativos"]
        self.assertTrue(n["comparacao"].startswith("Em 28 de fevereiro: "), n["comparacao"])

    def test_toda_comparacao_de_quantidade_tem_a_palavra(self):
        for nome, n in numeros(apoio.painel()).items():
            if n["unidade"]:
                ultima = n["comparacao"].split(". ")[0].rstrip(".").split()[-1]  # a parte do mês passado, antes do "a mais"
                self.assertIn(ultima, (n["unidade"], n["unidade"][:-1]), nome)

    def test_diz_a_mais_ou_a_menos(self):
        # 10/12 16h (sobra da vendedora): "9 clientes" contra "13 clientes" sem ela fazer a conta de cabeça
        p = apoio.painel()
        n = numeros(p)["Clientes ativos"]
        antes = ativos_em(p, "2026-11-07")
        dif = n["valor"] - antes
        fim = "Igual." if dif == 0 else "%d a %s." % (abs(dif), "mais" if dif > 0 else "menos")
        self.assertTrue(n["comparacao"].endswith(" " + fim), n["comparacao"])
        for nome in ("Clientes ativos", "Contatos registrados"):
            self.assertRegex(numeros(p)[nome]["comparacao"], r"(\d+ a (mais|menos)|Igual)\.$")

    def test_tela_mostra_a_palavra_sempre(self):
        import os
        js = open(os.path.join(os.path.dirname(__file__), "..", "web", "js", "06-numeros-conexoes.js"), encoding="utf-8").read()
        corpo = js.split("function unidadeNum")[1].split("\n}")[0]
        self.assertNotIn("indexOf", corpo)   # não esconde mais a palavra quando o nome começa por ela


if __name__ == "__main__":
    unittest.main()
