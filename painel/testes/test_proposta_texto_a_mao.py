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

    def test_so_a_frase_dela_volta_num_toque(self):
        """Usuária de teste (19/12): ela caçava a frase no e-mail antigo inteiro. Volta só o que ela escreveu, e some da
        tela quando já está de volta no texto."""
        p = apoio.painel()
        cv = levar(p, 100)
        auto = chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_texto"]
        linhas = auto.split("\n")
        linhas[0] += " Como combinamos por telefone, qualquer coisa me chama."
        linhas.insert(-1, "Posso mandar amostra.")
        chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": "\n".join(linhas)})
        levar(p, 90)
        c = chamar(p, "GET", "/api/caixa/%d" % cv)[1]
        self.assertEqual(c["rascunho_mao"], "Como combinamos por telefone, qualquer coisa me chama.\nPosso mandar amostra.")
        chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": c["rascunho_texto"] + "\n" + c["rascunho_mao"]})
        c = chamar(p, "GET", "/api/caixa/%d" % cv)[1]
        self.assertEqual(c["rascunho_mao"], "")  # já está de volta
        # revisor (19/12): uma já de volta e a outra não; só a que falta é oferecida
        chamar(p, "POST", "/api/caixa/%d/rascunho" % cv, {"corpo": c["rascunho_texto"].replace("\nPosso mandar amostra.", "")})
        self.assertEqual(chamar(p, "GET", "/api/caixa/%d" % cv)[1]["rascunho_mao"], "Posso mandar amostra.")
        self.assertTrue(c["rascunho_anterior"])  # o texto antigo inteiro segue à mão

    def test_frases_a_mao(self):
        from servidor.proposta import frases_a_mao
        auto = "Oi, Rita! Tudo bem?\n\nTotal: R$ 540,00\nProposta válida até 30/12.\n\nBia, Serra Clara"
        self.assertEqual(frases_a_mao(auto, auto), "")
        self.assertEqual(frases_a_mao("Oi, Rita! Tudo bem? Tudo certo por aí?\n\nTotal: R$ 540,00", auto), "Tudo certo por aí?")
        self.assertEqual(frases_a_mao("Oi, Rita!\n\nTotal: R$ 540,00\nObrigada!", auto), "Obrigada!")  # apagar não é frase
        self.assertEqual(frases_a_mao("Total: R$ 500,00", auto), "")  # só número mudado não é frase
        # revisor (19/12): mudança no meio da linha não vira pedaço solto no e-mail; fica só no texto antigo inteiro
        self.assertEqual(frases_a_mao("Oi, Rita querida! Tudo bem?", auto), "")
        self.assertEqual(frases_a_mao("Total: R$ 540,00 no boleto, me avisa.", auto), "")  # pedaço solto não volta
        self.assertEqual(frases_a_mao("Proposta válida até 30/12. Depois disso, me chama.", auto), "Depois disso, me chama.")
        self.assertEqual(frases_a_mao("Proposta válida até 30/12. ou no Pix", auto), "")
        self.assertEqual(frases_a_mao("Atenção: Proposta válida até 30/12.", auto), "")
        self.assertEqual(frases_a_mao("Total: R$ 540,00 (pode ser 2x)", auto), "")
        self.assertEqual(frases_a_mao("Proposta válida até o fim do mês, me avisa.", auto), "")
        self.assertEqual(frases_a_mao("Bom dia! Oi, Rita! Tudo bem?", auto), "Bom dia!")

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
                  ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/caixa/13/rascunho", {"corpo": "Oi, Rita! Tudo bem? Que bom falar com você.\nTotal: errado\nAté já."}],
                  ["POST", "/api/clientes/7/proposta/rascunho", r1], ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/caixa/13/rascunho", {"corpo": "Oi, Rita querida! Tudo bem?\nBom dia! Segue a proposta da Serra Clara:\nFrete: até o fim do mês, me avisa.\nObrigada!"}],
                  ["POST", "/api/clientes/7/proposta/rascunho", r2], ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/caixa/13/rascunho", {"corpo": "Bom dia!\nOutro texto"}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/clientes/7/proposta/rascunho", r1], ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"],
                  ["POST", "/api/caixa/13/rascunho", {"corpo": "Frete: R$ 60,00, grátis se fechar hoje\nAtenção: Chegada: até 15/12/2026.\nOi, Rita! Tudo bem? Vamos fechar?\nPagamento: Boleto em 28 dias. Ou no Pix."}],
                  ["POST", "/api/clientes/7/proposta/rascunho", r2], ["POST", "/api/clientes/7/proposta/email", {}], ["GET", "/api/caixa/13"]]
        p = apoio.painel()
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
