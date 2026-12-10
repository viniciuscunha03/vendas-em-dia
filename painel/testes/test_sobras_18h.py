"""Sobras da vendedora (rodada das 18h de 10/12):
- Números do mês diz no topo com qual período compara (servidor e demonstração iguais);
- Números e Funil explicam que o em aberto não soma Ativo, Comprou e Encerrado;
- ficha de quem pediu para não ser chamado sem Registrar contato em destaque e sem Mudar o próximo passo
  (conferido também no navegador em navegador_clientes.py). Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

JS = os.path.join(apoio.RAIZ, "web", "js")


def ler(nome):
    with open(os.path.join(JS, nome), encoding="utf-8") as f:
        return f.read()


class TestNumerosDizOPeriodo(unittest.TestCase):
    def test_topo_diz_com_qual_periodo_compara(self):
        p = apoio.painel()   # relógio em 07/12/2026
        r = chamar(p, "GET", "/api/numeros")[1]
        self.assertEqual(r["periodo"], "De 01/12/2026 a 07/12/2026. Compara com 1 a 7 de novembro.")

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/numeros"]]
        py = chamar(p, "GET", "/api/numeros")[1]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(json.loads(saida)[0]["dados"]["periodo"], py["periodo"])


class TestTelas(unittest.TestCase):
    def test_em_aberto_explicado(self):
        self.assertIn("funil-aberto-nota", ler("05-funil-pos.js"))
        self.assertIn("O em aberto não soma Ativo, Comprou e Encerrado", ler("06-numeros-conexoes.js"))

    def test_nao_chamar_sem_destaque_e_sem_mudar(self):
        js = ler("04-clientes.js")
        self.assertIn('f.nao_chamar ? "bt quieto" : "bt cheio", k: "f-registrar"', js)
        self.assertIn('f.nao_chamar ? null : botao("Mudar"', js)


if __name__ == "__main__":
    unittest.main()
