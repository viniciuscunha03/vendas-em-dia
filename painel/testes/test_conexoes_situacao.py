"""Conexões (sobra d, 10/12): cada cartão diz se a conexão funciona hoje e quando leu pela última vez.
Tudo simulado: o texto diz "leitura de teste"; o selo e o aviso "Tudo simulado" já dizem o resto."""
import unittest

from testes import apoio


class TestConexoesSituacao(unittest.TestCase):
    def test_cada_conexao_diz_estado_e_ultima_leitura(self):
        p = apoio.painel()   # relógio em 07/12/2026 às 10:40
        _, r = apoio.chamar(p, "GET", "/api/conexoes")
        hora = p.sincronizado_em[11:16]
        self.assertTrue(hora)
        for s in r["sistemas"]:
            self.assertEqual(s["estado"], "simulado", s["chave"])
            self.assertEqual(s["situacao"], "Última leitura de teste: hoje, %s" % hora, s["chave"])
            self.assertNotIn("—", s["situacao"])
            self.assertNotIn("–", s["situacao"])
            self.assertNotIn("Simulado", s["situacao"])

    def test_desligada_diz_que_nao_le(self):
        p = apoio.painel()
        p.con["email"].estado = "desligado"
        _, r = apoio.chamar(p, "GET", "/api/conexoes")
        s = [x for x in r["sistemas"] if x["chave"] == "email"][0]
        self.assertEqual(s["situacao"], "Não lê nada.")

    def test_sem_leitura_ainda(self):
        p = apoio.painel()
        p.sincronizado_em = ""
        _, r = apoio.chamar(p, "GET", "/api/conexoes")
        for s in r["sistemas"]:
            self.assertEqual(s["situacao"], "Ainda sem leitura de teste.")


if __name__ == "__main__":
    unittest.main()
