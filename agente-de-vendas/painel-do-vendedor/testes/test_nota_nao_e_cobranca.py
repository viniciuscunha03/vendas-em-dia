"""Sobra do revisor (22/12): com a proposta esperando, o pedido da nota no WhatsApp contava como cobrança da proposta. A cobrança
do dia seguinte sumia e a próxima já vinha como "Cobrança 2 de 3". O pedido da nota não é cobrança. Servidor e demonstração iguais."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA, propostas


class TestNotaNaoECobranca(unittest.TestCase):
    def passos(self, p):
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        corpo = chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_texto"]
        return [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}],
                ["POST", "/api/caixa/%d/enviar" % cv, {"corpo": corpo}], ["POST", "/api/relogio", {"dias": 7}],
                ["POST", "/api/clientes/12/pesquisa", {"texto": "Oi! De 0 a 10, qual a chance de nos recomendar?"}],
                ["POST", "/api/relogio", {"dias": 8}], ["GET", "/api/hoje"], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"]]

    def linha_do_12(self, hoje):
        return [(i["estado"], i["motivo"]) for b in hoje["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 12]

    def test_pedido_da_nota_nao_conta_como_cobranca(self):
        passos = self.passos(apoio.painel())
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        self.assertTrue(py[4]["ok"], py[4])
        self.assertEqual(propostas(py[6]).get(12), "Proposta sem resposta há 8 dias")
        # no dia do pedido da nota, a cobrança da proposta segue por fazer
        self.assertEqual(self.linha_do_12(py[8]), [("pendente", "Proposta sem resposta há 7 dias")])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        passos = self.passos(apoio.painel())
        js = js_passos(passos)
        self.assertEqual(propostas(js[6]).get(12), "Proposta sem resposta há 8 dias")
        self.assertEqual(self.linha_do_12(js[8]), [("pendente", "Proposta sem resposta há 7 dias")])


if __name__ == "__main__":
    unittest.main()
