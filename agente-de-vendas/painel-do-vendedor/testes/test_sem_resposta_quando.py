"""Usuária de teste (26/12): marcar "Sem resposta" em Tarefas não dizia quando tentar de novo.

Cliente parado pode voltar depois do intervalo entre contatos (15 dias nos dados fictícios), a partir da data que o aviso diz
(a lista mostra só os 8 de maior valor); retorno,
resposta e problema ficam em Tarefas amanhã. Servidor e demonstração dizem o mesmo. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def contatos_do_dia(p):
    its = []

    def andar(o):
        if isinstance(o, dict):
            if (o.get("acao") or {}).get("tipo") == "contato" and "id" in o:
                its.append(o)
            for v in o.values():
                andar(v)
        elif isinstance(o, list):
            for v in o:
                andar(v)
    andar(chamar(p, "GET", "/api/hoje")[1])
    return its


class TestQuandoTentarDeNovo(unittest.TestCase):
    def test_parado_diz_a_data_e_volta_nela(self):
        p = apoio.painel()
        it = [x for x in contatos_do_dia(p) if x["motivo"].startswith("Sem pedido há")][0]
        r = chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "sem_resposta"}, "rotulo": "Sem resposta: " + it["titulo"]})[1]
        self.assertEqual(r["mensagem"], "Sem resposta: %s. Pode voltar para Tarefas a partir de 22/12, para tentar de novo" % it["titulo"])
        cid = it["acao"]["contato_id"]
        chamar(p, "POST", "/api/relogio", {"dias": 14})
        self.assertFalse(any(x["acao"]["contato_id"] == cid for x in contatos_do_dia(p)), "voltou antes da data dita")
        chamar(p, "POST", "/api/relogio", {"dias": 15})
        self.assertTrue(any(x["acao"]["contato_id"] == cid for x in contatos_do_dia(p)), "não voltou na data dita (22/12)")

    def test_retorno_fica_amanha(self):
        p = apoio.painel()
        r = chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta: Casa Pimenta"})[1]
        self.assertEqual(r["mensagem"], "Sem resposta: Casa Pimenta. Fica em Tarefas amanhã, para tentar de novo")
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        self.assertTrue(any(x["acao"]["contato_id"] == 4 for x in contatos_do_dia(p)))

    def test_pela_ficha_o_parado_diz_a_data(self):
        """Usuária de teste (28/12): pela ficha (Registrar contato, Ligação, Sem resposta) o aviso dizia só "Contato registrado"."""
        p = apoio.painel()
        it = [x for x in contatos_do_dia(p) if x["motivo"].startswith("Sem pedido há")][0]
        cid = it["acao"]["contato_id"]
        r = chamar(p, "POST", "/api/clientes/%d/registrar" % cid, {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"})[1]
        self.assertEqual(r["mensagem"], "Contato registrado. Pode voltar para Tarefas a partir de 22/12, para tentar de novo")
        # com retorno marcado, não diz a data do parado
        r = chamar(p, "POST", "/api/clientes/%d/registrar" % cid, {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "De novo",
                                                                  "proximo_passo": "Ligar de novo", "proximo_data": "2026-12-10"})[1]
        self.assertNotIn("Pode voltar para Tarefas", r["mensagem"])

    def test_pela_ficha_com_retorno_na_base_nao_diz_a_data(self):
        """Revisor (28/12): os clientes 23 e 25 têm retorno na base de clientes (15/12 e 12/12) e voltam antes da data do parado."""
        for cid in (23, 25):
            p = apoio.painel()
            r = chamar(p, "POST", "/api/clientes/%d/registrar" % cid, {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"})[1]
            self.assertNotIn("para Tarefas", r["mensagem"], cid)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_diz_o_mesmo(self):
        p = apoio.painel()
        parado = [x for x in contatos_do_dia(p) if x["motivo"].startswith("Sem pedido há")][0]["id"]
        passos = [["POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta: Casa Pimenta"}],
                  ["POST", "/api/hoje", {"estados": {parado: "sem_resposta"}, "rotulo": "Sem resposta: parado"}],
                  ["POST", "/api/clientes/%s/registrar" % parado[2:], {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"}],
                  ["POST", "/api/clientes/2/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Mandei"}],
                  ["POST", "/api/clientes/23/registrar", {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"}]]
        py = [chamar(p, *x)[1]["mensagem"] for x in passos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], x[1], x[2]] for x in passos], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual([x["dados"]["mensagem"] for x in json.loads(saida)], py)


if __name__ == "__main__":
    unittest.main()
