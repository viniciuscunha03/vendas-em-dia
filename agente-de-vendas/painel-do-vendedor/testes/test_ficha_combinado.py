"""Tarefa 12, etapa 4: a ficha traz o último combinado ainda aberto e o problema aberto, no servidor e na demonstração."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.roteiro import ROTEIRO

# do roteiro: reunião do Mercado Sol (cliente 5) confirmada com quatro combinados
REUNIAO = [p for p in ROTEIRO[ROTEIRO.index(["GET", "/api/reunioes"]):] if p[1] in
           ("/api/reunioes/6/transcricao", "/api/reunioes/6/analisar", "/api/pos/6/confirmar") and p[0] == "POST"]


def py_passos(passos):
    p = apoio.painel()
    return [apoio.chamar(p, x[0], x[1], x[2] if len(x) > 2 else None)[1] for x in passos]


def js_passos(passos):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in passos], f)
    try:
        saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                               capture_output=True, text=True, timeout=60, check=True).stdout
    finally:
        os.unlink(f.name)
    return [x["dados"] for x in json.loads(saida)]


class TestFichaServidor(unittest.TestCase):
    def test_problema_aberto_da_marta(self):
        f = py_passos([["GET", "/api/clientes/1"]])[0]
        self.assertEqual(f["problema_aberto"], {"id": 15, "texto": "Entrega atrasada em 27/11 e pedido incompleto em 02/12.",
                                                "desde": "2026-12-02", "quando_rotulo": "desde 02/12",
                                                "prazo": "04/12", "prazo_rotulo": "Passou do prazo, era até 04/12",
                                                "passou": True, "urgente": True})
        # etapa 13: o combinado do cenário dela ("vou verificar e te retorno", 27/11, sem dia) vem dos dados fictícios
        self.assertEqual(f["ultimo_combinado"], {"id": 1, "texto": "Verificar a entrega atrasada e dar retorno", "quem": "Nós",
                                                 "prazo": "", "atrasado": False, "quando_rotulo": "Você deve, sem prazo"})

    def test_sem_problema_e_sem_combinado(self):
        f = py_passos([["GET", "/api/clientes/4"]])[0]
        self.assertIsNone(f["problema_aberto"])
        self.assertIsNone(f["ultimo_combinado"])

    def test_problema_resolvido_some(self):
        p = apoio.painel()
        with p.reg.sem_diario():
            p.reg.atualizar("atividades", 15, {"feito": 1})
        self.assertIsNone(apoio.chamar(p, "GET", "/api/clientes/1")[1]["problema_aberto"])

    def test_ultimo_combinado_aberto_quem_deve_e_prazo(self):
        passos = REUNIAO + [["GET", "/api/clientes/5"], ["POST", "/api/combinados/5", {"cumprido": True}], ["GET", "/api/clientes/5"]]
        r = py_passos(passos)
        k = r[len(REUNIAO)]["ultimo_combinado"]
        self.assertEqual((k["texto"], k["quem"], k["prazo"], k["quando_rotulo"]),
                         ("Visita no Mercado Sol", "Nós", "2026-12-15", "Você deve, até 15/12"))
        k = r[-1]["ultimo_combinado"]  # cumprido o último, vale o anterior ainda aberto (do cliente, já vencido)
        self.assertEqual((k["texto"], k["quem"], k["atrasado"], k["quando_rotulo"]),
                         ("Mandar a contagem de sacolas", "Cliente", False, "Cliente deve, até 8/12"))

    def test_resolvido_com_desfazer(self):
        """Etapa 12: "Resolvido" tira o problema da ficha; Desfazer traz de volta."""
        p = apoio.painel()
        st, r = apoio.chamar(p, "POST", "/api/problemas/15", {"resolvido": True})
        # sessão das 10h de 12/12 (sobra da usuária de teste): o aviso lembra o combinado seu que segue aberto
        self.assertEqual((st, r["mensagem"], r["desfazer"]), (200, "Problema resolvido. Ainda aberto: Verificar a entrega atrasada e dar retorno", True))
        self.assertIsNone(apoio.chamar(p, "GET", "/api/clientes/1")[1]["problema_aberto"])
        apoio.chamar(p, "POST", "/api/desfazer")
        self.assertEqual(apoio.chamar(p, "GET", "/api/clientes/1")[1]["problema_aberto"]["id"], 15)
        apoio.chamar(p, "POST", "/api/problemas/15", {})
        apoio.chamar(p, "POST", "/api/problemas/15", {"resolvido": False})  # reabrir também vale
        self.assertEqual(apoio.chamar(p, "GET", "/api/clientes/1")[1]["problema_aberto"]["id"], 15)

    def test_resolvido_so_em_problema(self):
        p = apoio.painel()
        self.assertEqual(apoio.chamar(p, "POST", "/api/problemas/1", {"resolvido": True})[0], 404)  # atividade comum
        self.assertEqual(apoio.chamar(p, "POST", "/api/problemas/9999", {"resolvido": True})[0], 404)

    def test_sem_dado_sensivel_no_texto(self):
        f = py_passos([["GET", "/api/clientes/1"]])[0]
        texto = json.dumps([f["problema_aberto"], f["ultimo_combinado"]], ensure_ascii=False).lower()
        for palavra in ("cpf", "senha", "saúde", "doença", "token"):
            self.assertNotIn(palavra, texto)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestCumpriOsDois(unittest.TestCase):
    """Usuária de teste (21/12: "pareceu dar baixa três vezes"): resolvido o problema da Marta, a pergunta do combinado leva
    junto o próximo passo vencido, e Cumpri os dois fecha os dois num passo só do Desfazer. Servidor e demonstração iguais."""
    PASSOS = [["POST", "/api/problemas/15", {"resolvido": True}], ["GET", "/api/clientes/1"]]

    def test_pergunta_leva_o_passo_e_fecha_os_dois(self):
        py = py_passos(self.PASSOS)
        k = py[0]["cumprir"]
        self.assertEqual(k["passo_junto"], py[1]["proximo_passo"])
        p = apoio.painel()
        for x in self.PASSOS:
            apoio.chamar(p, *x)
        st, r = apoio.chamar(p, "POST", "/api/clientes/1/resolver-junto", {"passo": k["passo_junto"], "combinado_id": k["id"]})
        self.assertEqual((st, r["mensagem"]), (200, "Feito: o próximo passo e o combinado"))
        f = apoio.chamar(p, "GET", "/api/clientes/1")[1]
        self.assertFalse([x for x in f["combinados"]["nos"]["abertos"] if x["id"] == k["id"]])
        self.assertNotEqual(f["proximo_passo"], k["passo_junto"])
        apoio.chamar(p, "POST", "/api/desfazer", {})  # um passo só do Desfazer volta os dois, e o problema segue resolvido
        f = apoio.chamar(p, "GET", "/api/clientes/1")[1]
        self.assertEqual(f["proximo_passo"], k["passo_junto"])
        self.assertTrue([x for x in f["combinados"]["nos"]["abertos"] if x["id"] == k["id"]])
        self.assertIsNone(f["problema_aberto"])

    def test_cumpri_os_tres_fecha_tambem_a_tarefa(self):
        """Usuária de teste (21/12): a tarefa de conferir o prazo, da mesma entrega, ficava de fora. Vem junto e fecha junto."""
        py = py_passos(self.PASSOS)
        k = py[0]["cumprir"]
        self.assertEqual(k["tarefa_junto"], {"id": 12, "texto": "Conferir prazo de entrega com o dono"})
        corpo = {"passo": k["passo_junto"], "combinado_id": k["id"], "tarefa_id": 12}
        passos = self.PASSOS + [["POST", "/api/clientes/1/resolver-junto", corpo], ["GET", "/api/clientes/1"], ["POST", "/api/desfazer", {}],
                                ["GET", "/api/clientes/1"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[2]["mensagem"], "Feito: o próximo passo, o combinado e a tarefa")
                self.assertEqual([t for t in r[3]["tarefas"] if t["id"] == 12], [])  # feita, sai das abertas
                self.assertEqual([t["feito"] for t in r[5]["tarefas"] if t["id"] == 12], [False])  # um passo só do Desfazer
                self.assertEqual(r[5]["proximo_passo"], k["passo_junto"])

    def test_tarefa_de_outro_assunto_ou_de_responder_nao_vai_junto(self):
        """Revisor (22/12): "Mandar catálogo de Natal" e "Responder a Marta" não são da entrega e não fecham junto."""
        feita = ["POST", "/api/tarefas/12", {"feito": True}]
        casos = [[feita, ["POST", "/api/clientes/1/tarefa", {"titulo": "Mandar catálogo de Natal", "vence": "2026-12-07"}]],
                 [feita, ["POST", "/api/clientes/1/escreveu", {"canal": "whatsapp"}]],
                 [feita, ["POST", "/api/clientes/1/tarefa", {"titulo": "Ligar sobre a entrega", "vence": "2026-12-09"}]],
                 # revisor (22/12): uma palavra em comum bastava; "pedido" (ou "retorno") está em quase toda tarefa de venda
                 [feita, ["POST", "/api/clientes/1/tarefa", {"titulo": "Montar o pedido de Natal", "vence": "2026-12-07"}]],
                 [feita, ["POST", "/api/clientes/1/tarefa", {"titulo": "Dar retorno do catálogo", "vence": "2026-12-07"}]]]
        for passos in casos:
            passos = passos + self.PASSOS
            for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
                with self.subTest(nome, tarefa=passos[1]):
                    self.assertIn("passo_junto", r[2]["cumprir"])
                    self.assertNotIn("tarefa_junto", r[2]["cumprir"])

    def test_palavras_de_toda_tarefa_iguais_na_demonstracao(self):
        import os
        import re
        from servidor.reunioes import PALAVRAS_DE_TODA_TAREFA
        with open(os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), encoding="utf-8") as f:
            lista = re.search(r"var deToda = \[(.*?)\];", f.read()).group(1)
        self.assertEqual(set(re.findall(r'"([a-z]+)"', lista)), PALAVRAS_DE_TODA_TAREFA)

    def test_contas_nao_e_contato(self):
        """Revisor (23/12): "contas" (de pagar) virava "conta", como "contato", e caía nas palavras de toda tarefa."""
        import os
        from servidor.reunioes import PALAVRAS_DE_TODA_TAREFA, palavras_principais
        contas, contato = palavras_principais("Conferir as contas do mês"), palavras_principais("Contatar a Marta e o contato da loja")
        self.assertFalse(contas & contato)
        self.assertIn("conta", contas)
        self.assertNotIn("conta", PALAVRAS_DE_TODA_TAREFA)
        self.assertEqual(contato & PALAVRAS_DE_TODA_TAREFA, {"contat"})
        with open(os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), encoding="utf-8") as f:
            self.assertIn('/^conta[tc]/.test(w) ? "contat" : w.slice(0, 5)', f.read())  # igual na demonstração

    def test_desfazer_diz_o_botao_que_ela_tocou(self):
        """Usuária de teste (22/12): "Desfeito: Cumprido junto" não é palavra dela."""
        k = py_passos(self.PASSOS)[0]["cumprir"]
        for tarefa, rotulo in ((12, "Cumpri os três"), (None, "Cumpri sem a tarefa")):
            passos = self.PASSOS + [["POST", "/api/clientes/1/resolver-junto", {"passo": k["passo_junto"], "combinado_id": k["id"], "tarefa_id": tarefa}],
                                    ["POST", "/api/desfazer", {}]]
            for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
                with self.subTest(nome, rotulo=rotulo):
                    self.assertEqual(r[3]["mensagem"], "Desfeito: " + rotulo)

    def test_tarefa_que_nao_e_a_da_pergunta_recusa(self):
        """O servidor confere de novo: outra tarefa, ou a mesma já feita, não fecha junto."""
        passos = self.PASSOS + [["POST", "/api/tarefas/12", {"feito": True}],
                                ["POST", "/api/clientes/1/resolver-junto", {"passo": "x", "combinado_id": 1, "tarefa_id": 12}],
                                ["POST", "/api/clientes/1/resolver-junto", {"passo": py_passos(self.PASSOS)[0]["cumprir"]["passo_junto"], "combinado_id": 1, "tarefa_id": 13}],
                                ["GET", "/api/clientes/1"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual(r[3]["erro"], "O próximo passo mudou. Confira na ficha.")
                self.assertEqual(r[4]["erro"], "A tarefa mudou. Confira na ficha.")
                self.assertTrue([x for x in r[5]["combinados"]["nos"]["abertos"] if x["id"] == 1])  # nada fechou

    def test_sem_problema_id_com_problema_aberto_recusa(self):
        p = apoio.painel()
        st, _ = apoio.chamar(p, "POST", "/api/clientes/1/resolver-junto", {"passo": "x", "combinado_id": 1})
        self.assertEqual(st, 409)

    def test_sem_problema_id_recusa_o_que_a_pergunta_nao_ofereceu(self):
        """Revisor (21/12): sem problema, só fecha o par que a pergunta mostrou; passo ou combinado mudados recusam."""
        p = apoio.painel()
        k = apoio.chamar(p, *self.PASSOS[0])[1]["cumprir"]
        for corpo in ({"combinado_id": k["id"]}, {"passo": k["passo_junto"]},
                      {"passo": "Outro passo", "combinado_id": k["id"]}, {"passo": k["passo_junto"], "combinado_id": k["id"] + 99}):
            st, r = apoio.chamar(p, "POST", "/api/clientes/1/resolver-junto", corpo)
            self.assertEqual(st, 409, corpo)
        f = apoio.chamar(p, "GET", "/api/clientes/1")[1]
        self.assertEqual(f["proximo_passo"], k["passo_junto"])  # nada fechou
        self.assertTrue([x for x in f["combinados"]["nos"]["abertos"] if x["id"] == k["id"]])

    def test_igual_na_demonstracao(self):
        passos = self.PASSOS + [["POST", "/api/clientes/1/resolver-junto", {"passo": py_passos(self.PASSOS)[0]["cumprir"]["passo_junto"],
                                                                               "combinado_id": py_passos(self.PASSOS)[0]["cumprir"]["id"]}],
                                ["GET", "/api/clientes/1"]]
        py, js = py_passos(passos), js_passos(passos)
        self.assertEqual(py[0], js[0])
        self.assertEqual(py[2], js[2])
        self.assertEqual(py[3]["proximo_passo"], js[3]["proximo_passo"])


class TestFichaParidade(unittest.TestCase):
    def test_demonstracao_igual_ao_servidor(self):
        passos = [["GET", "/api/clientes/1"]] + REUNIAO + [["GET", "/api/clientes/5"], ["POST", "/api/combinados/5", {"cumprido": True}],
                                                         ["GET", "/api/clientes/5"]]
        py, js = py_passos(passos), js_passos(passos)
        for i in (0, len(REUNIAO) + 1, len(passos) - 1):
            for campo in ("ultimo_combinado", "problema_aberto"):
                self.assertEqual(py[i][campo], js[i][campo], "passo %d, %s" % (i, campo))
        self.assertIsNotNone(js[0]["problema_aberto"])
        self.assertIsNotNone(js[0]["ultimo_combinado"])  # o da Marta, dos dados fictícios
        self.assertIsNotNone(js[-1]["ultimo_combinado"])

    def test_resolvido_igual_na_demonstracao(self):
        passos = [["POST", "/api/problemas/15", {"resolvido": True}], ["GET", "/api/clientes/1"], ["POST", "/api/desfazer", {}],
                  ["GET", "/api/clientes/1"], ["POST", "/api/problemas/1", {"resolvido": True}]]
        py, js = py_passos(passos), js_passos(passos)
        self.assertEqual(py[0], js[0])
        self.assertIsNone(js[1]["problema_aberto"])
        self.assertEqual(py[3]["problema_aberto"], js[3]["problema_aberto"])
        self.assertEqual(js[3]["problema_aberto"]["id"], 15)
        self.assertEqual(py[4], js[4])


if __name__ == "__main__":
    unittest.main()
