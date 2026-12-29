"""Tarefa 18, etapa 4 (decisão do Vini, 18/12 às 14h29): a tela Propostas, com a Nova proposta e o que está em aberto.
O que falta terminar (rascunho ou e-mail na Caixa), o que espera o cliente e quem pode receber proposta. Servidor e
demonstração dão o mesmo resultado."""
import shutil
from datetime import timedelta
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA


def andar(p, minutos):
    base = p.relogio
    p.relogio = lambda: base() + timedelta(minutes=minutos)


def linha(lista, cid):
    return next((x for x in lista if x["contato_id"] == cid), None)


class TestTelaPropostas(unittest.TestCase):
    def test_quem_pediu_para_nao_ser_chamado_fica_de_fora(self):
        d = chamar(apoio.painel(), "GET", "/api/propostas")[1]
        ids = [c["id"] for c in d["clientes"]]
        self.assertNotIn(20, ids)
        self.assertIn(12, ids)
        self.assertEqual([c["nome"].lower() for c in d["clientes"]], sorted(c["nome"].lower() for c in d["clientes"]))

    def test_quem_respondeu_nao_esta_esperando_o_cliente(self):
        """Revisor (19/12): o Bistrô e a Camila já responderam; quem deve agir é a vendedora."""
        d = chamar(apoio.painel(), "GET", "/api/propostas")[1]
        # usuária de teste (24/12): "respondeu depois" não dizia quando; a primeira resposta depois da proposta foi ontem
        self.assertEqual(linha(d["respondeu"], 3)["situacao"], "Enviada em 24/11. Respondeu\u00a0ontem,\u00a019:02")
        self.assertEqual((d["esperando"], d["terminar"]), ([], []))
        p = apoio.painel()
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertEqual(linha(chamar(p, "GET", "/api/propostas")[1]["respondeu"], 3)["situacao"], "Enviada em 24/11. Respondeu\u00a0em\u00a006/12")

    def test_resposta_por_email_leva_a_conversa(self):
        """Usuária de teste (27/12): tocava no Bistrô para ler o que ele respondeu e não achava. A primeira resposta por e-mail
        diz a conversa, para abrir na Caixa; resposta só por contato registrado não tem conversa."""
        p = apoio.painel()
        d = chamar(p, "GET", "/api/propostas")[1]
        self.assertEqual(linha(d["respondeu"], 3)["resposta_conversa_id"], 1)
        self.assertEqual(chamar(p, "GET", "/api/caixa/1")[1]["assunto"], "Dúvida sobre a proposta")
        self.assertEqual(p.primeira_resposta(3, "2099-01-01"), ("", None))

    def test_rotulo_da_resposta(self):
        from servidor import util as u
        self.assertEqual([u.rotulo_resposta(q, "2026-12-07") for q in ("2026-12-07T10:30", "2026-12-07", "2026-12-06T18:00", "2026-11-30T09:00")],
                         ["hoje,\u00a010:30", "hoje", "ontem,\u00a018:00", "em\u00a030/11"])

    def test_rascunho_sem_itens_nao_diz_zero_reais(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, itens=[]))
        self.assertEqual(linha(chamar(p, "GET", "/api/propostas")[1]["terminar"], 12)["valor_rotulo"], "Sem itens")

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
        self.assertEqual(linha(chamar(p, "GET", "/api/propostas")[1]["esperando"], 12)["situacao"], "Enviada em 07/12, sem resposta há 7 dias. Vale até 30/12")
        chamar(p, "POST", "/api/relogio", {"dias": 25})
        e = linha(chamar(p, "GET", "/api/propostas")[1]["esperando"], 12)
        self.assertEqual((e["situacao"], e["alerta"]), ("Enviada em 07/12. Venceu em 30/12", True))

    def test_funil_oferece_proposta_so_em_conversa(self):
        p = apoio.painel()
        negs = {n["id"]: n for e in chamar(p, "GET", "/api/funil")[1]["etapas"] for n in e["negocios"]}
        self.assertTrue(negs[1]["proposta"])  # Empório Aurora, Em conversa
        self.assertTrue(negs[7]["proposta"])  # Loja Ninho, Novo contato (usuária de teste, 19/12)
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

    def test_proposta_enviada_responde_o_pedido_de_orcamento(self):
        """Revisor (19/12): a Rita pediu a tabela nova; mandada a proposta, aquele e-mail sai de Responder. Desfazer volta."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/7/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}]))
        cv = chamar(p, "POST", "/api/clientes/7/proposta/email", {})[1]["conversa_id"]
        self.assertEqual(chamar(p, "GET", "/api/caixa/2")[1]["estado"], "precisa")
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        r = chamar(p, "GET", "/api/caixa/2")[1]
        self.assertEqual((r["estado"], r["pede_orcamento"]), ("aguardando", False))  # sem Montar proposta de novo
        self.assertEqual(chamar(p, "GET", "/api/caixa/3")[1]["estado"], "precisa")  # o da entrega, de outro cliente, fica
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(chamar(p, "GET", "/api/caixa/2")[1]["estado"], "precisa")

    def test_email_do_cliente_antes_do_envio_nao_e_resposta(self):
        """Sobra de 18/12 (idade 1): a Rita escreveu às 07h48 e a proposta saiu depois, no mesmo dia; aquele e-mail não
        é resposta à proposta, e aos 7 dias ela aparece para cobrar."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/7/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}]))
        cv = chamar(p, "POST", "/api/clientes/7/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        self.assertIsNone(linha(chamar(p, "GET", "/api/propostas")[1]["respondeu"], 7))
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertEqual(linha(chamar(p, "GET", "/api/propostas")[1]["esperando"], 7)["situacao"], "Enviada em 07/12, sem resposta há 7 dias. Vale até 30/12")
        h = chamar(p, "GET", "/api/hoje")[1]
        self.assertTrue(any(i["acao"].get("contato_id") == 7 and "Proposta sem resposta há 7 dias" in i["motivo"] for b in h["blocos"] for i in b["itens"]))

    def test_rascunho_mudado_depois_de_levar_segue_como_proposta_nova(self):
        """Sobra de 18/12 (idade 1): guardou de novo depois de levar ao e-mail e antes de enviar; a montagem abria esse
        rascunho, mas a ficha dizia Montar outra. Sem mudança depois de levar, o rascunho saiu e a montagem recomeça."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        andar(p, 5)
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, frete="70,00"))
        andar(p, 5)
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        f = chamar(p, "GET", "/api/clientes/12")[1]["proposta"]
        self.assertEqual((f["rascunho"], f["enviada"]), ("07/12", "07/12"))
        self.assertEqual(chamar(p, "GET", "/api/clientes/12/proposta")[1]["conta"]["frete_rotulo"], "R$ 70,00")
        # revisor (19/12): no mesmo minuto, com o relógio parado, a mudança também conta, e a Caixa avisa
        p = apoio.painel()
        parado = p.relogio()
        p.relogio = lambda: parado
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        self.assertFalse(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["proposta_mudou"])
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, frete="70,00"))
        self.assertTrue(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["proposta_mudou"])
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        self.assertEqual(chamar(p, "GET", "/api/clientes/12")[1]["proposta"]["rascunho"], "07/12")
        self.assertEqual(chamar(p, "GET", "/api/clientes/12/proposta")[1]["conta"]["frete_rotulo"], "R$ 70,00")
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        self.assertEqual(chamar(p, "GET", "/api/clientes/12")[1]["proposta"]["rascunho"], "")
        self.assertIsNone(chamar(p, "GET", "/api/clientes/12/proposta")[1]["rascunho"])

    def test_frete_zero_e_validade_antes_da_chegada(self):
        """Sobras de 18/12 (idade 1): frete zero não dizia se é grátis; vencer antes de a mercadoria chegar não avisava."""
        p = apoio.painel()
        corpo = dict(PROPOSTA, frete="0", chegada="2026-12-20", validade="2026-12-15")
        c = chamar(p, "POST", "/api/clientes/12/proposta/calcular", corpo)[1]
        self.assertEqual(c["frete_rotulo"], "Grátis")
        # revisor (19/12): em branco é a definir, e a proposta não fica pronta sem o frete
        branco = dict(corpo, frete="")
        self.assertEqual(chamar(p, "POST", "/api/clientes/12/proposta/calcular", branco)[1]["frete_rotulo"], "A definir")
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", branco)
        r = chamar(p, "GET", "/api/clientes/12/proposta")[1]
        self.assertEqual((r["texto"], r["conta"]["frete_rotulo"]), ("", "A definir"))
        self.assertIn("Falta o frete: ponha 0 se for grátis.", r["falta"])
        self.assertEqual(c["aviso_datas"], "Vale até 15/12, antes da chegada em 20/12: confira as datas.")
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", corpo)
        r = chamar(p, "GET", "/api/clientes/12/proposta")[1]
        self.assertIn("Frete: grátis", r["texto"])
        self.assertEqual(r["conta"]["aviso_datas"], "Vale até 15/12, antes da chegada em 20/12: confira as datas.")
        self.assertEqual(chamar(p, "POST", "/api/clientes/12/proposta/calcular", dict(corpo, validade="2026-12-30"))[1]["aviso_datas"], "")
        self.assertEqual(chamar(p, "POST", "/api/clientes/12/proposta/calcular", dict(corpo, validade="31/12"))[0], 200)  # data estranha só não avisa
        # usuária de teste (29/12): o limite de 60 dias só aparecia ao guardar, longe da data; agora avisa junto dela, com o dia
        longe = dict(corpo, validade="2027-02-06")  # hoje fictício 07/12/2026 + 60 dias = 05/02/2027 (conta em Python)
        self.assertEqual(chamar(p, "POST", "/api/clientes/12/proposta/calcular", longe)[1]["aviso_datas"],
                         "Vale até no máximo 05/02/2027 (60 dias a partir de hoje).")
        self.assertEqual(chamar(p, "POST", "/api/clientes/12/proposta/calcular", dict(corpo, validade="2027-02-05"))[1]["aviso_datas"], "")
        # usuária de teste (29/12): a tela recebe o intervalo das datas para o calendário do aparelho não oferecer o que o guardar recusa
        self.assertEqual(chamar(p, "GET", "/api/clientes/12/proposta")[1]["datas_entre"], {"min": "2026-12-07", "validade_max": "2027-02-05"})
        if shutil.which("node"):
            passos = [["POST", "/api/clientes/12/proposta/calcular", corpo], ["POST", "/api/clientes/12/proposta/rascunho", corpo],
                      ["GET", "/api/clientes/12/proposta"], ["POST", "/api/clientes/12/proposta/calcular", dict(corpo, validade="31/12")],
                      ["POST", "/api/clientes/12/proposta/calcular", longe]]
            p = apoio.painel()
            self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_funil_e_caixa_iguais_na_demonstracao(self):
        passos = [["GET", "/api/funil"], ["GET", "/api/caixa/6"], ["GET", "/api/caixa/2"], ["GET", "/api/caixa/3"],
                  ["POST", "/api/clientes/7/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}])],
                  ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/clientes/7/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 90}])], ["GET", "/api/caixa/13"],
                  ["GET", "/api/clientes/7"], ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}],
                  ["GET", "/api/caixa/2"], ["GET", "/api/clientes/7"], ["GET", "/api/clientes/7/proposta"], ["GET", "/api/propostas"], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/propostas"], ["GET", "/api/hoje"]]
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
