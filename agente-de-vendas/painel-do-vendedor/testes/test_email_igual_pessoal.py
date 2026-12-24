"""Tarefa 19, etapa 7 (auditor e revisor, 22/12): dois e-mails que só mudam na parte pessoal tinham a mesma cópia guardada (a
parte pessoal sai dela), e o segundo era barrado como "já enviado hoje". Agora o painel compara a marca do texto inteiro, que
fica só na memória do programa e nunca é gravada. O mesmo texto inteiro, duas vezes, segue barrado. Servidor e demonstração."""
import json
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

A = "Oi, Fernanda! Melhoras da cirurgia. Segue a tabela das caixas."
B = "Oi, Fernanda! Melhoras da quimioterapia. Segue a tabela das caixas."


class TestEmailIgualPessoal(unittest.TestCase):
    def test_so_muda_a_parte_pessoal_sai(self):
        passos = [["POST", "/api/caixa/4/enviar", {"corpo": A}], ["POST", "/api/caixa/4/enviar", {"corpo": B}],
                  ["POST", "/api/caixa/4/enviar", {"corpo": B}], ["GET", "/api/caixa/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertTrue(r[0].get("ok"), r[0])
                self.assertTrue(r[1].get("ok"), r[1])  # só a parte pessoal mudou: sai
                self.assertIn("já foi enviado hoje", r[2].get("erro", ""))  # o mesmo texto inteiro: barrado
                guardado = json.dumps(r[3], ensure_ascii=False)
                self.assertNotIn("cirurgia", guardado)
                self.assertNotIn("quimioterapia", guardado)


if __name__ == "__main__":
    unittest.main()
