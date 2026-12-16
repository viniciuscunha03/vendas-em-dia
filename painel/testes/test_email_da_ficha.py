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
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/clientes/4"], ["GET", "/api/hoje"]]
        py = [chamar(self.p, *x)[1] for x in passos]
        js = js_passos(passos)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, passos[i][1])


if __name__ == "__main__":
    unittest.main()
