"""Usuária de teste (15/12, um dia inteiro no celular):
1. "Registrei a ligação e a cliente continuou atrasada": contato com Respondeu cumpre o retorno que já tinha vencido.
2. "Com o próximo passo novo, a ligação some do meu dia": quem estava na lista de hoje e teve contato continua nela, feito.
Servidor e demonstração iguais. Só dados fictícios."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos, py_passos

PIMENTA = 4  # Casa Pimenta: retorno de 01/12, o próximo passo vem da base que simula o CRM


def reg(**k):
    return dict({"tipo": "ligacao", "resultado": "respondeu", "texto": "Quer a tabela.", "proximo_passo": "", "proximo_data": ""}, **k)


def na_lista(plano, cid=PIMENTA):
    return [(b["id"], i["estado"]) for b in plano["blocos"] for i in b["itens"] if i["id"] == "c-%d" % cid]


class TestContatoCumpreRetorno(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.antes = self.ficha()
        self.assertTrue(self.antes["atrasado"])

    def ficha(self, cid=PIMENTA):
        return chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]

    def registrar(self, cid=PIMENTA, **k):
        st, r = chamar(self.p, "POST", "/api/clientes/%d/registrar" % cid, reg(**k))
        self.assertEqual(st, 200, r)
        return r["mensagem"]

    def lista(self):
        return na_lista(chamar(self.p, "GET", "/api/hoje")[1])

    def test_respondeu_cumpre_o_retorno_vencido(self):
        self.assertEqual(self.registrar(), "Contato registrado. Retorno de 01/12 feito, sem próximo passo marcado")
        f = self.ficha()
        self.assertEqual((f["atrasado"], f["proximo_passo"], f["proximo_data"]), (False, "", ""))
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_passo_velho_repetido_tambem_cumpre(self):
        self.registrar(proximo_passo=self.antes["proximo_passo"], proximo_data=self.antes["proximo_data"])
        self.assertFalse(self.ficha()["atrasado"])

    def test_passo_novo_fica_e_o_dia_conta(self):
        self.assertEqual(self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10"), "Contato registrado")
        f = self.ficha()
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), ("Mandar o preço", "2026-12-10"))
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_passo_novo_sem_data(self):
        self.assertEqual(self.registrar(proximo_passo="Mandar o preço"), "Contato registrado. Retorno de 01/12 feito")
        self.assertEqual((self.ficha()["proximo_passo"], self.ficha()["proximo_data"]), ("Mandar o preço", ""))

    def test_sem_resposta_e_so_anotar_nao_cumprem(self):
        self.assertEqual(self.registrar(resultado="sem_resposta"), "Contato registrado. O retorno de 01/12 continua")
        self.registrar(resultado="")
        self.registrar(tipo="anotacao")
        self.assertTrue(self.ficha()["atrasado"])

    def test_remarcar_sem_contato_nao_conta_como_feito(self):
        chamar(self.p, "POST", "/api/clientes/%d/proximo" % PIMENTA, {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"})
        self.assertEqual(self.lista(), [])

    def test_mudar_o_passo_depois_da_ligacao(self):
        self.registrar()
        chamar(self.p, "POST", "/api/clientes/%d/proximo" % PIMENTA, {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"})
        self.assertEqual(self.lista(), [("b-atrasados", "feito")])

    def test_desfazer_volta_tudo(self):
        self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10")
        chamar(self.p, "POST", "/api/desfazer", {})
        f = self.ficha()
        self.assertEqual((f["atrasado"], f["proximo_passo"]), (True, self.antes["proximo_passo"]))
        self.assertEqual(self.lista(), [("b-atrasados", "pendente")])

    def test_amanha_nao_volta(self):
        self.registrar(proximo_passo="Mandar o preço", proximo_data="2026-12-10")
        self.p.desloc_dias = 1
        self.assertEqual(self.lista(), [])

    def test_cliente_parado_com_whatsapp_conta(self):
        parado = [i["acao"]["contato_id"] for b in chamar(self.p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-parados-1" for i in b["itens"]][0]
        chamar(self.p, "POST", "/api/clientes/%d/whatsapp" % parado, {"texto": "Oi, tudo bem?"})
        self.assertEqual(na_lista(chamar(self.p, "GET", "/api/hoje")[1], parado), [("b-parados-1", "feito")])

    def test_passo_futuro_nao_muda(self):
        futuro = [c for c in chamar(self.p, "GET", "/api/clientes")[1]["clientes"] if c["proximo_data"] > "2026-12-07" and not c["encerrado"]][0]
        self.registrar(futuro["id"], proximo_passo=futuro["proximo_passo"], proximo_data=futuro["proximo_data"])
        self.assertEqual(self.ficha(futuro["id"])["proximo_data"], futuro["proximo_data"])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidade(unittest.TestCase):
    def test_mesmo_resultado(self):
        olha = [["GET", "/api/clientes/%d" % PIMENTA], ["GET", "/api/hoje"], ["GET", "/api/clientes"]]
        rota = "/api/clientes/%d/registrar" % PIMENTA
        for corpo in (reg(), reg(proximo_passo="Mandar o preço", proximo_data="2026-12-10"), reg(proximo_passo="Mandar o preço"), reg(resultado="sem_resposta")):
            passos = [["POST", rota, corpo]] + olha + [["POST", "/api/desfazer", {}]] + olha
            py, js = py_passos(passos), js_passos(passos)
            for i, (a, b) in enumerate(zip(py, js)):
                self.assertEqual(a, b, "%s, pedido %d" % (corpo, i))


if __name__ == "__main__":
    unittest.main()
