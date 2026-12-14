"""Tarefa 16, sobra da usuária de teste (12/12, 11h): "dois Levar para a ficha e um Confirmar tudo, não sei qual tocar".

O Confirmar tudo agora leva junto o que está marcado no bloco "Para conferir na ficha", no mesmo passo do Desfazer.
O lado pessoal só vai se estiver marcado. Confirmar um campo só não leva nada à ficha. Servidor e demonstração iguais.
Conversa da Cantina da Nonna (cenarios/gabaritos/2026-12-03-cantina-da-nonna.md). Só dados fictícios."""
import base64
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


def cid_cantina(p):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]


def pedido_confirmar_tudo(pos, ficha=None):
    c = pos["sugestao"]["conteudo"]
    campos = {"resumo": c["resumo"], "quer": c["quer"], "objecoes": c["objecoes"], "combinados": c["combinados"],
              "tarefa": c["tarefa"], "email": c["email"]}
    quais = ["resumo", "quer", "objecoes", "combinados", "tarefa"]
    if pos["negocio"]:
        campos["etapa"] = pos["negocio"]["etapa"]
        quais.append("etapa")
    corpo = {"campos": campos, "quais": quais, "encerrar": True}
    if ficha is not None:
        corpo["ficha"] = ficha
    return corpo


class TestConfirmarTudoLevaFicha(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = cid_cantina(self.p)
        shutil.copy(os.path.join(ENTRADA, CANTINA), self.p.pasta().entrada)
        r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": CANTINA, "cliente_id": self.cid, "consentimento": True})[1]
        self.eid = r["id"]
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % self.eid, {})
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]

    def ficha(self):
        return chamar(self.p, "GET", "/api/clientes/%d" % self.cid)[1]

    def test_confirmar_tudo_leva_o_marcado(self):
        i_pietro = [i for i, t in enumerate(self.pos["ficha"]["pessoal"]) if "Pietro" in t]
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid,
                       pedido_confirmar_tudo(self.pos, {"etapa": True, "dados": [0], "pessoal": i_pietro, "lembretes": [0]}))
        self.assertEqual(st, 200)
        self.assertIn("ficha", r["gravados"])
        self.assertIn("Levado para a ficha: a etapa, 1 dado novo, 1 do lado pessoal, 1 lembrete e o que virou das 2 tarefas de antes da conversa", r["mensagem"])  # 14/12, sessão das 10h
        f = self.ficha()
        self.assertEqual(f["etapa"], "Em retomada")
        self.assertEqual([o["telefone"] for o in f["outros_contatos"]], ["(00) 90000-0313"])
        pessoal = [a["corpo"] for a in f["linha"] if a["titulo"] == "Lado pessoal"]
        self.assertEqual(pessoal, ["O filho, Pietro, assumiu a cozinha este ano"])  # só o marcado
        self.assertEqual(len([a for a in f["linha"] if a["tipo"] == "reuniao"]), 1)  # a reunião não entra duas vezes

    def test_lado_pessoal_desmarcado_nao_vai(self):
        chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid,
               pedido_confirmar_tudo(self.pos, {"etapa": True, "dados": [0], "pessoal": [], "lembretes": [0]}))
        self.assertFalse([a for a in self.ficha()["linha"] if a["titulo"].startswith("Lado pessoal")])

    def test_um_desfazer_volta_tudo(self):
        etapa_antes = self.ficha()["etapa"]
        chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid,
               pedido_confirmar_tudo(self.pos, {"etapa": True, "dados": [0], "pessoal": [], "lembretes": [0]}))
        chamar(self.p, "POST", "/api/desfazer", {})
        f = self.ficha()
        self.assertEqual(f["etapa"], etapa_antes)
        self.assertEqual(f["outros_contatos"], [])
        self.assertFalse(chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]["sugestao"]["gravados"])

    def test_sem_marcas_continua_como_antes(self):
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, pedido_confirmar_tudo(self.pos))
        self.assertEqual(st, 200)
        self.assertNotIn("ficha", r["gravados"])
        self.assertNotIn("Levado para a ficha", r["mensagem"])

    def test_confirmar_o_resto_com_um_campo_leva_a_ficha(self):
        """Revisor (13/12): ela confirmou campo por campo e deixou um só para o Confirmar tudo."""
        corpo = pedido_confirmar_tudo(self.pos, {"etapa": True, "dados": [0]})
        unico = dict(corpo, quais=["resumo"])
        r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, unico)[1]
        self.assertIn("ficha", r["gravados"])
        self.assertEqual(len(self.ficha()["outros_contatos"]), 1)

    def test_nada_marcado_deixa_a_ficha_para_depois(self):
        """Revisor (13/12): desmarcou tudo e tocou Confirmar tudo; o bloco continua para levar depois."""
        r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid,
                   pedido_confirmar_tudo(self.pos, {"etapa": False, "dados": [], "pessoal": [], "lembretes": []}))[1]
        self.assertNotIn("ficha", r["gravados"])
        self.assertNotIn("Levado para a ficha", r["mensagem"])
        depois = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]  # revisor (13/12): o bloco segue para levar depois
        self.assertTrue(depois["evento"]["registrado"])
        self.assertTrue(depois["ficha"]["etapa"])
        st, r2 = chamar(self.p, "POST", "/api/pos/%d/ficha" % self.eid, {"etapa": True})
        self.assertEqual(st, 200)
        self.assertEqual(self.ficha()["etapa"], "Em retomada")

    def test_um_campo_so_nao_leva_a_ficha(self):
        corpo = {"campos": {"resumo": self.pos["sugestao"]["conteudo"]["resumo"]}, "quais": ["resumo"],
                 "ficha": {"etapa": True, "dados": [0]}}
        r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, corpo)[1]
        self.assertNotIn("ficha", r["gravados"])
        self.assertEqual(self.ficha()["outros_contatos"], [])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeConfirmarTudoLevaFicha(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        cid = cid_cantina(p)
        with open(os.path.join(ENTRADA, CANTINA), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        eid = 7
        inicio = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": CANTINA, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
                  ["POST", "/api/reunioes/%d/analisar" % eid, {}]]
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in inicio]
        pos = chamar(p, "GET", "/api/pos/%d" % eid)[1]
        resto = [["POST", "/api/pos/%d/confirmar" % eid, pedido_confirmar_tudo(pos, {"etapa": True, "dados": [0], "pessoal": [1], "lembretes": [0]})],
                 ["GET", "/api/pos/%d" % eid],
                 ["GET", "/api/clientes/%d" % cid],
                 ["POST", "/api/desfazer", {}],
                 ["GET", "/api/clientes/%d" % cid]]
        py.append({"status": 200, "dados": None})
        py += [dict(zip(("status", "dados"), chamar(p, *x))) for x in resto]
        pedidos = inicio + [["GET", "/api/pos/%d" % eid]] + resto
        self.assertIn("Levado para a ficha", py[3]["dados"]["mensagem"])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(len(js), len(py))
        for i, (a, b) in enumerate(zip(py, js)):
            if a["dados"] is None:
                continue  # GET da revisão só para montar o pedido
            self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
