"""Usuária de teste (15/12, ficha da Aurora): "resolvo a reclamação e esqueço a venda". Feito o próximo passo, a ficha lembra o
passo seguinte que já estava na base de clientes (a cotação de 1000 caixas). Só sugere; ela marca com um toque."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

FICHA = ["GET", "/api/clientes/1"]
FALEI = ["POST", "/api/clientes/1/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Falei."}]
COTACAO = {"passo": "Responder a cotação de 1000 caixas para presente sugerindo a quantidade que a loja gira", "data": "2026-12-11", "data_rotulo": "11/12"}
MARCAR = ["POST", "/api/clientes/1/proximo", {"proximo_passo": COTACAO["passo"], "proximo_data": COTACAO["data"]}]


class TestPassoSeguinte(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def seguinte(self, cid=1):
        return chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["passo_seguinte"]

    def test_aparece_so_depois_de_feito_o_primeiro(self):
        self.assertIsNone(self.seguinte())
        chamar(self.p, *FALEI)
        self.assertEqual(self.seguinte(), COTACAO)
        chamar(self.p, *MARCAR)
        self.assertIsNone(self.seguinte())

    def test_o_que_ja_foi_proximo_passo_nao_volta(self):
        chamar(self.p, *FALEI)
        chamar(self.p, *MARCAR)
        self.p.desloc_dias = 4  # 11/12, o dia da cotação
        chamar(self.p, *FALEI)
        self.assertIsNone(self.seguinte())

    def test_passado_o_dia_nao_sugere(self):
        chamar(self.p, *FALEI)
        self.p.desloc_dias = 5
        self.assertIsNone(self.seguinte())

    def test_quem_pediu_para_nao_ser_chamado_e_encerrado_nao_ganham(self):
        chamar(self.p, *FALEI)
        for campo, valor in (("nao_chamar", 1), ("etapa", "Encerrado")):
            with self.subTest(campo), self.p.reg.grupo("teste"):
                antes = self.p.reg.um("contatos", 1)[campo]
                self.p.reg.atualizar("contatos", 1, {campo: valor})
                self.assertIsNone(self.p.passo_seguinte(self.p.reg.um("contatos", 1)))
                self.p.reg.atualizar("contatos", 1, {campo: antes})

    def test_dado_sensivel_nao_aparece(self):
        chamar(self.p, *FALEI)
        self.p.crm["marta@emporioaurora.example"]["seguintes"] = [{"passo": "Perguntar do tratamento de câncer", "data": "2026-12-11"}]
        self.assertIsNone(self.seguinte())

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [FICHA, FALEI, FICHA, MARCAR, FICHA, ["GET", "/api/clientes/4"]]
        py = [chamar(self.p, *x)[1] for x in passos]
        js = js_passos(passos)
        self.assertEqual([x.get("passo_seguinte") for x in py], [x.get("passo_seguinte") for x in js])
        self.assertEqual(js[2]["passo_seguinte"], COTACAO)


if __name__ == "__main__":
    unittest.main()
