"""Tarefa 19, etapa 4 (decisão da sessão de 22/12, 10h, com o revisor): o e-mail segue inteiro para o cliente e fica
inteiro no Gmail dela; a cópia que o painel guarda (a mensagem na Caixa e o registro na ficha) perde a parte pessoal.
Vale para o e-mail que chega, para a resposta e para o e-mail novo. Servidor e demonstração iguais."""
import json
import os
import tempfile
import unittest

from testes import apoio
from testes.test_ficha_combinado import js_passos, py_passos

MARCA = "[trecho pessoal descartado]"
AVISO = "Na ficha, a cópia guardada ficou sem a parte pessoal: o painel não guarda dado sensível"
CHEGOU = {"thread_id": "g-teste-pessoal", "assunto": "Pedido de Natal", "categoria": "principal", "mensagens": [
    {"id": "g-teste-pessoal-1", "de": "joana@casapimenta.example", "nome": "Joana Pimentel", "para": "bia@serraclara.example",
     "quando": "2026-12-06T18:00", "corpo": "Oi, Bia. Estou fazendo quimioterapia e demoro a responder. Pode mandar 40 caixas médias?"}]}


def ficticios_com_email_pessoal():
    with open(os.path.join(apoio.RAIZ, "dados", "ficticios.json"), encoding="utf-8") as f:
        d = json.load(f)
    d["gmail"]["conversas"].append(CHEGOU)
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(d, f, ensure_ascii=False)
    f.close()
    return f.name


def caixa_da_joana(caixa):
    return next(c["id"] for g in caixa["grupos"] for c in g["conversas"] if c["assunto"] == "Pedido de Natal")


class TestEmailSemPessoal(unittest.TestCase):
    def test_resposta_e_email_novo_guardam_a_copia_sem_a_parte_pessoal(self):
        texto = "Oi, Joana! Melhoras da quimioterapia. Segue a tabela nova de caixas."
        passos = [["POST", "/api/clientes/4/email", {"assunto": "Tabela nova", "corpo": texto}],
                  ["POST", "/api/caixa/1/enviar", {"corpo": "Caio, desejo melhoras na cirurgia. Dá sim para começar com metade."}],
                  ["GET", "/api/caixa/1"], ["GET", "/api/clientes/4"], ["GET", "/api/clientes/3"],
                  ["POST", "/api/clientes/4/email", {"assunto": "Tabela nova", "corpo": texto}],
                  ["POST", "/api/clientes/5/email", {"assunto": "Tabela", "corpo": "Segue a tabela."}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertIn(AVISO, r[0]["mensagem"])
                self.assertIn(AVISO, r[1]["mensagem"])
                corpos = [m["corpo"] for m in r[2]["mensagens"]]
                self.assertFalse([c for c in corpos if "cirurgia" in c])
                self.assertIn(MARCA + ". Dá sim para começar com metade.", corpos)
                for ficha in (r[3], r[4]):
                    guardados = [a.get("corpo") or "" for a in ficha["linha"]]
                    self.assertFalse([c for c in guardados if "quimio" in c or "cirurgia" in c])
                self.assertTrue([a for a in r[3]["linha"] if "Segue a tabela nova de caixas." in (a.get("corpo") or "")])
                # o mesmo texto de novo, no mesmo dia e assunto, continua barrado (a comparação é com a cópia guardada)
                self.assertIn("já foi enviado hoje", r[5].get("erro", ""))
                self.assertNotIn("parte pessoal", r[6]["mensagem"])

    def test_resposta_sai_inteira_para_o_cliente(self):
        p = apoio.painel()
        apoio.chamar(p, "POST", "/api/caixa/1/enviar", {"corpo": "Caio, desejo melhoras na cirurgia. Dá sim para começar com metade."})
        enviada = [m for c in p.con["email"]._conversas.values() for m in c["mensagens"] if m["id"] in p.con["email"].enviados]
        self.assertEqual(enviada[-1]["corpo"], "Caio, desejo melhoras na cirurgia. Dá sim para começar com metade.")

    def test_email_que_chega_e_guardado_sem_a_parte_pessoal(self):
        caminho = ficticios_com_email_pessoal()
        try:
            p = apoio.painel(apoio.config(dados_ficticios=caminho))
            caixa = apoio.chamar(p, "GET", "/api/caixa")[1]
            py = apoio.chamar(p, "GET", "/api/caixa/%d" % caixa_da_joana(caixa))[1]
            guardado = [m["corpo"] for m in p.reg.todos("mensagens", "externo_id=?", ("g-teste-pessoal-1",))]
            os.environ["DADOS_FICTICIOS"] = caminho
            try:
                js = js_passos([["GET", "/api/caixa"]])[0]
                js = js_passos([["GET", "/api/caixa/%d" % caixa_da_joana(js)]])[0]
            finally:
                del os.environ["DADOS_FICTICIOS"]
        finally:
            os.unlink(caminho)
        esperado = "Oi, Bia. " + MARCA + ". Pode mandar 40 caixas médias?"
        self.assertEqual(guardado, [esperado])
        for nome, r in (("servidor", py), ("demonstração", js)):
            with self.subTest(nome):
                self.assertEqual([m["corpo"] for m in r["mensagens"]], [esperado])
        self.assertNotIn("quimio", json.dumps(caixa, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
