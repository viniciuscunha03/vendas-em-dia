"""Descoberta de 16/12, defeitos 2 e 4: o e-mail igual não sai duas vezes; enviada a mensagem, a ficha pergunta se ela resolve
o próximo passo e um toque dá baixa. Demonstração igual."""
import shutil
import unittest
from unittest import mock

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

SERRANO = 30  # próximo passo: enviar a proposta das 200 sacolas, até 08/12
PASSO = "Enviar a proposta das 200 sacolas com alça que ficou prometida"
PROPOSTA = ["POST", "/api/clientes/30/email", {"assunto": "Proposta das 200 sacolas", "corpo": "Segue a proposta."}]
FEITO = ["POST", "/api/clientes/30/proximo", {"feito": True}]
RESPOSTA = ["POST", "/api/caixa/1/enviar", {"corpo": "Segue a resposta."}]


class TestEmailDaFicha(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def ficha(self, cid=SERRANO):
        return chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]

    def test_email_igual_sai_uma_vez_so(self):
        for pedido in (PROPOSTA, RESPOSTA):
            self.assertEqual(chamar(self.p, *pedido)[0], 200)
            antes = len(self.p.reg.todos("mensagens"))
            st, r = chamar(self.p, *pedido)
            self.assertEqual(st, 409, pedido[1])
            self.assertRegex(r["erro"], r"^Este e-mail já foi enviado hoje às \d{2}:\d{2}\. Para mandar outro, mude o texto\.$")
            self.assertEqual(len(self.p.reg.todos("mensagens")), antes)
            self.assertEqual(chamar(self.p, pedido[0], pedido[1], dict(pedido[2], corpo="Outro texto."))[0], 200)

    def test_desfeito_ou_no_dia_seguinte_pode_de_novo(self):
        chamar(self.p, *PROPOSTA)
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual(chamar(self.p, *PROPOSTA)[0], 200)
        self.p.desloc_dias = 1
        self.assertEqual(chamar(self.p, *PROPOSTA)[0], 200)

    def test_se_o_email_nao_saiu_ela_pode_tentar_de_novo(self):
        """Revisor (16/12): o aviso dizia "não saiu, tente de novo" e a trava respondia "já foi enviado"."""
        for pedido in (PROPOSTA, RESPOSTA):
            chamar(self.p, *pedido)
            ultima = self.p.reg.todos("mensagens", ordem="id")[-1]
            mail = self.p.con["email"]
            with mock.patch.object(mail, "estado", "real"), \
                    mock.patch.object(mail, "falhas_de_envio", lambda: [{"id": ultima["externo_id"], "para": ultima["de"]}]):
                self.assertEqual(chamar(self.p, *pedido)[0], 200, pedido[1])

    def test_resposta_igual_pode_se_o_cliente_escreveu_no_meio(self):
        chamar(self.p, *RESPOSTA)
        with self.p.reg.sem_diario():
            self.p.reg.inserir("mensagens", {"conversa_id": 1, "externo_id": "x9", "de": "caio@bistrodovale.example", "nome": "Caio",
                                             "quando": self.p.agora(), "corpo": "Recebi, obrigado.", "minha": 0})
        self.assertEqual(chamar(self.p, *RESPOSTA)[0], 200)

    def test_pergunta_pelo_passo_e_um_toque_da_baixa(self):
        r = chamar(self.p, *PROPOSTA)[1]
        self.assertEqual(r["cumprir"], {"passo": True, "texto": PASSO})
        self.assertEqual(self.ficha()["proximo_passo"], PASSO)  # só com o sim dela
        self.assertEqual(chamar(self.p, *FEITO)[1]["mensagem"], "Próximo passo feito")
        self.assertNotEqual(self.ficha()["proximo_passo"], PASSO)
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual(self.ficha()["proximo_passo"], PASSO)

    def test_whatsapp_tambem_pergunta_e_o_vencido_conta_no_dia(self):
        r = chamar(self.p, "POST", "/api/clientes/4/whatsapp", {"texto": "Oi, Joana!"})[1]  # Casa Pimenta, retorno de 01/12
        self.assertTrue(r["cumprir"]["passo"])
        chamar(self.p, "POST", "/api/clientes/4/proximo", {"feito": True})
        its = [i for b in self.p.plano_hoje()["blocos"] for i in b["itens"] if i["id"] == "c-4"]
        self.assertEqual([i["estado"] for i in its], ["feito"])

    def test_devolvido_a_lista_o_retorno_volta_para_a_ficha(self):
        """Revisor (15/12): feito pela ficha e devolvido à lista, o item citava um retorno que a ficha já não tinha."""
        antes = self.ficha(4)["proximo_passo"]
        for pedido in (["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu"}],
                       ["POST", "/api/clientes/4/proximo", {"feito": True}]):
            chamar(self.p, *pedido)
            self.assertNotEqual(self.ficha(4)["proximo_passo"], antes)
            chamar(self.p, "POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"})
            f = self.ficha(4)
            self.assertEqual((f["proximo_passo"], f["proximo_data"]), (antes, "2026-12-01"), pedido[1])
            its = [i["estado"] for b in self.p.plano_hoje()["blocos"] for i in b["itens"] if i["id"] == "c-4"]
            self.assertEqual(its, ["pendente"])
            self.assertFalse(self.p.reg.todos("retornos", "contato_id=4"))

    def itens_de(self, cid):
        return [(i["id"], i["estado"]) for b in self.p.plano_hoje()["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == cid]

    def test_devolvido_a_lista_quem_tem_email_nao_aparece_em_dobro(self):
        """Revisor (16/12): a Quitanda voltava pela linha do e-mail e pela do contato, com o mesmo retorno."""
        antes = self.itens_de(6)
        chamar(self.p, "POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "respondeu"})
        self.assertIn(("c-6", "feito"), self.itens_de(6))
        r = chamar(self.p, "POST", "/api/hoje", {"estados": {"c-6": "pendente"}, "rotulo": "Voltou"})[1]
        self.assertEqual(self.itens_de(6), antes)
        self.assertEqual(r["mensagem"], "Voltou. O contato de hoje continua na ficha; se foi engano, tire por lá")  # a ligação segue na linha do tempo
        chamar(self.p, "POST", "/api/hoje", {"estados": {"m-3": "feito"}, "rotulo": "Feito"})
        self.assertEqual([x[0] for x in self.itens_de(6)], ["m-3"])

    def test_voltar_o_que_foi_marcado_na_lista_nao_fala_de_contato(self):
        chamar(self.p, "POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu"})
        self.assertEqual(chamar(self.p, "POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"})[1]["mensagem"], "Voltou")

    def test_tirar_o_contato_registrado_por_engano(self):
        """Usuária de teste (16/12): a ficha dizia Último contato hoje, e ela não tinha falado com a cliente."""
        for cid, extra in ((4, None), (6, None), (4, ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}]), (5, ["POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."}])):
            self.p = apoio.painel()
            if cid == 5:
                chamar(self.p, *extra)
            f0, itens = self.ficha(cid), self.itens_de(cid)
            chamar(self.p, "POST", "/api/clientes/%d/registrar" % cid, {"tipo": "ligacao", "resultado": "respondeu"})
            if extra and cid == 4:
                chamar(self.p, *extra)
            aid = [a["id"] for a in self.ficha(cid)["linha"] if a.get("pode_tirar")]
            self.assertEqual(len(aid), 1)
            st, r = chamar(self.p, "POST", "/api/contatos/%d/tirar" % aid[0], {})
            self.assertEqual(st, 200, r)
            f1 = self.ficha(cid)
            for campo in ("ultimo_contato", "proximo_passo", "proximo_data", "nota_baixa", "linha"):
                self.assertEqual(f1[campo], f0[campo], (cid, campo))
            self.assertEqual(self.itens_de(cid), itens, cid)
            self.assertFalse(self.p.reg.todos("retornos", "contato_id=?", (cid,)))
            self.assertEqual(chamar(self.p, "POST", "/api/contatos/%d/tirar" % aid[0], {})[0], 404)
            chamar(self.p, "POST", "/api/desfazer", {})
            self.assertEqual(self.ficha(cid)["ultimo_contato"][:10], "2026-12-07")

    def registrar(self, cid, **k):
        chamar(self.p, "POST", "/api/clientes/%d/registrar" % cid, dict({"tipo": "ligacao", "resultado": "respondeu"}, **k))
        return max(a["id"] for a in self.ficha(cid)["linha"] if a.get("pode_tirar"))

    def tirar(self, aid):
        return chamar(self.p, "POST", "/api/contatos/%d/tirar" % aid, {})[1]["mensagem"]

    def passo(self, cid):
        f = self.ficha(cid)
        return f["proximo_passo"], f["proximo_data"]

    def test_tirar_devolve_o_passo_antigo_mesmo_com_passo_novo(self):
        """Revisor (16/12): registrado por engano com passo novo, o antigo se perdia."""
        novo = {"proximo_passo": "Mandar foto", "proximo_data": "2026-12-10"}
        for cid, k in ((4, {}), (4, {"resultado": "sem_resposta"}), (3, {})):  # vencido, sem resposta e ainda por vencer
            self.p = apoio.painel()
            antes = self.passo(cid)
            aid = self.registrar(cid, **dict(novo, **k))
            self.assertEqual(self.passo(cid), ("Mandar foto", "2026-12-10"))
            self.assertEqual(self.tirar(aid), "Contato tirado da ficha. O próximo passo de antes voltou")
            self.assertEqual(self.passo(cid), antes)
            self.assertFalse(self.p.reg.todos("retornos", "contato_id=?", (cid,)))

    def test_tirar_nao_mexe_no_passo_escrito_depois(self):
        aid = self.registrar(4)
        chamar(self.p, "POST", "/api/clientes/4/proximo", {"proximo_passo": "Mandar foto", "proximo_data": "2026-12-10"})
        self.assertEqual(self.tirar(aid), "Contato tirado da ficha. O próximo passo que você escreveu depois continua")
        self.assertEqual(self.passo(4), ("Mandar foto", "2026-12-10"))

    def test_tirar_nao_apaga_a_tentativa_marcada_na_lista(self):
        chamar(self.p, "POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta"})
        linha = self.ficha(4)["linha"]
        self.tirar(self.registrar(4))
        self.assertEqual(self.ficha(4)["linha"], linha)

    def test_tirar_um_de_dois_contatos_mantem_a_baixa_do_outro(self):
        antes = self.passo(4)
        errado, certo = self.registrar(4), self.registrar(4, tipo="whatsapp")
        self.assertEqual(self.tirar(errado), "Contato tirado da ficha")
        self.assertEqual(self.passo(4), ("", ""))  # o outro também teve resposta
        self.tirar(certo)
        self.assertEqual(self.passo(4), antes)
        self.assertFalse(self.p.reg.todos("retornos", "contato_id=4"))

    def test_so_sai_o_que_foi_registrado_hoje_pela_ficha(self):
        chamar(self.p, *PROPOSTA)  # o e-mail saiu de verdade: não se tira
        self.assertFalse([a for a in self.ficha()["linha"] if a.get("pode_tirar")])
        self.assertEqual(chamar(self.p, "POST", "/api/contatos/15/tirar", {})[0], 404)  # o problema da Aurora
        chamar(self.p, "POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu"})
        aid = [a["id"] for a in self.ficha(4)["linha"] if a.get("pode_tirar")][0]
        self.p.desloc_dias = 1
        self.assertFalse([a for a in self.ficha(4)["linha"] if a.get("pode_tirar")])
        self.assertEqual(chamar(self.p, "POST", "/api/contatos/%d/tirar" % aid, {})[0], 404)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_tirar_igual_na_demonstracao(self):
        registrar = ["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu"}]
        aid = chamar(self.p, *registrar) and [a["id"] for a in self.ficha(4)["linha"] if a.get("pode_tirar")][0]
        self.p = apoio.painel()
        passos = [registrar, ["GET", "/api/clientes/4"], ["POST", "/api/contatos/%d/tirar" % aid, {}], ["GET", "/api/clientes/4"], ["GET", "/api/hoje"],
                  ["POST", "/api/contatos/%d/tirar" % aid, {}], ["POST", "/api/desfazer", {}], ["GET", "/api/clientes/4"],
                  ["POST", "/api/clientes/4/registrar", {"tipo": "whatsapp", "resultado": "respondeu", "proximo_passo": "Mandar foto", "proximo_data": "2026-12-10"}],
                  ["POST", "/api/contatos/%d/tirar" % aid, {}], ["GET", "/api/clientes/4"], ["GET", "/api/hoje"]]
        for q, a, b in zip(passos, [chamar(self.p, *x)[1] for x in passos], js_passos(passos)):
            self.assertEqual(a, b, q[1])

    def test_o_email_de_quem_ela_contatou_hoje_vem_marcado(self):
        """Revisor (16/12): o Fechar o dia só via quem tinha retorno para hoje; ligação fora disso e WhatsApp ficavam de fora."""
        def marcados():
            return sorted(i["id"] for b in self.p.plano_hoje()["blocos"] for i in b["itens"] if i.get("contatado_hoje"))
        self.assertEqual(marcados(), [])
        chamar(self.p, "POST", "/api/clientes/3/registrar", {"tipo": "ligacao", "resultado": "respondeu"})
        chamar(self.p, "POST", "/api/clientes/7/whatsapp", {"texto": "Oi, Rita!"})
        self.assertEqual(marcados(), ["m-1", "m-2"])

    def test_sem_passo_nao_pergunta_nem_da_baixa(self):
        self.assertNotIn("cumprir", chamar(self.p, "POST", "/api/clientes/12/email", {"assunto": "Oi", "corpo": "Tudo bem?"})[1])
        self.assertEqual(chamar(self.p, "POST", "/api/clientes/12/proximo", {"feito": True})[0], 400)

    def test_a_tarefa_igual_fecha_junto(self):
        chamar(self.p, "POST", "/api/clientes/30/tarefa", {"titulo": PASSO, "vence": "2026-12-08"})
        chamar(self.p, *FEITO)
        self.assertFalse([a for a in self.p.atividades_de(SERRANO) if a["titulo"] == PASSO and not a["feito"]])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [PROPOSTA, PROPOSTA, FEITO, FEITO, RESPOSTA, RESPOSTA, ["POST", "/api/clientes/4/whatsapp", {"texto": "Oi, Joana!"}],
                  ["POST", "/api/clientes/4/proximo", {"feito": True}], ["GET", "/api/hoje"], ["GET", "/api/clientes/30"],
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/clientes/4"], ["GET", "/api/hoje"],
                  ["POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "respondeu"}], ["GET", "/api/hoje"],
                  ["POST", "/api/hoje", {"estados": {"c-6": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/hoje"]]
        py = [chamar(self.p, *x)[1] for x in passos]
        js = js_passos(passos)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, passos[i][1])


if __name__ == "__main__":
    unittest.main()
