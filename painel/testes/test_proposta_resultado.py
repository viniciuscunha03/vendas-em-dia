"""Tarefa 18, etapa 6: a proposta aceita (com o valor final) ou recusada (com o motivo em um toque). E a sobra da usuária de
teste de 18/12: encerrar, aceitar ou recusar pela lista do dia conta no Feito, em vez de a linha sumir."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA

MANDAR = [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}],
          ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}]]


def negocio_de(p, cid):
    return chamar(p, "GET", "/api/clientes/%d" % cid)[1]["negocios"][0]


def linhas_da_proposta(h, cid):
    return [i for b in h["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == cid and i["acao"].get("negocio_id")]


class TestResultadoDaProposta(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        for x in MANDAR:
            self.assertEqual(chamar(self.p, *x)[0], 200)
        self.nid = negocio_de(self.p, 12)["id"]

    def test_aceita_com_valor_final(self):
        st, r = chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita", "valor": "4.500,00"})
        self.assertEqual((st, r["mensagem"]), (200, "Proposta aceita, R$ 4.500,00"))
        n = negocio_de(self.p, 12)
        self.assertEqual((n["etapa"], n["valor"]), ("Ativo", 4500.0))
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/12")[1]["proposta"]["resultado"], "aceita em 07/12 por R$ 4.500,00")
        self.assertIsNone(next((x for x in chamar(self.p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12), None))
        chamar(self.p, "POST", "/api/desfazer", {})
        n = negocio_de(self.p, 12)
        self.assertEqual((n["etapa"], chamar(self.p, "GET", "/api/clientes/12")[1]["proposta"]["resultado"]), ("Proposta enviada", ""))

    def test_aceita_sem_valor_fica_o_da_proposta(self):
        valor = negocio_de(self.p, 12)["valor"]
        chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita"})
        self.assertEqual(negocio_de(self.p, 12)["valor"], valor)

    def test_recusada_com_motivo(self):
        st, r = chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "recusada", "motivo": "Preço"})
        self.assertEqual((st, r["mensagem"]), (200, "Proposta recusada: preço"))
        f = chamar(self.p, "GET", "/api/clientes/12")[1]["proposta"]
        self.assertEqual((f["resultado"], f["encerrada"], self.p.reg.um("negocios", self.nid)["etapa"]), ("recusada em 07/12 (preço)", "", "Encerrado"))

    def test_recusas_invalidas(self):
        for corpo in ({"resultado": "recusada"}, {"resultado": "recusada", "motivo": "<b>x</b>"}, {"resultado": "talvez"},
                      {"resultado": "aceita", "valor": "-3"}, {"resultado": "aceita", "valor": "0"}):
            self.assertEqual(chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, corpo)[0], 400, corpo)
        self.assertEqual(negocio_de(self.p, 12)["etapa"], "Proposta enviada")
        chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "recusada", "motivo": "Preço"})
        self.assertEqual(chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita"})[0], 409)

    def test_reaberta_deixa_de_dizer_o_resultado(self):
        chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita"})
        chamar(self.p, "POST", "/api/negocios/%d/etapa" % self.nid, {"etapa": "Em conversa"})
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/12")[1]["proposta"]["resultado"], "")

    def test_resolver_pela_lista_do_dia_conta_no_feito(self):
        """Usuária de teste (18/12): encerrar a proposta pela linha do dia fazia a linha sumir, sem contar no Feito."""
        chamar(self.p, "POST", "/api/relogio", {"dias": 7})
        linhas = linhas_da_proposta(chamar(self.p, "GET", "/api/hoje")[1], 12)
        self.assertEqual([i["estado"] for i in linhas], ["pendente"])
        chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "recusada", "motivo": "Comprou de outro"})
        linhas = linhas_da_proposta(chamar(self.p, "GET", "/api/hoje")[1], 12)
        self.assertEqual([i["estado"] for i in linhas], ["feito"])

    def test_encerrar_tambem_conta_no_feito(self):
        chamar(self.p, "POST", "/api/relogio", {"dias": 7})
        chamar(self.p, "GET", "/api/hoje")
        chamar(self.p, "POST", "/api/negocios/%d/etapa" % self.nid, {"etapa": "Encerrado"})
        self.assertEqual([i["estado"] for i in linhas_da_proposta(chamar(self.p, "GET", "/api/hoje")[1], 12)], ["feito"])

    def test_motivos_da_tela_iguais_aos_do_servidor(self):
        import json
        import os
        import re
        from servidor.nucleo import MOTIVOS_RECUSA
        with open(os.path.join(apoio.RAIZ, "web", "js", "09-proposta.js"), encoding="utf-8") as f:
            tela = json.loads(re.search(r"var MOTIVOS_RECUSA = (\[[^\]]*\]);", f.read()).group(1))
        self.assertEqual(tela, list(MOTIVOS_RECUSA))

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_igual_na_demonstracao(self):
        nid = self.nid
        passos = MANDAR + [["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"],
                           ["POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "4.500,00"}],
                           ["GET", "/api/hoje"], ["GET", "/api/clientes/12"], ["POST", "/api/desfazer", {}],
                           ["POST", "/api/negocios/%d/proposta" % nid, {"resultado": "recusada", "motivo": "Prazo de entrega"}],
                           ["GET", "/api/clientes/12"], ["GET", "/api/propostas"],
                           ["POST", "/api/negocios/%d/proposta" % nid, {"resultado": "recusada"}]]
        p = apoio.painel()
        servidor = [chamar(p, *x)[1] for x in passos]
        demo = js_passos(passos)
        for i, (a, b) in enumerate(zip(servidor, demo)):
            self.assertEqual(a, b, (i, passos[i]))


if __name__ == "__main__":
    unittest.main()
