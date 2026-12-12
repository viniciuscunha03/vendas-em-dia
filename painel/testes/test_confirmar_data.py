"""Sessão das 04h de 12/12 (usuária de teste, ligação da Cantina): "a ligação foi em 03/12 e a ficha diz 07/12".
Confirmar tudo grava o registro da reunião na linha do tempo com a data e a hora da reunião, não com a hora em que a
vendedora confirmou, como já fazia o Levar para a ficha. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
CANTINA = "cantina-da-nonna-2026-12-03.txt"


def pedidos_cantina(cid, conteudo=None):
    reg = {"nome": CANTINA, "cliente_id": cid, "consentimento": True}
    if conteudo:
        reg.update(origem="arquivo", conteudo=conteudo)
    return reg


class TestConfirmarComDataDaReuniao(unittest.TestCase):
    def test_ultimo_contato_e_a_data_da_ligacao(self):
        p = apoio.painel()
        cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]
        shutil.copy(os.path.join(ENTRADA, CANTINA), p.pasta().entrada)
        eid = chamar(p, "POST", "/api/reunioes/registrar", pedidos_cantina(cid))[1]["id"]
        chamar(p, "POST", "/api/reunioes/%d/analisar" % eid, {})
        c = chamar(p, "GET", "/api/pos/%d" % eid)[1]["sugestao"]["conteudo"]
        s, r = chamar(p, "POST", "/api/pos/%d/confirmar" % eid, {"campos": c, "quais": ["resumo", "quer", "objecoes"]})
        self.assertEqual(s, 200, r)
        ficha = chamar(p, "GET", "/api/clientes/%d" % cid)[1]
        self.assertEqual(ficha["ultimo_contato"][:10], "2026-12-03")
        datas = {a["titulo"]: a["quando"][:10] for a in ficha["linha"] if a.get("origem") == "ia"}
        self.assertTrue(datas)
        self.assertEqual(set(datas.values()), {"2026-12-03"}, datas)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeConfirmarData(unittest.TestCase):
    def test_mesma_data_na_demonstracao(self):
        import base64
        p = apoio.painel()
        cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]
        with open(os.path.join(ENTRADA, CANTINA), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        py0 = chamar(p, "POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo))
        eid = py0[1]["id"]
        chamar(p, "POST", "/api/reunioes/%d/analisar" % eid, {})
        c = chamar(p, "GET", "/api/pos/%d" % eid)[1]["sugestao"]["conteudo"]
        pedidos = [["POST", "/api/reunioes/registrar", pedidos_cantina(cid, conteudo)], ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                   ["POST", "/api/pos/%d/confirmar" % eid, {"campos": c, "quais": ["resumo", "quer", "objecoes"]}], ["GET", "/api/clientes/%d" % cid]]
        p2 = apoio.painel()
        py = [dict(zip(("status", "dados"), chamar(p2, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(py[3], js[3])  # a ficha inteira, com o total dos pedidos somado em centavos
        self.assertEqual(py[3]["dados"]["ultimo_contato"][:10], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
