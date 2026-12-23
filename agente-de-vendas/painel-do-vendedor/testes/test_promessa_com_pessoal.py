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


if __name__ == "__main__":
    unittest.main()
