"""Tarefa 9, primeira parte: promessa vaga ("te retorno", "vou verificar", "estamos verificando") vira combinado com prazo.

Frases dos cenários fictícios de 08/12 (cenarios/lojista/2026-12-08-silencio-e-reclamacao.md e
cenarios/consumidor/2026-12-08-caixa-amassada-e-nps.md). Python e a demonstração (JavaScript) dão o mesmo resultado."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import promessas
from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal

CASOS = [
    # (texto, hoje, esperado)
    ("Oi, Marta! Vou verificar e te retorno.", "2026-11-27", {"frase": "Vou verificar e te retorno.", "prazo": "2026-11-30", "vago": True}),
    ("Oi, Cecília, que chato isso. Vou ver com a transportadora e te retorno até quinta à tarde, combinado?", "2026-12-02",
     {"frase": "Vou ver com a transportadora e te retorno até quinta à tarde, combinado?", "prazo": "2026-12-03", "vago": False}),
    ("Estamos verificando com o estoque.", "2026-12-08", {"frase": "Estamos verificando com o estoque.", "prazo": "2026-12-09", "vago": True}),
    ("Vou confirmar e te aviso amanhã.", "2026-12-08", {"frase": "Vou confirmar e te aviso amanhã.", "prazo": "2026-12-09", "vago": False}),
    ("Te retorno ainda hoje.", "2026-12-08", {"frase": "Te retorno ainda hoje.", "prazo": "2026-12-08", "vago": False}),
    ("Vou checar o frete e te retorno até 15/12.", "2026-12-08", {"frase": "Vou checar o frete e te retorno até 15/12.", "prazo": "2026-12-15", "vago": False}),
    ("Te retorno até 05/01.", "2026-12-08", {"frase": "Te retorno até 05/01.", "prazo": "2027-01-05", "vago": False}),
    ("Te retorno na terça.", "2026-12-08", {"frase": "Te retorno na terça.", "prazo": "2026-12-15", "vago": False}),
    ("Vou verificar.", "2026-12-11", {"frase": "Vou verificar.", "prazo": "2026-12-14", "vago": True}),  # sexta: vai para segunda
]
SEM_PROMESSA = ["Obrigada pelo retorno!", "Combinado, até quinta.", "Segue a tabela nova.", "O retorno do pedido foi ótimo.", ""]


class TestPromessas(unittest.TestCase):
    def test_promessas_dos_cenarios(self):
        for texto, hoje, esperado in CASOS:
            self.assertEqual(promessas.achar(texto, hoje), esperado, texto)

    def test_frase_sem_promessa(self):
        for texto in SEM_PROMESSA:
            self.assertIsNone(promessas.achar(texto, "2026-12-08"), texto)

    def test_dia_util_seguinte(self):
        self.assertEqual(promessas.dia_util_seguinte("2026-12-11"), "2026-12-14")
        self.assertEqual(promessas.dia_util_seguinte("2026-12-12"), "2026-12-14")
        self.assertEqual(promessas.dia_util_seguinte("2026-12-08"), "2026-12-09")

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_acha_igual(self):
        entrada = [[t, h] for t, h, _ in CASOS] + [[t, "2026-12-08"] for t in SEM_PROMESSA]
        codigo = ("var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  var PROMESSAS = '), fim = js.indexOf('})();', ini) + 5;"
                  "eval(js.slice(ini, fim));"
                  "var e = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));"
                  "process.stdout.write(JSON.stringify(e.map(function (x) { return PROMESSAS.achar(x[0], x[1]); })));")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(entrada, f, ensure_ascii=False)
        try:
            saida = subprocess.run(["node", "-e", codigo, os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(json.loads(saida), [promessas.achar(t, h) for t, h in entrada])



class TestWhatsApp(unittest.TestCase):
    """Mandei no WhatsApp com promessa: vira combinado "Nós" com prazo e tarefa; o Desfazer tira tudo."""
    def setUp(self):
        self.p = apoio.painel()
        self.cid = self.p.reg.todos("contatos", "telefone<>''")[0]["id"]

    def mandar(self, texto):
        st, r = chamar(self.p, "POST", "/api/clientes/%d/whatsapp" % self.cid, {"texto": texto})
        self.assertEqual(st, 200, r)
        return r

    def test_promessa_vaga_vira_combinado(self):
        n = len(self.p.reg.todos("combinados"))
        r = self.mandar("Oi! Vou verificar e te retorno.")
        hoje = self.p.hoje()
        prazo = promessas.dia_util_seguinte(hoje)
        self.assertIn("Promessa virou combinado até %s/%s" % (prazo[8:10], prazo[5:7]), r["mensagem"])
        novos = self.p.reg.todos("combinados")[n:]
        self.assertEqual(len(novos), 1)
        k = novos[0]
        self.assertEqual((k["quem"], k["tipo"], k["data"], k["contato_id"]), ("Nós", "tarefa", prazo, self.cid))
        self.assertTrue(k["texto"].endswith("Vou verificar e te retorno."))
        t = self.p.reg.um("atividades", k["atividade_id"])
        self.assertEqual((t["tipo"], t["vence"], t["feito"]), ("tarefa", prazo, 0))

    def test_sem_promessa_nada_muda(self):
        n = len(self.p.reg.todos("combinados"))
        self.assertEqual(self.mandar("Segue a tabela nova.")["mensagem"], "Mensagem registrada")
        self.assertEqual(len(self.p.reg.todos("combinados")), n)

    def test_desfazer_tira_o_combinado(self):
        n = len(self.p.reg.todos("combinados"))
        self.mandar("Te retorno até quinta.")
        chamar(self.p, "POST", "/api/desfazer")
        self.assertEqual(len(self.p.reg.todos("combinados")), n)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_registra_igual(self):
        roteiro = [["POST", "/api/clientes/%d/whatsapp" % self.cid, {"texto": "Oi! Vou verificar e te retorno."}],
                   ["GET", "/api/clientes/%d" % self.cid, None],
                   ["POST", "/api/clientes/%d/whatsapp" % self.cid, {"texto": "Te retorno até 15/12, combinado?"}],
                   ["GET", "/api/clientes/%d" % self.cid, None], ["POST", "/api/desfazer", None], ["GET", "/api/clientes/%d" % self.cid, None]]
        py = [{"status": st, "dados": obj} for st, obj in (chamar(self.p, a, b, c) for a, b, c in roteiro)]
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
        self.assertIn("Promessa virou combinado", py[0]["dados"]["mensagem"])


if __name__ == "__main__":
    unittest.main()
