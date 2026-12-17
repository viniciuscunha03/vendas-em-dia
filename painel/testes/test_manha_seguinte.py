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

    def test_passo_feito_pergunta_o_combinado(self):
        self.assertEqual(self.pedir(["POST", "/api/clientes/1/proximo", {"feito": True}])["cumprir"]["texto"], "Verificar a entrega atrasada e dar retorno")
        self.assertNotIn("cumprir", self.pedir(["POST", "/api/clientes/4/proximo", {"feito": True}]))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [ENVIAR, HOJE, RESOLVE, HOJE, ["POST", "/api/caixa/1/enviar", {"corpo": "Oi, vai sim."}], ["POST", "/api/pos/6/concluir", {}], HOJE,
                  ["POST", "/api/hoje", {"estados": {"p-15": "feito"}, "rotulo": "Resolvido"}], ["POST", "/api/combinados/1", {"cumprido": True}], HOJE, ["POST", "/api/clientes/1/proximo", {"feito": True}],
                  registrar(PIMENTA, "respondeu", proximo_passo="Mandar o catálogo"), HOJE, AMANHA, HOJE, ["GET", "/api/numeros"]]
        for x, py, js in zip(passos, [self.pedir(x) for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
