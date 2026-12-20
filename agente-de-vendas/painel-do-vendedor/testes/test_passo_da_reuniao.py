"""Descoberta de 16/12, defeito 6, e sobras da usuária: confirmar a reunião não apaga o próximo passo que a conversa não tratou;
"não quero levar" fecha o Falta levar para a ficha; a resposta pronta avisa do contato de hoje. Demonstração igual."""
import os
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

CANTINA = "cantina-da-nonna-2026-12-03.txt"
CAIXAS = "Dar retorno sobre a entrega atrasada do pedido 1011 e as 50 caixas que faltaram"
TABELA = "Enviar tabela e sugestão de pedido"
AURORA = [["POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True}],
          ["POST", "/api/reunioes/1/analisar", {}], ["GET", "/api/pos/1"]]
SO_TAREFA = ["POST", "/api/pos/1/confirmar", {"campos": {"tarefa": {"titulo": TABELA, "data": "2026-12-09"}}, "quais": ["tarefa"]}]
RESOLVEU = ["POST", "/api/clientes/1/proximo", {"feito": True, "proximo_passo": TABELA, "proximo_data": "2026-12-09"}]
FICHA = ["GET", "/api/clientes/1"]


class TestPassoDaReuniao(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def pedir(self, *passos):
        for x in passos:
            st, r = chamar(self.p, *x)
            self.assertEqual(st, 200, r)
        return r

    def passo(self, cid=1):
        f = self.pedir(["GET", "/api/clientes/%d" % cid])
        return f["proximo_passo"], f["proximo_data"]

    def test_o_passo_que_a_reuniao_nao_tratou_continua(self):
        r = self.pedir(*AURORA, SO_TAREFA)
        self.assertEqual(self.passo(), (CAIXAS, "2026-12-07"))
        self.assertEqual(r["cumprir"]["depois"], {"passo": TABELA, "data": "2026-12-09"})
        self.assertTrue(r["mensagem"].endswith("O próximo passo da ficha continua: " + CAIXAS))
        self.assertIn(TABELA, [t["titulo"] for t in self.pedir(FICHA)["tarefas"]])  # a tarefa nova não se perde

    def test_resolveu_troca_pelo_passo_da_reuniao(self):
        r = self.pedir(*AURORA, SO_TAREFA, RESOLVEU)
        self.assertEqual(r["mensagem"], "Próximo passo feito. Agora: " + TABELA + ". O problema aberto continua na ficha")
        self.assertEqual(self.passo(), (TABELA, "2026-12-09"))
        self.pedir(["POST", "/api/desfazer", {}])
        self.assertEqual(self.passo(), (CAIXAS, "2026-12-07"))

    def test_resolveu_nao_apaga_o_passo_escrito_depois(self):
        self.pedir(*AURORA, SO_TAREFA, ["POST", "/api/clientes/1/proximo", {"proximo_passo": "Cobrar a fábrica", "proximo_data": "2026-12-08"}])
        st, r = chamar(self.p, RESOLVEU[0], RESOLVEU[1], dict(RESOLVEU[2], de=CAIXAS))
        self.assertEqual((st, r["erro"]), (409, "O próximo passo mudou. Confira na ficha."))
        self.assertEqual(self.passo(), ("Cobrar a fábrica", "2026-12-08"))
        self.assertEqual(self.pedir(["GET", "/api/pos/1"])["proximo_passo"], "Cobrar a fábrica")

    def test_mesmo_assunto_ou_sem_passo_troca_direto(self):
        # o Mercado Sol já tinha "Confirmar a reposição de dezembro"; a reunião traz "Confirmar reposição de dezembro"
        sol = ["POST", "/api/pos/6/confirmar", {"campos": {"tarefa": {"titulo": "Confirmar reposição de dezembro", "data": "2026-12-15"}}, "quais": ["tarefa"]}]
        self.assertNotIn("cumprir", self.pedir(sol))
        self.assertEqual(self.passo(5), ("Confirmar reposição de dezembro", "2026-12-15"))
        self.pedir(["POST", "/api/clientes/1/proximo", {"proximo_passo": "", "proximo_data": ""}])
        self.assertNotIn("cumprir", self.pedir(*AURORA, SO_TAREFA))
        self.assertEqual(self.passo(), (TABELA, "2026-12-09"))

    def test_nao_levar_nada_para_a_ficha(self):
        shutil.copy(os.path.join(apoio.RAIZ, "reunioes", "entrada", CANTINA), self.p.pasta().entrada)
        arq = {"nome": CANTINA, "consentimento": True, "cliente_id": 13}
        eid = self.pedir(["POST", "/api/reunioes/registrar", arq])["id"]
        self.pedir(["POST", "/api/reunioes/%d/analisar" % eid, {}])
        c = self.pedir(["GET", "/api/pos/%d" % eid])["sugestao"]["conteudo"]
        self.pedir(["POST", "/api/pos/%d/confirmar" % eid, {"campos": {"resumo": c["resumo"]}, "quais": ["resumo"], "encerrar": True}])
        linha = len(self.pedir(["GET", "/api/clientes/13"])["linha"])
        r = self.pedir(["POST", "/api/pos/%d/ficha" % eid, {"dispensar": True}])
        self.assertEqual((r["mensagem"], r["entrou"]), ("Certo. Na ficha fica só o registro da reunião", []))
        self.assertIn("ficha", self.pedir(["GET", "/api/pos/%d" % eid])["sugestao"]["gravados"])
        self.assertEqual(len(self.pedir(["GET", "/api/clientes/13"])["linha"]), linha)
        self.pedir(["POST", "/api/desfazer", {}])
        self.assertNotIn("ficha", self.pedir(["GET", "/api/pos/%d" % eid])["sugestao"]["gravados"])

    def conversa_da(self, cid):
        return next(c["id"] for g in self.pedir(["GET", "/api/caixa"])["grupos"] for c in g["conversas"] if c["cliente"] and c["cliente"]["id"] == cid)

    def test_resposta_avisa_do_contato_de_hoje(self):
        cv = ["GET", "/api/caixa/%d" % self.conversa_da(6)]
        self.assertEqual(self.pedir(cv)["falou_hoje"], "")
        self.pedir(["POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "sem_resposta"}])
        self.assertEqual(self.pedir(cv)["falou_hoje"], "")
        self.pedir(["POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "respondeu"}])
        self.assertEqual(self.pedir(cv)["falou_hoje"], "ligação, às 10:40")

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        cv = self.conversa_da(6)
        passos = AURORA + [SO_TAREFA, FICHA, ["GET", "/api/pos/1"], [RESOLVEU[0], RESOLVEU[1], dict(RESOLVEU[2], de=CAIXAS)], FICHA, ["GET", "/api/hoje"], ["GET", "/api/numeros"],
                           ["POST", "/api/pos/6/confirmar", {"campos": {"tarefa": {"titulo": "Confirmar reposição de dezembro", "data": "2026-12-15"}}, "quais": ["tarefa"]}],
                           ["GET", "/api/clientes/5"], ["POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "respondeu"}], ["GET", "/api/caixa/%d" % cv]]
        for x, py, js in zip(passos, [self.pedir(x) for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
