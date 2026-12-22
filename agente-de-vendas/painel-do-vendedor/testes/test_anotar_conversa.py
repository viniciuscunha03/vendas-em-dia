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

    def test_so_o_registro_de_hoje_marcado_em_tarefas(self):
        passos = [["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Falei."}],
                  ["POST", "/api/atividades/1/conversa", {"texto": "x"}], ["POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[1]["erro"], "Esse registro não pode mais ser anotado. Use Registrar contato na ficha.")
                self.assertNotIn("anotar", r[2])


if __name__ == "__main__":
    unittest.main()
