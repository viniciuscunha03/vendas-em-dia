"""Sessão das 04h de 12/12 (usuária de teste, 06h13: "procurei um Ligar em Tarefas e só achei Copiar número"): o
telefone do cliente do cartão Agora tem Ligar junto do Copiar, no celular e no computador; quem pediu para não ser
chamado fica sem os dois, como na ficha (regra de segurança: nenhuma ação de contato para quem pediu)."""
import os
import unittest

from testes import apoio


def funcao(js, nome):
    i = js.index("function " + nome + "(")
    return js[i:js.index("\n}\n", i)]


class TestLigarNoAgora(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "02-hoje.js"), encoding="utf-8") as f:
            self.js = f.read()

    def test_ligar_e_copiar_so_para_quem_pode(self):
        for nome in ("linhaTelefone", "fichaCurta"):
            corpo = funcao(self.js, nome)
            self.assertIn('link("Ligar", "tel:"', corpo, nome)
            self.assertIn("f.nao_chamar || f.pode_ligar === false", corpo, nome)

    def test_servidor_manda_pode_ligar(self):
        p = apoio.painel()
        nc = [c for c in apoio.chamar(p, "GET", "/api/clientes")[1]["clientes"] if c.get("nao_chamar")]
        self.assertTrue(nc)
        f = apoio.chamar(p, "GET", "/api/clientes/%d" % nc[0]["id"])[1]
        self.assertFalse(f["pode_ligar"])


if __name__ == "__main__":
    unittest.main()
