"""Tarefa 19, etapa 7 (auditor e revisor, 22/12): a promessa dita numa frase com termo sensível ("Melhoras da cirurgia, te
retorno amanhã") não virava combinado no WhatsApp, porque a frase saía antes de procurar a promessa. Agora a promessa é vista
no texto inteiro; o combinado guarda só o que é de negócio ("o que prometeu no WhatsApp"), nunca a parte pessoal. Servidor e
demonstração iguais."""
import json
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

TEXTO = "Oi, Joana! Melhoras da cirurgia, te retorno amanhã sobre o pedido."


class TestPromessaComPessoal(unittest.TestCase):
    def test_promessa_vira_combinado_sem_a_parte_pessoal(self):
        passos = [["POST", "/api/clientes/4/whatsapp", {"texto": TEXTO}], ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertIn("Promessa virou combinado até", r[0]["mensagem"])
                abertos = [k["texto"] for k in r[1]["combinados"]["nos"]["abertos"]]
                self.assertIn("Retornar a Joana: o que prometeu no WhatsApp", abertos)
                self.assertNotIn("cirurgia", json.dumps(r[1], ensure_ascii=False))

    def test_promessa_sem_parte_pessoal_segue_com_a_frase(self):
        passos = [["POST", "/api/clientes/4/whatsapp", {"texto": "Oi, Joana! Vou verificar o prazo e te retorno amanhã."}], ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                abertos = [k["texto"] for k in r[1]["combinados"]["nos"]["abertos"]]
                self.assertIn("Retornar a Joana: Vou verificar o prazo e te retorno amanhã.", abertos)

    def test_resposta_a_pergunta_pessoal_nao_guarda_a_frase(self):
        """Revisor (23/12): "Deu PT? Sim, te retorno amanhã." virava combinado com "Sim, te retorno amanhã.", a resposta a uma
        pergunta pessoal. A frase logo antes, pessoal e com pergunta, faz o combinado ficar "o que prometeu no WhatsApp"."""
        for texto in ("Deu PT? Sim, te retorno amanhã.", "Oi! Votou no PT? Claro. Te retorno amanhã."):
            passos = [["POST", "/api/clientes/4/whatsapp", {"texto": texto}], ["GET", "/api/clientes/4"]]
            for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
                with self.subTest(nome, texto=texto):
                    abertos = [k["texto"] for k in r[1]["combinados"]["nos"]["abertos"]]
                    self.assertIn("Retornar a Joana: o que prometeu no WhatsApp", abertos)

    def test_pergunta_de_negocio_antes_segue_com_a_frase(self):
        passos = [["POST", "/api/clientes/4/whatsapp", {"texto": "Chegou o pedido? Sim, te retorno amanhã com o prazo."}], ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                abertos = [k["texto"] for k in r[1]["combinados"]["nos"]["abertos"]]
                self.assertIn("Retornar a Joana: Sim, te retorno amanhã com o prazo.", abertos)

    def test_promessa_pessoal_nao_vira_pergunta_respondeu(self):
        """Revisor (23/12): o "o cliente respondeu?" lia a cópia guardada, sem a frase pessoal, e não via a promessa: perguntava
        se o cliente respondeu, quando a última mensagem só prometeu. Agora vale o combinado que a promessa criou."""
        passos = [["POST", "/api/clientes/4/escreveu", {"canal": "whatsapp"}], ["POST", "/api/clientes/4/whatsapp", {"texto": TEXTO}],
                  ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                e = r[2]["espera"]
                self.assertFalse(e["pergunta"])
                self.assertEqual(e["promessa"], "o que prometeu no WhatsApp")
                self.assertTrue(e["promessa_prazo"])


if __name__ == "__main__":
    unittest.main()
