"""Tarefa 12, etapa 4: a ficha traz o último combinado ainda aberto e o problema aberto, no servidor e na demonstração."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.roteiro import ROTEIRO

# do roteiro: reunião do Mercado Sol (cliente 5) confirmada com quatro combinados
REUNIAO = [p for p in ROTEIRO[ROTEIRO.index(["GET", "/api/reunioes"]):] if p[1] in
           ("/api/reunioes/6/transcricao", "/api/reunioes/6/analisar", "/api/pos/6/confirmar") and p[0] == "POST"]


def py_passos(passos):
    p = apoio.painel()
    return [apoio.chamar(p, x[0], x[1], x[2] if len(x) > 2 else None)[1] for x in passos]


def js_passos(passos):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in passos], f)
    try:
        saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                               capture_output=True, text=True, timeout=60, check=True).stdout
    finally:
        os.unlink(f.name)
    return [x["dados"] for x in json.loads(saida)]


class TestFichaServidor(unittest.TestCase):
    def test_problema_aberto_da_marta(self):
        f = py_passos([["GET", "/api/clientes/1"]])[0]
        self.assertEqual(f["problema_aberto"], {"id": 15, "texto": "Entrega atrasada em 27/11 e pedido incompleto em 02/12.",
                                                "desde": "2026-11-27", "quando_rotulo": "desde 27/11"})
        self.assertIsNone(f["ultimo_combinado"])  # a reunião ainda não foi registrada

    def test_sem_problema_e_sem_combinado(self):
        f = py_passos([["GET", "/api/clientes/4"]])[0]
        self.assertIsNone(f["problema_aberto"])
        self.assertIsNone(f["ultimo_combinado"])

    def test_problema_resolvido_some(self):
        p = apoio.painel()
        with p.reg.sem_diario():
            p.reg.atualizar("atividades", 15, {"feito": 1})
        self.assertIsNone(apoio.chamar(p, "GET", "/api/clientes/1")[1]["problema_aberto"])

    def test_ultimo_combinado_aberto_quem_deve_e_prazo(self):
        passos = REUNIAO + [["GET", "/api/clientes/5"], ["POST", "/api/combinados/4", {"cumprido": True}], ["GET", "/api/clientes/5"]]
        r = py_passos(passos)
        k = r[len(REUNIAO)]["ultimo_combinado"]
        self.assertEqual((k["texto"], k["quem"], k["prazo"], k["quando_rotulo"]),
                         ("Visita no Mercado Sol", "Nós", "2026-12-15", "Você deve, até 15/12"))
        k = r[-1]["ultimo_combinado"]  # cumprido o último, vale o anterior ainda aberto (do cliente, já vencido)
        self.assertEqual((k["texto"], k["quem"], k["atrasado"], k["quando_rotulo"]),
                         ("Mandar a contagem de sacolas", "Cliente", False, "Cliente deve, até 8/12"))

    def test_sem_dado_sensivel_no_texto(self):
        f = py_passos([["GET", "/api/clientes/1"]])[0]
        texto = json.dumps([f["problema_aberto"], f["ultimo_combinado"]], ensure_ascii=False).lower()
        for palavra in ("cpf", "senha", "saúde", "doença", "token"):
            self.assertNotIn(palavra, texto)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestFichaParidade(unittest.TestCase):
    def test_demonstracao_igual_ao_servidor(self):
        passos = [["GET", "/api/clientes/1"]] + REUNIAO + [["GET", "/api/clientes/5"], ["POST", "/api/combinados/4", {"cumprido": True}],
                                                         ["GET", "/api/clientes/5"]]
        py, js = py_passos(passos), js_passos(passos)
        for i in (0, len(REUNIAO) + 1, len(passos) - 1):
            for campo in ("ultimo_combinado", "problema_aberto"):
                self.assertEqual(py[i][campo], js[i][campo], "passo %d, %s" % (i, campo))
        self.assertIsNotNone(js[0]["problema_aberto"])
        self.assertIsNotNone(js[-1]["ultimo_combinado"])


if __name__ == "__main__":
    unittest.main()
