"""Usuária de teste (26/12): registrou a ligação com Respondeu e a linha do tempo da ficha dizia só "Ligação".
O contato de hoje diz Hoje, não a data. O contato registrado só com o tipo no título diz o resultado ("Ligação, respondeu"; "Ligação, sem resposta"); WhatsApp
e e-mail só com Respondeu, porque sem resposta logo depois de mandar é o normal. Servidor e demonstração iguais.
Só dados fictícios."""
import shutil
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

PIMENTA = 4


def passos(tipo, resultado):
    return [["POST", "/api/clientes/%d/registrar" % PIMENTA, {"tipo": tipo, "resultado": resultado, "texto": "", "proximo_passo": "", "proximo_data": ""}],
            ["GET", "/api/clientes/%d" % PIMENTA]]


def titulo(respostas):
    return respostas[-1]["linha"][0]["titulo"]


CASOS = [("ligacao", "respondeu", "Ligação, respondeu"), ("ligacao", "sem_resposta", "Ligação, sem resposta"),
         ("whatsapp", "respondeu", "WhatsApp, respondeu"), ("whatsapp", "sem_resposta", "WhatsApp"),
         ("email", "respondeu", "E-mail, respondeu"), ("anotacao", "", "Anotação")]


class TestLinhaResultado(unittest.TestCase):
    def test_servidor(self):
        for tipo, res, esperado in CASOS:
            with self.subTest(tipo=tipo, resultado=res):
                self.assertEqual(titulo(py_passos(passos(tipo, res))), esperado)

    def test_contato_de_hoje_diz_hoje(self):
        # usuária de teste (26/12): o contato de agora dizia "07/12"
        self.assertEqual(py_passos(passos("ligacao", "respondeu"))[-1]["linha"][0]["quando_rotulo"], "Hoje")

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_demonstracao_diz_hoje(self):
        self.assertEqual(js_passos(passos("ligacao", "respondeu"))[-1]["linha"][0]["quando_rotulo"], "Hoje")

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_demonstracao_igual(self):
        for tipo, res, esperado in CASOS:
            with self.subTest(tipo=tipo, resultado=res):
                self.assertEqual(titulo(js_passos(passos(tipo, res))), esperado)


if __name__ == "__main__":
    unittest.main()
