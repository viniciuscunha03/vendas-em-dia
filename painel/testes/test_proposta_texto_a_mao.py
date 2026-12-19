"""Sobra de 18/12 (idade 2): a vendedora muda à mão o texto da proposta na Caixa e depois leva a proposta de novo; o
texto novo entra, mas o dela não some: fica guardado para ela ver e copiar. Servidor e demonstração dão o mesmo
resultado."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_cobrar import PROPOSTA

MAO = "Oi, Rita! Como combinamos por telefone, segue a proposta.\n\nAbraço."


def levar(p, qtd):
    chamar(p, "POST", "/api/clientes/7/proposta/rascunho", dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": qtd}]))
    return chamar(p, "POST", "/api/clientes/7/proposta/email", {})[1]["conversa_id"]


class TestTextoAMao(unittest.TestCase):
    def test_texto_mudado_a_mao_fica_guardado_ao_levar_de_novo(self):
        p = apoio.painel()
        cv = levar(p, 100)
        self.assertEqual(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_anterior"], "")
        st, r = chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": MAO})
        self.assertEqual(st, 200)
        self.assertEqual(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_texto"], MAO)  # sair da Caixa não perde
        self.assertEqual(levar(p, 90), cv)
        c = chamar(p, "GET", "/api/caixa/%d" % cv)[1]
        self.assertNotEqual(c["rascunho_texto"], MAO)  # o texto da proposta nova entra
        self.assertEqual(c["rascunho_anterior"], MAO)  # e o dela fica guardado
        self.assertEqual(levar(p, 80), cv)  # levar de novo sem mexer não apaga o guardado
        self.assertEqual(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_anterior"], MAO)

    def test_sem_mudanca_a_mao_nada_fica_guardado(self):
        p = apoio.painel()
        cv = levar(p, 100)
        self.assertEqual(levar(p, 90), cv)
        self.assertEqual(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_anterior"], "")

    def test_so_o_rascunho_da_proposta_e_guardado_e_com_as_regras_de_sempre(self):
        p = apoio.painel()
        self.assertEqual(chamar(p, "POST", "/api/caixa/2/rascunho", {"corpo": "Oi"})[0], 400)  # e-mail comum: não
        cv = levar(p, 100)
        self.assertEqual(chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": ""})[0], 400)
        self.assertEqual(chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": "x" * 5001})[0], 400)
        self.assertEqual(chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": "CPF 123.456.789-09"})[0], 400)
        self.assertEqual(chamar(p, "POST", "/api/caixa/999/rascunho", {"corpo": "Oi"})[0], 404)
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv, {"corpo": "Segue a proposta."})
        self.assertEqual(chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": "Oi"})[0], 400)  # já saiu

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_demonstracao_igual(self):
        r1 = dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 100}])
        r2 = dict(PROPOSTA, itens=[{"codigo": "SC-03", "quantidade": 90}])
        passos = [["POST", "/api/clientes/7/proposta/rascunho", r1], ["POST", "/api/clientes/7/proposta/email", {}],
                  ["POST", "/api/caixa/13/rascunho", {"corpo": MAO}], ["GET", "/api/caixa/13"], ["POST", "/api/caixa/2/rascunho", {"corpo": "Oi"}],
                  ["POST", "/api/clientes/7/proposta/rascunho", r2], ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"]]
        p = apoio.painel()
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
