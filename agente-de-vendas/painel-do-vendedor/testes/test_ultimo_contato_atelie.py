"""Tarefa 15 (sobra da vendedora, 11/12): o Ateliê Margarida mostrava "último contato há 2 dias", mas a conversa foi em 03/12.

A mensagem pelo site da base de clientes estava em 05/12, depois da conversa. Ela passou para 01/12: antes da conversa
registrada, o último contato é 01/12; depois, é a conversa de 03/12. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import sensivel
from testes import apoio
from testes.apoio import chamar
from testes.test_analise_atelie import ATELIE, ENTRADA, registrar_e_analisar


class TestUltimoContatoAtelie(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.atelie = self.p.reg.db.execute("SELECT id FROM contatos WHERE email=?",
                                            ("simone@ateliemargarida.example",)).fetchone()[0]

    def linha(self):
        return [l for l in chamar(self.p, "GET", "/api/clientes")[1]["clientes"] if l["id"] == self.atelie][0]

    def test_mensagem_do_site_vem_antes_da_conversa(self):
        self.assertEqual(self.linha()["ultimo_contato"], "2026-12-01")

    def test_conversa_de_03_12_conta_como_ultimo_contato(self):
        eid = registrar_e_analisar(self.p)
        # a vendedora leva para a ficha: a reunião de 03/12 entra na linha do tempo
        st, r = chamar(self.p, "POST", "/api/pos/%d/ficha" % eid, {"etapa": True})
        self.assertEqual(st, 200, r)
        l = self.linha()
        self.assertEqual(l["ultimo_contato"][:10], "2026-12-03")
        self.assertNotIn("2 dias", l["ultimo_rotulo"])
        self.assertEqual(l["proximo_rotulo"], "Atrasado 3 dias")
        self.assertIn("04/12", l["retorno_motivo"])


class TestFichaDizOUltimoContato(unittest.TestCase):
    """11/12 (vendedora, 10h08): a lista dizia "último contato há 6 dias" e a ficha "Nenhum contato registrado ainda".
    Agora a ficha traz a data do último contato da mesma conta da lista e o contato de 01/12 na linha do tempo."""

    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.atelie = self.p.reg.db.execute("SELECT id FROM contatos WHERE email=?",
                                            ("simone@ateliemargarida.example",)).fetchone()[0]

    def lista_e_ficha(self):
        l = [x for x in chamar(self.p, "GET", "/api/clientes")[1]["clientes"] if x["id"] == self.atelie][0]
        return l, chamar(self.p, "GET", "/api/clientes/%d" % self.atelie)[1]

    def test_antes_de_levar_ficha_mostra_01_12(self):
        l, f = self.lista_e_ficha()
        self.assertEqual((f["ultimo_dia"], f["ultimo_rotulo"]), ("01/12", "Há 6 dias"))
        self.assertEqual((l["ultimo_dia"], l["ultimo_rotulo"]), (f["ultimo_dia"], f["ultimo_rotulo"]))
        dia = [x for x in f["linha"] if x["quando_rotulo"] == "01/12"]
        self.assertEqual(len(dia), 1, f["linha"])
        self.assertIn("site", dia[0]["titulo"])
        self.assertEqual(dia[0]["origem_rotulo"], "Base de clientes")

    def test_depois_de_levar_ficha_mostra_03_12(self):
        eid = registrar_e_analisar(self.p)
        st, r = chamar(self.p, "POST", "/api/pos/%d/ficha" % eid, {"etapa": True})
        self.assertEqual(st, 200, r)
        l, f = self.lista_e_ficha()
        self.assertEqual(f["ultimo_dia"], "03/12")
        self.assertEqual((l["ultimo_dia"], l["ultimo_rotulo"]), (f["ultimo_dia"], f["ultimo_rotulo"]))
        # o 01/12 continua escrito na linha do tempo, abaixo da reunião
        self.assertIn("01/12", [x["quando_rotulo"] for x in f["linha"]])

    def test_dia_do_registro_nao_repete(self):
        # CLI-001: o registro já tem 26/11 e 27/11; a base só acrescenta os dias que faltam
        cid = self.p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (self.p.reg.um("contatos", 1)["email"],)).fetchone()[0]
        f = chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]
        dias = [x["quando"][:10] for x in f["linha"] if x["tipo"] != "pedido"]
        self.assertEqual(len(dias), len(set(dias)), dias)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        pedidos = [["GET", "/api/clientes", None], ["GET", "/api/clientes/%d" % self.atelie, None]]
        py = [chamar(self.p, m, c)[1] for m, c, _ in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as arq:
            json.dump(pedidos, arq)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), arq.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(arq.name)
        js = [x["dados"] if isinstance(x, dict) and "dados" in x else x for x in json.loads(saida)]
        lj = [x for x in js[0]["clientes"] if x["id"] == self.atelie][0]
        self.assertEqual(lj["ultimo_dia"], "01/12")
        self.assertEqual(js[1]["ultimo_dia"], py[1]["ultimo_dia"])
        self.assertEqual(js[1]["linha"], py[1]["linha"])


class TestFraseDaBaseSemDadoSensivel(unittest.TestCase):
    """Revisor, 11/12 às 10h: a frase do histórico da base que entra na linha do tempo da ficha passa pelo mesmo filtro
    de dado sensível do painel (tarefa 8), no servidor e na demonstração. Frase fictícia, só para o teste."""
    EMAIL = "simone@ateliemargarida.example"
    FRASE = "Mensagem pelo site pedindo orçamento. Contou que fez uma cirurgia no joelho."
    EXTRA = {EMAIL: {"registros": [{"data": "2026-12-01", "tipo": "email", "resumo": FRASE}]}}

    def setUp(self):
        self.p = apoio.painel()
        self.p.crm[self.EMAIL] = dict(self.p.crm[self.EMAIL], **self.EXTRA[self.EMAIL])
        self.atelie = self.p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (self.EMAIL,)).fetchone()[0]

    def titulo_01_12(self, ficha):
        dia = [x for x in ficha["linha"] if x["origem"] == "crm" and x["quando_rotulo"] == "01/12"]
        self.assertEqual(len(dia), 1, ficha["linha"])
        return dia[0]["titulo"]

    def test_servidor_filtra(self):
        t = self.titulo_01_12(chamar(self.p, "GET", "/api/clientes/%d" % self.atelie)[1])
        self.assertNotIn("cirurgia", t)
        self.assertEqual(t, "Mensagem pelo site pedindo orçamento. " + sensivel.MARCA)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        py = chamar(self.p, "GET", "/api/clientes/%d" % self.atelie)[1]
        with tempfile.TemporaryDirectory() as pasta:
            ped, extra = os.path.join(pasta, "pedidos.json"), os.path.join(pasta, "extra.json")
            with open(ped, "w") as a:
                json.dump([["GET", "/api/clientes/%d" % self.atelie, None]], a)
            with open(extra, "w") as a:
                json.dump(self.EXTRA, a)
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), ped, extra],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        js = json.loads(saida)[0]
        js = js["dados"] if isinstance(js, dict) and "dados" in js else js
        self.assertNotIn("cirurgia", self.titulo_01_12(js))
        self.assertEqual(self.titulo_01_12(js), self.titulo_01_12(py))
        self.assertEqual(js["linha"], py["linha"])


if __name__ == "__main__":
    unittest.main()
