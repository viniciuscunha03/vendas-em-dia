"""Tarefa 11, etapa 6 (sessão das 04h de 13/12): pedir a nota poucos dias depois da entrega (documento do produto, 3.5
e achado 10: duas perguntas, poucos dias depois da entrega, no máximo uma vez a cada três meses, nunca com problema
aberto). Entre 3 e 7 dias depois do pedido atendido, o dia traz "Pedir a nota", se der tempo, só para quem pode receber
o pedido (a mesma trava da ficha). Nada é enviado: o item abre a mensagem pronta e o registro só sai no Mandei.
O pedido simulado só tem a data do pedido; tomamos o atendido como entregue nessa data (data de entrega no Bling:
a confirmar). Servidor e demonstração iguais. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

JASMIM = 17  # Floricultura Jasmim: pedido atendido em 03/12; o dia fictício é 07/12


def itens_nota(p):
    return [it for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-nota" for it in b["itens"]]


class TestPedirNotaDepoisDaEntrega(unittest.TestCase):
    def test_pedido_de_4_dias_vira_pedir_a_nota(self):
        p = apoio.painel()
        its = itens_nota(p)
        self.assertEqual([it["acao"] for it in its], [{"tipo": "pedir_nota", "contato_id": JASMIM}])
        self.assertEqual(its[0]["titulo"], "Floricultura Jasmim")
        self.assertRegex(its[0]["motivo"], r"^Pedido atendido há 4 dias$")
        self.assertEqual(its[0]["prioridade"], "se_der_tempo")

    def test_fora_da_janela_nao_entra(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/relogio", {"dias": 4})  # 8 dias depois do pedido
        self.assertEqual(itens_nota(p), [])

    def test_mandei_fica_feito_no_dia_e_nao_volta_em_90_dias(self):
        p = apoio.painel()
        texto = chamar(p, "GET", "/api/clientes/%d/pesquisa" % JASMIM)[1]["texto"]
        st, r = chamar(p, "POST", "/api/clientes/%d/pesquisa" % JASMIM, {"texto": texto})
        self.assertEqual(st, 200, r)
        # revisor (13/12): pedida hoje, fica no dia como feita
        its = itens_nota(p)
        self.assertEqual([(it["id"], it["estado"]) for it in its], [("n-%d" % JASMIM, "feito")])
        chamar(p, "POST", "/api/relogio", {"dias": 1})  # no dia seguinte, a trava dos 90 dias tira do dia
        self.assertEqual(itens_nota(p), [])

    def test_problema_aberto_trava(self):
        p = apoio.painel()
        with p.reg.grupo("teste"):
            p.nova_atividade("anotacao", "Problema aberto", "Flores chegaram murchas.", JASMIM, resultado="problema", feito=0)
        self.assertEqual(itens_nota(p), [])

    def test_servidor_recusa_feito_sem_mandei(self):
        """Revisor (13/12): marcar feito pelo caminho genérico não vale; só o Mandei conta."""
        p = apoio.painel()
        it = itens_nota(p)[0]
        st, r = chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Feito"})
        self.assertEqual(st, 400)
        self.assertIn("Mandei", r["erro"])
        self.assertEqual(itens_nota(p)[0]["estado"], "pendente")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadePedirNota(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        texto = chamar(apoio.painel(), "GET", "/api/clientes/%d/pesquisa" % JASMIM)[1]["texto"]
        pedidos = [["GET", "/api/hoje"], ["POST", "/api/clientes/%d/pesquisa" % JASMIM, {"texto": texto}], ["GET", "/api/hoje"],
                   ["GET", "/api/contadores"], ["POST", "/api/relogio", {"dias": 4}], ["GET", "/api/hoje"]]
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        nota = lambda r: [b for b in r["dados"]["blocos"] if b["id"] == "b-nota"]  # noqa: E731
        self.assertEqual(nota(py[0]), nota(js[0]))
        self.assertTrue(nota(js[0]))
        self.assertEqual(nota(py[2]), nota(js[2]))
        self.assertEqual(py[3], js[3])
        self.assertEqual(nota(py[5]), nota(js[5]))


if __name__ == "__main__":
    unittest.main()
