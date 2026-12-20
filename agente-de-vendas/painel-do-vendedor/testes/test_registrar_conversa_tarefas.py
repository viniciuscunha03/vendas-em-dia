"""Tarefa 16, rodada das 10h de 11/12. A vendedora (6h) viu Tarefas subir de 16 para 17 ao guardar a conversa da
reunião (Registrar conversa) enquanto a revisão dizia "Nada foi gravado ainda". Decisão do orquestrador às 07h20:
corrigir no plano do dia, onde nasce o item "Registrar reunião", igual no servidor e na demonstração. A conversa
registrada hoje fora da agenda já é o registro: o item entra no dia como feito (a reunião não some do dia) e o número
de Tarefas não sobe. Só dados fictícios (as conversas de teste de agente-de-vendas/painel-do-vendedor/reunioes/entrada/)."""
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


def cliente_por_email(p, email):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (email,)).fetchone()[0]


def item_pos(hoje, eid):
    for b in hoje["blocos"]:
        for it in b["itens"]:
            if it["id"] == "pos-%d" % eid:
                return it
    return None


class TestRegistrarConversaNaoCriaTarefa(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.atelie = cliente_por_email(self.p, "simone@ateliemargarida.example")

    def registrar(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "cliente_id": self.atelie, "consentimento": True})
        self.assertEqual(st, 200, r)
        return r["id"]

    def test_numero_de_tarefas_nao_sobe_e_a_reuniao_fica_no_dia(self):
        antes = chamar(self.p, "GET", "/api/contadores")[1]["hoje"]
        eid = self.registrar()
        self.assertEqual(chamar(self.p, "GET", "/api/contadores")[1]["hoje"], antes)
        it = item_pos(chamar(self.p, "GET", "/api/hoje")[1], eid)
        self.assertIsNotNone(it, "a reunião sumiu do dia")
        self.assertEqual(it["estado"], "feito")
        # a revisão ainda não confirmada não muda nada: a sugestão segue nova e a reunião sem registro
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % eid, {})
        pos = chamar(self.p, "GET", "/api/pos/%d" % eid)[1]
        self.assertEqual(pos["sugestao"]["estado"], "nova")
        self.assertFalse(self.p.reg.um("eventos", eid)["registrado"])
        self.assertEqual(chamar(self.p, "GET", "/api/contadores")[1]["hoje"], antes)

    def test_desfazer_tira_a_reuniao_do_dia(self):
        eid = self.registrar()
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertIsNone(item_pos(chamar(self.p, "GET", "/api/hoje")[1], eid))

    def test_reuniao_da_agenda_sem_registro_segue_pendente(self):
        # a regra vale só para a conversa registrada hoje fora da agenda
        h = chamar(self.p, "GET", "/api/hoje")[1]
        pend = [it for b in h["blocos"] for it in b["itens"] if it["acao"]["tipo"] == "pos"]
        self.assertTrue(pend)
        self.assertTrue(all(it["estado"] == "pendente" for it in pend))

    def test_conversa_de_outro_dia_sem_revisao_volta_como_pendente(self):
        eid = self.registrar()
        self.p.reg.db.execute("UPDATE transcricoes SET recebida_em='2026-12-01T09:00' WHERE evento_id=?", (eid,))
        self.assertEqual(item_pos(chamar(self.p, "GET", "/api/hoje")[1], eid)["estado"], "pendente")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeRegistrarConversa(unittest.TestCase):
    """A demonstração conta igual ao servidor depois de registrar a conversa."""

    def test_mesmas_respostas(self):
        p = apoio.painel()
        atelie = cliente_por_email(p, "simone@ateliemargarida.example")
        with open(os.path.join(ENTRADA, ATELIE), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        pedidos = [
            ["GET", "/api/contadores"],
            ["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": ATELIE, "conteudo": conteudo, "cliente_id": atelie, "consentimento": True}],
            ["GET", "/api/contadores"],
            ["GET", "/api/hoje"],
        ]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        self.assertEqual(py[0]["dados"]["hoje"], py[2]["dados"]["hoje"])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            if pedidos[i][1] == "/api/hoje":
                eid = py[1]["dados"]["id"]
                self.assertEqual(item_pos(a["dados"], eid), item_pos(b["dados"], eid))
            else:
                self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
