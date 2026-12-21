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
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        js = js_passos(passos)
        self.assertEqual(len(linhas_do_12(js[-4])), 1)
        self.assertEqual(py[-3]["texto"], js[-3]["texto"])
        self.assertIn("4.860", js[-3]["texto"])
        for i in (-4, -1):
            self.assertEqual(normal(py[i]), normal(js[i]))
        self.assertEqual(py[-2]["espera_proposta"], js[-2]["espera_proposta"])


if __name__ == "__main__":
    unittest.main()
