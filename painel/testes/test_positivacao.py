"""Tarefa 6, etapa 2 (sessão das 04h de 13/12): positivação no placar da vendedora (documento do produto, item 6 da
proposta): dos clientes da carteira, quantos compraram no mês. Carteira: sem quem pediu para não ser chamado e sem os
encerrados, a mesma regra do dia. Aparece junto de "Compraram no mês". Servidor e demonstração iguais."""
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
    def test_conta_a_carteira_e_quem_comprou(self):
        p = apoio.painel()   # relógio em 07/12/2026
        reg = p.reg
        carteira = {c["id"] for c in reg.todos("contatos") if not p.nao_chamar(c) and c["etapa"] != "Encerrado"}
        positivos = {reg.primeiro("pedido", x["id"], "contato") for x in reg.todos("pedidos") if "2026-12-01" <= x["data"] <= "2026-12-07"}
        positivos &= carteira
        pct = round(100 * len(positivos) / len(carteira))  # aqui sem empate de meio
        self.assertGreater(len(positivos), 0)
        self.assertEqual(compraram(p)["positivacao"],
                         "Positivação: %d%% da carteira (%d de %d clientes)." % (pct, len(positivos), len(carteira)))

    def test_quem_pediu_para_nao_ser_chamado_sai_da_carteira(self):
        p = apoio.painel()
        antes = compraram(p)["positivacao"]
        cid = [c["id"] for c in p.reg.todos("contatos") if not p.nao_chamar(c)][0]
        with p.reg.grupo("teste"):
            p.reg.atualizar("contatos", cid, {"nao_chamar": 1})
        depois = compraram(p)["positivacao"]
        self.assertNotEqual(antes, depois)
        n_antes = int(antes.split(" de ")[1].split()[0])
        n_depois = int(depois.split(" de ")[1].split()[0])
        self.assertEqual(n_depois, n_antes - 1)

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
