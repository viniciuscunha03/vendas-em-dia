"""Sobra da usuária de teste (13/12 e 14/12), sessão das 10h de 14/12: depois de Confirmar tudo, nada dizia o que virou
das tarefas que já estavam abertas antes da conversa da Cantina da Nonna. Agora cada uma fica anotada na linha do tempo
da ficha ("Tarefa de antes da conversa"), com o que virou dela, e o aviso diz isso. A do Estoque diz que é do Estoque.
Bate com cenarios/gabaritos/2026-12-03-cantina-da-nonna.md: a ligação foi feita; "Separar as 40 caixas" segue aberta.
Servidor e demonstração iguais (a paridade da Cantina está em test_confirmar_leva_ficha.py). Só dados fictícios."""
import os
import shutil
import unittest

from servidor import nucleo
from testes import apoio
from testes.apoio import chamar
from testes.test_confirmar_leva_ficha import CANTINA, ENTRADA, cid_cantina, pedido_confirmar_tudo


class TestTarefasAntigasNaFicha(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = cid_cantina(self.p)
        shutil.copy(os.path.join(ENTRADA, CANTINA), self.p.pasta().entrada)
        r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": CANTINA, "cliente_id": self.cid, "consentimento": True})[1]
        self.eid = r["id"]
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % self.eid, {})
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]

    def anotadas(self):
        linha = chamar(self.p, "GET", "/api/clientes/%d" % self.cid)[1]["linha"]
        return [a["corpo"] for a in linha if a["titulo"] == "Tarefa de antes da conversa"]

    def test_confirmar_tudo_diz_o_que_virou_das_tarefas_abertas(self):
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid,
                       pedido_confirmar_tudo(self.pos, {"etapa": True, "dados": [0], "pessoal": [], "lembretes": [0]}))
        self.assertEqual(st, 200)
        self.assertIn("o que virou das 2 tarefas de antes da conversa", r["mensagem"])
        anotadas = self.anotadas()
        self.assertEqual(len(anotadas), 2, anotadas)
        # revisor (14/12): na linha do tempo, na mesma ordem da revisão
        self.assertTrue(anotadas[0].startswith("Ligar e reconhecer a troca atrasada das 40 caixas. Feita nesta ligação"), anotadas)
        self.assertTrue(anotadas[1].startswith("Separar as 40 caixas (Estoque). Segue aberta"), anotadas)
        self.assertIn("Combinados", anotadas[1])

    def test_desfazer_tira_as_anotacoes(self):
        chamar(self.p, "POST", "/api/pos/%d/ficha" % self.eid, {"etapa": True})
        self.assertEqual(len(self.anotadas()), 2)
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual(self.anotadas(), [])

    def test_segundo_toque_nao_duplica(self):
        chamar(self.p, "POST", "/api/pos/%d/ficha" % self.eid, {"etapa": True})
        chamar(self.p, "POST", "/api/pos/%d/ficha" % self.eid, {"etapa": True})
        self.assertEqual(len(self.anotadas()), 2)

    def test_despacho_diz_que_e_do_estoque(self):
        despacho = [x["texto"] for x in self.pos["sugestao"]["conteudo"]["combinados"] if x["texto"].startswith("Despachar")]
        self.assertEqual(len(despacho), 1)
        self.assertIn("o Estoque faz", despacho[0])

    def test_frase_das_tarefas_antigas(self):
        ta = {"titulo": "A", "nota": "Feita.", "outras": [{"titulo": "B", "nota": ""}, {"titulo": " ", "nota": "x"}]}
        self.assertEqual(nucleo.textos_tarefas_antigas(ta), ["A. Feita.", "B"])
        self.assertEqual(nucleo.textos_tarefas_antigas(None), [])


if __name__ == "__main__":
    unittest.main()
