"""Tarefa 10, etapa 8 (sessão das 04h de 12/12): o tempo de espera é só da vendedora (proposta de 08/12, item 4:
"número só para a vendedora"). Sem a sessão dela, nenhuma tela que mostra a espera responde; e o que sai do painel
para o cliente (mensagem pronta de WhatsApp, rascunho de e-mail) nunca leva o tempo de espera nem o horário dela."""
import json
import unittest

from testes import apoio
from testes.apoio import chamar

JORNADA = {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}}
MARCAS = ("Espera há", "esperando há", "do seu horário")


class TestSemSessaoNaoVe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = apoio.servidor()

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def test_telas_com_espera_pedem_a_sessao(self):
        for caminho in ("/api/caixa", "/api/hoje", "/api/inicio", "/api/clientes/5", "/api/bem-estar", "/api/contadores"):
            self.assertEqual(apoio.http(self.s, "GET", caminho).status, 401, caminho)


class TestNadaVaiParaOCliente(unittest.TestCase):
    def test_mensagem_pronta_e_rascunho_sem_espera(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/bem-estar", {"jornada": JORNADA})
        chamar(p, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        caixa = chamar(p, "GET", "/api/caixa")[1]
        self.assertTrue([c for g in caixa["grupos"] for c in g["conversas"] if c.get("espera_horario") is not None])
        saidas = [chamar(p, "GET", "/api/clientes/%d/whatsapp" % cid)[1] for cid in (5, 1, 16)]
        for g in caixa["grupos"]:
            for c in g["conversas"]:
                conv = chamar(p, "GET", "/api/caixa/%d" % c["id"])[1]
                saidas.append({k: v for k, v in conv.items() if k in ("sugestao", "rascunho_texto")})
        texto = json.dumps(saidas, ensure_ascii=False)
        for marca in MARCAS:
            self.assertNotIn(marca, texto)


if __name__ == "__main__":
    unittest.main()
