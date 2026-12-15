"""Sobras da usuária de teste (14/12), sessão das 04h de 15/12, na ficha da Cantina da Nonna depois de Confirmar tudo:
1. Antes de ligar dizia "último combinado até 8/12" com dois combinados atrasados desde 4/12: agora a ficha traz os atrasados.
2. Tarefas mostrava 1 e Combinados 5 porque a próxima tarefa da reunião repetia um combinado: agora é um item só.
A ficha inteira igual na demonstração está em test_confirmar_leva_ficha.py; aqui, a ordem de confirmar. Só dados fictícios."""
import os
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_confirmar_leva_ficha import CANTINA, ENTRADA, cid_cantina, pedido_confirmar_tudo
from testes.test_ficha_combinado import js_passos, py_passos

LIGAR = "Ligar para a Gio e confirmar que a troca chegou sem amassado"


class TestCombinadosAtrasados(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.cid = cid_cantina(self.p)
        shutil.copy(os.path.join(ENTRADA, CANTINA), self.p.pasta().entrada)
        self.eid = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": CANTINA, "cliente_id": self.cid, "consentimento": True})[1]["id"]
        chamar(self.p, "POST", "/api/reunioes/%d/analisar" % self.eid, {})
        self.corpo = pedido_confirmar_tudo(chamar(self.p, "GET", "/api/pos/%d" % self.eid)[1])

    def confirmar(self, quais=None):
        corpo = self.corpo if quais is None else {"campos": self.corpo["campos"], "quais": quais}
        st, r = chamar(self.p, "POST", "/api/pos/%d/confirmar" % self.eid, corpo)
        self.assertEqual(st, 200, r)
        return r

    def ficha(self):
        return chamar(self.p, "GET", "/api/clientes/%d" % self.cid)[1]

    def abertas(self):
        return [a for a in self.p.atividades_de(self.cid) if a["tipo"] == "tarefa" and not a["feito"] and a["titulo"] == LIGAR]

    def test_vencendo_do_mais_antigo_com_quem_deve(self):
        self.assertEqual(self.ficha()["combinados_vencendo"], [])
        self.confirmar()
        l = self.ficha()["combinados_vencendo"]
        self.assertEqual([x["quando_rotulo"] for x in l], ["Você deve, era até 4/12"] * 2 + ["Cliente deve, até hoje"])
        self.assertTrue(l[0]["texto"].startswith("Despachar as quarenta caixas"))
        chamar(self.p, "POST", "/api/combinados/%d" % l[0]["id"], {"cumprido": True})
        self.assertEqual([x["id"] for x in self.ficha()["combinados_vencendo"]], [l[1]["id"], l[2]["id"]])

    def test_no_dia_seguinte_os_nossos_antes_do_cliente(self):
        self.confirmar()
        self.p.desloc_dias = 1  # 8/12: a lista de Natal, do cliente, era até 7/12
        l = self.ficha()["combinados_vencendo"]
        self.assertEqual([(x["quando_rotulo"], x["atrasado"]) for x in l],
                         [("Você deve, era até 4/12", True)] * 2 + [("Você deve, até hoje", False)] * 2 + [("Cliente deve, era até 7/12", True)])
        self.assertEqual([x["data"] for x in l], ["2026-12-04"] * 2 + ["2026-12-08"] * 2 + ["2026-12-07"])

    def test_reuniao_de_hoje_fica_na_agenda(self):
        comb = [{"quem": "Nós", "tipo": "reuniao", "texto": "Visita na Cantina", "agenda": {"data": "2026-12-08", "inicio": "15:00", "fim": "15:30"}}]
        self.corpo["campos"]["combinados"] = comb
        self.confirmar(["combinados"])
        self.p.desloc_dias = 1
        self.assertEqual(self.ficha()["combinados_vencendo"], [])

    def test_proxima_tarefa_igual_a_combinado_e_um_item_so(self):
        r = self.confirmar()
        self.assertTrue(r["mensagem"].startswith("Reunião registrada: 4 tarefas, 1 cobrança"), r["mensagem"])
        self.assertEqual(len(self.abertas()), 1)
        f = self.ficha()
        self.assertEqual(f["tarefas"], [])  # está em Combinados
        self.assertEqual((f["proximo_passo"], f["proximo_data"]), (LIGAR, "2026-12-08"))

    def test_campo_por_campo_em_qualquer_ordem(self):
        for ordem in (["tarefa", "combinados"], ["combinados", "tarefa"]):
            for q in ordem:
                self.confirmar([q])
            self.assertEqual(len(self.abertas()), 1, ordem)
            self.assertEqual(self.ficha()["tarefas"], [], ordem)
            chamar(self.p, "POST", "/api/desfazer", {})
            chamar(self.p, "POST", "/api/desfazer", {})
            self.assertEqual(self.abertas(), [], ordem)

    def test_outra_data_continua_sendo_outra_tarefa(self):
        self.corpo["campos"]["tarefa"] = {"titulo": LIGAR, "data": "2026-12-11"}
        self.confirmar()
        self.assertEqual(len(self.abertas()), 2)

    def test_combinados_iguais_na_lista_nao_dividem_a_mesma_tarefa(self):
        k = [x for x in self.corpo["campos"]["combinados"] if x["texto"] == LIGAR][0]
        self.corpo["campos"]["combinados"] = [k, dict(k)]
        self.confirmar(["combinados"])
        self.assertEqual(len(self.abertas()), 2)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidade(unittest.TestCase):
    def test_tarefa_antes_do_combinado(self):
        """Mercado Sol (reunião 6): a tarefa confirmada primeiro é a mesma do combinado."""
        tarefa = {"titulo": "Mandar a tabela", "data": "2026-12-04"}
        comb = [{"quem": "Nós", "tipo": "tarefa", "texto": "mandar a tabela.", "data": "2026-12-04"}]
        passos = [["POST", "/api/pos/6/confirmar", {"campos": {"tarefa": tarefa}, "quais": ["tarefa"]}],
                  ["POST", "/api/pos/6/confirmar", {"campos": {"combinados": comb}, "quais": ["combinados"]}],
                  ["GET", "/api/clientes/5"]]
        py, js = py_passos(passos), js_passos(passos)
        self.assertEqual(py, js)
        self.assertEqual(py[2]["tarefas"], [])
        self.assertEqual([x["quando_rotulo"] for x in py[2]["combinados_vencendo"]], ["Você deve, era até 4/12"])


if __name__ == "__main__":
    unittest.main()
