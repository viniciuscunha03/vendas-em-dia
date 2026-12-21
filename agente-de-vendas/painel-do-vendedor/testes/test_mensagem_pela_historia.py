"""Tarefa 18, etapa 7: a mensagem pronta do WhatsApp lê a história do cliente. Problema aberto vem primeiro (a Aurora recebia
"faz um tempo que a gente não se fala"); proposta enviada sem resposta vira a mensagem da proposta; sem nada disso, o modelo
de sempre. A sugestão do assistente, quando existe, segue na frente. Servidor e demonstração iguais."""
import shutil
import unittest

from servidor import promessas
from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_resultado import MANDAR


class TestMensagemPelaHistoria(unittest.TestCase):
    def test_problema_aberto_vem_primeiro(self):
        r = chamar(apoio.painel(), "GET", "/api/clientes/1/whatsapp")[1]
        # sobra de 19/12 (usuária de teste): diz qual pedido, pelo Bling, sem copiar a nota
        self.assertEqual(r["texto"], "Oi, Marta! Bia, da Serra Clara. Desculpa pelo problema com o pedido 1011, de 25/11. Quero resolver isso com você: pode falar agora?")
        self.assertEqual(r["fontes"], ["Problema aberto desde 02/12: Entrega atrasada em 27/11 e pedido incompleto em 02/12",
                                       "Pedido mais recente antes do dia do problema, no Bling: 1011, de 25/11"])
        self.assertIsNone(promessas.achar(r["texto"], "2026-12-07"))  # não promete prazo

    def test_sem_pedido_antes_do_problema_fica_o_seu_pedido(self):
        p = apoio.painel()
        aid = p.problema_aberto(1)["id"]
        with p.reg.sem_diario():
            p.reg.atualizar("atividades", aid, {"quando": "2025-11-01T10:00"})
        r = chamar(p, "GET", "/api/clientes/1/whatsapp")[1]
        self.assertIn("Desculpa pelo problema com o seu pedido.", r["texto"])
        self.assertEqual(len(r["fontes"]), 1)

    def test_pedido_do_mesmo_dia_do_problema_nao_entra(self):
        """Revisor (20/12): o pedido feito no dia da reclamação ainda não chegou; a mensagem fala do pedido de antes."""
        p = apoio.painel()
        aid = p.problema_aberto(1)["id"]
        with p.reg.sem_diario():
            p.reg.atualizar("atividades", aid, {"quando": "2026-11-25T10:00"})  # o dia do pedido 1011
        r = chamar(p, "GET", "/api/clientes/1/whatsapp")[1]
        self.assertIn("Desculpa pelo problema com o pedido 1010, de 27/10.", r["texto"])

    def test_a_nota_da_vendedora_nao_vai_para_o_cliente(self):
        """Revisor (19/12): a nota é dela para ela mesma, em terceira pessoa; ia inteira para a cliente."""
        p = apoio.painel()
        nota = "Chegou faltando 20 caixas e o motorista foi grosso. Ela disse que se acontecer de novo troca de fornecedor."
        aid = p.problema_aberto(1)["id"]
        with p.reg.sem_diario():
            p.reg.atualizar("atividades", aid, {"corpo": nota})
        r = chamar(p, "GET", "/api/clientes/1/whatsapp")[1]
        self.assertNotIn("motorista", r["texto"])
        self.assertNotIn("fornecedor", r["texto"])
        self.assertIn(nota.rstrip("."), r["fontes"][0])  # ela lê a nota como fonte

    def test_proposta_sem_resposta(self):
        p = apoio.painel()
        self.assertIn("Faz um tempo", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        for x in MANDAR:
            chamar(p, *x)
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        r = chamar(p, "GET", "/api/clientes/12/whatsapp")[1]
        self.assertEqual((r["texto"], r["fontes"]), ("Oi, Davi! Bia, da Serra Clara. Sobre a proposta de R$ 4.860,00 de 07/12: se ajudar, ajusto "
                                                     "quantidade, prazo ou frete. A proposta vale até 30/12.", ["Proposta de 07/12, primeira cobrança"]))
        self.assertNotIn("viu a proposta", r["texto"].lower())
        # revisor (19/12): da segunda cobrança em diante, o texto muda
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"})
        chamar(p, "POST", "/api/relogio", {"dias": 8})
        r = chamar(p, "GET", "/api/clientes/12/whatsapp")[1]
        self.assertIn("quer que eu monte uma opção com outra quantidade ou outro prazo?", r["texto"])
        # usuária de teste (20/12): da segunda em diante, sem se apresentar de novo; a base diz qual cobrança; perto de vencer, o dia
        self.assertEqual(r["texto"], "Oi, Davi! Sobre a proposta de 07/12: quer que eu monte uma opção com outra quantidade ou outro prazo? "
                                     "A proposta vale até 30/12.")
        self.assertEqual(r["fontes"], ["Proposta de 07/12, segunda cobrança"])
        chamar(p, "POST", "/api/relogio", {"dias": 20})
        self.assertIn("A proposta vale até quarta, 30/12.", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        chamar(p, "POST", "/api/relogio", {"dias": 25})  # vencida: não diz que vale
        self.assertNotIn("vale até", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Vai pensar"})
        self.assertIn("Faz um tempo", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])  # respondeu: não cobra a proposta

    def test_no_dia_do_envio_nao_e_cobranca(self):
        """Revisor (20/12): no dia do envio a base dizia "primeira cobrança" e a mensagem oferecia ajustar o que acabou de sair."""
        passos = list(MANDAR) + [["GET", "/api/clientes/12/whatsapp"]]
        p = apoio.painel()
        r = [chamar(p, *x)[1] for x in passos][-1]
        self.assertEqual((r["texto"], r["fontes"]), ("Oi, Davi! Bia, da Serra Clara. Te mandei a proposta por e-mail hoje: qualquer dúvida, "
                                                     "me chama por aqui.", ["Proposta de 07/12, enviada hoje"]))
        if shutil.which("node"):
            self.assertEqual(r, js_passos(passos)[-1])

    def test_movida_a_mao_no_dia_nao_diz_que_mandou(self):
        """Revisor (20/12): a Renata movida no Funil para Proposta enviada recebia "Te mandei a proposta por e-mail agora" sem e-mail."""
        passos = [["GET", "/api/clientes/2/whatsapp"], ["POST", "/api/negocios/2/etapa", {"etapa": "Proposta enviada"}], ["GET", "/api/clientes/2/whatsapp"]]
        p = apoio.painel()
        res = [chamar(p, *x)[1] for x in passos]
        self.assertTrue(res[1]["ok"], res[1])
        self.assertNotIn("Te mandei", res[2]["texto"])
        self.assertFalse([f for f in res[2]["fontes"] if "enviada hoje" in f])
        if shutil.which("node"):
            self.assertEqual(res, js_passos(passos))

    def test_mandei_diz_qual_cobranca(self):
        """Usuária de teste (20/12): "queria ler Cobrança 1 de 3 registrada"."""
        passos = list(MANDAR) + [["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, Davi"}], ["POST", "/api/relogio", {"dias": 7}],
                                 ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, Davi, sobre a proposta"}], ["POST", "/api/relogio", {"dias": 14}],
                                 ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi de novo"}], ["POST", "/api/relogio", {"dias": 21}],
                                 ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, terceira"}], ["POST", "/api/relogio", {"dias": 28}],
                                 ["GET", "/api/clientes/12/whatsapp"], ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, quarta"}]]
        p = apoio.painel()
        res = [chamar(p, *x)[1] for x in passos]
        n = len(MANDAR)
        self.assertNotIn("cobrança", res[n]["mensagem"])  # no dia do envio não é cobrança
        self.assertTrue(res[n + 2]["mensagem"].startswith("Mensagem registrada: cobrança 1 de 3 da proposta"), res[n + 2])
        self.assertTrue(res[n + 4]["mensagem"].startswith("Mensagem registrada: cobrança 2 de 3 da proposta"), res[n + 4])
        self.assertTrue(res[n + 6]["mensagem"].startswith("Mensagem registrada: cobrança 3 de 3 da proposta"), res[n + 6])
        # revisor (20/12): da quarta em diante não repete "3 de 3" nem "terceira"
        self.assertEqual(res[n + 8]["fontes"], ["Proposta de 07/12, cobrança a mais (as 3 já foram feitas)"])
        self.assertTrue(res[n + 9]["mensagem"].startswith("Mensagem registrada: cobrança a mais, as 3 já foram feitas"), res[n + 9])
        if shutil.which("node"):
            self.assertEqual(res, js_passos(passos))

    def test_mandei_diz_que_sem_resposta_nao_precisa_marcar(self):
        """Sobra da usuária de teste (20/12): no WhatsApp não havia como marcar "sem resposta". Não precisa: o Mandei já é a
        cobrança, e o aviso diz o que Tarefas faz se o cliente não responder, e quando."""
        passos = list(MANDAR) + [["POST", "/api/relogio", {"dias": 7}], ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, Davi"}],
                                 ["POST", "/api/relogio", {"dias": 14}], ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi de novo"}],
                                 ["POST", "/api/relogio", {"dias": 21}], ["POST", "/api/clientes/12/whatsapp", {"texto": "Oi, terceira"}]]
        p = apoio.painel()
        res = [chamar(p, *x)[1] for x in passos]
        n = len(MANDAR)
        self.assertEqual(res[n + 1]["mensagem"], "Mensagem registrada: cobrança 1 de 3 da proposta. Sem resposta, não precisa marcar: "
                                                 "Tarefas lembra de cobrar em 21/12")
        self.assertTrue(res[n + 3]["mensagem"].endswith("Sem resposta, não precisa marcar: Tarefas lembra de cobrar em 28/12"), res[n + 3])
        self.assertTrue(res[n + 5]["mensagem"].endswith("Sem resposta, não precisa marcar: Tarefas pede em 31/12 para rever a proposta vencida"), res[n + 5])
        if shutil.which("node"):
            self.assertEqual(res, js_passos(passos))

    def test_problema_no_dia_oferece_a_mensagem(self):
        """Usuária de teste (19/12): no cartão Agora, o problema da Aurora tinha Ligar e não a mensagem pronta."""
        p = apoio.painel()
        its = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertTrue(its["p-15"]["mensagem"])
        with p.reg.sem_diario():
            p.reg.atualizar("contatos", 1, {"nao_chamar": 1})
        its = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertFalse(its["p-15"]["mensagem"])  # quem pediu para não ser chamado não recebe mensagem

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_igual_na_demonstracao(self):
        passos = [["GET", "/api/hoje"], ["GET", "/api/clientes/1/whatsapp"], ["GET", "/api/clientes/12/whatsapp"]] + MANDAR + [
            ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/clientes/12/whatsapp"],
            ["POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "sem_resposta", "texto": "Não atendeu"}],
            ["POST", "/api/relogio", {"dias": 8}], ["GET", "/api/clientes/12/whatsapp"], ["POST", "/api/relogio", {"dias": 25}],
            ["GET", "/api/clientes/12/whatsapp"], ["GET", "/api/clientes/3/whatsapp"], ["GET", "/api/clientes/21/whatsapp"]]
        p = apoio.painel()
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
