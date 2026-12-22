"""Revisor (22/12): o próximo passo e o nome da tarefa aparecem em Tarefas, na lista e na ficha. Com dado sensível, o painel
recusa e pede para tirar a parte pessoal (no texto longo do contato, ele tira e avisa). Servidor e demonstração iguais."""
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

ERRO = "Tire a parte pessoal do %s: o painel não guarda dado sensível."


class TestPassoSemPessoal(unittest.TestCase):
    def test_passo_e_tarefa_com_dado_sensivel_sao_recusados(self):
        pessoal = "Ligar depois da quimioterapia dela"
        passos = [["POST", "/api/clientes/4/proximo", {"proximo_passo": pessoal, "proximo_data": "2026-12-10"}],
                  ["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Falei.", "proximo_passo": pessoal, "proximo_data": "2026-12-10"}],
                  ["POST", "/api/clientes/4/tarefa", {"titulo": pessoal, "vence": "2026-12-10"}],
                  ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Ligar sobre a linha de Natal", "proximo_data": "2026-12-10"}],
                  ["GET", "/api/clientes/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual([x.get("erro") for x in r[:3]], [ERRO % "próximo passo", ERRO % "próximo passo", ERRO % "nome da tarefa"])
                self.assertIsNone(r[3].get("erro"))
                self.assertEqual(r[4]["proximo_passo"], "Ligar sobre a linha de Natal")
                self.assertFalse([t for t in r[4]["tarefas"] if "quimio" in t["titulo"]])


    def test_whatsapp_guarda_a_copia_sem_a_parte_pessoal(self):
        """Tarefa 19 (revisor, 22/12): a mensagem do WhatsApp fica na ficha; a cópia guardada perde a parte pessoal, e o aviso diz."""
        texto = "Oi, Rita! Melhoras da quimioterapia. Te mando a tabela nova amanhã."
        passos = [["POST", "/api/clientes/4/whatsapp", {"texto": texto}], ["GET", "/api/clientes/4"],
                  ["POST", "/api/clientes/5/whatsapp", {"texto": "Oi! Te mando a tabela amanhã."}]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertTrue(r[0]["mensagem"].endswith("Na ficha, a cópia guardada ficou sem a parte pessoal: o painel não guarda dado sensível"), r[0]["mensagem"])
                corpos = [a.get("corpo") or "" for a in r[1]["linha"]]
                self.assertFalse([c for c in corpos if "quimio" in c])
                self.assertTrue([c for c in corpos if "Te mando a tabela nova amanhã." in c])
                self.assertNotIn("parte pessoal", r[2]["mensagem"])


    def test_pedido_da_nota_guarda_a_copia_sem_a_parte_pessoal(self):
        passos = [["POST", "/api/clientes/5/pesquisa", {"texto": "Oi, Sol! Melhoras da quimioterapia. De 0 a 10, quanto recomendaria?"}],
                  ["GET", "/api/clientes/5"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertIn("Na ficha, a cópia guardada ficou sem a parte pessoal", r[0]["mensagem"])
                corpos = [a.get("corpo") or "" for a in r[1]["linha"]]
                self.assertFalse([c for c in corpos if "quimio" in c])
                self.assertTrue([c for c in corpos if "De 0 a 10, quanto recomendaria?" in c])


if __name__ == "__main__":
    unittest.main()
