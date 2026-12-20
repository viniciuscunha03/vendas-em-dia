"""Sobra de 19/12 (usuária de teste: "três perguntas sobre a mesma coisa"): com o problema aberto, a ficha pergunta uma vez
só e "Resolvi tudo" fecha o problema, o próximo passo e o combinado que ela viu, num passo só do Desfazer. O servidor
confere cada um de novo: o que mudou desde a pergunta não fecha nada."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

PASSO = "Dar retorno sobre a entrega atrasada do pedido 1011 e as 50 caixas que faltaram"


def ficha(p):
    return chamar(p, "GET", "/api/clientes/1")[1]


class TestResolverJunto(unittest.TestCase):
    def test_ficha_diz_o_combinado_que_fecha_junto(self):
        f = ficha(apoio.painel())
        self.assertEqual(f["problema_aberto"]["id"], 15)
        self.assertEqual(f["combinado_junto"], {"id": 1, "texto": "Verificar a entrega atrasada e dar retorno"})

    def test_sem_problema_nao_ha_combinado_junto(self):
        self.assertIsNone(chamar(apoio.painel(), "GET", "/api/clientes/12")[1]["combinado_junto"])

    def test_resolvi_tudo_fecha_os_tres_e_desfaz_de_uma_vez(self):
        p = apoio.painel()
        st, r = chamar(p, "POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": PASSO, "combinado_id": 1})
        self.assertEqual(st, 200, r)
        self.assertEqual(r["mensagem"], "Resolvido: o problema, o próximo passo e o combinado")
        self.assertNotIn("cumprir", r)
        f = ficha(p)
        self.assertIsNone(f["problema_aberto"])
        self.assertNotEqual(f["proximo_passo"], PASSO)
        self.assertFalse([k for k in f["combinados"]["nos"]["abertos"] if k["id"] == 1])
        chamar(p, "POST", "/api/desfazer", {})
        f = ficha(p)
        self.assertEqual(f["problema_aberto"]["id"], 15)
        self.assertEqual(f["proximo_passo"], PASSO)
        self.assertTrue([k for k in f["combinados"]["nos"]["abertos"] if k["id"] == 1])

    def test_lista_diz_a_sugestao_que_a_ficha_mostra(self):
        """Sobra de 20/12 (usuária de teste): depois do "Resolvi tudo", a lista dizia "Sem próximo passo" enquanto a ficha
        sugeria um passo. A linha da lista traz a mesma sugestão; continua não marcada (ela marca na ficha)."""
        passos = [["POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": PASSO, "combinado_id": 1}], ["GET", "/api/clientes"],
                  ["GET", "/api/clientes/1"]]
        p = apoio.painel()
        res = [chamar(p, *x)[1] for x in passos]
        linha = [c for c in res[1]["clientes"] if c["id"] == 1][0]
        self.assertEqual(linha["passo_sugerido"], res[2]["passo_seguinte"])
        self.assertEqual(linha["passo_sugerido"]["data_rotulo"], "11/12")
        self.assertEqual(linha["proximo_passo"], "")
        outros = [c for c in res[1]["clientes"] if c["id"] != 1 and c["proximo_passo"]]
        self.assertTrue(outros and all(c["passo_sugerido"] is None for c in outros))  # com passo marcado, não sugere
        if shutil.which("node"):
            self.assertEqual(res, js_passos(passos))

    def test_so_problema_e_combinado(self):
        p = apoio.painel()
        st, r = chamar(p, "POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": "", "combinado_id": 1})
        self.assertEqual((st, r["mensagem"]), (200, "Resolvido: o problema e o combinado"))
        self.assertEqual(ficha(p)["proximo_passo"], PASSO)

    def test_o_que_mudou_nao_fecha_nada(self):
        p = apoio.painel()
        for corpo in ({"problema_id": 99, "passo": PASSO, "combinado_id": 1}, {"problema_id": 15, "passo": "Outro passo", "combinado_id": 1},
                      {"problema_id": 15, "passo": PASSO, "combinado_id": 9999}):
            st, r = chamar(p, "POST", "/api/clientes/1/resolver-junto", corpo)
            self.assertEqual(st, 409, (corpo, r))
        f = ficha(p)
        self.assertEqual(f["problema_aberto"]["id"], 15)
        self.assertEqual(f["proximo_passo"], PASSO)

    def test_combinado_de_outro_cliente_recusado(self):
        p = apoio.painel()
        with p.reg.grupo("Combinado de outro cliente"):
            outro = p.reg.inserir("combinados", {"contato_id": 2, "quem": "Nós", "tipo": "tarefa", "texto": "Mandar a tabela", "data": "",
                                                 "cumprido": 0, "cumprido_em": "", "cobrado_em": "", "criado_em": "2026-12-01T10:00"})
        st, r = chamar(p, "POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": PASSO, "combinado_id": outro})
        self.assertEqual(st, 409, r)
        self.assertEqual(ficha(p)["problema_aberto"]["id"], 15)

    def test_so_o_combinado_da_pergunta(self):
        """Revisor (20/12): outro combinado aberto do cliente (do lado dele) não fecha por aqui."""
        p = apoio.painel()
        with p.reg.grupo("Combinado do cliente"):
            dele = p.reg.inserir("combinados", {"contato_id": 1, "quem": "Cliente", "tipo": "tarefa", "texto": "Mandar o comprovante", "data": "",
                                                "cumprido": 0, "cumprido_em": "", "cobrado_em": "", "criado_em": "2026-12-01T10:00"})
        st, r = chamar(p, "POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": PASSO, "combinado_id": dele})
        self.assertEqual(st, 409, r)
        self.assertEqual(ficha(p)["problema_aberto"]["id"], 15)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        passos = [["GET", "/api/clientes/1"], ["POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": "x", "combinado_id": 1}],
                  ["POST", "/api/clientes/1/resolver-junto", {"problema_id": 15, "passo": PASSO, "combinado_id": 1}],
                  ["GET", "/api/clientes/1"], ["POST", "/api/desfazer", {}], ["GET", "/api/clientes/1"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        self.assertEqual(py, js_passos(passos))


if __name__ == "__main__":
    unittest.main()
