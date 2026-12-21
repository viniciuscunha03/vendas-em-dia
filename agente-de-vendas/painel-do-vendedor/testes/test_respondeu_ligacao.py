"""Sobra da usuária de teste (21/12, sessão das 10h): ela copiou o número da Casa Pimenta, ligou do celular e tocou em Respondeu
no cartão Agora de Tarefas. A linha do tempo dizia Anotação. Agora a tela manda canal "ligacao" quando ela tocou em Ligar ou
copiou o número desse cliente, e o registro vira Ligação. Voltar à lista tira a ligação. Igual na demonstração."""
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_paridade import normal


def do_dia(f):
    return [(a["tipo"], a["titulo"]) for a in f["linha"] if (a.get("corpo") or "").startswith("Marcado em Tarefas")]


class TestRespondeuComoLigacao(unittest.TestCase):
    def test_canal_ligacao_registra_ligacao(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu", "canal": "ligacao"})
        self.assertEqual(do_dia(chamar(p, "GET", "/api/clientes/4")[1]), [("ligacao", "Respondeu")])

    def test_sem_canal_segue_anotacao(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta"})
        self.assertEqual(do_dia(chamar(p, "GET", "/api/clientes/4")[1]), [("anotacao", "Sem resposta")])

    def test_voltar_a_lista_tira_a_ligacao(self):
        p = apoio.painel()
        antes = len(chamar(p, "GET", "/api/clientes/4")[1]["linha"])
        chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu", "canal": "ligacao"})
        chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"})
        self.assertEqual(len(chamar(p, "GET", "/api/clientes/4")[1]["linha"]), antes)

    def test_canal_desconhecido_recusa(self):
        p = apoio.painel()
        st, r = chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu", "canal": "fax"})
        self.assertEqual(st, 400)
        self.assertEqual(do_dia(chamar(p, "GET", "/api/clientes/4")[1]), [])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        passos = [["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu", "canal": "ligacao"}], ["GET", "/api/clientes/4"],
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}, "rotulo": "Voltou"}], ["GET", "/api/clientes/4"],
                  ["POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu", "canal": "fax"}]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        js = js_passos(passos)
        self.assertEqual(do_dia(js[1]), [("ligacao", "Respondeu")])
        for a, b in zip(py, js):
            self.assertEqual(normal(a), normal(b))


if __name__ == "__main__":
    unittest.main()
