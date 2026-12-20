"""Sessão das 04h de 12/12 (usuária de teste, 05h28): na terça, quem tinha retorno combinado e e-mail esperando aparecia
em Retornos atrasados só com "1 dia de atraso", e a Caixa dizia "Espera há 3 dias". Agora a linha de Tarefas diz também
há quanto tempo o e-mail espera, com o mesmo texto da Caixa. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def retornos_com_email(p):
    return [it for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for it in b["itens"]
            if it["acao"].get("tipo") == "email" and it["prioridade"] == "urgente"]


class TestRetornoComEmail(unittest.TestCase):
    def test_diz_o_tempo_do_email_igual_a_caixa(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        its = retornos_com_email(p)
        self.assertTrue(its)
        caixa = {c["id"]: c for g in chamar(p, "GET", "/api/caixa")[1]["grupos"] for c in g["conversas"]}
        for it in its:
            c = caixa[it["acao"]["conversa_id"]]
            if c.get("espera_real"):
                rot = c["espera_real"]["rotulo"].replace("Espera há ", "esperando há ")
                self.assertIn(". E-mail " + rot + ": " + c["assunto"], it["motivo"])
            self.assertTrue(it["motivo"].startswith("Retorno combinado para "))


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeRetornoComEmail(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["POST", "/api/relogio", {"dias": 1}], ["GET", "/api/hoje"]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))
        self.assertIn("E-mail esperando há", json.dumps(py, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
