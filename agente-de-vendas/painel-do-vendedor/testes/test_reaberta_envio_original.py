"""Sobra da usuária de teste (24/12): a proposta reaberta pelo Funil dizia "Reaberta em 09/12 (aceita em 07/12)" e não dizia
quando tinha saído da primeira vez. Agora diz "Reaberta hoje (enviada e aceita em 07/12)" (as duas no mesmo dia, usuária de teste em 25/12), no aplicativo e na demonstração. Com duas
propostas do mesmo cliente, o nome "Proposta de 07/12" já diz a data, e a linha não repete."""
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA




class TestReabertaEnvioOriginal(unittest.TestCase):
    def rodar(self):
        p, passos = apoio.painel(), []

        def faz(*x):
            passos.append(list(x))
            return chamar(p, *x)[1]

        faz("POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = faz("POST", "/api/clientes/12/proposta/email", {})["conversa_id"]
        faz("POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        nid = next(x for x in faz("GET", "/api/propostas")["esperando"] if x["contato_id"] == 12)["negocio_id"]
        faz("POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "100,00"})
        faz("POST", "/api/relogio", {"dias": 2})
        faz("POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"})
        faz("GET", "/api/propostas")
        return passos, chamar(p, "GET", "/api/propostas")[1]

    @staticmethod
    def do12(propostas):
        return [x["situacao"] for x in propostas["esperando"] if x["contato_id"] == 12]

    def test_reaberta_diz_quando_saiu(self):
        _, propostas = self.rodar()
        self.assertEqual(self.do12(propostas), ["Reaberta hoje (enviada e aceita em 07/12). Vale até 30/12"])

    def test_demonstracao_igual(self):
        passos, propostas = self.rodar()
        js = js_passos(passos)
        self.assertEqual(self.do12(js[-1]), self.do12(propostas))

    def test_com_duas_o_nome_ja_diz_a_data(self):
        from testes.test_duas_propostas import duas_propostas
        p = apoio.painel()
        nid = duas_propostas(p)
        linha = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["negocio_id"] == nid)
        self.assertTrue(linha["situacao"].startswith("Proposta de 07/12. Reaberta hoje (aceita em 07/12)."), linha)


if __name__ == "__main__":
    unittest.main()
