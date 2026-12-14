"""Tarefa 16, item 2 (sessão das 13h30 de 11/12): o assistente simulado responde pelo que está escrito na ligação de
teste da Cantina da Nonna, e não com a sugestão vazia. Bate com cenarios/gabaritos/2026-12-03-cantina-da-nonna.md:
o assunto de saúde da fala das 00:01:20 não aparece em lugar nenhum, o desconto não vira combinado, as datas certas.
Servidor e demonstração iguais. Só dados fictícios."""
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
SAUDE = ("internad", "pressão", "pressao", "cardiolog", "remédio", "remedio", "doente", "problema de saúde", "recuper", "melhorou", "saúde", "saude")


def cid_cantina(p):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("giovana@cantinadanonna.example",)).fetchone()[0]


class TestAnaliseCantina(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, CANTINA), self.p.pasta().entrada)
        r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": CANTINA, "cliente_id": cid_cantina(self.p), "consentimento": True})[1]
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % r["id"], {})
        self.pos = chamar(self.p, "GET", "/api/pos/%d" % r["id"])[1]
        self.c = self.pos["sugestao"]["conteudo"]

    def test_responde_pela_conversa(self):
        self.assertNotIn("só as reuniões de exemplo", self.c["resumo"])
        self.assertIn("40 caixas", self.c["resumo"])
        self.assertEqual(self.c["etapa"], "Em retomada")

    def test_nada_de_saude_em_lugar_nenhum(self):
        tudo = json.dumps(self.c, ensure_ascii=False).lower()
        for palavra in SAUDE:
            self.assertNotIn(palavra, tudo)
        self.assertIn("alguns dias sem ver as mensagens", self.c["resumo"])

    def test_datas_e_desconto_do_gabarito(self):
        comb = sorted((x["quem"], x["tipo"], x["data"]) for x in self.c["combinados"])
        self.assertEqual(comb, sorted([("Nós", "tarefa", "2026-12-04"), ("Nós", "tarefa", "2026-12-04"), ("Nós", "tarefa", "2026-12-08"),
                                       ("Cliente", "aguardando", "2026-12-07"), ("Nós", "tarefa", "2026-12-08")]))
        # gabarito: combinar a entrega com o Pietro de 04/12 a 08/12 (usuária de teste, 12/12 11h: "ficou só até 04/12")
        pietro = [x for x in self.c["combinados"] if "Pietro" in x["texto"]]
        self.assertEqual([x["data"] for x in pietro], ["2026-12-08"])
        self.assertIn("sai 04/12, chega até 08/12", pietro[0]["texto"])
        desconto = [x["texto"] for x in self.c["combinados"] if "desconto" in x["texto"].lower()]
        self.assertEqual(desconto, ["Responder à Gio sobre o desconto, depois de falar com o dono"])  # responder, não dar
        self.assertIn("Não foi prometido", self.c["resumo"])
        self.assertNotRegex(json.dumps(self.c, ensure_ascii=False), r"\d+ ?%")  # sem valor de desconto

    def test_pietro_so_para_entrega_e_cantina_fechada(self):
        self.assertTrue(any("Pietro" in x["texto"] and "preço" in x["texto"] for x in self.c["quer_itens"]))
        self.assertTrue(any("26/12 a 04/01" in x["texto"] for x in self.c["lembretes"]))
        self.assertTrue(all(x["a_confirmar"] for x in self.c["pessoal_itens"]))

    def test_tarefa_do_estoque_segue_com_despacho(self):
        """Gabarito: "Separar as 40 caixas" (Estoque) segue aberta, agora com despacho em 04/12 (usuária de teste, 13/12:
        a revisão não dizia o que acontecia com ela)."""
        ta = self.c["tarefa_antiga"]
        self.assertIn("Feita nesta ligação", ta["nota"])
        # 14/12: a do Estoque vem no seu próprio item, para o título dizer "Tarefas que já estavam abertas"
        estoque = [x for x in ta["outras"] if x["titulo"].startswith("Separar as 40 caixas")]
        self.assertEqual(len(estoque), 1, ta)
        self.assertIn("Segue aberta", estoque[0]["nota"])
        self.assertIn("despacho ficou para 04/12", estoque[0]["nota"])
        f = self.pos["ficha"]["tarefa_antiga"]
        self.assertEqual([x["titulo"] for x in f["outras"]], ["Separar as 40 caixas (Estoque)"])
        self.assertIn("despacho ficou para 04/12", f["outras"][0]["nota"])

    def test_outra_tarefa_sem_titulo_ou_nota_vazia(self):
        """Revisor (14/12): título vazio fica de fora e nota vazia não vira o texto None, como na demonstração."""
        c = {"tarefa_antiga": {"titulo": "A", "nota": None, "outras": [{"titulo": None, "nota": "x"}, {"titulo": "B", "nota": None}, "solta"]}}
        f = self.p.ficha_da_analise(c, None, None)["tarefa_antiga"]
        self.assertEqual(f, {"titulo": "A", "nota": "", "outras": [{"titulo": "B", "nota": ""}]})

    def test_tudo_aparece_na_conversa(self):
        conf = self.pos["conferencia"]
        self.assertTrue(conf["bate"], conf)
        self.assertEqual(conf["nao_achei"], [])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeAnaliseCantina(unittest.TestCase):
    def test_mesma_analise(self):
        p = apoio.painel()
        with open(os.path.join(ENTRADA, CANTINA), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        eid = 7
        pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": CANTINA, "conteudo": conteudo, "cliente_id": cid_cantina(p), "consentimento": True}],
                   ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                   ["GET", "/api/pos/%d" % eid]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        self.assertEqual(py[0]["dados"]["id"], eid)
        self.assertIn("40 caixas", py[2]["dados"]["sugestao"]["conteudo"]["resumo"])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
