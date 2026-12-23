"""Usuária de teste (21/12): o Respondeu do cartão Agora não pedia o que conversaram. A resposta traz o registro que dá para
anotar; o texto entra nele, com Desfazer, e passa pelo filtro de dado sensível. Servidor e demonstração iguais."""
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

RESPONDEU = ["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu: Casa Pimenta"}]


class TestAnotarConversa(unittest.TestCase):
    def test_respondeu_oferece_anotar_e_o_texto_vai_para_a_ficha(self):
        aid = py_passos([RESPONDEU])[0]["anotar"]
        passos = [RESPONDEU, ["POST", "/api/atividades/%d/conversa" % aid, {"texto": "Vai fechar o pedido de janeiro na sexta."}],
                  ["GET", "/api/clientes/4"], ["POST", "/api/desfazer", {}], ["GET", "/api/clientes/4"],
                  ["POST", "/api/atividades/%d/conversa" % aid, {"texto": ""}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[0]["anotar"], aid)
                self.assertEqual(r[1]["mensagem"], "Conversa anotada na ficha")
                corpo = [a["corpo"] for a in r[2]["linha"] if a.get("id") == aid or (a.get("corpo") or "").startswith("Vai fechar")]
                self.assertTrue(corpo and corpo[0].startswith("Vai fechar o pedido de janeiro na sexta.\n\nMarcado em Tarefas"), corpo)
                self.assertFalse([a for a in r[4]["linha"] if (a.get("corpo") or "").startswith("Vai fechar")])
                self.assertEqual(r[5]["erro"], "Preencha o texto.")

    def test_parte_pessoal_sai_e_ela_fica_sabendo(self):
        """Revisor (22/12): a frase pessoal saía calada, e o "vai fechar na sexta" junto dela. Agora o aviso diz. O mesmo no
        Registrar contato da ficha, que gravava o dado sensível inteiro (limite 8 do agente)."""
        aid = py_passos([RESPONDEU])[0]["anotar"]
        frase = "Ela contou que está fazendo quimioterapia. Vai fechar o pedido na sexta."
        passos = [RESPONDEU, ["POST", "/api/atividades/%d/conversa" % aid, {"texto": frase}],
                  ["POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": frase}], ["GET", "/api/clientes/4"],
                  ["GET", "/api/clientes/5"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertTrue(r[1]["mensagem"].startswith("Conversa anotada na ficha. Uma parte pessoal saiu do texto"), r[1]["mensagem"])
                self.assertIn("Uma parte pessoal saiu do texto", r[2]["mensagem"])
                corpos = [a.get("corpo") or "" for a in r[3]["linha"] + r[4]["linha"]]
                self.assertFalse([c for c in corpos if "quimioterapia" in c], corpos)
                self.assertTrue([c for c in corpos if "Vai fechar o pedido na sexta." in c])

    def test_data_anotada_vira_oferta_de_retorno(self):
        """Usuária de teste (22/12): anotou "ligar na sexta" e o aviso não oferecia marcar essa data. Agora oferece, com a frase
        como próximo passo; aceitar grava o retorno. Sem data, ou com a data só na frase pessoal, não oferece."""
        from datetime import date, timedelta
        from testes import apoio
        hoje = date.fromisoformat(apoio.painel().hoje())
        sexta = (hoje + timedelta(days=(4 - hoje.weekday()) % 7 or 7)).isoformat()
        aid = py_passos([RESPONDEU])[0]["anotar"]
        conv = "/api/atividades/%d/conversa" % aid
        passos = [RESPONDEU, ["POST", conv, {"texto": "Gostou da tabela. Pediu para ligar na sexta."}],
                  ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Pediu para ligar na sexta.", "proximo_data": sexta}],
                  ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[1]["marcar"], {"contato_id": 4, "passo": "Pediu para ligar na sexta.", "data": sexta,
                                                  "troca": "",
                                                  "data_rotulo": "sexta, %s/%s" % (sexta[8:10], sexta[5:7])})
                self.assertEqual((r[3]["proximo_passo"], r[3]["proximo_data"]), ("Pediu para ligar na sexta.", sexta))
        # revisor (23/12): data que já passou (sem ano, ia para o ano seguinte), "passado" e data a mais de 60 dias não oferecem
        ontem = (hoje - timedelta(days=1)).strftime("%d/%m")
        longe = (hoje + timedelta(days=61)).strftime("%d/%m/%Y")
        # revisor (23/12): com próximo passo na ficha, a oferta diz qual sai
        passos = [RESPONDEU, ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Mandar a tabela nova", "proximo_data": sexta}],
                  ["POST", conv, {"texto": "Pediu para ligar na sexta."}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome, caso="troca"):
                self.assertEqual(r[2]["marcar"]["troca"], "Mandar a tabela nova")
        for texto in ("Gostou da tabela.", "Ela foi para o hospital na sexta.", "Fechou hoje.", "Ela comprou dia %s." % ontem,
                      "Recebeu a tabela 15/11 e gostou.", "Falei com ela no domingo passado.", "Volta a comprar em %s." % longe):
            passos = [RESPONDEU, ["POST", conv, {"texto": texto}]]
            for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
                with self.subTest(nome, texto=texto):
                    self.assertNotIn("marcar", r[1])

    def test_so_o_registro_de_hoje_marcado_em_tarefas(self):
        passos = [["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Falei."}],
                  ["POST", "/api/atividades/1/conversa", {"texto": "x"}], ["POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[1]["erro"], "Esse registro não pode mais ser anotado. Use Registrar contato na ficha.")
                self.assertNotIn("anotar", r[2])


if __name__ == "__main__":
    unittest.main()
