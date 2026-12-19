"""Tarefa 18, etapa 4 (decisão do Vini, 18/12 às 14h29): a tela Propostas, com a Nova proposta e o que está em aberto.
O que falta terminar (rascunho ou e-mail na Caixa), o que espera o cliente e quem pode receber proposta. Servidor e
demonstração dão o mesmo resultado."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA


def linha(lista, cid):
    return next((x for x in lista if x["contato_id"] == cid), None)


class TestTelaPropostas(unittest.TestCase):
    def test_quem_pediu_para_nao_ser_chamado_fica_de_fora(self):
        d = chamar(apoio.painel(), "GET", "/api/propostas")[1]
        ids = [c["id"] for c in d["clientes"]]
        self.assertNotIn(20, ids)
        self.assertIn(12, ids)
        self.assertEqual([c["nome"].lower() for c in d["clientes"]], sorted(c["nome"].lower() for c in d["clientes"]))

    def test_ja_enviadas_aparecem_esperando_o_cliente(self):
        d = chamar(apoio.painel(), "GET", "/api/propostas")[1]
        self.assertEqual(linha(d["esperando"], 3)["situacao"], "Respondeu depois do envio")
        self.assertEqual(d["terminar"], [])

    def test_caminho_da_proposta_na_lista(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        t = linha(chamar(p, "GET", "/api/propostas")[1]["terminar"], 12)
        self.assertTrue(t["situacao"].startswith("Rascunho guardado às "), t)
        self.assertIsNone(t["conversa_id"])
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        t = linha(chamar(p, "GET", "/api/propostas")[1]["terminar"], 12)
        self.assertEqual((t["situacao"], t["conversa_id"]), ("No e-mail, falta enviar", cv))
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_texto"]})
        d = chamar(p, "GET", "/api/propostas")[1]
        self.assertIsNone(linha(d["terminar"], 12))
        e = linha(d["esperando"], 12)
        self.assertEqual((e["situacao"], e["valor_rotulo"], e["alerta"]), ("Enviada hoje. Vale até 30/12", t["valor_rotulo"], False))
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertEqual(linha(chamar(p, "GET", "/api/propostas")[1]["esperando"], 12)["situacao"], "Sem resposta há 7 dias. Vale até 30/12")
        chamar(p, "POST", "/api/relogio", {"dias": 25})
        e = linha(chamar(p, "GET", "/api/propostas")[1]["esperando"], 12)
        self.assertEqual((e["situacao"], e["alerta"]), ("Venceu em 30/12", True))

    def test_funil_oferece_proposta_so_em_conversa(self):
        p = apoio.painel()
        negs = {n["id"]: n for e in chamar(p, "GET", "/api/funil")[1]["etapas"] for n in e["negocios"]}
        self.assertTrue(negs[1]["proposta"])  # Empório Aurora, Em conversa
        self.assertFalse(negs[3]["proposta"])  # Bistrô, Proposta enviada
        with p.reg.sem_diario():
            p.reg.atualizar("contatos", 1, {"nao_chamar": 1})
        negs = {n["id"]: n for e in chamar(p, "GET", "/api/funil")[1]["etapas"] for n in e["negocios"]}
        self.assertFalse(negs[1]["proposta"])

    def test_caixa_sabe_quando_o_cliente_pede_orcamento(self):
        p = apoio.painel()
        self.assertTrue(chamar(p, "GET", "/api/caixa/6")[1]["pede_orcamento"])  # "Gostaria de um orçamento de 300 sacolas"
        self.assertTrue(chamar(p, "GET", "/api/caixa/2")[1]["pede_orcamento"])  # "a tabela nova"
        self.assertFalse(chamar(p, "GET", "/api/caixa/3")[1]["pede_orcamento"])  # data da entrega
        self.assertFalse(chamar(p, "GET", "/api/caixa/5")[1]["pede_orcamento"])  # prazo do kit

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_funil_e_caixa_iguais_na_demonstracao(self):
        passos = [["GET", "/api/funil"], ["GET", "/api/caixa/6"], ["GET", "/api/caixa/2"], ["GET", "/api/caixa/3"]]
        p = apoio.painel()
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_demonstracao_igual(self):
        passos = [["GET", "/api/propostas"], ["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["GET", "/api/propostas"],
                  ["POST", "/api/clientes/12/proposta/email", {}], ["GET", "/api/propostas"],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/propostas"],
                  ["POST", "/api/relogio", {"dias": 25}], ["GET", "/api/propostas"]]
        p = apoio.painel()
        servidor = [chamar(p, *x)[1] for x in passos]
        demo = js_passos(passos)
        for i in (0, 2, 4, 7, 9):
            self.assertEqual(servidor[i], demo[i], i)


if __name__ == "__main__":
    unittest.main()
