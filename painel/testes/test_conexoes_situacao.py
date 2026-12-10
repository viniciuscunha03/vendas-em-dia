"""Conexões: cada cartão diz em palavras se a conexão funciona ("Funcionando" ou o problema) e a hora da SUA
última resposta (10/12 14h, pedido da vendedora às 12h: antes todas mostravam a mesma hora, igual ao rodapé, e
nenhuma dizia "está funcionando"). No WhatsApp, sem a palavra "leitura" (confunde com abrir a conversa).
Tudo simulado: o texto diz "de teste"; o selo e o aviso "Tudo simulado" já dizem o resto."""
import unittest
from datetime import datetime, timedelta

from testes import apoio


def sistemas(p):
    _, r = apoio.chamar(p, "GET", "/api/conexoes")
    return {s["chave"]: s for s in r["sistemas"]}


class TestConexoesSituacao(unittest.TestCase):
    def test_lidas_dizem_funcionando_e_a_propria_hora(self):
        p = apoio.painel()   # relógio em 07/12/2026 às 10:40
        r = sistemas(p)
        for chave in ("pedidos", "email", "agenda", "sugestoes"):
            s = r[chave]
            self.assertEqual(s["estado"], "simulado", chave)
            self.assertEqual(s["funciona"], "Funcionando (dados de teste)", chave)
            self.assertEqual(s["situacao"], "Última leitura: hoje, %s" % p.lidos[chave][11:16], chave)
        for s in r.values():
            for t in (s["funciona"], s["situacao"]):
                self.assertNotIn("—", t)
                self.assertNotIn("–", t)
                self.assertNotIn("Simulado", t)

    def test_cada_conexao_tem_a_sua_hora(self):
        p = apoio.painel()
        p.lidos["email"] = "2026-12-07T09:15:00"
        p.lidos["agenda"] = "2026-12-06T18:02:00"
        r = sistemas(p)
        self.assertEqual(r["email"]["situacao"], "Última leitura: hoje, 09:15")
        self.assertEqual(r["agenda"]["situacao"], "Última leitura: 06/12, 18:02")
        self.assertNotEqual(r["email"]["situacao"], r["pedidos"]["situacao"])

    def test_whatsapp_sem_leitura_e_com_a_hora_da_ultima_conversa_aberta(self):
        p = apoio.painel()
        w = sistemas(p)["mensageria"]
        self.assertEqual(w["funciona"], "Funcionando (dados de teste)")
        self.assertEqual(w["situacao"], "Ainda nenhuma conversa aberta.")
        self.assertNotIn("leitura", w["situacao"].lower())
        # abrir uma conversa mais tarde muda só a hora do WhatsApp
        cid = [c for c in p.reg.todos("contatos") if c["telefone"] and not c["nao_chamar"]][0]["id"]
        p.desloc_dias = 0
        base = p.relogio
        p.relogio = lambda: base() + timedelta(minutes=17)
        p.whatsapp_abrir(cid, {"texto": "Oi, tudo bem?"})
        r = sistemas(p)
        self.assertEqual(r["mensageria"]["situacao"], "Última conversa aberta: hoje, 10:57")
        self.assertNotIn("leitura", r["mensageria"]["situacao"].lower())
        self.assertEqual(r["pedidos"]["situacao"], "Última leitura: hoje, 10:40")

    def test_hubspot_diz_que_ainda_nao_e_usada(self):
        s = sistemas(apoio.painel())["crm_externo"]
        self.assertEqual(s["funciona"], "Ainda não usada")
        self.assertEqual(s["situacao"], "Não lê nem grava nada por enquanto.")

    def test_desligada_diz_o_problema(self):
        p = apoio.painel()
        p.con["email"].estado = "desligado"
        s = sistemas(p)["email"]
        self.assertEqual((s["funciona"], s["situacao"]), ("Desligada", "Não lê nada."))

    def test_sem_resposta_ainda_diz_o_problema(self):
        p = apoio.painel()
        p.lidos = {}
        r = sistemas(p)
        for chave in ("pedidos", "email", "agenda", "sugestoes"):
            self.assertEqual(r[chave]["funciona"], "Ainda não respondeu", chave)
            self.assertEqual(r[chave]["situacao"], "Ainda sem leitura.", chave)

    # 10/12 15h (sobra da vendedora): "Simulado" e "Funcionando" juntos confundiam; a ideia de teste aparece uma vez só
    def test_teste_dito_uma_vez_so(self):
        for s in sistemas(apoio.painel()).values():
            junto = (s["funciona"] + " " + s["situacao"]).lower()
            self.assertLessEqual(junto.count("teste"), 1, s["chave"])
            self.assertNotIn("simulado", junto)


class TestConexoesResumo(unittest.TestCase):
    """10/12 15h (sobra da vendedora): uma frase no topo diz se está tudo certo hoje, dos mesmos dados dos cartões."""

    def resumo(self, p):
        return apoio.chamar(p, "GET", "/api/conexoes")[1]["resumo"]

    def test_tudo_certo(self):
        r = self.resumo(apoio.painel())
        self.assertTrue(r["ok"])
        # 10/12 17h (vendedora): "HubSpot ainda não é usado" confundia; a frase do topo não fala da conexão sem uso
        self.assertEqual(r["texto"], "Tudo funcionando hoje.")
        self.assertNotIn("HubSpot", r["texto"])

    def test_uma_precisa_de_atencao(self):
        p = apoio.painel()
        p.con["email"].estado = "desligado"
        r = self.resumo(p)
        self.assertFalse(r["ok"])
        nome = sistemas(p)["email"]["sistema"]
        self.assertEqual(r["texto"], "1 conexão precisa de atenção: %s (desligada)." % nome)

    def test_duas_precisam_de_atencao(self):
        p = apoio.painel()
        p.con["email"].estado = "desligado"
        del p.lidos["agenda"]
        r = self.resumo(p)
        s = sistemas(p)
        self.assertEqual(r["texto"], "2 conexões precisam de atenção: %s (desligada) e %s (ainda não respondeu)."
                         % (s["email"]["sistema"], s["agenda"]["sistema"]))
        for t in ("—", "–"):
            self.assertNotIn(t, r["texto"])


if __name__ == "__main__":
    unittest.main()
