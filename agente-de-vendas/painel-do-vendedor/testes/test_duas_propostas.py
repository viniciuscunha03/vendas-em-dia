"""Sobra do revisor (20/12): com duas propostas do mesmo cliente em Proposta enviada, Tarefas mostrava duas linhas iguais (com o
mesmo id), e a contagem da cobrança e o dia da próxima podiam falar de propostas diferentes. Agora só a mais nova é cobrada, e
Tarefas, a ficha e o Mandei no WhatsApp falam dela."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_paridade import normal
from testes.test_proposta_cobrar import PROPOSTA, mandar


def duas_propostas(p):
    """O 12 recebe a proposta, aceita; dois dias depois recebe outra, e a primeira é reaberta pelo Funil."""
    mandar(p)
    nid = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12)["negocio_id"]
    chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "100,00"})
    chamar(p, "POST", "/api/relogio", {"dias": 2})
    mandar(p)
    chamar(p, "POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"})
    return nid


def linhas_do_12(hoje):
    return [i for b in hoje["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 12]


class TestDuasPropostas(unittest.TestCase):
    def test_uma_linha_so_em_tarefas(self):
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        linhas = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])
        self.assertEqual([i["motivo"] for i in linhas], ["Proposta sem resposta há 7 dias"])
        ids = [i["id"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_tarefas_ficha_e_whatsapp_falam_da_mesma(self):
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        linha = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])[0]
        ficha = chamar(p, "GET", "/api/clientes/12")[1]["espera_proposta"]
        # revisor (21/12): o texto pronto do WhatsApp fala da mesma proposta (valor do negócio da linha)
        valor = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["negocio_id"] == linha["acao"]["negocio_id"])["valor_rotulo"]
        self.assertIn(valor, chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        self.assertEqual(ficha["cobrar_rotulo"], "Hoje")
        msg = chamar(p, "POST", "/api/clientes/12/whatsapp", {"texto": "Oi, conseguiu ver a proposta?"})[1]["mensagem"]
        self.assertIn("cobrança 1 de 3 da proposta", msg)
        chamar(p, "POST", "/api/relogio", {"dias": 16})
        depois = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])
        self.assertEqual([i["acao"]["negocio_id"] for i in depois], [linha["acao"]["negocio_id"]])
        self.assertEqual([i["motivo"] for i in depois], ["Proposta sem resposta há 14 dias. Cobrança 2 de 3: ofereça outra opção"])

    def test_propostas_diz_qual_e_cobrada(self):
        """Sobras do revisor (21/12): a tela Propostas mostrava as duas como esperando, e a antiga com a validade da outra."""
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        linha = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])[0]
        do12 = {x["negocio_id"]: x["situacao"] for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12}
        self.assertEqual(len(do12), 2)
        cobrada = do12.pop(linha["acao"]["negocio_id"])
        self.assertIn("Vale até", cobrada)
        self.assertEqual(list(do12.values()), ["Proposta de 07/12. Reaberta em 09/12 (aceita em 07/12). Esta não é cobrada: Tarefas cobra a de R$ 4.860,00"])

    def test_reaberta_nao_diz_enviada(self):
        """Usuária de teste (23/12): a reaberta pelo Funil dizia "Enviada em" no dia da reabertura, a mesma data da nova.
        Agora diz "Reaberta"; a enviada pelo painel segue "Enviada em"."""
        p = apoio.painel()
        nid = duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 3})  # o relógio conta do primeiro dia: 10/12
        do12 = {x["negocio_id"]: x["situacao"] for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12}
        # usuária de teste (24/12): com duas, o nome do negócio diz qual é qual, e a reaberta diz quando foi aceita
        self.assertTrue(do12.pop(nid).startswith("Proposta de 07/12. Reaberta em 09/12 (aceita em 07/12)."))
        # usuária de teste (24/12): o nome "Proposta de 09/12" repetia a data do envio; a nova diz só "Enviada em 09/12"
        self.assertTrue(list(do12.values())[0].startswith("Enviada em 09/12,"), do12)

    def test_reaberta_e_enviada_depois_no_mesmo_dia_diz_enviada(self):
        """Revisor (24/12): reaberta pelo Funil e enviada pelo painel mais tarde no mesmo dia é enviada."""
        p = apoio.painel()
        mandar(p)
        nid = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12)["negocio_id"]
        chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "100,00"})
        chamar(p, "POST", "/api/relogio", {"dias": 2})
        chamar(p, "POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"})
        for i in p.reg.associados("negocio", nid, "atividade"):  # a reabertura foi de manhã, o envio depois
            if p.reg.um("atividades", i)["titulo"] == "Etapa: Proposta enviada":
                with p.reg.grupo("teste"):
                    p.reg.atualizar("atividades", i, {"quando": "2026-12-09T08:00"})
        chamar(p, "POST", "/api/relogio", {"dias": 2})
        mandar(p)
        do12 = [x["situacao"] for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12]
        self.assertEqual(len(do12), 1)
        self.assertTrue(do12[0].startswith("Enviada hoje"), do12)

    def test_outro_envio_depois_nao_muda_a_reaberta(self):
        """Revisor (24/12): o envio de outra proposta ao mesmo cliente, depois da reabertura, fazia a reaberta dizer "Enviada"."""
        passos = [["POST", "/api/relogio", {"dias": 5}], ["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA],
                  ["POST", "/api/clientes/12/proposta/email", {}]]
        p = apoio.painel()
        nid = duas_propostas(p)
        r = [chamar(p, *x)[1] for x in passos]
        chamar(p, "POST", "/api/caixa/%d/enviar" % r[2]["conversa_id"], {"corpo": "Segue a proposta."})
        linha = next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["negocio_id"] == nid)
        self.assertTrue(linha["situacao"].startswith("Proposta de 07/12. Reaberta em 09/12 (aceita em 07/12)."), linha)
        if shutil.which("node"):  # igual na demonstração
            ida = [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}]]
            js1 = js_passos(ida)
            ida += [["POST", "/api/caixa/%d/enviar" % js1[1]["conversa_id"], {"corpo": "Segue a proposta."}], ["GET", "/api/propostas"]]
            nid_js = next(x for x in js_passos(ida)[-1]["esperando"] if x["contato_id"] == 12)["negocio_id"]
            ida += [["POST", "/api/negocios/%d/proposta" % nid_js, {"resultado": "aceita", "valor": "100,00"}], ["POST", "/api/relogio", {"dias": 2}]]
            ida += ida[:2]
            js2 = js_passos(ida)
            ida += [["POST", "/api/caixa/%d/enviar" % js2[-1]["conversa_id"], {"corpo": "Segue a proposta."}],
                    ["POST", "/api/negocios/%d/etapa" % nid_js, {"etapa": "Proposta enviada"}]] + passos
            js3 = js_passos(ida)
            ida += [["POST", "/api/caixa/%d/enviar" % js3[-1]["conversa_id"], {"corpo": "Segue a proposta."}], ["GET", "/api/propostas"]]
            ljs = next(x for x in js_passos(ida)[-1]["esperando"] if x["negocio_id"] == nid_js)
            self.assertEqual(ljs["situacao"], linha["situacao"])

    def test_posta_na_etapa_pelo_funil_diz_marcada(self):
        """Negócio que entra em Proposta enviada pelo Funil, sem envio pelo painel, diz "Marcada como enviada"."""
        p = apoio.painel()
        funil = chamar(p, "GET", "/api/funil")[1]
        nid = next(n["id"] for e in funil["etapas"] if e["nome"] == "Em conversa" for n in e["negocios"])
        chamar(p, "POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"})
        r = chamar(p, "GET", "/api/propostas")[1]
        linha = [x for x in r["esperando"] + r["respondeu"] if x["negocio_id"] == nid]
        self.assertTrue(linha and linha[0]["situacao"].startswith("Marcada como enviada hoje"), linha)
        if shutil.which("node"):  # igual na demonstração
            js = js_passos([["POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"}], ["GET", "/api/propostas"]])[1]
            self.assertEqual(normal(js["esperando"] + js["respondeu"]), normal(r["esperando"] + r["respondeu"]))

    def test_a_cobrada_vem_antes_da_antiga(self):
        """Usuária de teste (22/12): em Propostas, a antiga do mesmo cliente ficava em cima, e ela lia primeiro a que não é cobrada."""
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        cobrada = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])[0]["acao"]["negocio_id"]
        esperando = chamar(p, "GET", "/api/propostas")[1]["esperando"]
        do12 = [i for i, x in enumerate(esperando) if x["contato_id"] == 12]
        self.assertEqual(esperando[do12[0]]["negocio_id"], cobrada)
        self.assertEqual(do12[1], do12[0] + 1)

    def test_mandei_vai_para_o_negocio_da_proposta_cobrada(self):
        """Sobra do revisor (21/12): o Mandei no WhatsApp ia para o primeiro negócio aberto do histórico."""
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        cobrada = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])[0]["acao"]["negocio_id"]
        chamar(p, "POST", "/api/clientes/12/whatsapp", {"texto": "Oi, conseguiu ver a proposta?"})
        a = max(p.atividades_de(12), key=lambda x: x["id"])
        self.assertEqual((a["tipo"], p.reg.primeiro("atividade", a["id"], "negocio")), ("whatsapp", cobrada))

    def test_ligacao_e_nota_tambem_vao_para_a_cobrada(self):
        """Sobra do revisor (22/12): Registrar contato e o pedido da nota gravavam no primeiro negócio aberto."""
        p = apoio.painel()
        duas_propostas(p)
        chamar(p, "POST", "/api/relogio", {"dias": 9})
        cobrada = linhas_do_12(chamar(p, "GET", "/api/hoje")[1])[0]["acao"]["negocio_id"]
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"})
        a = max(p.atividades_de(12), key=lambda x: x["id"])
        self.assertEqual((a["tipo"], p.reg.primeiro("atividade", a["id"], "negocio")), ("ligacao", cobrada))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_linha_em_feito_diz_qual_cobranca(self):
        """Revisor (22/12): depois do Mandei em Tarefas, a linha vai para Feito e diz qual cobrança foi; igual na demonstração."""
        p, passos, py = apoio.painel(), [], []

        def faz(*x):
            passos.append(list(x))
            py.append(chamar(p, *x)[1])
            return py[-1]

        faz("POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
        cv = faz("POST", "/api/clientes/12/proposta/email", {})["conversa_id"]
        faz("POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        for dias, texto in ((7, "Oi, viu a proposta?"), (14, "Posso ajudar com o prazo?")):
            faz("POST", "/api/relogio", {"dias": dias})
            faz("POST", "/api/clientes/12/whatsapp", {"texto": texto})
            faz("GET", "/api/hoje")
        js = js_passos(passos)
        for nome, r in (("servidor", py), ("demonstração", js)):
            with self.subTest(nome):
                self.assertEqual([(i["estado"], i["motivo"]) for i in linhas_do_12(r[5])], [("feito", "Cobrada hoje: cobrança 1 de 3")])
                self.assertEqual([i["motivo"] for i in linhas_do_12(r[8])], ["Cobrada hoje: cobrança 2 de 3"])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        p, passos = apoio.painel(), []

        def faz(*x):
            passos.append(list(x))
            return chamar(p, *x)[1]

        def envia():
            faz("POST", "/api/clientes/12/proposta/rascunho", PROPOSTA)
            cv = faz("POST", "/api/clientes/12/proposta/email", {})["conversa_id"]
            faz("POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})

        envia()
        nid = next(x for x in faz("GET", "/api/propostas")["esperando"] if x["contato_id"] == 12)["negocio_id"]
        faz("POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "100,00"})
        faz("POST", "/api/relogio", {"dias": 2})
        envia()
        faz("POST", "/api/negocios/%d/etapa" % nid, {"etapa": "Proposta enviada"})
        faz("POST", "/api/relogio", {"dias": 9})
        faz("GET", "/api/hoje")
        faz("GET", "/api/clientes/12/whatsapp")
        faz("GET", "/api/clientes/12")
        faz("POST", "/api/clientes/12/whatsapp", {"texto": "Oi, conseguiu ver a proposta?"})
        faz("GET", "/api/propostas")
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        js = js_passos(passos)
        self.assertEqual(len(linhas_do_12(js[-5])), 1)
        self.assertEqual(py[-4]["texto"], js[-4]["texto"])
        self.assertIn("4.860", js[-4]["texto"])
        for i in (-5, -2):
            self.assertEqual(normal(py[i]), normal(js[i]))
        self.assertEqual(py[-3]["espera_proposta"], js[-3]["espera_proposta"])
        self.assertEqual(py[-1]["esperando"], js[-1]["esperando"])
        self.assertTrue(any("Reaberta em 09/12 (aceita em 07/12)" in x["situacao"] for x in js[-1]["esperando"]))  # usuária de teste (23/12)


if __name__ == "__main__":
    unittest.main()
