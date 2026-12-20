"""Tarefa 16, rodada das 11h de 11/12. Sobras da vendedora às 10h21, igual no servidor e na demonstração:
1. "A visita de 10/12 aparece em Para registrar antes de acontecer": a reunião combinada numa conversa registrada fora
   da agenda herdava o local "Fora da agenda" e contava como já acontecida. Reunião depois de hoje no painel fica em
   Próximas, não em Para registrar.
2. "A Agenda mostra 3 contas diferentes": o número da Agenda (/api/contadores) é o mesmo da lista Para registrar.
Só dados fictícios (a conversa de teste de agente-de-vendas/painel-do-vendedor/reunioes/entrada/)."""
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
ATELIE = "atelie-margarida-2026-12-03.txt"
VISITA = {"quem": "Nós", "tipo": "reuniao", "texto": "Visita ao Ateliê Margarida", "data": "2026-12-10",
          "agenda": {"data": "2026-12-10", "inicio": "15:00", "fim": "16:00"}}


def cid_atelie(p):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("simone@ateliemargarida.example",)).fetchone()[0]


def pedidos_do_fluxo(cid, conteudo, eid):
    return [
        ["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": ATELIE, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
        ["POST", "/api/reunioes/%d/analisar" % eid, {}],
        ["POST", "/api/pos/%d/confirmar" % eid, {"campos": {"combinados": [VISITA]}, "quais": ["combinados"], "encerrar": True}],
        ["GET", "/api/reunioes"],
        ["GET", "/api/contadores"],
    ]


def conteudo_atelie():
    with open(os.path.join(ENTRADA, ATELIE), "rb") as f:
        return base64.b64encode(f.read()).decode()


def para_registrar(lista):
    return [x for x in lista["passadas"] if x["estado"] != "registrada"]


class TestVisitaFuturaNaoEntraEmParaRegistrar(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = cid_atelie(self.p)
        self.eid = 7
        self.r = [chamar(self.p, x[0], x[1], x[2] if len(x) > 2 else None) for x in pedidos_do_fluxo(self.cid, conteudo_atelie(), self.eid)]

    def test_visita_de_10_12_fica_em_proximas(self):
        self.assertEqual(self.r[0][1]["id"], self.eid)
        self.assertEqual(self.r[2][0], 200, self.r[2])
        lista = self.r[3][1]
        visita = [x for x in lista["passadas"] + lista["proximas"] if x["data"] == "2026-12-10"]
        self.assertEqual(len(visita), 1)
        self.assertIn(visita[0], lista["proximas"])
        self.assertNotIn(visita[0]["id"], [x["id"] for x in lista["passadas"]])
        self.assertFalse(visita[0]["passado"])
        self.assertNotEqual(self.p.reg.um("eventos", visita[0]["id"])["local"], "Fora da agenda")

    def test_a_conversa_registrada_segue_registrada(self):
        lista = self.r[3][1]
        self.assertEqual([x["estado"] for x in lista["passadas"] if x["id"] == self.eid], ["registrada"])


class TestUmNumeroParaAgenda(unittest.TestCase):
    """O número da Agenda é o tamanho de Para registrar, antes e depois de registrar, e com o relógio andando."""

    def conferir(self, p, quando):
        n = chamar(p, "GET", "/api/contadores")[1]["agenda"]
        self.assertEqual(n, len(para_registrar(chamar(p, "GET", "/api/reunioes")[1])), quando)
        self.assertEqual(n, chamar(p, "GET", "/api/inicio")[1]["contadores"]["agenda"], quando)

    def test_mesmo_numero(self):
        p = apoio.painel()
        self.conferir(p, "início")
        self.assertGreater(chamar(p, "GET", "/api/contadores")[1]["agenda"], 0)
        for x in pedidos_do_fluxo(cid_atelie(p), conteudo_atelie(), 7)[:3]:
            chamar(p, x[0], x[1], x[2] if len(x) > 2 else None)
            self.conferir(p, x[1])
        for dias in (1, 3, 5, 9):
            chamar(p, "POST", "/api/relogio", {"dias": dias})
            self.conferir(p, "relógio +%d dias" % dias)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeSobras11h(unittest.TestCase):
    def test_mesmas_respostas(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/contadores"]] + pedidos_do_fluxo(cid_atelie(p), conteudo_atelie(), 7)
        for dias in (3, 5):
            pedidos += [["POST", "/api/relogio", {"dias": dias}], ["GET", "/api/reunioes"], ["GET", "/api/contadores"]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            if pedidos[i][1] in ("/api/reunioes", "/api/contadores", "/api/relogio"):
                self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))
            else:
                self.assertEqual(a["status"], b["status"], "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
