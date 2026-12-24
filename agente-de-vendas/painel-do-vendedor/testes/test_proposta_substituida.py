"""Usuária de teste (24/12, notas 2 e 3): o Bistrô tinha uma proposta em aberto (R$ 3.120,00, de 24/11). Reaberta pelo Funil e mandada
outra, a antiga sumia de Propostas sem aviso e a nova dizia "Reaberta". Agora a montagem e o envio dizem que a nova fica no
lugar da antiga, e a que acabou de sair diz "Enviada", na demonstração também."""
import shutil
import unittest

from testes.test_ficha_combinado import js_passos, py_passos
from testes.test_proposta_cobrar import PROPOSTA

ANTES = [["POST", "/api/negocios/3/etapa", {"etapa": "Ativo"}], ["POST", "/api/negocios/3/etapa", {"etapa": "Proposta enviada"}],
         ["GET", "/api/clientes/3/proposta"], ["POST", "/api/clientes/3/proposta/rascunho", PROPOSTA],
         ["POST", "/api/clientes/3/proposta/email", {}]]


def caminho(rodar):
    cv = rodar(ANTES)[-1]["conversa_id"]
    return rodar(ANTES + [["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["GET", "/api/propostas"]])


class TestPropostaSubstituida(unittest.TestCase):
    def test_montagem_e_envio_dizem_qual_sai_do_lugar(self):
        r = caminho(py_passos)
        self.assertEqual(r[2]["substitui"], "Embalagens para delivery, de R$ 3.120,00")
        self.assertEqual(r[5]["mensagem"], "E-mail enviado (simulação). A proposta nova ficou no lugar da que estava em aberto: Embalagens para delivery, de R$ 3.120,00")
        do3 = [x["situacao"] for x in r[6]["esperando"] + r[6]["respondeu"] if x["contato_id"] == 3]
        self.assertEqual(len(do3), 1)
        self.assertTrue(do3[0].startswith("Enviada hoje"), do3)

    def test_sem_proposta_em_aberto_nao_diz_nada(self):
        r = py_passos([["GET", "/api/clientes/12/proposta"]])
        self.assertEqual(r[0]["substitui"], "")

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_igual_na_demonstracao(self):
        py, js = caminho(py_passos), caminho(js_passos)
        self.assertEqual(js[2]["substitui"], py[2]["substitui"])
        self.assertEqual(js[5]["mensagem"], py[5]["mensagem"])
        self.assertEqual([x["situacao"] for x in js[6]["esperando"] if x["contato_id"] == 3],
                         [x["situacao"] for x in py[6]["esperando"] if x["contato_id"] == 3])


if __name__ == "__main__":
    unittest.main()


class TestRetornoCumpridoNoAviso(unittest.TestCase):
    """Usuária de teste (24/12, nota 3): o Respondeu da Casa Pimenta tirava o retorno calado; o aviso diz qual saiu."""
    PASSOS = [["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu: Casa Pimenta"}]]

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_igual_na_demonstracao(self):
        py, js = py_passos(self.PASSOS)[0]["mensagem"], js_passos(self.PASSOS)[0]["mensagem"]
        self.assertIn("Retorno de 01/12 cumprido: Chamar no começo de dezembro como ela pediu.", py)
        self.assertEqual(js, py)


class TestPassoDaAntiga(unittest.TestCase):
    """Usuária de teste (24/12): depois da proposta nova, a ficha do Bistrô seguia com "Cobrar resposta da proposta de delivery"."""
    def test_passo_da_antiga_vira_acompanhar_a_nova(self):
        r = caminho(py_passos)
        f = py_passos(ANTES + [["POST", "/api/caixa/%d/enviar" % r[4]["conversa_id"], {"corpo": "Segue a proposta."}], ["GET", "/api/clientes/3"]])[-1]
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), ("Acompanhar a proposta de 07/12", "2026-12-14"))
        if shutil.which("node"):
            j = js_passos(ANTES + [["POST", "/api/caixa/%d/enviar" % r[4]["conversa_id"], {"corpo": "Segue a proposta."}], ["GET", "/api/clientes/3"]])[-1]
            self.assertEqual((j["proximo_passo"], j["proximo_data"]), (f["proximo_passo"], f["proximo_data"]))

    def test_passo_com_outra_coisa_fica(self):
        """Revisor (24/12): só o passo de cobrar ou acompanhar a proposta sai; o que ela marcou com outra coisa fica, com a data."""
        for passo in ("Visitar dia 20 e fechar a proposta", "Ligar sexta para falar da proposta", "Preparar proposta de Natal em janeiro"):
            ida = [["POST", "/api/clientes/3/proximo", {"proximo_passo": passo, "proximo_data": "2026-12-20"}]] + ANTES
            cv = py_passos(ida)[-1]["conversa_id"]
            ida += [["POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."}], ["GET", "/api/clientes/3"]]
            f = py_passos(ida)[-1]
            self.assertEqual((f["proximo_passo"], f["proximo_data"]), (passo, "2026-12-20"))
            if shutil.which("node"):
                j = js_passos(ida)[-1]
                self.assertEqual((j["proximo_passo"], j["proximo_data"]), (passo, "2026-12-20"))
