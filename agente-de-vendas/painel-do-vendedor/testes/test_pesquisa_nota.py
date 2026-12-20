"""Tarefa 11, etapas 3 e 4 (sessão das 10h de 12/12): pedir a nota ao cliente pelo WhatsApp, em duas perguntas.
O servidor trava o pedido com problema aberto, nota baixa ainda sem ligação, pedido de não ser chamado ou nota pedida
ou registrada nos últimos 90 dias. Só registra quando a vendedora toca em Mandei (o painel nunca envia sozinho).
Demonstração igual."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

AURORA, SOL, FEIRA = 1, 5, 20  # Aurora tem problema aberto; Feira Fina pediu para não ser chamada


class TestPesquisaNota(unittest.TestCase):
    def test_pedido_em_duas_perguntas_sem_registrar_nada(self):
        p = apoio.painel()
        antes = len(chamar(p, "GET", "/api/clientes/%d" % SOL)[1]["linha"])
        s, r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)
        self.assertEqual(s, 200)
        self.assertTrue(r["pode"])
        self.assertIn("de 0 a 10", r["texto"])
        self.assertIn("principal motivo da sua nota", r["texto"])
        self.assertEqual(len(chamar(p, "GET", "/api/clientes/%d" % SOL)[1]["linha"]), antes)  # ver não é enviar

    def test_mandei_registra_e_trava_por_90_dias(self):
        p = apoio.painel()
        texto = chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)[1]["texto"]
        s, r = chamar(p, "POST", "/api/clientes/%d/pesquisa" % SOL, {"texto": texto})
        self.assertEqual(s, 200)
        self.assertTrue(r["desfazer"])
        self.assertIn("Pedido da nota no WhatsApp", [a["titulo"] for a in chamar(p, "GET", "/api/clientes/%d" % SOL)[1]["linha"]])
        r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)[1]
        self.assertFalse(r["pode"])
        self.assertRegex(r["motivo"], r"^Você pediu a nota em \d{2}/\d{2}\. A próxima, a partir de \d{2}/\d{2}\.$")
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/pesquisa" % SOL, {"texto": texto})[0], 409)
        chamar(p, "POST", "/api/desfazer", {})
        self.assertTrue(chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)[1]["pode"])

    def test_travada_com_problema_aberto_tambem_no_servidor(self):
        p = apoio.painel()
        r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % AURORA)[1]
        self.assertFalse(r["pode"])
        self.assertIn("problema aberto", r["motivo"])
        self.assertEqual(r["texto"], "")
        s, r = chamar(p, "POST", "/api/clientes/%d/pesquisa" % AURORA, {"texto": "Oi! De 0 a 10?"})
        self.assertEqual(s, 409)

    def test_travada_com_nota_baixa_sem_ligacao(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/%d/nota" % SOL, {"nota": 3, "motivo": "Atrasou."})
        r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)[1]
        self.assertFalse(r["pode"])
        self.assertIn("ainda espera sua ligação", r["motivo"])
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/pesquisa" % SOL, {"texto": "Oi"})[0], 409)

    def test_nota_registrada_conta_nos_90_dias(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/%d/nota" % SOL, {"nota": 9})
        r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % SOL)[1]
        self.assertFalse(r["pode"])
        self.assertTrue(r["motivo"].startswith("Você registrou a nota em "))

    def test_quem_pediu_para_nao_ser_chamado(self):
        p = apoio.painel()
        r = chamar(p, "GET", "/api/clientes/%d/pesquisa" % FEIRA)[1]
        self.assertFalse(r["pode"])
        self.assertEqual(r["motivo"], "Pediu para não ser chamado.")
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/pesquisa" % FEIRA, {"texto": "Oi"})[0], 409)

    def test_abrir_confere_a_trava_e_a_ficha_mostra_antes(self):
        """Revisor e usuária de teste (12/12, 10h20): Abrir no WhatsApp do pedido da nota também trava; a ficha diz o motivo."""
        p = apoio.painel()
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/whatsapp/abrir" % AURORA, {"texto": "Oi! De 0 a 10?", "pesquisa": True})[0], 409)
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/whatsapp/abrir" % AURORA, {"texto": "Oi, tudo bem?"})[0], 200)
        f = chamar(p, "GET", "/api/clientes/%d" % AURORA)[1]
        self.assertFalse(f["pedir_nota"]["pode"])
        self.assertIn("problema aberto", f["pedir_nota"]["motivo"])
        self.assertTrue(chamar(p, "GET", "/api/clientes/%d" % SOL)[1]["pedir_nota"]["pode"])

    def test_sem_texto_recusa(self):
        p = apoio.painel()
        self.assertEqual(chamar(p, "POST", "/api/clientes/%d/pesquisa" % SOL, {"texto": "  "})[0], 400)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadePesquisa(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/clientes/1/pesquisa"], ["GET", "/api/clientes/20/pesquisa"], ["GET", "/api/clientes/5/pesquisa"],
                   ["POST", "/api/clientes/1/pesquisa", {"texto": "Oi"}], ["POST", "/api/clientes/5/pesquisa", {"texto": "Oi, Sol! De 0 a 10?"}],
                   ["GET", "/api/clientes/5/pesquisa"], ["POST", "/api/clientes/9/nota", {"nota": 2}], ["GET", "/api/clientes/9/pesquisa"],
                   ["GET", "/api/clientes/5"], ["GET", "/api/clientes/1"], ["POST", "/api/clientes/1/whatsapp/abrir", {"texto": "Oi", "pesquisa": True}]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))
        self.assertEqual(py[3]["status"], 409)
        self.assertFalse(py[5]["dados"]["pode"])
        self.assertEqual(py[10]["status"], 409)


if __name__ == "__main__":
    unittest.main()
