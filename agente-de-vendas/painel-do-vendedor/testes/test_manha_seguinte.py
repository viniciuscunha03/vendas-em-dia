"""Dia inteiro da usuária de teste (17/12): no dia seguinte ela foi cobrada de um retorno que já tinha respondido por e-mail
(Loja Ninho) e o cliente salvo com passo e sem data sumiu dos dias (Casa Pimenta). Demonstração igual."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_contatos_do_dia import itens, registrar
from testes.test_ficha_combinado import js_passos

NINHO, PIMENTA, AURORA = 16, 4, 1
PASSO = "Responder o pedido de informação sobre caixas para presente"
ENVIAR = ["POST", "/api/caixa/4/enviar", {"corpo": "Oi, seguem as medidas das caixas."}]
RESOLVE = ["POST", "/api/clientes/16/proximo", {"feito": True, "de": PASSO}]
AURORA_PRONTA = [["POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True}],
                 ["POST", "/api/reunioes/1/analisar", {}], ["GET", "/api/pos/1"]]
HOJE, AMANHA = ["GET", "/api/hoje"], ["POST", "/api/relogio", {"dias": 1}]


class TestManhaSeguinte(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def pedir(self, *passos):
        for x in passos:
            st, r = chamar(self.p, *x)
            self.assertEqual(st, 200, r)
        return r

    def test_a_resposta_pergunta_se_resolve_o_retorno(self):
        self.assertEqual(self.pedir(ENVIAR)["cumprir"], {"passo": True, "texto": PASSO})
        it = itens(self.pedir(HOJE))["m-4"]
        self.assertEqual((it["estado"], it["segue"]), ("feito", PASSO))
        self.pedir(RESOLVE)
        self.assertEqual(itens(self.pedir(HOJE))["m-4"]["segue"], "")
        hoje = self.pedir(AMANHA, HOJE)
        self.assertNotIn("Loja Ninho", [i["titulo"] for i in itens(hoje).values()])

    def test_sem_passo_vencido_nao_pergunta(self):
        # o passo do Bistrô é para 09/12: a resposta de hoje não o cobra
        self.assertNotIn("cumprir", self.pedir(["POST", "/api/caixa/1/enviar", {"corpo": "Oi, vai sim."}]))

    def test_passo_sem_data_aparece_no_fechamento(self):
        self.pedir(registrar(PIMENTA, "respondeu", proximo_passo="Mandar o catálogo"))
        x = next(x for x in self.pedir(HOJE)["contatos"]["sem_passo"] if x["id"] == PIMENTA)
        self.assertEqual((x["passo"], x["sem_data"]), ("Mandar o catálogo", True))
        self.pedir(["POST", "/api/clientes/4/proximo", {"proximo_passo": "Mandar o catálogo", "proximo_data": "2026-12-08"}])
        self.assertNotIn(PIMENTA, [x["id"] for x in self.pedir(HOJE)["contatos"]["sem_passo"]])
        self.assertIn("c-4", itens(self.pedir(AMANHA, HOJE)))

    def test_reuniao_de_outro_dia_conta_no_feito(self):
        self.pedir(["POST", "/api/pos/6/concluir", {}])
        self.assertEqual(itens(self.pedir(HOJE))["pos-6"]["estado"], "feito")
        self.pedir(["POST", "/api/desfazer", {}])
        self.assertEqual(itens(self.pedir(HOJE))["pos-6"]["estado"], "pendente")

    def test_problema_resolvido_em_tarefas_pergunta_o_combinado(self):
        r = self.pedir(["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}])
        self.assertEqual((r["cumprir"]["cliente"], r["cumprir"]["texto"]), ("Empório Aurora", "Verificar a entrega atrasada e dar retorno"))

    def test_do_combinado_vai_ao_passo_da_ficha(self):
        caixas = self.pedir(["GET", "/api/clientes/1"])["proximo_passo"]
        self.assertIn(AURORA, [x["id"] for x in self.pedir(HOJE)["contatos"]["retornos"]])
        r = self.pedir(["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}])
        r = self.pedir(["POST", "/api/combinados/%d" % r["cumprir"]["id"], {"cumprido": True}])
        self.assertEqual(r["cumprir"], {"passo": True, "texto": caixas, "cid": AURORA, "cliente": "Empório Aurora"})
        self.pedir(["POST", "/api/clientes/1/proximo", {"feito": True, "de": caixas}])
        self.assertNotIn(AURORA, [x["id"] for x in self.pedir(HOJE)["contatos"]["retornos"]])
        self.assertNotIn("c-1", itens(self.pedir(AMANHA, HOJE)))

    def test_retorno_de_hoje_aparece_depois_do_problema(self):
        self.assertNotIn("c-1", itens(self.pedir(HOJE)))  # com o problema aberto, um item só
        self.pedir(["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}])
        hoje = self.pedir(HOJE)
        self.assertEqual(itens(hoje)["c-1"]["estado"], "pendente")
        self.assertEqual(hoje["contatos"]["retornos"], [])
        self.pedir(["POST", "/api/desfazer", {}])
        self.assertNotIn("c-1", itens(self.pedir(HOJE)))

    def test_problema_nao_esconde_o_retorno_de_quem_nao_tem_reuniao(self):
        """Revisor (17/12): o Rafael tem retorno hoje e nenhuma reunião; a reclamação dele não tira o retorno de Tarefas."""
        self.pedir(["POST", "/api/clientes/22/problema", {"texto": "Caixa amassada."}])
        self.assertEqual(itens(self.pedir(HOJE))["c-22"]["estado"], "pendente")

    def test_tarefa_igual_ao_retorno_aparece_uma_vez(self):
        self.pedir(["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}],
                   ["POST", "/api/clientes/1/tarefa", {"titulo": "Enviar tabela", "vence": "2026-12-07"}],
                   ["POST", "/api/clientes/1/proximo", {"proximo_passo": "Enviar tabela", "proximo_data": "2026-12-07"}])
        hoje = self.pedir(HOJE)
        self.assertNotIn("c-1", itens(hoje))
        self.assertEqual(hoje["contatos"]["retornos"], [])
        self.assertEqual([i["titulo"] for i in itens(hoje).values()].count("Enviar tabela"), 1)

    def test_tarefa_feita_pergunta_o_passo_igual(self):
        passos = [["POST", "/api/clientes/22/tarefa", {"titulo": "Ligar para o Rafael", "vence": "2026-12-07"}],
                  ["POST", "/api/clientes/22/proximo", {"proximo_passo": "Ligar para o Rafael.", "proximo_data": "2026-12-07"}], HOJE]
        hoje = self.pedir(*passos)
        iid = next(k for k, i in itens(hoje).items() if i["titulo"] == "Ligar para o Rafael")
        feito = ["POST", "/api/hoje", {"estados": {iid: "feito"}, "rotulo": "Feito"}]
        passos += [feito, HOJE, ["POST", "/api/desfazer", {}], ["POST", "/api/tarefas/%s" % iid[2:], {"feito": True}], HOJE]
        esperado = {"passo": True, "texto": "Ligar para o Rafael.", "cid": 22, "cliente": "Rafael Tavares"}
        self.assertEqual(self.pedir(feito)["cumprir"], esperado)
        self.assertEqual(self.pedir(*passos[4:7])["cumprir"], esperado)
        self.assertNotIn("cumprir", self.pedir(["POST", "/api/hoje", {"estados": {"t-12": "feito"}, "rotulo": "Feito"}]))
        if shutil.which("node"):
            self.p = apoio.painel()
            for x, py, js in zip(passos, [self.pedir(x) for x in passos], js_passos(passos)):
                self.assertEqual(py, js, x)

    def test_registrar_a_reuniao_nao_da_baixa_no_retorno(self):
        """A Bia respondeu Ainda não duas vezes e o retorno da Aurora ficou riscado em Tarefas."""
        passos = [["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}], *AURORA_PRONTA, HOJE]
        conteudo = self.pedir(*AURORA_PRONTA)["sugestao"]["conteudo"]
        passos[4:] = [["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "quer", "objecoes", "combinados", "tarefa", "email"], "encerrar": True}], HOJE]
        self.p = apoio.painel()
        py = [self.pedir(x) for x in passos]
        it = itens(py[-1])
        self.assertEqual(it["c-1"]["estado"], "pendente")
        rascunho = [i["rascunho"] for i in it.values() if i["acao"]["tipo"] == "email" and i["acao"]["contato_id"] == AURORA]
        self.assertEqual(rascunho, [True])  # ninguém espera resposta: é o e-mail dela por mandar
        self.assertFalse(it["m-4"]["rascunho"])
        if shutil.which("node"):
            for x, a, b in zip(passos, py, js_passos(passos)):
                self.assertEqual(a, b, x)
        # o que se leva da reunião para a ficha nasce sem o código da agenda (revisor, 17/12)
        with self.p.reg.grupo("Levado para a ficha"):
            self.p.nova_atividade("anotacao", "Da reunião", "Filha faz aniversário", AURORA, None, origem="ia")
            self.p.nova_atividade("reuniao", "Reunião fora da agenda", "Resumo", AURORA, None, origem="ia")
        self.assertEqual(itens(self.pedir(HOJE))["c-1"]["estado"], "pendente")
        self.pedir(registrar(AURORA, "sem_resposta"))  # o contato de verdade conta
        self.assertEqual(itens(self.pedir(HOJE))["c-1"]["estado"], "feito")

    def test_rascunho_diz_que_o_email_e_dela_por_mandar(self):
        """Na manhã seguinte a linha dizia só "E-mail: Reunião de segunda", como se o cliente esperasse. Começa pelo que falta,
        porque no celular o fim da linha some."""
        conteudo = self.pedir(*AURORA_PRONTA)["sugestao"]["conteudo"]
        passos = [*AURORA_PRONTA, ["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "email"], "encerrar": True}], HOJE, AMANHA, HOJE]
        self.p = apoio.painel()
        py = [self.pedir(x) for x in passos]
        motivos = [next(i["motivo"] for i in itens(d).values() if i["acao"]["tipo"] == "email" and i["acao"]["contato_id"] == AURORA) for d in (py[4], py[6])]
        self.assertEqual(motivos[0], "Falta você mandar o e-mail: Reunião de segunda")
        self.assertTrue(motivos[1].startswith(motivos[0] + ". Retorno combinado para 07/12: "), motivos[1])
        self.assertNotIn("Falta você mandar", next(i["motivo"] for k, i in itens(py[6]).items() if k == "m-4"))  # a Loja Ninho espera resposta
        if shutil.which("node"):
            for x, a, b in zip(passos, py, js_passos(passos)):
                self.assertEqual(a, b, x)

    def test_diz_o_que_volta_atrasado(self):
        """Revisor (17/12): o aviso do Fechar o dia sumia quando só sobravam e-mails de quem tem retorno hoje."""
        passos = [HOJE, ENVIAR, HOJE, RESOLVE, HOJE]
        py = [self.pedir(x) for x in passos]
        it = itens(py[0])
        com = {i["titulo"] for i in it.values() if i["vence_hoje"]}
        self.assertTrue({"Loja Ninho", "Camila Duarte", "Armazém Dona Rita", "Marcos Vieira"} <= com, com)
        # sem dia marcado para hoje, parado ou já atrasado: não volta como novidade
        self.assertFalse({"Bistrô do Vale", "Compras Loja Flor", "Sabor do Campo", "Casa Pimenta", "Quitanda do Ipê"} & com, com)
        self.assertTrue(itens(py[2])["m-4"]["vence_hoje"])  # respondido, com o retorno em aberto
        self.assertFalse(itens(py[4])["m-4"]["vence_hoje"])
        self.assertTrue(next(x for x in py[0]["contatos"]["retornos"] if x["id"] == AURORA)["vence_hoje"])
        depois = {i["titulo"] for i in itens(self.pedir(AMANHA, HOJE)).values() if i["selo"] == "1 dia de atraso"}
        self.assertTrue({"Camila Duarte", "Armazém Dona Rita"} <= depois and "Loja Ninho" not in depois, depois)
        if shutil.which("node"):
            for x, a, b in zip(passos, py, js_passos(passos)):
                self.assertEqual(a, b, x)

    def test_abrir_rascunho_leva_a_conversa_do_cliente(self):
        """Na tela Reunião registrada, o botão abria a Caixa na conversa de outro cliente, com Enviar pronto."""
        self.assertIsNone(self.pedir(["GET", "/api/pos/1"])["rascunho_id"])
        conteudo = self.pedir(*AURORA_PRONTA)["sugestao"]["conteudo"]
        pos = self.pedir(["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "email"], "encerrar": True}], ["GET", "/api/pos/1"])
        cv = self.pedir(["GET", "/api/caixa/%d" % pos["rascunho_id"]])
        self.assertEqual((cv["cliente"]["id"], cv["rascunho_texto"]), (AURORA, conteudo["email"]["corpo"]))
        self.pedir(["POST", "/api/caixa/%d/enviar" % pos["rascunho_id"], {"corpo": "Oi, Marta."}])
        self.assertIsNone(self.pedir(["GET", "/api/pos/1"])["rascunho_id"])  # enviado, o botão some

    def test_rascunho_diz_quando_foi_a_reuniao(self):
        """Sobra de 17/12: no dia seguinte, o aviso do rascunho diz "a reunião foi ontem"; no dia, não pede acerto."""
        conteudo = self.pedir(*AURORA_PRONTA)["sugestao"]["conteudo"]
        pos = self.pedir(["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "email"], "encerrar": True}], ["GET", "/api/pos/1"])
        ver = ["GET", "/api/caixa/%d" % pos["rascunho_id"]]
        self.assertEqual(self.pedir(ver)["rascunho_reuniao"], "hoje")
        # usuária de teste (18/12): na lista da Caixa, a linha mostra o e-mail por mandar, não a mensagem antiga
        linhas = [c for g in self.pedir(["GET", "/api/caixa"])["grupos"] for c in g["conversas"] if c["id"] == pos["rascunho_id"]]
        self.assertTrue(linhas[0]["trecho"].startswith(conteudo["email"]["corpo"][:20]) and linhas[0]["rascunho"], linhas[0])
        self.assertEqual(linhas[0]["quando_rotulo"], "Hoje")  # o dia do rascunho, não o da mensagem antiga (revisor, 18/12)
        linhas = [c for g in self.pedir(AMANHA, ["GET", "/api/caixa"])["grupos"] for c in g["conversas"] if c["id"] == pos["rascunho_id"]]
        self.assertEqual(linhas[0]["quando_rotulo"], "Ontem")
        self.assertEqual(self.pedir(AMANHA, ver)["rascunho_reuniao"], "ontem, 07/12")
        self.assertEqual(self.pedir(["POST", "/api/relogio", {"dias": 2}], ver)["rascunho_reuniao"], "em 07/12")
        if shutil.which("node"):
            passos = list(AURORA_PRONTA) + [["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "email"], "encerrar": True}], ver, AMANHA, ver]
            caixa = list(AURORA_PRONTA) + [["POST", "/api/pos/1/confirmar", {"campos": conteudo, "quais": ["resumo", "email"], "encerrar": True}], ["GET", "/api/caixa"]]
            self.p = apoio.painel()
            self.assertEqual(self.pedir(*caixa), js_passos(caixa)[-1])
            self.assertEqual([x.get("rascunho_reuniao") for x in js_passos(passos) if "rascunho_reuniao" in x], ["hoje", "ontem, 07/12"])

    def test_passo_feito_pergunta_o_combinado(self):
        self.assertEqual(self.pedir(["POST", "/api/clientes/1/proximo", {"feito": True}])["cumprir"]["texto"], "Verificar a entrega atrasada e dar retorno")
        self.assertNotIn("cumprir", self.pedir(["POST", "/api/clientes/4/proximo", {"feito": True}]))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [ENVIAR, HOJE, RESOLVE, HOJE, ["POST", "/api/caixa/1/enviar", {"corpo": "Oi, vai sim."}], ["POST", "/api/pos/6/concluir", {}], HOJE,
                  ["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}], ["POST", "/api/combinados/1", {"cumprido": True}], HOJE, ["POST", "/api/clientes/1/proximo", {"feito": True}],
                  ["POST", "/api/clientes/22/problema", {"texto": "Caixa amassada."}],
                  registrar(PIMENTA, "respondeu", proximo_passo="Mandar o catálogo"), HOJE, AMANHA, HOJE, ["GET", "/api/numeros"]]
        for x, py, js in zip(passos, [self.pedir(x) for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
