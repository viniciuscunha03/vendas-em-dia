"""Tarefa 16, item 4 (rodada das 18h de 10/12): a revisão da conversa do Ateliê Margarida mostra o que vai
para a ficha e a vendedora confere: etapa Em conversa (o cliente não tem negócio aberto), lado pessoal
"a confirmar", a tarefa antiga dizendo que a visita de 10/12 já foi marcada e o lembrete da promoção de
aniversário de 11/12 como lembrete, não tarefa (cenarios/gabaritos/2026-12-03-atelie-margarida.md).
E o aviso da análise de exemplo não fala em "texto colado" quando a conversa veio da pasta.
Servidor e demonstração iguais (paridade em test_analise_atelie.py). Só dados fictícios."""
import json
import os
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_analise_atelie import ATELIE, ENTRADA, registrar_e_analisar

WEB = os.path.join(apoio.RAIZ, "web", "js", "05-funil-pos.js")


class TestFichaDaAnalise(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % registrar_e_analisar(self.p))[1]
        self.f = self.pos["ficha"]

    def test_etapa_em_conversa_sem_negocio(self):
        self.assertIsNone(self.pos["negocio"])
        self.assertEqual(self.f["etapa"], {"atual": "Novo contato", "sugerida": "Em conversa"})

    def test_lado_pessoal_a_confirmar(self):
        self.assertTrue(any("Alice" in x and "05/12" in x for x in self.f["pessoal"]))
        self.assertTrue(any("11/12" in x and "Simone" in x for x in self.f["pessoal"]))

    def test_tarefa_antiga_diz_que_a_visita_ja_foi_marcada(self):
        ta = self.f["tarefa_antiga"]
        self.assertEqual(ta["titulo"], "Mandar a tabela e marcar uma visita")
        self.assertIn("já foi marcada para 10/12", ta["nota"])
        self.assertIn("04/12", ta["nota"])

    def test_promocao_de_aniversario_e_lembrete_nao_tarefa(self):
        self.assertTrue(any("11/12" in x and "10/12" in x for x in self.f["lembretes"]))
        textos = [x["texto"].lower() for x in self.pos["sugestao"]["conteudo"]["combinados"]]
        self.assertFalse(any("aniversário" in t or "promoção" in t for t in textos))
        tudo = json.dumps(self.f, ensure_ascii=False).lower()
        for proibido in ("anos", "idade", "parabéns", "parabens"):
            self.assertNotIn(proibido, tudo)

    def test_origem_da_pasta(self):
        self.assertEqual(self.pos["transcricao_origem"], "pasta")

    def test_tela_mostra_a_ficha_e_troca_o_aviso(self):
        with open(WEB, encoding="utf-8") as f:
            js = f.read()
        self.assertIn("blocoFicha(r.ficha, id, r.cliente, gravados, false)", js)  # revisão: o bloco vai junto no Confirmar tudo
        self.assertIn("Lembrete (não é tarefa)", js)
        self.assertIn("Lado pessoal: marque o que guardar", js)  # sessão das 13h30 de 11/12: marcar e levar já confirma
        self.assertIn('origemTexto === "colado"', js)
        self.assertIn("o assistente não lê a conversa", js)


class TestSemFichaQuandoNaoHaAnalise(unittest.TestCase):
    def test_reuniao_sem_sugestao(self):
        p = apoio.painel()
        self.assertIsNone(p.ficha_da_analise(None, None, None))


if __name__ == "__main__":
    unittest.main()
