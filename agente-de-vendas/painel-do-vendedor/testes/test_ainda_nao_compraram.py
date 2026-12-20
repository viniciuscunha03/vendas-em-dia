"""Sobra da usuária de teste (13/12), tarefa 6: em Números, no cartão Compraram no mês, a lista de quem está ativo e ainda
não comprou no mês, com a ficha a um toque para chamar. Quem pediu para não ser chamado fica fora. Igual na demonstração."""
import unittest
from datetime import datetime

from testes import apoio
from testes.apoio import chamar
from servidor import util as u


def cartao(p):
    return [n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Compraram no mês"][0]


class TestAindaNaoCompraram(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()   # relógio em 07/12/2026

    def test_ativos_que_nao_compraram_no_mes(self):
        reg = self.p.reg
        dono = {x["id"]: reg.primeiro("pedido", x["id"], "contato") for x in reg.todos("pedidos")}
        ultimo = {}
        for x in reg.todos("pedidos"):
            if dono[x["id"]] and x["data"] <= "2026-12-07":
                ultimo[dono[x["id"]]] = max(ultimo.get(dono[x["id"]], ""), x["data"])
        esperado = sorted([c for c, d in ultimo.items() if d < "2026-12-01" and u.dias_entre(d, "2026-12-07") <= 60],
                          key=lambda c: (ultimo[c], c))
        f = cartao(self.p)["faltam"]
        self.assertTrue(f)
        self.assertEqual([x["id"] for x in f], esperado)
        n = {x["nome"]: x for x in chamar(self.p, "GET", "/api/numeros")[1]["numeros"]}
        self.assertEqual(len(f) + n["Compraram no mês"]["valor"], n["Clientes ativos"]["valor"])  # na base fictícia, ninguém ativo pediu para não ser chamado
        self.assertEqual(f[0]["ultimo"], "Último pedido há %d dias" % u.dias_entre(ultimo[f[0]["id"]], "2026-12-07"))

    def test_linha_do_meio_e_um_dia_no_singular(self):
        """Revisor (14/12): conferir uma linha do meio, e no dia 1 quem comprou no último dia do mês diz "há 1 dia"."""
        f = cartao(self.p)["faltam"]
        self.assertEqual(f[3]["ultimo"], "Último pedido há 20 dias")  # Mercado Sol, como na tela da demonstração
        cid = f[0]["id"]
        ped = max((x for x in self.p.reg.todos("pedidos") if self.p.reg.primeiro("pedido", x["id"], "contato") == cid), key=lambda x: x["data"])
        with self.p.reg.grupo("teste"):
            self.p.reg.atualizar("pedidos", ped["id"], {"data": "2026-11-30"})
        self.p.relogio = lambda: datetime(2026, 12, 1, 10, 0)
        linha = [x for x in cartao(self.p)["faltam"] if x["id"] == cid][0]
        self.assertEqual(linha["ultimo"], "Último pedido há 1 dia")

    def test_quem_pediu_para_nao_ser_chamado_fica_fora(self):
        primeiro = cartao(self.p)["faltam"][0]["id"]
        with self.p.reg.grupo("teste"):
            self.p.reg.atualizar("contatos", primeiro, {"nao_chamar": 1})
        self.assertNotIn(primeiro, [x["id"] for x in cartao(self.p)["faltam"]])

    def test_encerrado_fica_fora(self):
        primeiro = cartao(self.p)["faltam"][0]["id"]
        with self.p.reg.grupo("teste"):
            self.p.reg.atualizar("contatos", primeiro, {"etapa": "Encerrado"})
        self.assertNotIn(primeiro, [x["id"] for x in cartao(self.p)["faltam"]])


if __name__ == "__main__":
    unittest.main()
