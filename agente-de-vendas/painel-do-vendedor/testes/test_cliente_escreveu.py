"""Tarefa 9, etapas 3 e 4: "Cliente escreveu" em um toque (espera marcada à mão) e, depois do envio,
"Respondeu? Sim / Não / Depois". "Estamos verificando" não conta como resposta. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import util as u
from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal


class TestClienteEscreveu(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = self.p.reg.todos("contatos", "telefone<>'' AND nao_chamar=0")[0]["id"]

    def ok(self, metodo, caminho, corpo=None):
        st, r = chamar(self.p, metodo, caminho, corpo)
        self.assertEqual(st, 200, r)
        return r

    def ficha(self):
        return self.ok("GET", "/api/clientes/%d" % self.cid)

    def escreveu(self):
        return self.ok("POST", "/api/clientes/%d/escreveu" % self.cid, {"canal": "whatsapp"})

    def mandar(self, texto):
        return self.ok("POST", "/api/clientes/%d/whatsapp" % self.cid, {"texto": texto})

    def responder(self, r):
        return chamar(self.p, "POST", "/api/clientes/%d/respondeu" % self.cid, {"resposta": r})

    def test_um_toque_marca_espera_a_mao_com_hora(self):
        self.assertIsNone(self.ficha()["espera"])
        r = self.escreveu()
        self.assertTrue(r["desfazer"])
        e = self.ficha()["espera"]
        self.assertEqual(e["hora"], self.p.agora()[11:16])
        self.assertFalse(e["pergunta"])
        t = self.p.reg.um("atividades", e["tarefa_id"])
        self.assertEqual((t["tipo"], t["origem"], t["vence"], t["feito"]), ("tarefa", "mao", self.p.hoje(), 0))
        self.assertIn("Espera marcada por você", t["corpo"])
        self.assertNotIn("leu", t["corpo"].lower())

    def test_entra_no_hoje(self):
        self.escreveu()
        hoje = json.dumps(self.ok("GET", "/api/hoje"), ensure_ascii=False)
        self.assertIn("Responder a ", hoje)

    def test_segundo_toque_nao_duplica(self):
        self.escreveu()
        n = len(self.p.reg.todos("atividades"))
        self.assertFalse(self.escreveu()["desfazer"])
        self.assertEqual(len(self.p.reg.todos("atividades")), n)

    def test_desfazer_tira_a_espera(self):
        self.escreveu()
        self.ok("POST", "/api/desfazer")
        self.assertIsNone(self.ficha()["espera"])

    def test_respondeu_sim_tira_da_espera(self):
        self.escreveu()
        self.assertFalse(self.ficha()["espera"]["pergunta"])  # antes do envio não pergunta
        self.mandar("Oi! Chegou sim, segue o código de rastreio: AB123.")
        self.assertTrue(self.ficha()["espera"]["pergunta"])
        st, r = self.responder("sim")
        self.assertEqual(st, 200, r)
        self.assertIsNone(self.ficha()["espera"])

    def test_nao_continua_esperando_sem_perguntar_de_novo(self):
        self.escreveu()
        self.mandar("Oi! Me manda a foto da caixa?")
        self.assertEqual(self.responder("nao")[0], 200)
        e = self.ficha()["espera"]
        self.assertIsNotNone(e)
        self.assertFalse(e["pergunta"])
        self.mandar("Recebi a foto, obrigada. A troca sai amanhã.")
        self.assertTrue(self.ficha()["espera"]["pergunta"])

    def test_depois_pergunta_no_dia_seguinte(self):
        self.escreveu()
        self.mandar("Oi! Segue a tabela nova.")
        self.assertEqual(self.responder("depois")[0], 200)
        e = self.ficha()["espera"]
        self.assertFalse(e["pergunta"])
        t = self.p.reg.um("atividades", e["tarefa_id"])
        self.assertEqual(t["vence"], u.mais_dias(self.p.hoje(), 1))

    def test_estamos_verificando_nao_conta_como_resposta(self):
        self.escreveu()
        self.mandar("Estamos verificando com o estoque.")
        e = self.ficha()["espera"]
        self.assertFalse(e["pergunta"])
        self.assertEqual(e["promessa"], "Estamos verificando com o estoque.")
        st, r = self.responder("sim")
        self.assertEqual(st, 400)
        self.assertIn("Promessa não é resposta", json.dumps(r, ensure_ascii=False))
        self.assertIsNotNone(self.ficha()["espera"])

    def test_resposta_invalida(self):
        self.escreveu()
        self.assertEqual(self.responder("talvez")[0], 400)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_registra_igual(self):
        c = "/api/clientes/%d" % self.cid
        roteiro = [["POST", c + "/escreveu", {"canal": "whatsapp"}], ["GET", c, None], ["POST", c + "/escreveu", {}],
                   ["POST", c + "/whatsapp", {"texto": "Estamos verificando com o estoque."}], ["GET", c, None],
                   ["POST", c + "/respondeu", {"resposta": "sim"}],
                   ["POST", c + "/whatsapp", {"texto": "Chegou! Segue o rastreio AB123."}], ["GET", c, None],
                   ["POST", c + "/respondeu", {"resposta": "nao"}], ["GET", c, None],
                   ["POST", c + "/whatsapp", {"texto": "A troca sai amanhã."}], ["POST", c + "/respondeu", {"resposta": "depois"}], ["GET", c, None],
                   ["POST", "/api/desfazer", None], ["POST", c + "/respondeu", {"resposta": "sim"}], ["GET", c, None], ["GET", "/api/hoje", None]]
        py = [{"status": st, "dados": obj} for st, obj in (chamar(self.p, a, b, d) for a, b, d in roteiro)]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(roteiro, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s" % (i, roteiro[i][1]))
        self.assertIsNone(py[-2]["dados"]["espera"])


if __name__ == "__main__":
    unittest.main()
