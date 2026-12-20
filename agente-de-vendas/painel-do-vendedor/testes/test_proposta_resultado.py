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

    def test_valor_final_com_teto(self):
        """Revisor (19/12): um zero a mais virava R$ 99.999.999.999,00 nos números do mês."""
        st, r = chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita", "valor": "99999999999,00"})
        self.assertEqual(st, 400)
        self.assertIn("3 vezes", r["erro"])
        self.assertEqual(negocio_de(self.p, 12)["etapa"], "Proposta enviada")

    def test_retorno_da_proposta_sai_e_conta_no_dia(self):
        """Usuária de teste (19/12): recusada pela tela Propostas, o Bistrô seguia "Proposta enviada" na ficha e com "Cobrar
        resposta da proposta" atrasado no dia; aceita, a Camila seguia "Oferta enviada"."""
        p = apoio.painel()
        chamar(p, "POST", "/api/relogio", {"dias": 3})
        dia = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertIn("Cobrar resposta da proposta", dia["m-1"]["motivo"])  # o e-mail do Bistrô leva o retorno
        chamar(p, "POST", "/api/negocios/3/proposta", {"resultado": "recusada", "motivo": "Preço"})
        dia = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        f = chamar(p, "GET", "/api/clientes/3")[1]
        self.assertNotIn("Cobrar resposta da proposta", dia["m-1"]["motivo"])  # o e-mail segue para responder, sem a cobrança
        # sobra de 19/12 (revisor): o Bistrô nunca comprou, então volta a "Em conversa", não a "Parado"
        self.assertEqual(p.pedidos_de(3), [])
        self.assertEqual((f["proximo_passo"], p.reg.um("contatos", 3)["etapa"]), ("", "Em conversa"))
        chamar(p, "POST", "/api/negocios/8/proposta", {"resultado": "aceita", "valor": "350"})
        self.assertEqual(p.reg.um("contatos", 21)["etapa"], "Comprou")
        chamar(p, "POST", "/api/desfazer", {})
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual((p.reg.um("contatos", 3)["etapa"], chamar(p, "GET", "/api/clientes/3")[1]["proximo_passo"]), ("Proposta enviada", "Cobrar resposta da proposta de delivery"))
        if shutil.which("node"):
            passos = [["POST", "/api/relogio", {"dias": 3}], ["GET", "/api/hoje"], ["POST", "/api/negocios/3/proposta", {"resultado": "recusada", "motivo": "Preço"}],
                      ["GET", "/api/hoje"], ["GET", "/api/clientes/3"], ["POST", "/api/negocios/8/proposta", {"resultado": "aceita", "valor": "350"}],
                      ["GET", "/api/clientes/21"], ["POST", "/api/negocios/8/proposta", {"resultado": "aceita", "valor": "99999999999,00"}]]
            p = apoio.painel()
            servidor = [chamar(p, *x)[1] for x in passos]
            for i, (a, b) in enumerate(zip(servidor, js_passos(passos))):
                self.assertEqual(a, b, (i, passos[i]))

    def test_retorno_separado_da_proposta_conta_como_feito(self):
        """O retorno de hoje que fala da proposta, numa linha própria (sem a cobrança), conta como feito quando ela registra
        o resultado."""
        chamar(self.p, "POST", "/api/relogio", {"dias": 1})
        chamar(self.p, "POST", "/api/clientes/12/proximo", {"proximo_passo": "Ligar sobre a proposta", "proximo_data": "2026-12-08"})
        dia = {i["id"]: i for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertEqual((dia["c-12"]["estado"], dia["c-12"]["acao"].get("negocio_id")), ("pendente", None))
        chamar(self.p, "POST", "/api/negocios/%d/proposta" % self.nid, {"resultado": "aceita"})
        dia = {i["id"]: i for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertEqual(dia["c-12"]["estado"], "feito")

    def test_enviada_a_ficha_deixa_de_dizer_parado(self):
        """Sobra de 18/12 (usuária de teste): com a proposta aberta, a ficha do Sabor do Campo dizia Parado e "Nenhum próximo
        passo". Enviada, o cliente vai para Proposta enviada (a cobrança vem sozinha em Tarefas aos 7 dias); Desfazer volta."""
        self.assertEqual(self.p.reg.um("contatos", 12)["etapa"], "Proposta enviada")
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual((self.p.reg.um("contatos", 12)["etapa"], chamar(self.p, "GET", "/api/clientes/12")[1]["proximo_passo"]), ("Parado", ""))
        # revisor (19/12): quem compra (Marta, Ativo) ou está em retomada (Rita) não muda de etapa, nem ao enviar nem ao recusar
        p = apoio.painel()
        for cid in (1, 7):
            antes = p.reg.um("contatos", cid)["etapa"]
            chamar(p, "POST", "/api/clientes/%d/proposta/rascunho" % cid, dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}]))
            cv = chamar(p, "POST", "/api/clientes/%d/proposta/email" % cid, {})[1]["conversa_id"]
            chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
            self.assertEqual(p.reg.um("contatos", cid)["etapa"], antes, cid)
            nid = [n for n in chamar(p, "GET", "/api/clientes/%d" % cid)[1]["negocios"] if n["etapa"] == "Proposta enviada"][0]["id"]
            chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "recusada", "motivo": "Preço"})
            self.assertEqual(p.reg.um("contatos", cid)["etapa"], antes, cid)
        self.assertEqual([p.reg.um("contatos", i)["etapa"] for i in (1, 7)], ["Ativo", "Em retomada"])
        if shutil.which("node"):
            passos = MANDAR + [["GET", "/api/clientes/12"], ["GET", "/api/hoje"], ["POST", "/api/desfazer", {}], ["GET", "/api/clientes/12"],
                               ["POST", "/api/clientes/1/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}])],
                               ["POST", "/api/clientes/1/proposta/email", {}], ["POST", "/api/caixa/14/enviar", {"corpo": "Segue a proposta."}],
                               ["GET", "/api/clientes/1"], ["POST", "/api/negocios/1/proposta", {"resultado": "recusada", "motivo": "Preço"}], ["GET", "/api/clientes/1"]]
            p = apoio.painel()
            self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))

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
