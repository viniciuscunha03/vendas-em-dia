"""Tarefa 10, etapa 4: a espera marcada à mão ("Cliente escreveu", tarefa 9) traz os minutos de expediente desde a marca
e o rótulo no mesmo jeito da Caixa, com "aproximado": a hora é a da marca, não a da mensagem do cliente. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import espera
from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal


class TestEsperaMarcada(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = self.p.reg.todos("contatos", "telefone<>'' AND nao_chamar=0")[0]["id"]
        self.c = "/api/clientes/%d" % self.cid

    def ficha(self):
        st, r = chamar(self.p, "GET", self.c)
        self.assertEqual(st, 200, r)
        return r

    def test_campos_novos_logo_depois_da_marca(self):
        chamar(self.p, "POST", self.c + "/escreveu", {"canal": "whatsapp"})
        e = self.ficha()["espera"]
        self.assertIs(e["aproximado"], True)
        self.assertEqual(e["minutos"], 0)
        self.assertEqual(e["rotulo"], "chegou agora")

    def test_conta_so_expediente_desde_a_marca(self):
        chamar(self.p, "POST", self.c + "/escreveu", {"canal": "whatsapp"})
        tid = self.ficha()["espera"]["tarefa_id"]
        for marca in ("2026-12-04T17:45", "2026-12-07T21:00", self.p.agora()[:10] + "T08:00"):
            with self.p.reg.grupo("Teste: marca em outra hora"):
                self.p.reg.atualizar("atividades", tid, {"quando": marca})
            e = self.ficha()["espera"]
            m = espera.minutos_expediente(marca, self.p.agora(), self.p.jornada)
            self.assertEqual((e["minutos"], e["rotulo"], e["aproximado"]), (m, espera.rotulo(m, marca, self.p.agora()), True), marca)
            self.assertEqual(e["desde"], marca)

    def test_sem_marca_sem_espera(self):
        self.assertIsNone(self.ficha()["espera"])

    def test_tela_mostra_aproximado(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "04-clientes.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('" (aproximado)"', js)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_conta_igual(self):
        roteiro = [["POST", self.c + "/escreveu", {"canal": "whatsapp"}], ["GET", self.c, None],
                   ["POST", "/api/relogio", {"dias": 1}], ["GET", self.c, None],
                   ["POST", "/api/relogio", {"dias": 3}], ["GET", self.c, None]]
        py = [{"status": st, "dados": obj} for st, obj in (chamar(self.p, a, b, d) for a, b, d in roteiro)]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(roteiro, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i in (1, 3, 5):
            a, b = py[i]["dados"]["espera"], js[i]["dados"]["espera"]
            self.assertEqual({k: a[k] for k in ("minutos", "rotulo", "aproximado")},
                             {k: b[k] for k in ("minutos", "rotulo", "aproximado")}, "passo %d" % i)
            self.assertEqual(normal(py[i]), normal(js[i]), "passo %d" % i)
        self.assertGreater(py[3]["dados"]["espera"]["minutos"], 0)  # um dia depois, a espera cresceu


if __name__ == "__main__":
    unittest.main()
