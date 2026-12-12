"""Tarefa 16 (rodada das 4h de 11/12): "Levar para a ficha" com um toque, na revisão da conversa do Ateliê Margarida.

A vendedora (10/12 às 18h26): "Está tudo certo, mas passar para a ficha ainda é comigo, um por um."
Com um toque entram na ficha a etapa sugerida, o lado pessoal "a confirmar" que ela deixou marcado, o lembrete e o
registro da reunião na linha do tempo. O que ela desmarca não entra; frase com dado sensível nunca entra; um passo do
Desfazer. O lado pessoal traz o ateliê aberto em maio de 2021 (cenarios/gabaritos/2026-12-03-atelie-margarida.md).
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
from testes.test_analise_atelie import ATELIE, ENTRADA, registrar_e_analisar

WEB = os.path.join(apoio.RAIZ, "web", "js")


def cid_atelie(p):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", ("simone@ateliemargarida.example",)).fetchone()[0]


class TestLevarParaFicha(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.eid = registrar_e_analisar(self.p)
        self.cid = cid_atelie(self.p)
        self.f = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]["ficha"]

    def levar(self, corpo):
        return chamar(self.p, "POST", "/api/pos/%d/ficha" % self.eid, corpo)

    def ficha(self):
        return chamar(self.p, "GET", "/api/clientes/%d" % self.cid)[1]

    def test_atelie_aberto_em_2021_no_lado_pessoal(self):
        self.assertTrue(any("2021" in x and "garagem" in x for x in self.f["pessoal"]))

    def test_um_toque_leva_tudo_que_ficou_marcado(self):
        antes = self.ficha()
        self.assertEqual(antes["etapa"], "Novo contato")
        st, r = self.levar({"etapa": True, "pessoal": list(range(len(self.f["pessoal"]))), "lembretes": [0]})
        self.assertEqual(st, 200)
        self.assertTrue(r["desfazer"])
        self.assertEqual(r["cliente_id"], self.cid)
        depois = self.ficha()
        self.assertEqual(depois["etapa"], "Em conversa")
        linha = depois["linha"]
        # sessão das 13h30 de 11/12: marcar e levar já é o sim dela; o lado pessoal entra confirmado
        pessoal = [a["corpo"] for a in linha if a["titulo"] == "Lado pessoal"]
        self.assertEqual(sorted(pessoal), sorted(self.f["pessoal"]))
        self.assertTrue(any(a["titulo"] == "Lembrete (não é tarefa)" and "11/12" in a["corpo"] for a in linha))
        reuniao = [a for a in linha if a["tipo"] == "reuniao"]
        self.assertEqual(len(reuniao), 1)
        self.assertIn("R$ 680,00", reuniao[0]["corpo"])
        self.assertEqual(reuniao[0]["quando"][:10], "2026-12-03")  # a data da conversa, não a de hoje
        self.assertIn("Registro da reunião na linha do tempo", r["entrou"])
        self.assertIn("Etapa: Em conversa", r["entrou"])
        # o lembrete não vira tarefa
        self.assertFalse(any("aniversário" in t["titulo"].lower() or "promoção" in t["titulo"].lower() for t in depois["tarefas"]))

    def test_numero_do_aviso_e_o_que_ela_marcou(self):
        # rodada das 10h de 11/12 (vendedora, 10h08): "diz 6 itens, mas marquei 4"
        st, r = self.levar({"etapa": True, "pessoal": [0, 2], "lembretes": [0]})
        self.assertEqual(st, 200)
        # sessão das 13h30 de 11/12 (usuária de teste: "diz 4, marquei 2"): o número vem por tipo
        self.assertTrue(r["mensagem"].startswith("Levado para a ficha: a etapa, 2 do lado pessoal, 1 lembrete"), r["mensagem"])
        self.assertIn("o registro da reunião", r["mensagem"])
        self.assertGreater(len(r["entrou"]), 4)  # o registro (e o próximo passo) entram sem caixa, pelo nome

    def test_o_que_ela_desmarca_nao_entra(self):
        alice = [i for i, x in enumerate(self.f["pessoal"]) if "Alice" in x][0]
        outros = [i for i in range(len(self.f["pessoal"])) if i != alice]
        self.levar({"etapa": False, "pessoal": outros, "lembretes": []})
        depois = self.ficha()
        self.assertEqual(depois["etapa"], "Novo contato")
        tudo = json.dumps(depois["linha"], ensure_ascii=False)
        self.assertNotIn("Alice", tudo)
        self.assertNotIn("Lembrete (não é tarefa)", tudo)

    def test_desfazer_volta_o_que_foi_para_a_ficha_e_guarda_a_reuniao(self):
        # rodada das 5h de 11/12 (vendedora, 04h18): "Desfazer apagou também a reunião"
        n = len(self.ficha()["linha"])
        st, r = self.levar({"etapa": True, "pessoal": [0, 1, 2], "lembretes": [0]})
        self.assertIn("Registro da reunião na linha do tempo", r["entrou"])
        chamar(self.p, "POST", "/api/desfazer", {})
        depois = self.ficha()
        self.assertEqual(depois["etapa"], "Novo contato")
        self.assertEqual(len(depois["linha"]), n + 1)
        self.assertEqual([a["tipo"] for a in depois["linha"] if a["tipo"] == "reuniao"], ["reuniao"])
        self.assertNotIn("a confirmar", json.dumps(depois["linha"], ensure_ascii=False))
        gravados = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]["sugestao"]["gravados"]
        self.assertIn("resumo", gravados)
        self.assertNotIn("ficha", gravados)
        # levar de novo não duplica a reunião
        self.levar({"etapa": True, "pessoal": [], "lembretes": []})
        self.assertEqual(len([a for a in self.ficha()["linha"] if a["tipo"] == "reuniao"]), 1)

    def test_proximo_passo_deixa_de_mandar_marcar_a_visita(self):
        # rodada das 5h de 11/12 (vendedora): a visita de 17/12 já está marcada
        self.assertIn("marcar uma visita", self.ficha()["proximo_passo"])
        st, r = self.levar({"etapa": False, "pessoal": [], "lembretes": []})
        depois = self.ficha()
        self.assertNotIn("visita", depois["proximo_passo"].lower())
        self.assertIn("tabela", depois["proximo_passo"])
        self.assertEqual(depois["proximo_data"], "2026-12-04")
        self.assertTrue(any(x.startswith("Próximo passo: ") for x in r["entrou"]))
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertIn("marcar uma visita", self.ficha()["proximo_passo"])

    def pessoais(self):
        return [a for a in self.ficha()["linha"] if a["titulo"].startswith("Lado pessoal")]

    def test_confirmar_o_lado_pessoal_na_ficha(self):
        # rodada das 5h de 11/12 (vendedora, 04h18): "não achei onde confirmar o a confirmar na ficha". Desde a sessão das
        # 13h30 de 11/12 o Levar para a ficha já grava confirmado; o Confirmar e o Não é isso ficam para o "a confirmar"
        # que já estava na ficha antes disso.
        with self.p.reg.grupo("Teste: lado pessoal a confirmar de antes"):
            for texto in (self.f["pessoal"][0], self.f["pessoal"][2]):
                self.p.nova_atividade("anotacao", "Lado pessoal, a confirmar", texto, self.cid)
        a, b = self.pessoais()
        st, r = chamar(self.p, "POST", "/api/atividades/%d/pessoal" % a["id"], {"confirmar": True})
        self.assertEqual(st, 200)
        self.assertTrue(r["desfazer"])
        st, r = chamar(self.p, "POST", "/api/atividades/%d/pessoal" % b["id"], {"confirmar": False})
        self.assertEqual(st, 200)
        self.assertEqual([(x["titulo"], x["corpo"]) for x in self.pessoais()], [("Lado pessoal", a["corpo"])])
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual(sorted(x["titulo"] for x in self.pessoais()), ["Lado pessoal", "Lado pessoal, a confirmar"])
        # só vale para o lado pessoal a confirmar
        self.assertEqual(chamar(self.p, "POST", "/api/atividades/%d/pessoal" % a["id"], {"confirmar": True})[0], 404)
        self.levar({"pessoal": []})  # grava o registro da reunião na linha do tempo
        reuniao = [x for x in self.ficha()["linha"] if x["tipo"] == "reuniao"][0]
        self.assertEqual(chamar(self.p, "POST", "/api/atividades/%d/pessoal" % reuniao["id"], {"confirmar": False})[0], 404)
        self.assertEqual(chamar(self.p, "POST", "/api/atividades/%d/pessoal" % b["id"], {"confirmar": "sim"})[0], 400)

    def test_segundo_toque_nao_duplica(self):
        self.levar({"etapa": True, "pessoal": [0], "lembretes": [0]})
        n = len(self.ficha()["linha"])
        st, r = self.levar({"etapa": True, "pessoal": [0], "lembretes": [0]})
        self.assertFalse(r["desfazer"])
        self.assertEqual(len(self.ficha()["linha"]), n)
        self.assertIn("ficha", chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]["sugestao"]["gravados"])

    def test_indice_invalido_e_ignorado(self):
        st, r = self.levar({"pessoal": [99, -1, "0", True], "lembretes": "tudo"})
        self.assertEqual(st, 200)
        self.assertNotIn("Lado pessoal", json.dumps(r["entrou"], ensure_ascii=False))

    def test_frase_sensivel_nunca_entra(self):
        s = self.p.reg.todos("sugestoes")[-1]
        c = json.loads(s["conteudo"])
        c["pessoal_itens"].append({"texto": "Ela está fazendo quimioterapia", "a_confirmar": True})
        self.p.reg.db.execute("UPDATE sugestoes SET conteudo=? WHERE id=?", (json.dumps(c, ensure_ascii=False), s["id"]))
        f = chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1]["ficha"]
        self.levar({"pessoal": list(range(len(f["pessoal"])))})
        self.assertNotIn("quimio", json.dumps(self.ficha(), ensure_ascii=False).lower())

    def test_tela_tem_o_botao_e_a_ficha_mostra_o_que_entrou(self):
        with open(os.path.join(WEB, "05-funil-pos.js"), encoding="utf-8") as f:
            pos = f.read()
        with open(os.path.join(WEB, "04-clientes.js"), encoding="utf-8") as f:
            cli = f.read()
        self.assertIn('"Levar para a ficha"', pos)
        self.assertIn('"/api/pos/" + id + "/ficha"', pos)
        self.assertIn('type: "checkbox"', pos)
        self.assertIn('var liga = !levada && (guardada != null ? guardada : nome !== "pessoal");', pos)  # lado pessoal desmarcado de início; só fica marcado o que ela marcou (12/12, 11h)
        self.assertIn("Entrou agora pela reunião", cli)
        self.assertIn('"/api/atividades/" + a.id + "/pessoal"', cli)  # Confirmar e Não é isso na linha do tempo

    def test_levar_para_a_ficha_no_pe_fixo_junto_do_confirmar_tudo(self):
        # rodada das 5h de 11/12 (vendedora, 04h18): "Levar para a ficha" só aparecia rolando
        with open(os.path.join(WEB, "05-funil-pos.js"), encoding="utf-8") as f:
            pos = f.read()
        pe = pos[pos.index('el("div", { "class": "pe-fixo"'):]
        pe = pe[:pe.index("])\n")]
        self.assertIn('"Confirmar tudo"', pe)
        self.assertIn('botao("Levar para a ficha"', pe)
        self.assertIn('k: "pos-levar-pe"', pe)
        with open(os.path.join(apoio.RAIZ, "web", "estilo.css"), encoding="utf-8") as f:
            self.assertIn(".pe-fixo.com-ficha{", f.read())


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeLevarParaFicha(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        cid = cid_atelie(p)
        with open(os.path.join(ENTRADA, ATELIE), "rb") as f:
            conteudo = base64.b64encode(f.read()).decode()
        eid = 7
        pedidos = [["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": ATELIE, "conteudo": conteudo, "cliente_id": cid, "consentimento": True}],
                   ["POST", "/api/reunioes/%d/analisar" % eid, {}],
                   ["POST", "/api/pos/%d/ficha" % eid, {"etapa": True, "pessoal": [0, 2], "lembretes": [0]}],
                   ["POST", "/api/pos/%d/ficha" % eid, {"etapa": True, "pessoal": [0, 2], "lembretes": [0]}],
                   ["GET", "/api/pos/%d" % eid],
                   ["GET", "/api/clientes/%d" % cid],
                   ["POST", "/api/desfazer", {}],  # rodada das 5h: volta só o que foi à ficha, a reunião fica
                   ["GET", "/api/pos/%d" % eid],
                   ["GET", "/api/clientes/%d" % cid]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        # sessão das 13h30 de 11/12: levar de novo grava o lado pessoal já confirmado; Desfazer volta (os dois lados iguais)
        chamar(p, "POST", "/api/pos/%d/ficha" % eid, {"pessoal": [0, 2]})
        pedidos.append(["POST", "/api/pos/%d/ficha" % eid, {"pessoal": [0, 2]}])
        mais = [["GET", "/api/clientes/%d" % cid],
                ["POST", "/api/desfazer", {}],
                ["GET", "/api/clientes/%d" % cid]]
        py.append({"status": 200, "dados": None})
        py += [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in mais]
        pedidos += mais
        self.assertEqual(py[2]["status"], 200)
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
                continue  # o mesmo pedido já foi feito antes no servidor
            self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
