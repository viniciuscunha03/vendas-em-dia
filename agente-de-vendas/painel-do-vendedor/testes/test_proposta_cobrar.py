"""Tarefa 18, etapa 3 (primeira parte), com um cliente sem outro retorno no dia (o 12): quem já respondeu depois da proposta não aparece em Propostas em aberto para cobrar.
Descoberta de 16/12: o Bistrô já tinha respondido pedindo a metade e o painel ainda mandava cobrar."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

PROPOSTA = {"itens": [{"codigo": "SC-03", "quantidade": 1000}], "frete": "60,00", "chegada": "2026-12-15", "pagamento": "Boleto em 28 dias", "validade": "2026-12-30"}


def mandar(p):
    chamar(p, "POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
    cv = chamar(p, "POST", "/api/clientes/12/proposta/email", {})[1]["conversa_id"]
    chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_texto"]})


def propostas(hoje):
    return {i["acao"]["contato_id"]: i["motivo"] for b in hoje["blocos"] if b["id"] == "b-propostas" for i in b["itens"]}


def prioridade(hoje, cid):
    return [i["prioridade"] for b in hoje["blocos"] if b["id"] == "b-propostas" for i in b["itens"] if i["acao"]["contato_id"] == cid]


class TestQuemRespondeuNaoECobrado(unittest.TestCase):
    def test_sem_resposta_aparece_aos_7_dias(self):
        p = apoio.painel()
        mandar(p)
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertEqual(propostas(chamar(p, "GET", "/api/hoje")[1]).get(12), "Proposta sem resposta há 7 dias")

    def test_esperar_mais_de_hoje_nao_fecha_a_linha_so_da_proposta(self):
        """Revisor (23/12): na linha só da proposta, feita é a cobrança de hoje; o "Esperar mais" de hoje contava como ela."""
        from servidor.nucleo import ESPERAR_PROPOSTA
        p = apoio.painel()
        mandar(p)
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        linha = [i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 12]
        self.assertTrue(linha and linha[0]["acao"].get("so_proposta"), linha)
        with p.reg.grupo("teste"):
            p.nova_atividade("anotacao", ESPERAR_PROPOSTA, "", 12, linha[0]["acao"]["negocio_id"], resultado="anotado")
        depois = [i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 12]
        self.assertEqual([i["estado"] for i in depois], ["pendente"])

    def test_respondeu_nao_aparece(self):
        p = apoio.painel()
        mandar(p)
        chamar(p, "POST", "/api/relogio", {"dias": 3})
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Vai pensar até sexta"})
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertNotIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))

    def test_cliente_que_ja_esta_no_dia_leva_a_proposta_no_motivo(self):
        """Usuária de teste (18/12): a Aurora estava no dia pelo problema e pelo retorno, e a proposta sem resposta sumia."""
        p = apoio.painel()
        corpo = dict(PROPOSTA)
        chamar(p, "POST", "/api/clientes/1/proposta/rascunho", corpo)
        cv = chamar(p, "POST", "/api/clientes/1/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        h = chamar(p, "GET", "/api/hoje")[1]
        motivos = [i["motivo"] for b in h["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 1]
        self.assertEqual(sum(m.startswith("Proposta sem resposta há 7 dias. ") for m in motivos), 1, motivos)
        if shutil.which("node"):
            passos = [["POST", "/api/clientes/1/proposta/rascunho", corpo], ["POST", "/api/clientes/1/proposta/email", {}],
                      ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"]]
            p = apoio.painel()
            self.assertEqual([chamar(p, *x)[1] for x in passos][-1], js_passos(passos)[-1])

    def test_reuniao_e_tarefa_nao_levam_o_aviso(self):
        """Revisor (18/12): na Bela Casa o primeiro item era de reunião, e o aviso quebrava o nome dela no Fechar o dia."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/2/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/2/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        h = chamar(p, "GET", "/api/hoje")[1]
        its = [i for b in h["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 2]
        self.assertFalse([i for i in its if i["acao"]["tipo"] not in ("contato", "email") and i["motivo"].startswith("Proposta")], its)
        self.assertTrue(any("Proposta" in i["motivo"] and "sem resposta" in i["motivo"] for i in its), its)
        if shutil.which("node"):
            passos = [["POST", "/api/clientes/2/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/2/proposta/email", {}],
                      ["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"]]
            p = apoio.painel()
            self.assertEqual([chamar(p, *x)[1] for x in passos][-1], js_passos(passos)[-1])

    def test_enviar_a_proposta_sai_do_proximo_passo(self):
        """Descoberta de 16/12 (sobra do revisor em 18/12): a Bela Casa tinha "Enviar a proposta..." como próximo passo."""
        p = apoio.painel()
        self.assertTrue(chamar(p, "GET", "/api/clientes/2")[1]["proximo_passo"].startswith("Enviar a proposta"))
        chamar(p, "POST", "/api/clientes/2/proposta/rascunho", PROPOSTA)
        cv = chamar(p, "POST", "/api/clientes/2/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        f = chamar(p, "GET", "/api/clientes/2")[1]
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), ("Acompanhar a proposta de 07/12", "2026-12-14"))
        chamar(p, "POST", "/api/desfazer", {})
        self.assertTrue(chamar(p, "GET", "/api/clientes/2")[1]["proximo_passo"].startswith("Enviar a proposta"))
        if shutil.which("node"):
            passos = [["POST", "/api/clientes/2/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/2/proposta/email", {}],
                      ["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["GET", "/api/clientes/2"], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"]]
            p = apoio.painel()
            py = [chamar(p, *x)[1] for x in passos]
            js = js_passos(passos)
            self.assertEqual((py[3], py[5]), (js[3], js[5]))

    def test_lembra_antes_de_vencer_e_pede_revisao_depois(self):
        """Etapa 3: lembra aos 7 dias ou até 2 dias antes de vencer, o que vier primeiro; vencida, pede para rever antes de cobrar."""
        corpo = dict(PROPOSTA, chegada="2026-12-08", validade="2026-12-10")
        passos = [["POST", "/api/clientes/12/proposta/rascunho", corpo], ["POST", "/api/clientes/12/proposta/email", {}],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["GET", "/api/hoje"],
                  ["POST", "/api/relogio", {"dias": 1}], ["GET", "/api/hoje"], ["POST", "/api/relogio", {"dias": 3}], ["GET", "/api/hoje"],
                  ["POST", "/api/relogio", {"dias": 4}], ["GET", "/api/hoje"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        self.assertEqual([propostas(py[i]).get(12) for i in (3, 5, 7, 9)],
                         [None, "Proposta de R$ 4.860,00 vence em 10/12, sem resposta", "Proposta de R$ 4.860,00 vence hoje, sem resposta",
                          "Proposta venceu em 10/12: reveja antes de cobrar"])
        self.assertEqual((prioridade(py[5], 12), prioridade(py[7], 12)), (["hoje"], ["urgente"]))
        # usuária de teste (18/12, nota 2): a Aurora, que já está no dia pelo atraso, ganha linha própria perto de vencer
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/1/proposta/rascunho", corpo)
        cv = chamar(p, "POST", "/api/clientes/1/proposta/email", {})[1]["conversa_id"]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue."})
        chamar(p, "POST", "/api/relogio", {"dias": 3})
        h = chamar(p, "GET", "/api/hoje")[1]
        self.assertEqual((propostas(h).get(1), prioridade(h, 1)), ("Proposta de R$ 4.860,00 vence hoje, sem resposta", ["urgente"]))
        if shutil.which("node"):
            js = js_passos(passos)
            for i in (3, 5, 7, 9):
                self.assertEqual(py[i], js[i], passos[i])

    def test_bistro_que_ja_respondeu(self):
        """O caso da descoberta: o Bistrô escreveu sobre a proposta; respondido, no dia seguinte ela não é mandada cobrar."""
        p = apoio.painel()
        chamar(p, "POST", "/api/caixa/1/enviar", {"corpo": "Segue."})
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        self.assertNotIn(3, propostas(chamar(p, "GET", "/api/hoje")[1]))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Oi, Marta! Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"],
                  ["POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Vai pensar"}],
                  ["POST", "/api/relogio", {"dias": 8}], ["GET", "/api/hoje"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        self.assertIn(12, propostas(py[4]))
        for x, a, b in zip(passos, py, js_passos(passos)):
            self.assertEqual(a, b, x)


def itens_proposta(hoje):
    return {i["acao"]["contato_id"]: i for b in hoje["blocos"] if b["id"] == "b-propostas" for i in b["itens"]}


class TestCobrancaComLimite(unittest.TestCase):
    """Tarefa 18, etapa 3 (descoberta de 16/12): no máximo 3 cobranças sem resposta, cada uma pedindo uma novidade; depois,
    ela decide se encerra. A vencida não é cobrada, é revista."""
    LONGA = dict(PROPOSTA, validade="2027-01-30")
    NOVA = "Cobrança 2 de 3: ofereça outra opção"
    ULTIMA = "Cobrança 3 de 3: pergunte se é o momento"

    def passos(self):
        def dia(n, *extra):
            return [["POST", "/api/relogio", {"dias": n}], ["GET", "/api/hoje"]] + list(extra)
        sem = ["POST", "/api/hoje", {"estados": {"c-12": "sem_resposta"}}]
        return ([["POST", "/api/clientes/12/proposta/rascunho", self.LONGA], ["POST", "/api/clientes/12/proposta/email", {}],
                 ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}]]
                + dia(7, sem, ["GET", "/api/hoje"]) + dia(8) + dia(14, sem) + dia(20) + dia(21, sem) + dia(28)
                + [["POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "sem_resposta"}}],
                   ["POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "feito"}}]] + dia(30))

    def setUp(self):
        p = apoio.painel()
        mandar(p)
        self.nid = chamar(p, "GET", "/api/clientes/12")[1]["negocios"][0]["id"]

    def test_tres_cobrancas_e_a_decisao(self):
        p = apoio.painel()
        passos = self.passos()
        py = [chamar(p, *x) for x in passos]
        hoje = [r[1] for x, r in zip(passos, py) if x[1] == "/api/hoje" and x[0] == "GET"]
        linhas = [itens_proposta(h).get(12) for h in hoje]
        motivos = [l and l["motivo"] for l in linhas]
        self.assertEqual(motivos[0], "Proposta sem resposta há 7 dias")
        # revisor (22/12): feita a cobrança, a linha vai para Feito e diz qual foi; a conta da próxima não muda
        self.assertEqual(motivos[1], "Cobrada hoje: cobrança 1 de 3", "a cobrança de hoje diz qual foi")
        self.assertEqual(linhas[1]["estado"] in ("feito", "sem_resposta"), True)
        self.assertIsNone(motivos[2], "no dia seguinte à cobrança, não pede de novo")
        self.assertEqual(motivos[3], "Proposta sem resposta há 14 dias. " + self.NOVA)
        self.assertIsNone(motivos[4])
        self.assertEqual(motivos[5], "Proposta sem resposta há 21 dias. " + self.ULTIMA)
        self.assertEqual(motivos[6], "Encerrar a proposta? 3 cobranças sem resposta")
        self.assertEqual((linhas[6]["acao"]["tipo"], linhas[6]["mensagem"]), ("decidir_proposta", False))
        quarta = [r for x, r in zip(passos, py) if x[1] == "/api/hoje" and x[0] == "POST"][-2]
        self.assertEqual(quarta[0], 400, "não há quarta cobrança")
        self.assertIsNone(motivos[7], "Esperar mais: volta só em 7 dias (o relógio de teste vai até 30)")
        if shutil.which("node"):
            js = js_passos(passos)
            for x, a, b in zip(passos, py, js):
                if x[0] == "GET":
                    self.assertEqual(a[1], b, x)

    def test_dois_registros_no_mesmo_dia_sao_uma_cobranca(self):
        """Revisor (18/12): Mandei no WhatsApp e Sem resposta no mesmo dia contavam 2; no dia 14 já dizia Última cobrança."""
        passos = [["POST", "/api/clientes/12/proposta/rascunho", self.LONGA], ["POST", "/api/clientes/12/proposta/email", {}],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"],
                  ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, Marta! Conseguiu ver a proposta?"}],
                  ["POST", "/api/hoje", {"estados": {"c-12": "sem_resposta"}}], ["POST", "/api/relogio", {"dias": 14}], ["GET", "/api/hoje"]]
        p = apoio.painel()
        py = [chamar(p, *x) for x in passos]
        self.assertEqual([r[0] for r in py[5:7]], [200, 200])
        self.assertEqual(propostas(py[8][1]).get(12), "Proposta sem resposta há 14 dias. " + self.NOVA)
        if shutil.which("node"):
            self.assertEqual(py[8][1], js_passos(passos)[8])

    def test_esperar_mais_volta_no_prazo(self):
        """Sobra do revisor: com prazo de 3 dias, Esperar mais tira a decisão por 3 dias, e ela volta no terceiro."""
        p = apoio.painel()
        p.regras["dias_proposta_aberta"] = 3
        mandar(p)
        for dia in (3, 6, 9):
            chamar(p, "POST", "/api/relogio", {"dias": dia})
            chamar(p, "GET", "/api/hoje")
            self.assertEqual(chamar(p, "POST", "/api/hoje", {"estados": {"c-12": "sem_resposta"}})[0], 200, dia)
        vistos = []
        for dia in (12, 13, 14, 15):
            chamar(p, "POST", "/api/relogio", {"dias": dia})
            h = chamar(p, "GET", "/api/hoje")[1]
            vistos.append(propostas(h).get(12))
            if dia == 12:
                chamar(p, "POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "feito"}})
        decidir = "Encerrar a proposta? 3 cobranças sem resposta"
        self.assertEqual(vistos, [decidir, None, None, decidir])

    def test_linha_juntada_tambem_pergunta(self):
        """Revisor (18/12): na Aurora, a proposta vai na frente do retorno; a linha leva o negócio, para a caixa perguntar em vez
        de marcar Respondeu, e Sem resposta nela faz a proposta voltar como segunda cobrança."""
        passos = [["POST", "/api/clientes/1/proposta/rascunho", self.LONGA], ["POST", "/api/clientes/1/proposta/email", {}],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/hoje"],
                  ["POST", "/api/hoje", {"estados": {"c-1": "sem_resposta"}}], ["POST", "/api/relogio", {"dias": 14}], ["GET", "/api/hoje"]]
        p = apoio.painel()
        py = [chamar(p, *x) for x in passos]
        linha = [i for b in py[4][1]["blocos"] for i in b["itens"] if i["id"] == "c-1"][0]
        self.assertTrue(linha["motivo"].startswith("Proposta sem resposta há 7 dias. "), linha["motivo"])
        self.assertTrue(linha["acao"].get("negocio_id"), linha["acao"])
        motivos = [i["motivo"] for b in py[7][1]["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 1]
        self.assertTrue(any(self.NOVA in m for m in motivos), motivos)
        if shutil.which("node"):
            js = js_passos(passos)
            self.assertEqual((py[4][1], py[7][1]), (js[4], js[7]))

    def test_encerrar_tira_do_dia(self):
        p = apoio.painel()
        for x in self.passos()[:-4]:
            chamar(p, *x)
        self.assertEqual(chamar(p, "POST", "/api/negocios/%d/etapa" % self.nid, {"etapa": "Encerrado"})[0], 200)
        # usuária de teste (18/12, sobra fechada em 19/12): encerrada, a linha não some; fica no dia como feita e conta no Feito
        self.assertEqual([i["estado"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-propostas" for i in b["itens"]
                          if i["acao"]["contato_id"] == 12], ["feito"])
        # usuária de teste (18/12): a ficha diz que a proposta foi encerrada; Desfazer volta a dizer só enviada
        self.assertEqual(chamar(p, "GET", "/api/clientes/12")[1]["proposta"]["encerrada"], "04/01")
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(chamar(p, "GET", "/api/clientes/12")[1]["proposta"]["encerrada"], "")
        if shutil.which("node"):
            passos = self.passos()[:-4] + [["POST", "/api/negocios/%d/etapa" % self.nid, {"etapa": "Encerrado"}], ["GET", "/api/clientes/12"],
                                           ["POST", "/api/relogio", {"dias": 29}], ["POST", "/api/negocios/%d/etapa" % self.nid, {"etapa": "Proposta enviada"}], ["GET", "/api/clientes/12"]]
            p2 = apoio.painel()
            py = [chamar(p2, *x)[1] for x in passos]
            js = js_passos(passos)
            self.assertEqual((py[-4]["proposta"]["encerrada"], py[-1]["proposta"]["encerrada"]), ("04/01", ""), "reaberta, a ficha não diz encerrada (revisor)")
            self.assertEqual((py[-4], py[-1]), (js[-4], js[-1]))

    def test_vencida_so_pede_para_rever(self):
        corpo = dict(PROPOSTA, chegada="2026-12-08", validade="2026-12-10")
        passos = [["POST", "/api/clientes/12/proposta/rascunho", corpo], ["POST", "/api/clientes/12/proposta/email", {}],
                  ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}], ["POST", "/api/relogio", {"dias": 4}], ["GET", "/api/hoje"],
                  ["POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "sem_resposta"}}], ["POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "feito"}}]]
        p = apoio.painel()
        py = [chamar(p, *x) for x in passos]
        it = itens_proposta(py[4][1])[12]
        self.assertEqual((it["acao"]["tipo"], it["mensagem"], it["motivo"]),
                         ("rever_proposta", False, "Proposta venceu em 10/12: reveja antes de cobrar"))
        self.assertEqual((py[5][0], py[6][0]), (400, 400))
        if shutil.which("node"):
            self.assertEqual(py[4][1], js_passos(passos)[4])

    def test_cobrou_perto_de_vencer_nao_repete(self):
        """Uma vez só perto de vencer: cobrou no dia 9 (vence dia 11), no dia 10 a linha não volta."""
        corpo = dict(PROPOSTA, chegada="2026-12-08", validade="2026-12-11")
        p = apoio.painel()
        for x in ([["POST", "/api/clientes/12/proposta/rascunho", corpo], ["POST", "/api/clientes/12/proposta/email", {}],
                   ["POST", "/api/caixa/13/enviar", {"corpo": "Segue."}], ["POST", "/api/relogio", {"dias": 2}], ["GET", "/api/hoje"],
                   ["POST", "/api/hoje", {"estados": {"v-%d" % self.nid: "sem_resposta"}}], ["POST", "/api/relogio", {"dias": 3}]]):
            chamar(p, *x)
        self.assertNotIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))


class TestLinhaQueAbreACobranca(unittest.TestCase):
    """Usuária de teste e revisor (21/12): tocar na linha só da proposta abre a mensagem pronta; a linha juntada a outro
    retorno do cliente abre a ficha, onde está o retorno. A tela decide pela marca so_proposta da ação."""

    def test_so_a_linha_so_da_proposta_tem_a_marca(self):
        p = apoio.painel()
        for cid in (12, 1):
            chamar(p, "POST", "/api/clientes/%d/proposta/rascunho" % cid, dict(PROPOSTA, validade="2027-01-30"))
            cv = chamar(p, "POST", "/api/clientes/%d/proposta/email" % cid, {})[1]["conversa_id"]
            chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        hoje = chamar(p, "GET", "/api/hoje")[1]
        itens = [(b["id"], i) for b in hoje["blocos"] for i in b["itens"] if "Proposta" in i["motivo"]]
        pura = [i for b, i in itens if i["acao"]["contato_id"] == 12]
        self.assertTrue(pura and pura[0]["acao"].get("so_proposta"))
        # a Aurora tem retorno atrasado: a proposta vai na frente daquela linha, que segue abrindo a ficha
        juntada = [i for b, i in itens if i["acao"]["contato_id"] == 1]
        self.assertEqual(len(juntada), 1)
        self.assertIn("Retorno combinado", juntada[0]["motivo"])
        self.assertNotIn("so_proposta", juntada[0]["acao"])


class TestRespostaNaConversaDaProposta(unittest.TestCase):
    """Revisor (21/12): a cliente respondeu na conversa da proposta e a Bia respondeu de volta; a resposta dela não pode virar
    o envio, senão a cliente que respondeu é cobrada aos 7 dias."""

    def test_cliente_que_respondeu_nao_e_cobrada(self):
        p = apoio.painel()
        mandar(p)
        cv = max(c["id"] for c in p.reg.todos("conversas") if c["origem"] == "proposta")
        with p.reg.sem_diario():
            p.reg.inserir("mensagens", {"conversa_id": cv, "externo_id": "r1", "de": "davi@sabordocampo.example", "nome": "Davi",
                                        "quando": "2026-12-07T10:50", "corpo": "Recebi, vou ver.", "minha": 0})
            p.reg.inserir("mensagens", {"conversa_id": cv, "externo_id": "r2", "de": "", "nome": "Bia",
                                        "quando": "2026-12-07T10:55", "corpo": "Qualquer dúvida, me chama.", "minha": 1})
        self.assertEqual(p._enviada_em(12)[:16], "2026-12-07T10:40")
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        self.assertNotIn(12, propostas(chamar(p, "GET", "/api/hoje")[1]))


if __name__ == "__main__":
    unittest.main()
