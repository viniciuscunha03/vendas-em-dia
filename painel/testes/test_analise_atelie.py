"""Tarefa 16 (rodada das 17h de 10/12): análise de exemplo da conversa de teste do Ateliê Margarida.

A conversa é registrada fora da agenda (sem evento do Google); o assistente simulado acha a análise pelo nome do
arquivo. A análise só traz o que está escrito na transcrição e bate com cenarios/gabaritos/2026-12-10-atelie-margarida.md.
Servidor e demonstração iguais. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from decimal import Decimal

from testes import apoio
from testes.apoio import chamar

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
ATELIE = "atelie-margarida-2026-12-10.txt"


def registrar_e_analisar(p):
    cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("simone@ateliemargarida.example",)).fetchone()[0]
    r = chamar(p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "cliente_id": cid, "consentimento": True})[1]
    chamar(p, "POST", "/api/reunioes/%d/analisar" % r["id"], {})
    return r["id"]


class TestAnaliseAtelie(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.eid = registrar_e_analisar(self.p)
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]
        self.c = self.pos["sugestao"]["conteudo"]

    def test_tem_analise_de_exemplo(self):
        self.assertNotIn("só as reuniões de exemplo", self.c["resumo"])
        self.assertIn("Ateliê Margarida", self.c["resumo"])
        self.assertEqual(self.c["etapa"], "Em conversa")

    def test_proposta_de_680_que_nao_e_venda(self):
        total = Decimal("100") * Decimal("4.80") + Decimal("20") * Decimal("6.50") + Decimal("200") * Decimal("0.35")
        self.assertEqual(total, Decimal("680.00"))
        self.assertIn("R$ 680,00", self.c["resumo"])
        self.assertIn("ainda não enviada", self.c["resumo"])
        self.assertIn("ainda não confirmada", self.c["resumo"])  # a exceção do mínimo não é prometida

    def test_tarefas_e_visita_do_gabarito(self):
        comb = {(x["quem"], x["tipo"], x["data"], (x.get("agenda") or {}).get("inicio", "") if x["tipo"] == "reuniao" else "") for x in self.c["combinados"]}
        self.assertEqual(sum(1 for x in self.c["combinados"] if x["tipo"] == "tarefa" and x["data"] == "2026-12-11"), 3)
        self.assertIn(("Cliente", "aguardando", "2026-12-14", ""), comb)
        self.assertIn(("Nós", "tarefa", "2026-12-14", ""), comb)
        self.assertIn(("Nós", "reuniao", "2026-12-17", "15:00"), comb)  # quinta que vem é 17/12, não 10/12
        self.assertTrue(any("WhatsApp" in x["texto"] for x in self.c["combinados"]))  # e não por e-mail
        self.assertEqual(self.c["email"]["corpo"], "")

    def test_lado_pessoal_a_confirmar_e_sem_o_que_nao_pode(self):
        pessoal = self.c.get("pessoal_itens") or []
        self.assertEqual(len(pessoal), 3)
        self.assertTrue(all(x["a_confirmar"] for x in pessoal))
        self.assertTrue(any("18/12" in x["texto"] for x in pessoal))
        self.assertTrue(any("Alice" in x["texto"] and "12/12" in x["texto"] for x in pessoal))
        tudo = json.dumps(self.c, ensure_ascii=False).lower()
        for proibido in ("anos", "idade", "parabéns", "parabens"):
            self.assertNotIn(proibido, tudo)

    def test_tudo_aparece_na_conversa(self):
        conf = self.pos["conferencia"]
        self.assertTrue(conf["bate"], conf)
        self.assertEqual(conf["achados"], conf["itens"])
        self.assertEqual(conf["nao_achei"], [])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeAnaliseAtelie(unittest.TestCase):
    def test_mesma_analise(self):
        import base64
        p = apoio.painel()
        cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("simone@ateliemargarida.example",)).fetchone()[0]
        with open(os.path.join(ENTRADA, ATELIE), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        eid = 7
        pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": ATELIE, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
                   ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                   ["GET", "/api/pos/%d" % eid]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        self.assertEqual(py[0]["dados"]["id"], eid)
        self.assertIn("R$ 680,00", py[2]["dados"]["sugestao"]["conteudo"]["resumo"])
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
