"""Usuária de teste (15/12, ficha da Aurora): "registrei a ligação e a cotação de 1000 caixas sumiu". O contato que ela grava
no painel não esconde o contato da base de clientes do mesmo dia. Igual na demonstração."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio

COTACAO = "Pediu cotação de 1000 caixas"


def titulos(linha):
    return [x["titulo"] for x in linha if x["quando"][:10] == "2026-12-07"]


class TestContatoNaoEscondeABase(unittest.TestCase):
    def pedidos(self, tipo):
        return [["GET", "/api/clientes/1", {}], ["POST", "/api/clientes/1/registrar", {"tipo": tipo, "resultado": "respondeu", "texto": "Falei com a Marta."}],
                ["GET", "/api/clientes/1", {}]]

    def conferir(self, fichas, tipo):
        for f in fichas:
            self.assertTrue(any(t.startswith(COTACAO) for t in titulos(f["linha"])), (tipo, titulos(f["linha"])))

    def test_servidor(self):
        for tipo in ("ligacao", "whatsapp", "reuniao"):
            p = apoio.painel()
            r = [apoio.chamar(p, *q)[1] for q in self.pedidos(tipo)]
            self.conferir([r[0], r[2]], tipo)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(self.pedidos("ligacao"), f)
        try:
            js = json.loads(subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                           capture_output=True, text=True, timeout=60, check=True).stdout)
        finally:
            os.unlink(f.name)
        self.conferir([js[0]["dados"], js[2]["dados"]], "ligacao")


if __name__ == "__main__":
    unittest.main()
