"""O backend da demonstração (JavaScript) devolve o mesmo que o servidor (Python) para o dia inteiro da vendedora."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

from testes import apoio
from testes.roteiro import ROTEIRO, com_consulta

IGNORAR = {"armazena", "sincronizado_em", "demo", "caminho"}  # o que é diferente de propósito (caminho: a pasta de cada computador)


def normal(o):
    if isinstance(o, dict):
        return {k: normal(v) for k, v in o.items() if k not in IGNORAR}
    if isinstance(o, list):
        return [normal(x) for x in o]
    if isinstance(o, float) and o == int(o):
        return int(o)
    if isinstance(o, float):
        return round(o, 2)
    return o


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidade(unittest.TestCase):
    def test_mesmas_respostas(self):
        p = apoio.painel()
        py = []
        for passo in ROTEIRO:
            u = urlsplit(com_consulta(passo))
            st, obj = apoio.chamar(p, passo[0], u.path, passo[2] if len(passo) > 2 else None, dict(parse_qsl(u.query)))
            py.append({"status": st, "dados": obj})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], com_consulta(x), x[2] if len(x) > 2 else None] for x in ROTEIRO], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(len(js), len(py))
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s %s" % (i, ROTEIRO[i][0], ROTEIRO[i][1]))


if __name__ == "__main__":
    unittest.main()
