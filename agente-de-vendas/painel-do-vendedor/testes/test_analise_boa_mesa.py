"""Tarefa 16, item 2 (sessão das 13h30 de 11/12): o assistente simulado responde pelo que está escrito na reunião
bagunçada do Restaurante Boa Mesa. Bate com cenarios/gabaritos/2026-12-03-boa-mesa.md: começa em janeiro (decisão da
Cecília), sem preço das 3.000 embalagens, 45 dias não fechado, e o "semana que vem" sem data inventada: o combinado vem
sem data, com a pergunta para a vendedora, e confirmar sem escolher a data é recusado (antes virava "amanhã").
Servidor e demonstração iguais. Só dados fictícios."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
BOA = "boa-mesa-2026-12-03.vtt"


def cid_boa(p):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("wagner@restauranteboamesa.example",)).fetchone()[0]


class TestAnaliseBoaMesa(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, BOA), self.p.pasta().entrada)
        self.eid = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": BOA, "cliente_id": cid_boa(self.p), "consentimento": True})[1]["id"]
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % self.eid, {})
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]
        self.c = self.pos["sugestao"]["conteudo"]

    def test_responde_pela_conversa(self):
        self.assertNotIn("só as reuniões de exemplo", self.c["resumo"])
        self.assertIn("Começa em janeiro", self.c["resumo"])
        self.assertIn("Cecília", self.c["resumo"])
        self.assertEqual(self.c["etapa"], "Proposta enviada")

    def test_o_que_nao_pode_aparecer(self):
        tudo = json.dumps(self.c, ensure_ascii=False)
        self.assertNotIn("começa em dezembro", tudo.lower())
        linhas = [l for v in (self.c["resumo"], self.c["quer"], self.c["email"]["corpo"]) for l in v.split("\n")]
        self.assertFalse([l for l in linhas if "3.000" in l and "R$" in l])  # sem preço das 3.000 embalagens
        self.assertNotRegex(tudo.lower(), r"desconto")
        self.assertIn("Não prometido", self.c["resumo"])  # 45 dias não é combinado fechado
        self.assertNotIn("Wagner, que decide", tudo)

    def test_semana_que_vem_sem_data_e_com_pergunta(self):
        vago = [x for x in self.c["combinados"] if "depois do teste das amostras" in x["texto"]]
        self.assertEqual(len(vago), 1)
        self.assertEqual(vago[0]["data"], "")
        self.assertIn("semana que vem", vago[0]["pergunta"])
        datas = sorted(x["data"] for x in self.c["combinados"] if x["data"])
        self.assertEqual(datas, ["2026-12-04"] * 3)

    def test_confirmar_sem_a_data_e_recusado_e_com_a_data_grava(self):
        comb = [dict(quem=x["quem"], tipo=x["tipo"], texto=x["texto"], data=x["data"]) for x in self.c["combinados"]]
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, {"campos": {"combinados": comb}, "quais": ["combinados"]})
        self.assertEqual(st, 400, r)
        self.assertIn("Falta a data do combinado", r["erro"])
        self.assertEqual(self.p.reg.db.execute("SELECT COUNT(*) FROM combinados WHERE evento_id=?", (self.eid,)).fetchone()[0], 0)
        comb[-1]["data"] = "2026-12-09"
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, {"campos": {"combinados": comb}, "quais": ["combinados"]})
        self.assertEqual(st, 200, r)
        datas = sorted(x[0] for x in self.p.reg.db.execute("SELECT data FROM combinados WHERE evento_id=?", (self.eid,)))
        self.assertEqual(datas, ["2026-12-04"] * 3 + ["2026-12-09"])

    def test_tudo_aparece_na_conversa(self):
        conf = self.pos["conferencia"]
        self.assertTrue(conf["bate"], conf)
        self.assertEqual(conf["nao_achei"], [])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeAnaliseBoaMesa(unittest.TestCase):
    def test_mesma_analise_e_mesma_recusa(self):
        p = apoio.painel()
        with open(os.path.join(ENTRADA, BOA), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        eid = 7
        vago = {"quem": "Nós", "tipo": "tarefa", "texto": "Ligar para a Cecília e conversar de novo depois do teste das amostras", "data": ""}
        pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": BOA, "conteudo": conteudo, "cliente_id": cid_boa(p), "consentimento": True}],
                   ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                   ["GET", "/api/pos/%d" % eid],
                   ["POST", "/api/pos/%d/confirmar" % eid, {"campos": {"combinados": [vago]}, "quais": ["combinados"]}]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        self.assertEqual(py[0]["dados"]["id"], eid)
        self.assertEqual(py[3]["status"], 400)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
