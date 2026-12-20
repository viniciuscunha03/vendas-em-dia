"""Números do mês: "Vendido no mês" mostra o valor vendido em reais de 01 até hoje, comparado com o MESMO
período do mês anterior (pedido da vendedora, 10/12 12h: "ainda não me diz se estou vendendo mais").
Antes de 10/12 14h o valor em reais não aparecia na tela e a conta escondida usava o mês anterior inteiro."""
import unittest
from datetime import datetime

from testes import apoio
from servidor import util as u
from servidor.montar import montar


def painel_em(dia):
    c = apoio.config()
    c.setdefault("pasta_reunioes", apoio.pasta_temporaria())
    c.setdefault("atraso_analise", 0)
    return montar(config=c, caminho_db=":memory:", relogio=lambda: datetime(*dia, 10, 40))


def numeros(p):
    return apoio.chamar(p, "GET", "/api/numeros")[1]


def vendido(p):
    return [n for n in numeros(p)["numeros"] if n["nome"] == "Vendido no mês"][0]


def soma(p, a, b):
    return sum(x["valor"] for x in p.reg.todos("pedidos") if a <= x["data"] <= b)


class TestVendidoNoMes(unittest.TestCase):
    def test_vem_primeiro_com_valor_em_reais(self):
        p = apoio.painel()   # relógio em 07/12/2026
        r = numeros(p)
        self.assertEqual(r["numeros"][0]["nome"], "Vendido no mês")
        n = r["numeros"][0]
        self.assertEqual(n["valor"], u.dinheiro(soma(p, "2026-12-01", "2026-12-07")))
        self.assertTrue(n["valor"].startswith("R$ "))

    def test_compara_com_1_a_7_de_novembro_e_nao_com_novembro_inteiro(self):
        p = apoio.painel()
        n = vendido(p)
        mesmo = soma(p, "2026-11-01", "2026-11-07")
        inteiro = soma(p, "2026-11-01", "2026-11-30")
        self.assertNotEqual(round(mesmo, 2), round(inteiro, 2))   # o dado fictício distingue as duas contas
        self.assertTrue(n["comparacao"].startswith("1 a 7 de novembro: %s. " % u.dinheiro(mesmo)))
        self.assertEqual(numeros(p)["vendido_ant_rotulo"], u.dinheiro(mesmo))

    def test_mes_anterior_mais_curto_para_no_ultimo_dia(self):
        n = vendido(painel_em((2027, 3, 31)))
        self.assertTrue(n["comparacao"].startswith("1 a 28 de fevereiro: R$ "), n["comparacao"])

    def test_diz_como_se_conta_sem_travessao(self):
        n = vendido(apoio.painel())
        self.assertIn("pedidos de 01/12 até hoje", n["definicao"])
        for t in (n["comparacao"], n["definicao"], n["nome"]):
            self.assertNotIn("—", t)
            self.assertNotIn("–", t)


if __name__ == "__main__":
    unittest.main()


class TestDiferencaVendido(unittest.TestCase):
    """10/12 14h (sobra da vendedora): a Bia teve que calcular sozinha que estava R$ 131,04 abaixo."""
    def test_diz_diferenca_em_reais_e_se_esta_abaixo(self):
        p = apoio.painel()
        agora = soma(p, "2026-12-01", "2026-12-07")
        antes = soma(p, "2026-11-01", "2026-11-07")
        dif = round(agora - antes, 2)
        self.assertLess(dif, 0)
        self.assertTrue(vendido(p)["comparacao"].endswith("%s a menos." % u.dinheiro(abs(dif))))

    def test_demo_tem_a_mesma_frase(self):
        import os
        js = open(os.path.join(os.path.dirname(__file__), "..", "web", "demo", "backend-demo.js"), encoding="utf-8").read()
        self.assertIn('"a mais" : "a menos"', js)
        self.assertIn("difVendido(vend, vendAnt)", js)


class TestCorConexoes(unittest.TestCase):
    """10/12 14h (sobra do revisor): "Desligada" e "Ainda não respondeu" apareciam iguais a "Funcionando"."""
    def test_problema_tem_estilo_diferente_de_funcionando(self):
        import os, re
        css = open(os.path.join(os.path.dirname(__file__), "..", "web", "estilo.css"), encoding="utf-8").read()
        ok = re.search(r"\.cnx-funciona\.ok\{([^}]*)\}", css)
        ruim = re.search(r"\.cnx-funciona:not\(\.ok\)\{([^}]*)\}", css)
        self.assertTrue(ok and ruim)
        self.assertIn("var(--feito)", ok.group(1))
        self.assertIn("var(--aviso)", ruim.group(1))
        self.assertIn("var(--aviso-fundo)", ruim.group(1))
