"""Tarefa 6, etapa 2 (sessão das 04h de 13/12): positivação no placar da vendedora (documento do produto, item 6 da
proposta): dos clientes ativos, quantos compraram no mês, com a do mesmo período do mês passado. Aparece junto de
"Compraram no mês". Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def compraram(p):
    return [n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Compraram no mês"][0]


class TestPositivacao(unittest.TestCase):
    def test_parte_dos_clientes_ativos_com_o_mes_passado(self):
        """Usuária de teste (13/12): a base é a dos clientes ativos do cartão ao lado, com a do mês passado junto."""
        p = apoio.painel()   # relógio em 07/12/2026
        nums = {n["nome"]: n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"]}
        ativos, comp = nums["Clientes ativos"]["valor"], nums["Compraram no mês"]["valor"]
        self.assertGreater(comp, 0)
        from servidor import util as u
        self.assertTrue(nums["Compraram no mês"]["positivacao"].startswith(
            "Positivação: %d%% dos clientes ativos (%d de %d). 1 a 7 de novembro: " % (u.porcentagem(comp, ativos), comp, ativos)))
        self.assertRegex(nums["Compraram no mês"]["positivacao"], r"novembro: \d+%\.$")

    def test_tela_mostra_junto_de_compraram(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "06-numeros-conexoes.js"), encoding="utf-8") as f:
            self.assertIn('k: "positivacao"', f.read())


class TestPorcentagem(unittest.TestCase):
    CASOS = [(1, 8, 13), (1, 3, 33), (2, 3, 67), (1, 200, 1), (1, 201, 0), (0, 5, 0), (5, 5, 100), (3, 0, 0)]

    def test_meio_para_cima(self):
        """Revisor (13/12): 1 de 8 = 12,5% vira 13%, no servidor e na demonstração."""
        from servidor import util as u
        self.assertEqual([u.porcentagem(a, b) for a, b, _ in self.CASOS], [c for _, _, c in self.CASOS])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);process.stdout.write(JSON.stringify(%s.map(function(c){return window.BackendDemo.porcentagem(c[0],c[1]);})))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps([[a, b] for a, b, _ in self.CASOS])))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), [c for _, _, c in self.CASOS])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadePositivacao(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/numeros"]]
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in pedidos]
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
