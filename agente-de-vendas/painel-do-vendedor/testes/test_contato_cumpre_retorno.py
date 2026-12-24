"""Usuária de teste (15/12, um dia inteiro no celular):
1. "Registrei a ligação e a cliente continuou atrasada": contato com Respondeu cumpre o retorno que já tinha vencido.
2. "Com o próximo passo novo, a ligação some do meu dia": quem estava na lista de hoje e teve contato continua nela, feito.
Servidor e demonstração iguais. Só dados fictícios."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos, py_passos

PIMENTA = 4  # Casa Pimenta: retorno de 01/12, o próximo passo vem da base que simula o CRM


def reg(**k):
    return dict({"tipo": "ligacao", "resultado": "respondeu", "texto": "Quer a tabela.", "proximo_passo": "", "proximo_data": ""}, **k)


def na_lista(plano, cid=PIMENTA):
    return [(b["id"], i["estado"]) for b in plano["blocos"] for i in b["itens"] if i["id"] == "c-%d" % cid]


class TestContatoCumpreRetorno(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.antes = self.ficha()
        self.assertTrue(self.antes["atrasado"])

    def ficha(self, cid=PIMENTA):
        return chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]

    def registrar(self, cid=PIMENTA, **k):
        st, r = chamar(self.p, "POST", "/api/clientes/%d/registrar" % cid, reg(**k))
        self.assertEqual(st, 200, r)
        return r["mensagem"]

    def lista(self):
        return na_lista(chamar(self.p, "GET", "/api/hoje")[1])

    def test_respondeu_cumpre_o_retorno_vencido(self):
        self.assertEqual(self.registrar(), "Contato registrado. Retorno de 01/12 feito, sem próximo passo marcado")
        f = self.ficha()
        self.assertEqual((f["atrasado"], f["proximo_passo"], f["proximo_data"]), (False, "", ""))
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_passo_velho_repetido_tambem_cumpre(self):
        self.registrar(proximo_passo=self.antes["proximo_passo"], proximo_data=self.antes["proximo_data"])
        self.assertFalse(self.ficha()["atrasado"])

    def test_passo_novo_fica_e_o_dia_conta(self):
        self.assertEqual(self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10"), "Contato registrado")
        f = self.ficha()
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), ("Mandar o preço", "2026-12-10"))
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_passo_novo_sem_data(self):
        self.assertEqual(self.registrar(proximo_passo="Mandar o preço"), "Contato registrado. Retorno de 01/12 feito")
        self.assertEqual((self.ficha()["proximo_passo"], self.ficha()["proximo_data"]), ("Mandar o preço", ""))

    def test_sem_resposta_e_so_anotar_nao_cumprem(self):
        self.assertEqual(self.registrar(resultado="sem_resposta"), "Contato registrado. O retorno de 01/12 continua")
        self.registrar(resultado="")
        self.registrar(tipo="anotacao")
        self.assertTrue(self.ficha()["atrasado"])

    def test_remarcar_sem_contato_nao_conta_como_feito(self):
        chamar(self.p, "POST", "/api/clientes/%d/proximo" % PIMENTA, {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"})
        self.assertEqual(self.lista(), [])

    def test_mudar_o_passo_depois_da_ligacao(self):
        self.registrar()
        chamar(self.p, "POST", "/api/clientes/%d/proximo" % PIMENTA, {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"})
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_desfazer_volta_tudo(self):
        self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10")
        chamar(self.p, "POST", "/api/desfazer", {})
        f = self.ficha()
        self.assertEqual((f["atrasado"], f["proximo_passo"]), (True, self.antes["proximo_passo"]))
        self.assertEqual(self.lista(), [("b-atrasados", "pendente")])

    def test_amanha_nao_volta(self):
        self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10")
        self.p.desloc_dias = 1
        self.assertEqual(self.lista(), [])

    def test_cliente_parado_com_whatsapp_conta(self):
        parado = [i["acao"]["contato_id"] for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-parados-1" for i in b["itens"]][0]
        chamar(self.p, "POST", "/api/clientes/%d/whatsapp" % parado, {"texto": "Oi, tudo bem?"})
        self.assertEqual(na_lista(chamar(self.p, "GET", "/api/hoje")[1], parado), [("b-parados-1", "feito")])

    def test_passo_futuro_nao_muda(self):
        futuro = [c for c in chamar(self.p, "GET", "/api/clientes")[1]["clientes"] if c["proximo_data"] > "2026-12-07" and not c["encerrado"]][0]
        self.registrar(futuro["id"], proximo_passo=futuro["proximo_passo"], proximo_data=futuro["proximo_data"])
        self.assertEqual(self.ficha(futuro["id"])["proximo_data"], futuro["proximo_data"])


    # ---- devolução do revisor e segunda passada da usuária de teste (15/12, 06h12)
    def test_so_a_data_nova(self):
        """O passo que fica é o que a ficha mostra (o da base), não o texto antigo do registro; com Respondeu, pede o texto."""
        self.registrar(1, resultado="sem_resposta", proximo_data="2026-12-10")
        self.assertIn("Dar retorno sobre a entrega", self.ficha(1)["proximo_passo"])
        self.assertEqual(self.ficha(1)["proximo_data"], "2026-12-10")
        st, r = chamar(self.p, "POST", "/api/clientes/%d/registrar" % PIMENTA, reg(proximo_data="2026-12-10"))
        self.assertEqual((st, r["erro"]), (400, "Escreva o próximo passo dessa data."))
        self.assertTrue(self.ficha()["atrasado"])  # nada gravado

    def reuniao_do_sergio(self):
        # desde 17/12 o passo que a reunião não tratou continua na ficha: aqui ela já tinha tirado o de antes
        comb = [{"quem": "Nós", "tipo": "tarefa", "texto": "Ligar para o Sérgio", "data": "2026-12-07"}]
        chamar(self.p, "POST", "/api/clientes/5/proximo", {"proximo_passo": "", "proximo_data": ""})
        chamar(self.p, "POST", "/api/pos/6/confirmar", {"campos": {"combinados": comb, "tarefa": {"titulo": "Ligar para o Sérgio", "data": "2026-12-07"}}, "quais": ["combinados", "tarefa"]})

    def test_combinado_igual_ao_proximo_passo_fica_cumprido(self):
        self.reuniao_do_sergio()
        self.assertEqual(len(self.ficha(5)["combinados_vencendo"]), 1)
        self.registrar(5)
        f = self.ficha(5)
        self.assertEqual((f["combinados_vencendo"], f["proximo_passo"]), ([], ""))
        feitos = [i["id"] for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 5 and i["estado"] == "feito" and b["tipo"] != "fixo"]
        self.assertEqual(len(feitos), 1, feitos)  # uma ligação, um feito
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertEqual(len(self.ficha(5)["combinados_vencendo"]), 1)

    def test_retorno_dentro_do_email_tambem_conta(self):
        """Quitanda do Ipê: o retorno atrasado aparece dentro do e-mail dela; a ligação conta, e o e-mail segue esperando."""
        def da_quitanda():
            return sorted((i["id"][0], i["estado"]) for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 6)
        self.assertEqual(da_quitanda(), [("m", "pendente")])
        self.registrar(6)
        self.assertEqual(da_quitanda(), [("c", "feito"), ("m", "pendente")])

    def test_tarefa_e_reabrir_pela_ficha(self):
        t = [i for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-tarefas" for i in b["itens"]][0]

        def estado():
            return [i["estado"] for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["id"] == t["id"]]
        rota = "/api/tarefas/%d" % t["acao"]["atividade_id"]
        chamar(self.p, "POST", rota, {"feito": True})
        self.assertEqual(estado(), ["feito"])
        chamar(self.p, "POST", rota, {"feito": False})
        self.assertEqual(estado(), ["pendente"])

    # ---- Respondeu marcado em Tarefas faz o mesmo que pela ficha (revisor, 15/12)
    def marcar(self, est, iid="c-%d" % PIMENTA):
        return chamar(self.p, "POST", "/api/hoje", {"estados": {iid: est}, "rotulo": "Respondeu: Casa Pimenta"})[1]["mensagem"]

    def em_dia(self):
        return [n for n in chamar(self.p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Retornos em dia"][0]["valor"]

    def test_respondeu_em_tarefas_cumpre_o_retorno(self):
        # usuária de teste (24/12): o aviso diz qual retorno saiu
        self.assertEqual(self.marcar("feito"), "Respondeu: Casa Pimenta. Retorno de 01/12 cumprido: Chamar no começo de dezembro como ela pediu. Sem próximo passo marcado")
        self.assertFalse(self.ficha()["atrasado"])
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])
        self.p.desloc_dias = 1
        self.assertEqual(self.lista(), [])  # não volta atrasada amanhã

    def test_voltar_para_a_lista_traz_tudo_de_volta(self):
        placar, linha = self.em_dia(), len(self.antes["linha"])
        self.marcar("feito")
        self.marcar("pendente")
        f = self.ficha()
        self.assertEqual((f["atrasado"], f["proximo_passo"], f["proximo_data"]), (True, self.antes["proximo_passo"], self.antes["proximo_data"]))
        self.assertEqual((self.lista(), self.em_dia(), len(f["linha"])), ([("b-atrasados", "pendente")], placar, linha))

    def test_feito_voltar_e_feito_de_novo(self):
        """Revisor (15/12): depois do vai e volta, o contato de verdade conta e o placar não perde o retorno."""
        self.marcar("feito")
        direto = self.em_dia()
        for ultimo in (lambda: self.marcar("feito"), self.registrar):
            self.marcar("pendente")
            ultimo()
            self.assertEqual((self.lista(), self.em_dia()), ([("b-atrasados", "feito")], direto))

    def como(self):
        return [i["como"] for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["id"] == "c-%d" % PIMENTA]

    def test_fechar_o_dia_diz_a_verdade(self):
        """Revisor (15/12): "retorno feito" aparecia com o retorno ainda atrasado na ficha."""
        self.assertEqual(self.como(), [""])
        for k, esperado in ((dict(resultado="sem_resposta"), "tentou"), ({}, "retorno")):
            self.registrar(**k)
            self.assertEqual(self.como(), [esperado], k)
        chamar(self.p, "POST", "/api/desfazer", {})
        self.registrar(resultado="sem_resposta", proximo_data="2026-12-10")  # remarcado, não feito
        self.assertEqual(self.como(), ["remarcou"])
        chamar(self.p, "POST", "/api/desfazer", {})
        self.marcar("sem_resposta")  # pela lista, o mesmo
        self.assertEqual(self.como(), ["tentou"])

    def test_anotacao_ou_mandei_deixam_o_retorno_para_amanha(self):
        """Sobra do revisor (15/12): com Mandei, o cliente segue atrasado e o Fechar o dia precisa dizer. Desde 17/12 (revisor e
        usuária de teste) Só anotar não é contato: o cliente continua pendente no dia."""
        chamar(self.p, "POST", "/api/clientes/%d/registrar" % PIMENTA, {"tipo": "anotacao", "texto": "Ver a tabela."})
        self.assertEqual(self.como(), [""])
        chamar(self.p, "POST", "/api/clientes/%d/whatsapp" % PIMENTA, {"texto": "Oi"})
        self.assertEqual(self.como(), ["segue"])
        chamar(self.p, "POST", "/api/clientes/%d/registrar" % PIMENTA, {"tipo": "ligacao", "resultado": "respondeu"})
        self.assertEqual(self.como(), ["retorno"])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_segue_igual_na_demonstracao(self):
        base = "/api/clientes/%d/" % PIMENTA
        for q in (["POST", base + "registrar", {"tipo": "anotacao", "texto": "Ver a tabela."}], ["POST", base + "whatsapp", {"texto": "Oi"}],
                  ["POST", base + "registrar", {"tipo": "ligacao", "resultado": "respondeu"}]):
            p = apoio.painel()
            chamar(p, *q)
            js = js_passos([q, ["GET", "/api/hoje"]])[1]
            como = [[i["como"] for b in h["blocos"] for i in b["itens"] if i["id"] == "c-%d" % PIMENTA] for h in (chamar(p, "GET", "/api/hoje")[1], js)]
            self.assertEqual(como[0], ["retorno" if q[2].get("resultado") else "segue" if q[1].endswith("whatsapp") else ""])
            self.assertEqual(como[0], como[1], q)

    def test_whatsapp_sem_cumprir_o_retorno(self):
        chamar(self.p, "POST", "/api/clientes/%d/whatsapp" % PIMENTA, {"texto": "Oi"})
        self.assertEqual((self.como(), self.ficha()["atrasado"]), (["segue"], True))

    def test_contato_depois_de_marcar_sem_resposta_ou_amanha(self):
        for marca in ("sem_resposta", "amanha"):
            self.marcar(marca)
            self.registrar()
            self.assertEqual(self.lista(), [("b-atrasados", "feito")], marca)
            chamar(self.p, "POST", "/api/desfazer", {})
            chamar(self.p, "POST", "/api/desfazer", {})

    def test_voltar_nao_apaga_o_passo_novo(self):
        self.marcar("feito")
        chamar(self.p, "POST", "/api/clientes/%d/proximo" % PIMENTA, {"proximo_passo": "Mandar o preço", "proximo_data": "2026-12-10"})
        self.marcar("pendente")
        self.assertEqual((self.ficha()["proximo_passo"], self.ficha()["proximo_data"]), ("Mandar o preço", "2026-12-10"))
        self.assertEqual(self.lista(), [("b-atrasados", "pendente")])

    def test_respondeu_em_tarefas_cumpre_o_combinado_igual(self):
        self.reuniao_do_sergio()

        def feitos():
            return len([1 for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] if b["tipo"] != "fixo" for i in b["itens"] if i["acao"].get("contato_id") == 5 and i["estado"] == "feito"])
        self.marcar("feito", "c-5")
        self.assertEqual((self.ficha(5)["combinados_vencendo"], feitos()), ([], 1))
        self.marcar("pendente", "c-5")
        self.assertEqual((len(self.ficha(5)["combinados_vencendo"]), feitos(), self.ficha(5)["proximo_passo"]), (1, 0, "Ligar para o Sérgio"))

    def test_sem_resposta_em_tarefas_nao_cumpre(self):
        self.marcar("sem_resposta")
        self.assertTrue(self.ficha()["atrasado"])
        self.assertEqual(self.lista(), [("b-atrasados", "sem_resposta")])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidade(unittest.TestCase):
    def test_mesmo_resultado(self):
        olha = [["GET", "/api/clientes/%d" % PIMENTA], ["GET", "/api/hoje"], ["GET", "/api/clientes"], ["GET", "/api/numeros"]]
        rota = "/api/clientes/%d/registrar" % PIMENTA
        for corpo in (reg(), reg(proximo_passo="Mandar o preço", proximo_data="2026-12-10"), reg(proximo_passo="Mandar o preço"), reg(resultado="sem_resposta")):
            passos = [["POST", rota, corpo]] + olha + [["POST", "/api/desfazer", {}]] + olha
            py, js = py_passos(passos), js_passos(passos)
            for i, (a, b) in enumerate(zip(py, js)):
                self.assertEqual(a, b, "%s, pedido %d" % (corpo, i))

    def test_outros_caminhos(self):
        comb = [{"quem": "Nós", "tipo": "tarefa", "texto": "Ligar para o Sérgio", "data": "2026-12-07"}]
        passos = [["POST", "/api/clientes/6/registrar", reg()], ["GET", "/api/hoje"],
                  ["POST", "/api/problemas/15", {"resolvido": True}], ["GET", "/api/hoje"],
                  ["POST", "/api/pos/6/confirmar", {"campos": {"combinados": comb, "tarefa": {"titulo": "Ligar para o Sérgio", "data": "2026-12-07"}}, "quais": ["combinados", "tarefa"]}],
                  ["POST", "/api/clientes/5/registrar", reg()], ["GET", "/api/hoje"], ["GET", "/api/clientes/5"],
                  ["POST", "/api/clientes/%d/registrar" % PIMENTA, reg(proximo_data="2026-12-10")],
                  ["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu"}], ["GET", "/api/hoje"], ["GET", "/api/numeros"],
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/hoje"], ["GET", "/api/clientes/4"],
                  ["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu"}], ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Mandar o preço", "proximo_data": "2026-12-10"}],
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/hoje"], ["GET", "/api/numeros"],
                  ["POST", "/api/clientes/4/whatsapp", {"texto": "Oi"}], ["GET", "/api/hoje"],
                  ["POST", "/api/clientes/24/registrar", reg(resultado="sem_resposta", proximo_data="2026-12-10")],
                  ["POST", "/api/clientes/22/registrar", reg(resultado="sem_resposta")], ["GET", "/api/hoje"],
                  ["POST", "/api/hoje", {"estados": {"c-22": "amanha"}, "rotulo": "Amanhã"}], ["POST", "/api/clientes/22/registrar", reg()], ["GET", "/api/hoje"],
                  ["POST", "/api/clientes/1/registrar", reg(resultado="sem_resposta", proximo_data="2026-12-10")], ["GET", "/api/clientes/1"], ["GET", "/api/numeros"]]
        py, js = py_passos(passos), js_passos(passos)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, "pedido %d: %s" % (i, passos[i][1]))


if __name__ == "__main__":
    unittest.main()
