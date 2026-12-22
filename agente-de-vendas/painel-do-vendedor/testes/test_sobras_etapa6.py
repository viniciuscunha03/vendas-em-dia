"""Sobras de 19/12 da tarefa 18, etapa 6 (revisor): negócio de valor zero ganha o teto pela última proposta enviada; recusada
devolve "Parado" só a quem já comprou; o passo que fala da proposta junto com outra coisa não sai inteiro; a terceira cobrança
tem texto próprio. Servidor e demonstração iguais."""
import shutil
import unittest

from servidor.nucleo import passo_so_da_proposta
from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import mandar


def negocio_12(p):
    return next(x for x in chamar(p, "GET", "/api/propostas")[1]["esperando"] if x["contato_id"] == 12)["negocio_id"]


class TestSobrasEtapa6(unittest.TestCase):
    def test_valor_zero_usa_a_proposta_enviada_como_teto(self):
        p = apoio.painel()
        mandar(p)
        nid = negocio_12(p)
        with p.reg.sem_diario():
            p.reg.atualizar("negocios", nid, {"valor": 0})
        st, r = chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "99999999,00"})
        self.assertEqual(st, 400, r)
        self.assertIn("passa de 3 vezes", r["erro"])
        st, r = chamar(p, "POST", "/api/negocios/%d/proposta" % nid, {"resultado": "aceita", "valor": "4000,00"})
        self.assertEqual(st, 200, r)

    def test_recusada_de_quem_ja_comprou_fica_parado(self):
        p = apoio.painel()
        self.assertTrue(p.pedidos_de(12))
        mandar(p)
        chamar(p, "POST", "/api/negocios/%d/proposta" % negocio_12(p), {"resultado": "recusada", "motivo": "Preço"})
        self.assertEqual(p.reg.um("contatos", 12)["etapa"], "Parado")

    def test_passo_com_outra_coisa_junto_fica(self):
        self.assertTrue(passo_so_da_proposta("Cobrar resposta da proposta de delivery"))
        self.assertTrue(passo_so_da_proposta("Mandar a tabela nova"))
        self.assertFalse(passo_so_da_proposta("Mandar a tabela e ligar sexta"))
        self.assertFalse(passo_so_da_proposta("Ver o orçamento, depois visitar a loja"))
        # revisor (20/12): outra coisa junto sem vírgula nem "e"
        for passo in ("Mandar tabela depois ligar", "Mandar a proposta então visitar", "Proposta + amostra", "Orçamento / visita",
                      "Mandar tabela ai ligar", "Mandar tabela dps ligar",
                      # sobras do revisor (21/12): barra depois de número que não é data, e "entao" sem acento
                      "Proposta 2/visita", "Mandar a proposta entao visitar"):
            self.assertFalse(passo_so_da_proposta(passo), passo)
        self.assertTrue(passo_so_da_proposta("Mandar proposta até 20/12"))  # revisor (21/12): a barra da data não é outra coisa
        self.assertFalse(passo_so_da_proposta("Ligar sexta"))
        self.assertFalse(passo_so_da_proposta(""))

    def test_terceira_cobranca_tem_texto_proprio(self):
        p = apoio.painel()
        mandar(p)
        textos = []
        for dias in (7, 14, 21):
            chamar(p, "POST", "/api/relogio", {"dias": dias})
            textos.append(chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
            chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei"})
        self.assertEqual(len(set(textos)), 3, textos)
        self.assertIn("se não for o momento", textos[2])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        p = apoio.painel()
        mandar(p)
        nid = negocio_12(p)
        cv = max(c["id"] for c in p.reg.todos("conversas"))
        from testes.test_proposta_cobrar import PROPOSTA
        passos = [["POST", "/api/clientes/12/proposta/rascunho", PROPOSTA], ["POST", "/api/clientes/12/proposta/email", {}],
                  ["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}]]
        for dias in (7, 14, 21):
            passos += [["POST", "/api/relogio", {"dias": dias}], ["GET", "/api/clientes/12/whatsapp"],
                       ["POST", "/api/clientes/12/registrar", {"tipo": "whatsapp", "resultado": "sem_resposta", "texto": "Cobrei"}]]
        # revisor (20/12): o passo com outra coisa junto, sem vírgula, fica também na demonstração
        passos += [["POST", "/api/clientes/12/proximo", {"proximo_passo": "Mandar tabela depois ligar", "proximo_data": "2026-12-31"}],
                   ["POST", "/api/negocios/%d/proposta" % nid, {"resultado": "recusada", "motivo": "Preço"}], ["GET", "/api/clientes/12"],
                   ["GET", "/api/clientes/3"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        self.assertEqual(py, js_passos(passos))
        self.assertEqual(py[-2]["proximo_passo"], "Mandar tabela depois ligar")


if __name__ == "__main__":
    unittest.main()
