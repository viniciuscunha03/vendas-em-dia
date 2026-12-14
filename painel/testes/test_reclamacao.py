"""Sobra da tarefa 11 (usuária de teste, 13/12): "a reclamação não vira problema aberto pela ficha". Registrar a reclamação
na ficha cria o problema aberto, com prazo de 48 horas de expediente em Tarefas, passa pelo filtro de dado sensível,
trava o pedido da nota e sai com Desfazer. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def problemas(p):
    h = chamar(p, "GET", "/api/hoje")[1]
    return [i for b in h["blocos"] for i in b["itens"] if i["acao"]["tipo"] == "problema" and i["estado"] == "pendente"]


class TestReclamacao(unittest.TestCase):
    def test_vira_problema_aberto_em_tarefas(self):
        p = apoio.painel()   # relógio em 07/12/2026, 10h40
        antes = len(problemas(p))
        st, r = chamar(p, "POST", "/api/clientes/5/problema", {"texto": "A caixa chegou amassada."})
        self.assertEqual(st, 200)
        self.assertTrue(r["mensagem"].startswith("Problema registrado: resolver até "), r)
        ps = problemas(p)
        self.assertEqual(len(ps), antes + 1)
        novo = [x for x in ps if x["acao"]["contato_id"] == 5][0]
        self.assertEqual((novo["titulo"], novo["motivo"]), ("Resolver o problema de Mercado Sol", "A caixa chegou amassada."))
        self.assertEqual(chamar(p, "GET", "/api/clientes/5")[1]["problema_aberto"]["texto"], "A caixa chegou amassada.")
        self.assertFalse(chamar(p, "GET", "/api/clientes/5/pesquisa")[1].get("pode", True))  # problema aberto trava o pedido da nota

    def test_sem_texto_e_desfazer(self):
        p = apoio.painel()
        st, r = chamar(p, "POST", "/api/clientes/5/problema", {"texto": "  "})
        self.assertEqual((st, r["erro"]), (400, "Preencha o texto da reclamação."))
        antes = len(problemas(p))
        chamar(p, "POST", "/api/clientes/5/problema", {"texto": "Atrasou."})
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(len(problemas(p)), antes)

    def test_quem_pediu_para_nao_ser_chamado_resolve_sem_contato(self):
        """Revisor (14/12): o item diz como resolver quando o cliente pediu para não ser chamado (Rogério, id 20)."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/20/problema", {"texto": "Cobrança em dobro."})
        it = [x for x in problemas(p) if x["acao"]["contato_id"] == 20][0]
        self.assertEqual(it["motivo"], "Cobrança em dobro. Pediu para não ser chamado: resolver sem contato.")
        self.assertFalse(it["mensagem"])
        outro = [x for x in problemas(p) if x["acao"]["contato_id"] != 20][0]
        self.assertNotIn("Pediu para não ser chamado", outro["motivo"])
        chamar(p, "POST", "/api/clientes/20/problema", {"texto": "Caixa amassada"})  # sem ponto no fim
        self.assertIn("Caixa amassada. Pediu para não ser chamado", [x["motivo"] for x in problemas(p) if x["acao"]["contato_id"] == 20][1])

    def test_dado_sensivel_sai(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/problema", {"texto": "Atrasou. Ela está grávida e ficou nervosa."})
        texto = chamar(p, "GET", "/api/clientes/5")[1]["problema_aberto"]["texto"]
        self.assertNotIn("grávida", texto)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeReclamacao(unittest.TestCase):
    def test_mesmo_resultado(self):
        pedidos = [["POST", "/api/clientes/5/problema", {"texto": "A caixa chegou amassada."}], ["GET", "/api/clientes/5"],
                   ["POST", "/api/clientes/20/problema", {"texto": "Cobrança em dobro."}],
                   ["POST", "/api/clientes/20/problema", {"texto": "Caixa amassada"}],
                   ["POST", "/api/clientes/5/problema", {"texto": ""}], ["GET", "/api/hoje"]]
        p = apoio.painel()
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))


if __name__ == "__main__":
    unittest.main()
