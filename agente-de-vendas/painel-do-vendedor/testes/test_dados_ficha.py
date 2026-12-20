"""Tarefa 16, sobra de 11/12 (sessão das 04h de 12/12): o dado de negócio novo que a conversa traz vai para a ficha,
como pedem os gabaritos da Cantina da Nonna (contato do Pietro, só para entrega) e da Boa Mesa (assunto a retomar
passa de dezembro para janeiro). Vem marcado no bloco "Para conferir na ficha", entra com Levar para a ficha e
sai com o Desfazer. Servidor e demonstração iguais. Só dados fictícios."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor.nucleo import mensagem_levado
from testes import apoio
from testes.apoio import chamar

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
CASOS = {"cantina-da-nonna-2026-12-03.txt": "giovana@cantinadanonna.example",
         "boa-mesa-2026-12-03.vtt": "wagner@restauranteboamesa.example"}


def preparar(p, nome):
    cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (CASOS[nome],)).fetchone()[0]
    shutil.copy(os.path.join(ENTRADA, nome), p.pasta().entrada)
    r = chamar(p, "POST", "/api/reunioes/registrar", {"nome": nome, "cliente_id": cid, "consentimento": True})[1]
    chamar(p, "POST", "/api/reunioes/%d/analisar" % r["id"], {})
    return cid, r["id"]


def linha_do_tempo(p, cid):
    return [(a["titulo"], a["corpo"]) for a in chamar(p, "GET", "/api/clientes/%d" % cid)[1]["linha"]]


class TestDadosDaFicha(unittest.TestCase):
    def test_pietro_vai_para_a_ficha_so_para_entrega(self):
        p = apoio.painel()
        cid, eid = preparar(p, "cantina-da-nonna-2026-12-03.txt")
        f = chamar(p, "GET", "/api/pos/%d" % eid)[1]["ficha"]
        self.assertEqual(len(f["dados"]), 1)
        self.assertIn("(00) 90000-0313", f["dados"][0])
        self.assertIn("Pedido e preço continuam com a Gio", f["dados"][0])
        r = chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"etapa": True, "dados": [0], "pessoal": [], "lembretes": []})[1]
        self.assertIn("1 dado novo", r["mensagem"])
        self.assertIn(("Dado novo da ficha", f["dados"][0]), linha_do_tempo(p, cid))

    def test_pietro_vira_segundo_contato_com_telefone(self):
        """Sobra da tarefa 16 (usuária de teste, 12/12 04h): o Pietro aparece no alto da ficha como segundo contato."""
        p = apoio.painel()
        cid, eid = preparar(p, "cantina-da-nonna-2026-12-03.txt")
        self.assertEqual(chamar(p, "GET", "/api/clientes/%d" % cid)[1]["outros_contatos"], [])
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"dados": [0], "pessoal": [], "lembretes": []})
        o = chamar(p, "GET", "/api/clientes/%d" % cid)[1]["outros_contatos"]
        self.assertEqual(o, [{"texto": "Contato para entrega: Pietro, filho da Gio. Pedido e preço continuam com a Gio",
                              "telefone": "(00) 90000-0313"}])
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(chamar(p, "GET", "/api/clientes/%d" % cid)[1]["outros_contatos"], [])

    def test_busca_acha_o_pietro_depois_de_levado(self):
        """Sobra da tarefa 16 (usuária de teste, 12/12 11h): "busquei Pietro em Clientes e não achei"."""
        p = apoio.painel()
        cid, eid = preparar(p, "cantina-da-nonna-2026-12-03.txt")
        self.assertEqual(chamar(p, "GET", "/api/clientes", consulta={"q": "pietro"})[1]["total"], 0)
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"dados": [0], "pessoal": [], "lembretes": []})
        r = chamar(p, "GET", "/api/clientes", consulta={"q": "Piétro"})[1]
        self.assertEqual([x["id"] for x in r["clientes"]], [cid])
        self.assertIn("Pietro", r["clientes"][0]["achado"])  # usuária de teste (13/12): a linha diz por que achou
        self.assertNotIn("achado", chamar(p, "GET", "/api/clientes", consulta={"q": "cantina"})[1]["clientes"][0])
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(chamar(p, "GET", "/api/clientes", consulta={"q": "pietro"})[1]["total"], 0)

    def test_assunto_a_retomar_da_boa_mesa_passa_para_janeiro(self):
        p = apoio.painel()
        cid, eid = preparar(p, "boa-mesa-2026-12-03.vtt")
        f = chamar(p, "GET", "/api/pos/%d" % eid)[1]["ficha"]
        self.assertEqual(len(f["dados"]), 1)
        self.assertIn("de dezembro para janeiro", f["dados"][0])
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"dados": [0]})

    def test_desmarcado_nao_entra_e_desfazer_tira(self):
        p = apoio.painel()
        cid, eid = preparar(p, "cantina-da-nonna-2026-12-03.txt")
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"dados": []})
        self.assertFalse([t for t in linha_do_tempo(p, cid) if t[0] == "Dado novo da ficha"])
        p2 = apoio.painel()
        cid2, eid2 = preparar(p2, "cantina-da-nonna-2026-12-03.txt")
        chamar(p2, "POST", "/api/pos/%d/ficha" % eid2, {"dados": [0]})
        chamar(p2, "POST", "/api/desfazer", {})
        self.assertFalse([t for t in linha_do_tempo(p2, cid2) if t[0] == "Dado novo da ficha"])

    def test_dado_novo_sensivel_nao_entra(self):
        """Revisor (04h37) e auditor (07h05): dado novo com saúde é descartado, como o lado pessoal."""
        p = apoio.painel()
        cid, eid = preparar(p, "cantina-da-nonna-2026-12-03.txt")
        s = p.reg.um("sugestoes", chamar(p, "GET", "/api/pos/%d" % eid)[1]["sugestao"]["id"])
        c = json.loads(s["conteudo"])
        c["dados_ficha"] = [{"texto": "Contato para entrega: Pietro"}, {"texto": "A Gio ficou internada com pressão alta"}]
        with p.reg.grupo("teste"):
            p.reg.atualizar("sugestoes", s["id"], {"conteudo": json.dumps(c, ensure_ascii=False)})
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"dados": [0, 1]})
        textos = " ".join(t[1] for t in linha_do_tempo(p, cid))
        self.assertIn("Contato para entrega: Pietro", textos)
        self.assertNotIn("internada", textos)

    def test_mensagem_por_tipo(self):
        self.assertEqual(mensagem_levado({"etapa": True, "dados": 2, "lembretes": 1}, []),
                         "Levado para a ficha: a etapa, 2 dados novos e 1 lembrete")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeDadosDaFicha(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        for nome in CASOS:
            p = apoio.painel()
            cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (CASOS[nome],)).fetchone()[0]
            with open(os.path.join(ENTRADA, nome), "rb") as f:
                conteudo = base64.b64encode(f.read()).decode()
            eid = 7
            pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": nome, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
                       ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                       ["GET", "/api/pos/%d" % eid],
                       ["POST", "/api/pos/%d/ficha" % eid, {"etapa": True, "dados": [0], "pessoal": [], "lembretes": [0]}],
                       ["GET", "/api/clientes/%d" % cid]]  # sessão das 10h de 12/12: outros contatos iguais na demonstração
            py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
            self.assertTrue(py[2]["dados"]["ficha"]["dados"])
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(pedidos, f)
            try:
                saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                       capture_output=True, text=True, timeout=60, check=True).stdout
            finally:
                os.unlink(f.name)
            js = json.loads(saida)
            for i, (a, b) in enumerate(zip(py, js)):
                self.assertEqual(a, b, "%s, pedido %d: %s" % (nome, i, pedidos[i][1]))

    def test_busca_do_pietro_igual_na_demonstracao(self):
        nome = "cantina-da-nonna-2026-12-03.txt"
        p = apoio.painel()
        cid = p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (CASOS[nome],)).fetchone()[0]
        with open(os.path.join(ENTRADA, nome), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": nome, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
                   ["POST", "/api/reunioes/7/analisar", {}],
                   ["POST", "/api/pos/7/ficha", {"dados": [0], "pessoal": [], "lembretes": []}]]
        for x in pedidos:
            chamar(p, x[0], x[1], x[2])
        py = chamar(p, "GET", "/api/clientes", consulta={"q": "pietro"})[1]
        self.assertEqual(py["total"], 1)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos + [["GET", "/api/clientes?q=pietro"]], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(json.loads(saida)[-1]["dados"], py)


if __name__ == "__main__":
    unittest.main()
