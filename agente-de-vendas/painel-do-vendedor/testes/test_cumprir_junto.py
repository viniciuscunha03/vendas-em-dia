"""Usuária de teste (15/12, ficha da Aurora): "tenho que dar baixa três vezes na mesma coisa". Resolvido o problema, ou registrada
a conversa, a ficha oferece cumprir o único combinado nosso que segue aberto. O painel pergunta, não fecha sozinho."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

MARTA = {"id": 1, "texto": "Verificar a entrega atrasada e dar retorno"}
FALEI = ["POST", "/api/clientes/1/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Falei."}]


class TestCumprirJunto(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def combinado(self, **k):
        with self.p.reg.grupo("teste"):
            self.p.reg.inserir("combinados", dict({"evento_id": None, "contato_id": 1, "negocio_id": None, "quem": "Nós", "tipo": "tarefa",
                                                   "texto": "Mandar a tabela", "data": "", "cumprido": 0, "criado_em": "2026-12-01T09:00"}, **k))

    def test_resolver_o_problema_oferece_e_um_toque_cumpre(self):
        r = chamar(self.p, "POST", "/api/problemas/15", {"resolvido": True})[1]
        # 21/12 (usuária de teste: "dar baixa três vezes"): leva junto o próximo passo vencido, para Cumpri os dois
        # e a tarefa sua da mesma entrega, que vence hoje (usuária de teste, 21/12: "ficou de fora da pergunta")
        self.assertEqual(r["cumprir"], dict(MARTA, passo_junto="Dar retorno sobre a entrega atrasada do pedido 1011 e as 50 caixas que faltaram",
                                            tarefa_junto={"id": 12, "texto": "Conferir prazo de entrega com o dono"}))
        self.assertFalse(self.p.reg.um("combinados", 1)["cumprido"])  # só com o sim dela
        self.assertEqual(chamar(self.p, "POST", "/api/combinados/1", {"cumprido": True})[0], 200)
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/1")[1]["combinados"]["nos"]["abertos"], [])
        self.assertNotIn("cumprir", chamar(self.p, "POST", "/api/problemas/15", {"resolvido": False})[1])

    def test_registrar_a_conversa_oferece(self):
        r = chamar(self.p, *FALEI)[1]
        self.assertEqual(r["cumprir"], MARTA)

    def test_sem_resposta_e_anotacao_nao_oferecem(self):
        for k in ({"resultado": "sem_resposta"}, {"tipo": "anotacao"}, {"resultado": ""}):
            r = chamar(self.p, "POST", FALEI[1], dict(FALEI[2], **k))[1]
            self.assertNotIn("cumprir", r, k)

    def test_dois_abertos_ou_prazo_la_na_frente_nao_oferecem(self):
        self.combinado()
        self.assertNotIn("cumprir", chamar(self.p, *FALEI)[1])
        self.p = apoio.painel()
        chamar(self.p, "POST", "/api/combinados/1", {"cumprido": True})
        self.combinado(data="2026-12-20")
        self.assertIsNone(chamar(self.p, "POST", "/api/problemas/15", {"resolvido": True})[1]["cumprir"])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        passos = [FALEI, ["POST", "/api/problemas/15", {"resolvido": True}], ["POST", "/api/combinados/1", {"cumprido": True}],
                  ["POST", "/api/problemas/15", {"resolvido": True}], FALEI]
        self.assertEqual([chamar(self.p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
