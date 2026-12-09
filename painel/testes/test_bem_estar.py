"""Aba Bem-estar (tarefa 14): só da vendedora, nada de saúde guardado, e igual no servidor e na demonstração."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.test_paridade import normal

SAUDE = ("humor", "sono", "sintoma", "sentindo", "saude", "saúde", "cansaco", "cansaço", "estresse", "ansiedade")

PASSOS = [
    ["GET", "/api/bem-estar"],
    ["POST", "/api/bem-estar", {"dica": False}],
    ["GET", "/api/bem-estar"],
    ["POST", "/api/bem-estar", {"dica": True}],
    ["POST", "/api/bem-estar", {"conversa": "feito"}],
    ["GET", "/api/bem-estar"],
    ["POST", "/api/relogio", {"dias": 14}],
    ["GET", "/api/bem-estar"],
    ["POST", "/api/relogio", {"dias": 1}],
    ["GET", "/api/bem-estar"],
    ["POST", "/api/bem-estar", {"humor": "cansada"}],
    ["POST", "/api/bem-estar", {"dica": True, "sono": "pouco"}],
    ["POST", "/api/bem-estar", {"conversa": "triste"}],
    ["POST", "/api/bem-estar", {}],
]


class TestBemEstar(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def chamar(self, metodo, caminho, corpo=None):
        return apoio.chamar(self.p, metodo, caminho, corpo)

    def test_comeca_com_dica_e_lembrete(self):
        st, r = self.chamar("GET", "/api/bem-estar")
        self.assertEqual(st, 200)
        self.assertTrue(r["dica"]["ligada"])
        self.assertTrue(r["dica"]["texto"])
        self.assertTrue(r["conversa"]["lembrar"])
        self.assertIn("fim", r["jornada"])

    def test_desligar_a_dica(self):
        self.chamar("POST", "/api/bem-estar", {"dica": False})
        r = self.chamar("GET", "/api/bem-estar")[1]
        self.assertFalse(r["dica"]["ligada"])
        self.assertEqual(r["dica"]["texto"], "")

    def test_lembrete_a_cada_15_dias(self):
        self.chamar("POST", "/api/bem-estar", {"conversa": "feito"})
        r = self.chamar("GET", "/api/bem-estar")[1]
        self.assertEqual(r["conversa"], {"lembrar": False, "faltam": 15})

    def test_nada_de_saude_e_guardado(self):
        antes = self.p.reg.db.execute("SELECT chave, valor FROM preferencias").fetchall()
        for corpo in ({"humor": "cansada"}, {"dica": True, "sono": "pouco"}, {"sintoma": "dor"}, {"conversa": "triste"}, {}):
            st, r = self.chamar("POST", "/api/bem-estar", corpo)
            self.assertEqual(st, 400, corpo)
        depois = self.p.reg.db.execute("SELECT chave, valor FROM preferencias").fetchall()
        self.assertEqual(antes, depois)
        # o que pode ser guardado: só a dica ligada e a data da conversa
        self.chamar("POST", "/api/bem-estar", {"dica": False})
        self.chamar("POST", "/api/bem-estar", {"conversa": "feito"})
        chaves = {c for c, _ in self.p.reg.db.execute("SELECT chave, valor FROM preferencias").fetchall()}
        self.assertLessEqual(chaves - {c for c, _ in antes}, {"dica_dia", "conversa_em"})
        texto = json.dumps(self.chamar("GET", "/api/bem-estar")[1], ensure_ascii=False).lower()
        for p in SAUDE:
            self.assertNotIn(p, texto)

    def test_tela_sem_pergunta_de_saude_nem_dono(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "08-bem-estar.js"), encoding="utf-8") as f:
            js = f.read()
        tela = js.split("TELAS[\"bem-estar\"]", 1)[1].lower()
        for p in SAUDE + ("dono", "gestor", "chefe"):
            self.assertNotIn(p, tela)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        py = []
        for passo in PASSOS:
            st, obj = apoio.chamar(self.p, passo[0], passo[1], passo[2] if len(passo) > 2 else None)
            py.append({"status": st, "dados": obj})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in PASSOS], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(len(js), len(py))
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s %s" % (i, PASSOS[i][0], PASSOS[i][1]))


if __name__ == "__main__":
    unittest.main()
