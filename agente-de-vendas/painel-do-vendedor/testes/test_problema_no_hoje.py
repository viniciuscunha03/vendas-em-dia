"""Tarefa 11, etapa 1 (sessão das 04h de 12/12): problema aberto do cliente vira item em Tarefas, com o motivo do
cliente e prazo de 2 dias úteis desde que foi registrado (decisão do Vini em 15/12). Passou do prazo, é
urgente. Some quando a vendedora marca Resolvido na ficha. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import espera
from testes import apoio
from testes.apoio import chamar


def problemas(p):
    return [it for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-problemas" for it in b["itens"]]


class TestPrazo(unittest.TestCase):
    """Etapa 7 (decisão do Vini em 15/12): 2 dias úteis. O dia do registro não conta, nem sábado e domingo."""
    def test_dois_dias_uteis(self):
        for registrado, vence in (("2026-12-07T09:00", "2026-12-09"), ("2026-12-07T20:12", "2026-12-09"),  # segunda
                                  ("2026-12-03T17:00", "2026-12-07"), ("2026-12-04T17:00", "2026-12-08"),  # quinta e sexta
                                  ("2026-12-05T10:00", "2026-12-08"), ("2026-12-06T10:00", "2026-12-08")):  # fim de semana
            self.assertEqual(espera.prazo_problema(registrado), vence, registrado)


class TestProblemaNoHoje(unittest.TestCase):
    def test_problema_aberto_vira_item_com_prazo(self):
        p = apoio.painel()
        its = problemas(p)
        self.assertEqual(len(its), 1)
        it = its[0]
        self.assertEqual(it["titulo"], "Resolver o problema de Empório Aurora")
        self.assertIn("Entrega atrasada", it["motivo"])
        self.assertEqual(it["prioridade"], "urgente")
        self.assertEqual(it["selo"], "Passou do prazo, era até 04/12")  # a reclamação é de 02/12

    def test_prazo_no_dia_depois_e_passado(self):
        p = apoio.painel()
        aid = problemas(p)[0]["acao"]["atividade_id"]
        with p.reg.grupo("teste"):
            p.reg.atualizar("atividades", aid, {"quando": p.agora()[:16]})  # registrado hoje, segunda 07/12: vence quarta
        vistos = []
        for dia in range(4):
            p.desloc_dias = dia
            it = problemas(p)[0]
            vistos.append((it["prioridade"], it["selo"]))
        # no dia do prazo já é urgente (revisor, 12/12), mas só no dia seguinte passou
        self.assertEqual(vistos, [("hoje", "Resolver até 09/12"), ("hoje", "Resolver até 09/12"),
                                  ("urgente", "Resolver até hoje"), ("urgente", "Passou do prazo, era até 09/12")])

    def test_dois_do_mesmo_cliente_um_lembrete_so(self):
        """Sobra da tarefa 11 (12/12): resolver de uma vez dois itens do mesmo cliente repetia o "Ainda aberto"."""
        p = apoio.painel()
        cid = problemas(p)[0]["acao"]["contato_id"]
        chamar(p, "POST", "/api/clientes/%d/nota" % cid, {"nota": 2, "motivo": "Atrasou."})
        its = [it for it in problemas(p) if it["acao"]["contato_id"] == cid]
        self.assertEqual(len(its), 2)
        r = chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito" for it in its}, "rotulo": "Resolvido"})[1]
        self.assertEqual(r["mensagem"].count("Ainda aberto"), 1, r["mensagem"])
        if shutil.which("node"):  # demonstração igual
            pedidos = [["POST", "/api/clientes/%d/nota" % cid, {"nota": 2, "motivo": "Atrasou."}],
                       ["POST", "/api/hoje", {"estados": {it["id"]: "feito" for it in its}, "rotulo": "Resolvido"}]]
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(pedidos, f)
            try:
                saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                       capture_output=True, text=True, timeout=60, check=True).stdout
            finally:
                os.unlink(f.name)
            self.assertEqual(json.loads(saida)[1]["dados"]["mensagem"], r["mensagem"])

    def test_resolvido_no_dia_resolve_e_desfazer_reabre(self):
        """Revisor (05h59): a caixa do dia diz Resolvido e vale como o Resolvido da ficha, com Desfazer."""
        p = apoio.painel()
        it = problemas(p)[0]
        s, r = chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Resolvido"})
        # revisor (12/12, 10h42): no dia, o aviso também lembra o combinado seu que segue aberto, como na ficha
        self.assertEqual(r["mensagem"], "Resolvido. Ainda aberto: Verificar a entrega atrasada e dar retorno")
        self.assertIsNone(chamar(p, "GET", "/api/clientes/%d" % it["acao"]["contato_id"])[1]["problema_aberto"])
        self.assertEqual([x["estado"] for x in problemas(p)], ["feito"])  # continua no dia, como feito
        # usuária de teste (12/12, 06h13): a linha do tempo diz que resolveu; (20/12) e quando, se não foi no dia do problema
        linha = [a for a in chamar(p, "GET", "/api/clientes/%d" % it["acao"]["contato_id"])[1]["linha"] if a["id"] == it["acao"]["atividade_id"]]
        self.assertEqual([(a["titulo"], a["quando_rotulo"]) for a in linha], [("Problema resolvido, aberto em 02/12", "Hoje")])  # usuária de teste (26/12): hoje diz Hoje
        # revisor (21/12): mudar o dia da linha não muda quais contatos da base aparecem (a cotação de 07/12 fica; a
        # reclamação de 02/12, que o problema já traz, não volta)
        ids = {a["id"] for a in chamar(p, "GET", "/api/clientes/%d" % it["acao"]["contato_id"])[1]["linha"]}
        self.assertIn("b1-3", ids)
        self.assertNotIn("b1-2", ids)
        chamar(p, "POST", "/api/desfazer", {})
        self.assertIsNotNone(chamar(p, "GET", "/api/clientes/%d" % it["acao"]["contato_id"])[1]["problema_aberto"])
        self.assertEqual([x["estado"] for x in problemas(p)], ["pendente"])

    def test_resolvido_pela_ficha_fica_no_dia_como_feito(self):
        """Usuária de teste (15/12): resolvida pela ficha, a reclamação sumia do dia e não contava em Fechar o dia."""
        p = apoio.painel()
        aid = problemas(p)[0]["acao"]["atividade_id"]
        s, r = chamar(p, "POST", "/api/problemas/%d" % aid, {"resolvido": True})
        self.assertEqual(s, 200, r)
        self.assertEqual([x["estado"] for x in problemas(p)], ["feito"])
        p.desloc_dias = 1
        self.assertEqual(problemas(p), [])  # amanhã não volta


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeProblema(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/hoje"], ["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}], ["GET", "/api/hoje"],
                   ["GET", "/api/clientes/1"], ["POST", "/api/desfazer", {}], ["GET", "/api/clientes/1"], ["POST", "/api/relogio", {"dias": 1}], ["GET", "/api/hoje"]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))


if __name__ == "__main__":
    unittest.main()
