"""Tarefa 7, reunião certa: a revisão confere se a análise é da conversa colada (data, falantes e trechos).

Se não bater, "Confirmar tudo" fica desligado (na tela e no servidor); confirmar campo por campo continua possível.
A demonstração avisa quando a análise é de exemplo. Python e JavaScript devolvem o mesmo. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal

# conversa de outra reunião, colada na reunião da Marta (07/12): sem hora, nada da análise de exemplo aparece nela
OUTRA = "Bia: Bom dia, Marta! Posso gravar?\nMarta Lins: Pode gravar.\nBia: Então mando o orçamento das caixas amanhã.\n"
# conversa com data no cabeçalho diferente da data da reunião
DATA_ERRADA = ("Reunião Empório Aurora, 05/12/2026\n[00:00:02] Bia: Bom dia, Marta! Posso gravar?\n"
               "[00:00:06] Marta Lins: Pode gravar.\n")
# falas com hora que cobrem os trechos da análise, mas quem fala é outro cliente
OUTRO_CLIENTE = "".join("[00:%02d:00] %s: Fala de teste número %d.\n" % (m, "Bia" if m % 2 else "Sérgio Alves", m) for m in range(0, 12))

TODOS = {"resumo": "Resumo.", "quer": "Tabela.", "objecoes": "Mínimo alto.", "combinados": [], "etapa": "Proposta enviada",
         "tarefa": {"titulo": "Ligar", "data": "2026-12-14"}, "email": {"assunto": "Tabela", "corpo": "Oi, Marta."}}


def colar(p, texto, eid=1):
    st, r = chamar(p, "POST", "/api/reunioes/%d/transcricao" % eid, {"origem": "colado", "texto": texto, "consentimento": True})
    assert st == 200, r
    st, r = chamar(p, "POST", "/api/reunioes/%d/analisar" % eid)
    assert st == 200, r
    return chamar(p, "GET", "/api/pos/%d" % eid)[1]


class TestConferencia(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_conversa_certa_bate_e_mostra_trechos(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
        self.assertEqual(st, 200, r)
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        k = chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"]
        self.assertTrue(k["bate"], k)
        self.assertEqual(k["motivos"], [])
        self.assertEqual(k["data_reuniao"], "Seg, 7 dez")
        self.assertEqual(k["falantes"], ["Bia", "Marta Lins"])
        self.assertEqual(k["achados"], k["itens"])
        self.assertEqual(len(k["trechos"]), 3)
        self.assertTrue(all(t["trecho"] and t["fala"].startswith("f") for t in k["trechos"]))

    def test_analise_de_exemplo_e_avisada(self):
        k = colar(self.p, OUTRA)["conferencia"]
        self.assertTrue(k["exemplo"])

    def test_outra_conversa_nao_bate(self):
        k = colar(self.p, OUTRA)["conferencia"]
        self.assertFalse(k["bate"])
        self.assertIn("Nenhum item da análise aparece na conversa colada.", k["motivos"])
        self.assertEqual(k["achados"], 0)
        self.assertEqual(k["trechos"], [])

    def test_data_diferente_nao_bate(self):
        k = colar(self.p, DATA_ERRADA)["conferencia"]
        self.assertFalse(k["bate"])
        self.assertEqual(k["data_conversa"], "05/12/2026")
        self.assertIn("A conversa colada é de 05/12/2026 e a reunião é de 07/12/2026.", k["motivos"])

    def test_cliente_que_nao_fala_nao_bate(self):
        k = colar(self.p, OUTRO_CLIENTE)["conferencia"]
        self.assertFalse(k["bate"])
        self.assertIn("Marta, cliente desta reunião, não fala na conversa colada.", k["motivos"])

    def test_confirmar_tudo_bloqueado_mas_campo_a_campo_pode(self):
        colar(self.p, OUTRA)
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": TODOS, "quais": list(TODOS), "encerrar": True})
        self.assertEqual(st, 400, r)
        self.assertIn("não bate", r["erro"])
        self.assertEqual(chamar(self.p, "GET", "/api/reunioes/1")[1]["estado"], "sugestao", "nada pode ter sido gravado")
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": {"resumo": "Conferido à mão."}, "quais": ["resumo"]})
        self.assertEqual(st, 200, r)

    def test_sem_transcricao_nao_confere(self):
        self.assertIsNone(chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"])


ROTEIRO = [
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": OUTRA, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/pos/1/confirmar", {"campos": TODOS, "quais": list(TODOS), "encerrar": True}],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": DATA_ERRADA, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": OUTRO_CLIENTE, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
]


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeConferencia(unittest.TestCase):
    def test_demo_confere_igual_ao_servidor(self):
        p = apoio.painel()
        py = []
        for passo in ROTEIRO:
            st, obj = chamar(p, passo[0], passo[1], passo[2] if len(passo) > 2 else None)
            py.append({"status": st, "dados": obj})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in ROTEIRO], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(len(js), len(py))
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s %s" % (i, ROTEIRO[i][0], ROTEIRO[i][1]))
        self.assertFalse(py[2]["dados"]["conferencia"]["bate"])
        self.assertEqual(py[3]["status"], 400)
        self.assertTrue(py[-1]["dados"]["conferencia"]["bate"])


if __name__ == "__main__":
    unittest.main()
