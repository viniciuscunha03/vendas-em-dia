"""Sobra de 19/12 (usuária de teste e revisor): depois de enviar a proposta a quem não tinha próximo passo, a ficha dizia
"Nenhum próximo passo combinado" e a lista "Sem próximo passo". Agora as duas dizem que espera a proposta e o dia da
cobrança, pelo mesmo critério de Tarefas: no dia que a ficha diz, a cobrança está em Tarefas; quem respondeu, recusou ou
pediu para não ser chamado não espera nada."""
import shutil
from datetime import date
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA, mandar, propostas


def u_dias(dia, desde="2026-12-07"):
    """Quantos dias o relógio anda, a partir do dia do exemplo, até `dia` (o /api/relogio conta desde o começo)."""
    return (date.fromisoformat(dia) - date.fromisoformat(desde)).days


def espera(p, cid=12):
    return chamar(p, "GET", "/api/clientes/%d" % cid)[1]["espera_proposta"]


def linha(p, cid=12):
    return next(x for x in chamar(p, "GET", "/api/clientes")[1]["clientes"] if x["id"] == cid)


class TestFichaEsperaAProposta(unittest.TestCase):
    def test_antes_da_proposta_nao_espera(self):
        self.assertIsNone(espera(apoio.painel()))

    def test_enviada_diz_o_dia_da_cobranca_e_tarefas_cobra_nesse_dia(self):
        p = apoio.painel()
        mandar(p)
        e = espera(p)
        self.assertEqual(e, {"cobrar_em": "2026-12-14", "cobrar_rotulo": "14/12", "acao": "cobrar"})
        self.assertEqual(linha(p)["espera_proposta"], e)
        chamar(p, "POST", "/api/relogio", {"dias": 6})
        self.assertNotIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))
        self.assertEqual(espera(p)["cobrar_rotulo"], "Amanhã")
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))
        e = espera(p)
        self.assertEqual(e["cobrar_rotulo"], "Hoje")
        # revisor (20/12): no dia, a ficha diz em que parte de Tarefas está a cobrança
        self.assertEqual(e["onde"], "Propostas em aberto")
        # usuária de teste (20/12): o bloco vinha fechado em Tarefas; a ficha leva até ele pelo id
        hoje = chamar(p, "GET", "/api/hoje")[1]
        self.assertEqual(e["onde_bloco"], next(b["id"] for b in hoje["blocos"] if b["titulo"] == "Propostas em aberto"))
        self.assertNotIn("onde", linha(p)["espera_proposta"])

    def test_perto_de_vencer_a_cobranca_vem_antes(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, validade="2026-12-10"))
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        e = espera(p)
        self.assertEqual(e["cobrar_em"], "2026-12-08")
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        self.assertIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))

    def test_cobrou_hoje_a_proxima_cobranca_anda(self):
        p = apoio.painel()
        mandar(p)
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei a proposta"})
        self.assertEqual(espera(p)["cobrar_em"], "2026-12-21")

    def test_respondeu_nao_espera(self):
        p = apoio.painel()
        mandar(p)
        chamar(p, "POST", "/api/relogio", {"dias": 2})
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Vai pensar"})
        self.assertIsNone(espera(p))
        self.assertIsNone(linha(p)["espera_proposta"])

    def test_recusada_nao_espera(self):
        p = apoio.painel()
        mandar(p)
        nid = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12)["negocio_id"]
        chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "recusada", "motivo": "Preço"})
        self.assertIsNone(espera(p))

    def test_com_proximo_passo_a_espera_segue(self):
        p = apoio.painel()
        mandar(p)
        st, r = chamar(p, "POST", "/api/clientes/12/proximo", {"proximo_passo": "Ligar para saber da proposta", "proximo_data": "2026-12-10"})
        self.assertEqual(st, 200, r)
        f = chamar(p, "GET", "/api/clientes/12")[1]
        self.assertEqual(f["proximo_passo"], "Ligar para saber da proposta")
        # revisor (20/12): com passo marcado, a espera segue (a ficha lembra a proposta embaixo, se o passo não fala dela)
        self.assertEqual(f["espera_proposta"]["cobrar_em"], "2026-12-14")

    def test_vencida_diz_rever_e_tarefas_pede_rever(self):
        """Revisor (20/12): com validade em 10/12, no dia 13/12 a ficha prometia cobrança e Tarefas pedia para rever."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, validade="2026-12-10"))
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei"})
        e = espera(p)
        self.assertEqual(e["acao"], "rever", e)
        chamar(p, "POST", "/api/relogio", {"dias": u_dias(e["cobrar_em"])})
        self.assertTrue(propostas(chamar(p, "GET", "/api/hoje")[1]).get(12, "").startswith("Proposta venceu"))

    def test_tres_cobrancas_dizem_decidir_e_tarefas_pergunta(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/12/proposta/rascunho", dict(PROPOSTA, validade="2027-02-05"))
        cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        for _ in range(3):
            chamar(p, "POST", "/api/relogio", {"dias": u_dias(espera(p)["cobrar_em"])})
            self.assertEqual(espera(p)["acao"], "cobrar")
            chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei"})
        e = espera(p)
        self.assertEqual(e["acao"], "decidir", e)
        chamar(p, "POST", "/api/relogio", {"dias": u_dias(e["cobrar_em"])})
        self.assertTrue(propostas(chamar(p, "GET", "/api/hoje")[1]).get(12, "").startswith("Encerrar a proposta?"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual_vencida(self):
        corpo = dict(PROPOSTA, validade="2026-12-10")
        passos = [["POST", "/api/clientes/12/proposta/rascunho", corpo], ["POST", "/api/clientes/12/proposta/email", {}]]
        p = apoio.painel()
        cv = [chamar(p, *x)[1] for x in passos][-1]["conversa_id"]
        passos += [["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 1}],
                   ["POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei"}],
                   ["GET", "/api/clientes/12"], ["GET", "/api/clientes"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        js = js_passos(passos)
        self.assertEqual(py[5]["espera_proposta"]["acao"], "rever")
        self.assertEqual(py[5], js[5])
        self.assertEqual(py[6], js[6])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        passos = [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}]]
        p = apoio.painel()
        res = [chamar(p, *x)[1] for x in passos]
        cv = res[-1]["conversa_id"]
        passos += [["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["GET", "/api/clientes/12"], ["GET", "/api/clientes"],
                   ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/clientes/12"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        js = js_passos(passos)
        for i in (3, 4, 6):
            self.assertEqual(py[i], js[i], passos[i])


if __name__ == "__main__":
    unittest.main()
