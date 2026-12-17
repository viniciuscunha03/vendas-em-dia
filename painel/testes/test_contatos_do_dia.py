"""Sobras de 14 a 16/12: Só anotar e mudar a etapa do funil não contam como contato no placar nem no último contato; o passo
sugerido e tirado à mão não volta; o dia diz quem ela contatou fora da lista e quem ficou sem próximo passo; o cliente
devolvido à lista mostra o passo novo. Demonstração igual."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

PIMENTA, SERRANO, RITA, AURORA = 4, 30, 7, 1


def registrar(cid, resultado, tipo="ligacao", **mais):
    return ["POST", "/api/clientes/%d/registrar" % cid, dict({"tipo": tipo, "resultado": resultado, "texto": ""}, **mais)]


def itens(hoje):
    return {i["id"]: i for b in hoje["blocos"] for i in b["itens"]}


class TestContatosDoDia(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def pedir(self, *passos):
        for x in passos:
            st, r = chamar(self.p, *x)
            self.assertEqual(st, 200, r)
        return r

    def retornos(self):
        n = next(x for x in self.pedir(["GET", "/api/numeros"])["numeros"] if x["nome"] == "Retornos em dia")
        return [x["contato_id"] for x in n["itens"] if x["em_dia"]]

    def test_so_anotar_nao_conta_como_retorno_em_dia(self):
        # a Rita tem o retorno para hoje: só anotar deixa esperando na ficha e fora do "em dia"
        for tipo, resultado in (("ligacao", ""), ("anotacao", "respondeu"), ("anotacao", "")):
            self.pedir(registrar(RITA, resultado, tipo))
            self.assertNotIn(RITA, self.retornos(), (tipo, resultado))
        self.pedir(registrar(RITA, "sem_resposta"))
        self.assertIn(RITA, self.retornos())

    def outros(self):
        return [(x["id"], x["como"]) for x in self.pedir(["GET", "/api/hoje"])["contatos"]["outros"]]

    def test_so_anotar_nao_e_contato_em_lugar_nenhum(self):
        """Revisor e usuária de teste (17/12): "escrevi um aniversário e a ficha disse que falei com ela"."""
        antes, n = self.pedir(["GET", "/api/clientes/4"]), self.pedir(["GET", "/api/numeros"])
        r = self.pedir(registrar(PIMENTA, "", "whatsapp", texto="A filha faz aniversário em janeiro"))
        self.assertEqual(r["mensagem"], "Anotado na ficha. O retorno de 01/12 continua")
        f = self.pedir(["GET", "/api/clientes/4"])
        self.assertEqual((f["ultimo_contato"], f["proximo_passo"], f["atrasado"]), (antes["ultimo_contato"], antes["proximo_passo"], True))
        self.assertEqual((f["linha"][0]["tipo"], f["linha"][0]["titulo"]), ("anotacao", "Anotação"))
        self.assertEqual(itens(self.pedir(["GET", "/api/hoje"]))["c-4"]["estado"], "pendente")
        self.assertEqual(self.pedir(["GET", "/api/numeros"])["numeros"], n["numeros"])

    def test_passo_novo_sem_data_nao_apaga_o_retorno_vencido(self):
        self.pedir(registrar(PIMENTA, "sem_resposta", proximo_passo="Tentar à tarde"))
        f = self.pedir(["GET", "/api/clientes/4"])
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), ("Tentar à tarde", "2026-12-01"))

    def test_quem_esta_na_lista_nao_conta_de_novo(self):
        self.pedir(registrar(PIMENTA, "respondeu"))
        for estado in ("pendente", "amanha"):
            self.pedir(["POST", "/api/hoje", {"estados": {"c-4": estado}}])
            self.assertEqual(self.outros(), [], estado)

    def test_contato_nao_some_por_outra_coisa_feita(self):
        # a Bela Casa tem uma tarefa atrasada (t-13); a reunião da Aurora, hoje cedo, já passou
        self.pedir(["POST", "/api/tarefas/13", {"feito": True}], registrar(2, "sem_resposta"),
                   ["POST", "/api/clientes/1/proximo", {"proximo_passo": "", "proximo_data": ""}], registrar(AURORA, "respondeu"))
        self.assertEqual(self.outros(), [(1, "contato"), (2, "tentou")])

    def test_quem_respondeu_no_dia_nao_vira_tentativa(self):
        self.pedir(registrar(PIMENTA, "respondeu"), registrar(PIMENTA, "sem_resposta"), registrar(8, "respondeu"), registrar(8, "sem_resposta"))
        self.assertEqual(itens(self.pedir(["GET", "/api/hoje"]))["c-4"]["como"], "retorno")
        self.assertEqual(self.outros(), [(8, "contato")])

    def test_problema_resolvido_nao_e_contato(self):
        self.pedir(["POST", "/api/clientes/12/problema", {"texto": "Caixa amassada."}])
        aid = self.pedir(["GET", "/api/clientes/12"])["problema_aberto"]["id"]
        self.pedir(["POST", "/api/problemas/%d" % aid, {"resolvido": True}])
        c = self.pedir(["GET", "/api/hoje"])["contatos"]
        self.assertEqual((c["outros"], c["sem_passo"]), ([], []))

    def test_mudar_a_etapa_do_funil_nao_e_contato(self):
        neg = self.p.negocio_aberto(AURORA)
        antes = self.pedir(["GET", "/api/clientes/1"])["ultimo_contato"]
        self.pedir(["POST", "/api/negocios/%d/etapa" % neg["id"], {"etapa": "Parado"}])
        self.assertEqual(self.p.ultimo_contato(AURORA)[:10], "2026-11-26")
        self.assertEqual(self.pedir(["GET", "/api/clientes/1"])["ultimo_contato"], antes)

    def test_passo_sugerido_e_tirado_nao_volta_no_dia_seguinte(self):
        self.pedir(registrar(AURORA, "respondeu"))
        s = self.pedir(["GET", "/api/clientes/1"])["passo_seguinte"]
        self.assertTrue(s)
        self.pedir(["POST", "/api/clientes/1/proximo", {"proximo_passo": s["passo"], "proximo_data": s["data"]}],
                   ["POST", "/api/clientes/1/proximo", {"proximo_passo": "", "proximo_data": ""}])
        self.assertIsNone(self.pedir(["GET", "/api/clientes/1"])["passo_seguinte"])
        self.p.desloc_dias = 1
        self.assertIsNone(self.pedir(["GET", "/api/clientes/1"])["passo_seguinte"])

    def test_o_dia_conta_quem_ela_contatou_fora_da_lista(self):
        c = self.pedir(["GET", "/api/hoje"])["contatos"]
        self.assertEqual((c["outros"], c["sem_passo"]), ([], []))
        self.pedir(registrar(8, "respondeu"), registrar(9, "sem_resposta"), registrar(10, ""), registrar(PIMENTA, "respondeu"))
        r = self.pedir(["GET", "/api/hoje"])
        # a Casa Pimenta estava na lista; só anotar (10) não é contato
        self.assertEqual(r["contatos"]["outros"], [{"id": 8, "nome": "Padaria Trigal", "como": "contato"},
                                                 {"id": 9, "nome": "Café da Estação", "como": "tentou"}])
        self.assertEqual(itens(r)["c-4"]["estado"], "feito")

    def test_o_dia_diz_quem_ficou_sem_proximo_passo(self):
        self.pedir(registrar(PIMENTA, "respondeu"), registrar(AURORA, "respondeu"), registrar(RITA, "respondeu", proximo_passo="Ligar", proximo_data="2026-12-10"))
        sem = self.pedir(["GET", "/api/hoje"])["contatos"]["sem_passo"]
        self.assertEqual([x["id"] for x in sem], [PIMENTA])  # a Aurora tem tarefa com data; a Rita tem próximo passo
        self.pedir(["POST", "/api/clientes/4/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"}])
        self.assertEqual(self.pedir(["GET", "/api/hoje"])["contatos"]["sem_passo"], [])

    def test_quem_pediu_para_nao_ser_chamado_nao_aparece_sem_passo(self):
        self.pedir(registrar(20, "respondeu"))
        self.assertEqual(self.pedir(["GET", "/api/hoje"])["contatos"]["sem_passo"], [])

    def test_devolvido_a_lista_mostra_o_passo_novo(self):
        self.pedir(registrar(PIMENTA, "respondeu", proximo_passo="Mandar o catálogo", proximo_data="2026-12-10"),
                   ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}])
        it = itens(self.pedir(["GET", "/api/hoje"]))["c-4"]
        self.assertEqual((it["motivo"], it["estado"]), ("Próximo passo para 10/12: Mandar o catálogo", "pendente"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        neg = self.p.negocio_aberto(AURORA)["id"]
        passos = [registrar(RITA, ""), ["POST", "/api/tarefas/13", {"feito": True}], registrar(2, "sem_resposta"), registrar(8, "respondeu"), registrar(8, "sem_resposta"),
                  registrar(16, "sem_resposta", proximo_passo="Tentar à tarde"), ["GET", "/api/hoje"], ["GET", "/api/clientes/8/whatsapp"], registrar(8, "respondeu"), registrar(9, "sem_resposta"), registrar(AURORA, "respondeu"),
                  registrar(PIMENTA, "respondeu", proximo_passo="Mandar o catálogo", proximo_data="2026-12-10"), ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}],
                  ["GET", "/api/hoje"], ["POST", "/api/clientes/4/proximo", {"proximo_passo": "", "proximo_data": ""}], ["GET", "/api/hoje"],
                  ["POST", "/api/negocios/%d/etapa" % neg, {"etapa": "Parado"}], ["GET", "/api/clientes/1"], ["GET", "/api/numeros"],
                  ["POST", "/api/relogio", {"dias": 1}], ["GET", "/api/clientes/1"], ["GET", "/api/hoje"], ["GET", "/api/numeros"]]
        for x, py, js in zip(passos, [self.pedir(x) for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
