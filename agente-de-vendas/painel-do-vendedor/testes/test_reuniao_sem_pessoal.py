"""Tarefa 19, etapa 6: o que vem da reunião e ela confirma (resumo, o que o cliente quer, objeções, combinados e próxima
tarefa) passa pelo filtro de dado sensível, também depois que ela edita. O texto longo perde só a frase pessoal, com aviso;
combinado e próxima tarefa viram tarefa, evento e próximo passo, e com parte pessoal são recusados (como o próximo passo
da ficha, etapa 2). Servidor e demonstração iguais."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_confirmar_data import CANTINA, ENTRADA, pedidos_cantina

PESSOAL = " Ela contou que está fazendo quimioterapia."


def roteiro():
    p = apoio.painel()
    cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]
    with open(os.path.join(ENTRADA, CANTINA), "rb") as f:
        conteudo = base64.b64encode(f.read()).decode()
    eid = chamar(p, "POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo))[1]["id"]
    chamar(p, "POST", "/api/reunioes/%d/analisar" % eid, {})
    c = chamar(p, "GET", "/api/pos/%d" % eid)[1]["sugestao"]["conteudo"]
    resumo = dict(c, resumo=c["resumo"] + PESSOAL)
    combinados = dict(c, combinados=[dict(c["combinados"][0], texto="Ligar depois da cirurgia dela")] + c["combinados"][1:])
    tarefa = dict(c, tarefa=dict(c["tarefa"], titulo="Ligar quando ela sair do hospital, internada"))
    conf = "/api/pos/%d/confirmar" % eid
    return cid, [["POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo)], ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                 ["POST", conf, {"campos": combinados, "quais": ["combinados"]}], ["POST", conf, {"campos": tarefa, "quais": ["tarefa"]}],
                 ["POST", conf, {"campos": resumo, "quais": ["resumo"]}], ["GET", "/api/clientes/%d" % cid]]


class TestReuniaoSemPessoal(unittest.TestCase):
    def conferir(self, r):
        self.assertEqual(r[2]["status"], 400)
        self.assertEqual(r[2]["dados"]["erro"], "Tire a parte pessoal do combinado 1: o painel não guarda dado sensível.")
        self.assertEqual(r[3]["status"], 400)
        self.assertIn("Tire a parte pessoal da próxima tarefa", r[3]["dados"]["erro"])
        self.assertEqual(r[4]["status"], 200, r[4])
        self.assertIn("Uma parte pessoal saiu do texto", r[4]["dados"]["mensagem"])
        self.assertTrue(r[4]["dados"]["pessoal"])
        self.assertEqual(r[4]["dados"]["pessoal_campos"], ["Resumo"])  # usuária de teste (23/12): a tela diz de qual campo saiu
        linha = json.dumps(r[5]["dados"]["linha"], ensure_ascii=False)
        self.assertNotIn("quimioterapia", linha)
        self.assertNotIn("cirurgia", json.dumps(r[5]["dados"], ensure_ascii=False))

    def test_servidor(self):
        _, passos = roteiro()
        p = apoio.painel()
        self.conferir([dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in passos])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        _, passos = roteiro()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(passos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.conferir(json.loads(saida))


if __name__ == "__main__":
    unittest.main()
