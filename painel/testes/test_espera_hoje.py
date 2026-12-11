"""Tarefa 10, etapa 4 (sessão das 13h30 de 11/12): em Tarefas (e no cartão Agora, que sai dela), os e-mails para
responder vêm na ordem de quem espera há mais tempo, a mesma da Caixa. Antes vinham do mais novo para o mais velho.
Servidor e demonstração iguais (a paridade de /api/hoje está em test_paridade.py). Só dados fictícios."""
import unittest

from testes import apoio
from testes.apoio import chamar


class TestEsperaNoHoje(unittest.TestCase):
    def test_emails_do_hoje_na_ordem_da_caixa(self):
        p = apoio.painel()
        bloco = [b for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails"][0]
        hoje = [i["id"] for i in bloco["itens"]]
        caixa = ["m-%d" % c["id"] for c in chamar(p, "GET", "/api/caixa")[1]["grupos"][0]["conversas"]]
        self.assertGreater(len(hoje), 2)
        self.assertEqual(hoje, [x for x in caixa if x in hoje])
        self.assertEqual(hoje[0], "m-4")  # Loja Ninho, esperando desde 04/12

    def test_linha_diz_ha_quanto_tempo_espera(self):
        # usuária de teste (11/12, 15h58): "em Tarefas não sei há quanto tempo cada um espera sem abrir"
        p = apoio.painel()
        bloco = [b for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails"][0]
        caixa = {"m-%d" % c["id"]: c["espera_real"]["rotulo"] for c in chamar(p, "GET", "/api/caixa")[1]["grupos"][0]["conversas"] if c["espera_real"]}
        self.assertEqual({i["id"]: i["selo"] for i in bloco["itens"]}, {k: v for k, v in caixa.items() if k in {i["id"] for i in bloco["itens"]}})


if __name__ == "__main__":
    unittest.main()
