"""Sobra da usuária de teste (24/12): o resumo da reunião que ela corrigiu antes de confirmar aparecia na ficha como escrito pelo
Assistente. Agora o campo que ela mudou entra como dela (Painel); o que ela confirmou sem mudar segue do Assistente. Só a parte
pessoal tirada pelo filtro não conta como mudança dela. Servidor e demonstração iguais."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_confirmar_data import CANTINA, ENTRADA, pedidos_cantina
from testes.test_reuniao_sem_pessoal import PESSOAL

CORRIGIDO = "Giovana quer o kit de Natal com entrega dividida; vou mandar a tabela nova na quarta."


def roteiro():
    p = apoio.painel()
    cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]
    with open(os.path.join(ENTRADA, CANTINA), "rb") as f:
        conteudo = base64.b64encode(f.read()).decode()
    eid = chamar(p, "POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo))[1]["id"]
    chamar(p, "POST", "/api/reunioes/%d/analisar" % eid, {})
    c = chamar(p, "GET", "/api/pos/%d" % eid)[1]["sugestao"]["conteudo"]
    campos = dict(c, resumo=CORRIGIDO, objecoes=c["objecoes"] + PESSOAL)
    conf = "/api/pos/%d/confirmar" % eid
    return c, [["POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo)], ["POST", "/api/reunioes/%d/analisar" % eid, {}],
               ["POST", conf, {"campos": campos, "quais": ["resumo", "quer", "objecoes"]}], ["GET", "/api/clientes/%d" % cid]]


class TestResumoEditado(unittest.TestCase):
    def conferir(self, r, c):
        self.assertEqual(r[2]["status"], 200, r[2])
        linha = r[3]["dados"]["linha"]

        def origem(trecho):
            achados = [x["origem_rotulo"] for x in linha if trecho in (x.get("corpo") or "")]
            self.assertEqual(len(achados), 1, (trecho, linha))
            return achados[0]
        self.assertEqual(origem(CORRIGIDO), "Você")  # ela mudou: é dela (usuária de teste, 25/12: "Painel" não dizia que foi ela)
        self.assertEqual(origem(c["quer"].split("\n")[0]), "Assistente")  # confirmou como veio
        self.assertEqual(origem(c["objecoes"].split("\n")[0]), "Assistente")  # só a parte pessoal saiu: segue do Assistente

    def test_servidor(self):
        c, passos = roteiro()
        p = apoio.painel()
        self.conferir([dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in passos], c)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        c, passos = roteiro()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(passos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.conferir(json.loads(saida), c)


if __name__ == "__main__":
    unittest.main()
