"""Tarefa 6, etapa 3 (sessão das 10h de 13/12): "Retornos em dia" no placar da vendedora. Das tarefas e retornos que
venceram no mês, quantos foram feitos até a data. O painel grava quando a tarefa foi feita (feito_em) num lugar só,
para todos os caminhos que marcam feito. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from servidor.nucleo import retornos_em_dia


def cartao(p):
    return [n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Retornos em dia"][0]


def tarefa(vence, feito=0, feito_em="", resultado=""):
    return {"vence": vence, "feito": feito, "feito_em": feito_em, "resultado": resultado}


# (tarefas, clientes, ini, ate, esperado): hoje = 07/12. Cliente: (data do retorno, datas dos contatos)
CASOS = [
    ([tarefa("2026-12-04")], [], "2026-12-01", "2026-12-07", [0, 1]),                              # venceu e não foi feita
    ([tarefa("2026-12-04", 1, "2026-12-04T17:00")], [], "2026-12-01", "2026-12-07", [1, 1]),       # feita no dia
    ([tarefa("2026-12-04", 1, "2026-12-06T09:00")], [], "2026-12-01", "2026-12-07", [0, 1]),       # feita com atraso
    ([tarefa("2026-12-07")], [], "2026-12-01", "2026-12-07", [0, 0]),                              # vence hoje: ainda no prazo
    ([tarefa("2026-12-07", 1, "2026-12-07T10:00")], [], "2026-12-01", "2026-12-07", [1, 1]),       # vence hoje e já foi feita
    ([tarefa("2026-12-09")], [], "2026-12-01", "2026-12-07", [0, 0]),                              # ainda não venceu
    ([tarefa("2026-12-04", resultado="espera")], [], "2026-12-01", "2026-12-07", [0, 0]),          # espera fica de fora
    ([tarefa("2026-12-04", 1, "")], [], "2026-12-01", "2026-12-07", [0, 0]),                       # feita sem data: fora
    ([tarefa("2026-11-30", 1, "2026-11-30T08:00")], [], "2026-12-01", "2026-12-07", [0, 0]),       # mês passado
    ([tarefa("2026-11-03", 1, "2026-11-02T08:00"), tarefa("2026-11-05")], [], "2026-11-01", "2026-11-07", [1, 2]),
    # retornos dos clientes (usuária de teste, 13/12): contato no dia combinado, como em Tarefas
    ([], [("2026-12-04", ["2026-12-04"], "")], "2026-12-01", "2026-12-07", [1, 1]),                   # contato no dia
    ([], [("2026-12-04", ["2026-12-03"], "")], "2026-12-01", "2026-12-07", [0, 1]),                   # antes: ainda pendente lá
    ([], [("2026-12-04", ["2026-12-06"], "")], "2026-12-01", "2026-12-07", [0, 1]),                   # depois: atrasado
    ([], [("2026-12-07", [], "")], "2026-12-01", "2026-12-07", [0, 0]),                               # hoje, ainda no prazo
    ([], [("2026-12-07", ["2026-12-07"], "")], "2026-12-01", "2026-12-07", [1, 1]),                   # hoje, já feito
    # revisor (13/12): o retorno que saiu da ficha (nova data) continua na conta
    ([], [("2026-12-04", ["2026-12-04"], "2026-12-04")], "2026-12-01", "2026-12-07", [1, 1]),       # feito e remarcado
    ([], [("2026-12-01", ["2026-12-06"], "2026-12-06")], "2026-12-01", "2026-12-07", [0, 1]),       # atrasado, remarcado
    ([], [("2026-12-10", [], "2026-12-03")], "2026-12-01", "2026-12-10", [0, 0]),                  # remarcado antes: não conta
    ([], [("2026-12-10", ["2026-12-03"], "2026-12-03")], "2026-12-01", "2026-12-10", [1, 1]),       # feito adiantado
    ([], [("2026-11-04", ["2026-11-04"], "2026-12-02")], "2026-11-01", "2026-11-07", [1, 1]),       # mês passado, no dia
    ([], [("2026-11-04", ["2026-12-02"], "2026-12-02")], "2026-11-01", "2026-11-07", [0, 1]),       # mês passado, em 07/11 vencido
]


class TestRegra(unittest.TestCase):
    def test_casos(self):
        self.assertEqual([list(retornos_em_dia(t, c, a, b)) for t, c, a, b, _ in CASOS], [e for *_, e in CASOS])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);process.stdout.write(JSON.stringify(%s.map(function(c){return window.BackendDemo.retornosEmDia(c[0],c[1],c[2],c[3]);})))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps([[t, c, a, b] for t, c, a, b, _ in CASOS])))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), [e for *_, e in CASOS])


class TestNoPainel(unittest.TestCase):
    def test_cartao_muda_ao_fazer_a_tarefa(self):
        """Relógio em 07/12 10h40. Venceram: a tarefa 13 (04/12) e os retornos da Joana (01/12) e da Lúcia (04/12), os
        mesmos de Retornos atrasados em Tarefas. A tarefa 12 e os retornos de hoje ainda estão no prazo."""
        p = apoio.painel()
        c = cartao(p)
        self.assertEqual((c["valor"], c["unidade"], c["comparacao"]),
                         ("0 de 3", "", "Feitos até a data: 0% dos que venceram até hoje. 1 a 7 de novembro: 100%."))  # 14/12: tarefa de 05/11 feita no dia
        chamar(p, "POST", "/api/tarefas/12", {})
        self.assertEqual(p.reg.um("atividades", 12)["feito_em"], "2026-12-07T10:40")
        self.assertEqual(cartao(p)["valor"], "1 de 4")
        chamar(p, "POST", "/api/tarefas/13", {})   # feita hoje, depois do dia 04: atrasada
        self.assertEqual(cartao(p)["valor"], "1 de 4")

    def test_retorno_de_hoje_feito_em_tarefas_conta(self):
        """Usuária de teste (13/12): marcou a Ateliê Margarida em Retornos de hoje e o cartão não mudou."""
        p = apoio.painel()
        chamar(p, "POST", "/api/hoje", {"estados": {"c-26": "feito"}, "rotulo": "Respondeu"})
        self.assertEqual(cartao(p)["valor"], "1 de 4")

    def test_atrasado_feito_hoje_nao_conta_em_dia(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "feito"}, "rotulo": "Respondeu"})
        self.assertEqual(cartao(p)["valor"], "0 de 3")

    def test_retorno_feito_com_nova_data_conta(self):
        """Revisor (13/12): registrar a ligação do retorno de hoje com o próximo passo para 20/12 conta em dia."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/26/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "",
                                                          "proximo_passo": "Visita", "proximo_data": "2026-12-20"})
        self.assertEqual(cartao(p)["valor"], "1 de 4")
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(cartao(p)["valor"], "0 de 3")

    def test_corrigir_a_data_no_mesmo_dia_nao_soma_retorno(self):
        """Revisor (13/12): contato com nova data (20/12) e correção para 21/12 no mesmo dia: um retorno só no mês."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/26/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "",
                                                          "proximo_passo": "Visita", "proximo_data": "2026-12-20"})
        chamar(p, "POST", "/api/clientes/26/proximo", {"proximo_passo": "Visita", "proximo_data": "2026-12-21"})
        self.assertEqual([r["vence"] for r in p.reg.todos("retornos")], ["2026-12-07"])
        self.assertEqual(p.reg.um("contatos", 26)["proximo_data"], "2026-12-21")
        self.assertNotIn("2026-12-20", [x[0] for x in p._retornos_de_clientes()])

    def test_atrasado_remarcado_segue_atrasado(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "",
                                                         "proximo_passo": "Mandar tabela", "proximo_data": "2026-12-15"})
        self.assertEqual(cartao(p)["valor"], "0 de 3")

    def test_remarcar_antes_do_dia_nao_conta(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/26/proximo", {"proximo_passo": "Visita", "proximo_data": "2026-12-20"})
        self.assertEqual(cartao(p)["valor"], "0 de 3")

    def test_tarefa_do_pos_reuniao_conta_uma_vez(self):
        """Revisor (13/12): a tarefa do pós-reunião também vira o próximo passo; conta uma vez, pela tarefa."""
        p = apoio.painel()
        antes = cartao(p)["valor"]
        with p.reg.grupo("Teste"):
            p.nova_atividade("tarefa", "Mandar proposta", "", 10, None, vence="2026-12-05", feito=0)
            p.mudar_proximo_do_cliente(10, "Mandar proposta", "2026-12-05")
        a, b = antes.split(" de ")
        self.assertEqual(cartao(p)["valor"], "%s de %d" % (a, int(b) + 1))

    def test_desmarcar_e_desfazer_apagam_a_data(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/tarefas/12", {})
        chamar(p, "POST", "/api/tarefas/12", {"feito": False})
        self.assertEqual(p.reg.um("atividades", 12)["feito_em"], "")
        chamar(p, "POST", "/api/tarefas/12", {})
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(p.reg.um("atividades", 12)["feito_em"], "")
        self.assertEqual(cartao(p)["valor"], "0 de 3")

    def test_qualquer_caminho_grava_a_data(self):
        """O registro grava a data, não cada tela: Hoje, ficha e reunião marcam feito pelo mesmo atualizar."""
        p = apoio.painel()
        p.desloc_dias = 1
        with p.reg.grupo("Teste"):
            p.reg.atualizar("atividades", 13, {"feito": 1})
        self.assertEqual(p.reg.um("atividades", 13)["feito_em"], "2026-12-08T10:40")

    def test_tela_mostra_o_cartao(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "06-numeros-conexoes.js"), encoding="utf-8") as f:
            self.assertIn("String(n.valor)", f.read())   # "1 de 4" aparece como veio


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeRetornos(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/numeros"], ["POST", "/api/tarefas/12", {}], ["GET", "/api/numeros"],
                   ["POST", "/api/tarefas/13", {}], ["GET", "/api/numeros"], ["POST", "/api/tarefas/12", {"feito": False}],
                   ["POST", "/api/hoje", {"estados": {"c-26": "feito"}, "rotulo": "Respondeu"}],
                   ["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "",
                                                          "proximo_passo": "Mandar tabela", "proximo_data": "2026-12-15"}],
                   ["POST", "/api/clientes/24/proximo", {"proximo_passo": "Visita", "proximo_data": "2026-12-20"}],
                   ["POST", "/api/clientes/26/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "",
                                                           "proximo_passo": "Visita", "proximo_data": "2026-12-20"}],
                   ["POST", "/api/clientes/26/proximo", {"proximo_passo": "Visita", "proximo_data": "2026-12-21"}],
                   ["GET", "/api/numeros"]]
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))



class TestVerQuaisEntraram(unittest.TestCase):
    def test_lista_dos_que_contaram(self):
        """Sobra da usuária de teste (13/12): tocar no cartão e ver quais retornos entraram, e o atrasado feito depois."""
        p = apoio.painel()
        itens = cartao(p)["itens"]
        self.assertEqual([(x["data"], x["situacao"]) for x in itens], [("01/12", "Atrasado"), ("04/12", "Atrasado"), ("04/12", "Atrasado")])
        self.assertEqual(len(itens), int(cartao(p)["valor"].split(" de ")[1]))
        self.assertTrue(itens[0]["titulo"].endswith(": Chamar no começo de dezembro como ela pediu"))
        self.assertIn("Bela Casa Presentes: Separar amostras de papel kraft", [x["titulo"] for x in itens])
        self.assertTrue(all(x["contato_id"] for x in itens))  # usuária de teste (14/12): cada um abre a ficha
        chamar(p, "POST", "/api/tarefas/13", {})   # feita hoje, depois do dia 04
        kraft = [x for x in cartao(p)["itens"] if x["titulo"].endswith("Separar amostras de papel kraft")][0]
        self.assertEqual((kraft["situacao"], kraft["em_dia"]), ("Feito em 07/12, depois do dia: não conta como em dia", False))
        chamar(p, "POST", "/api/tarefas/12", {})   # vence hoje, feita hoje: em dia
        self.assertIn(("07/12", "Em dia"), [(x["data"], x["situacao"]) for x in cartao(p)["itens"]])


class TestFraseSemHistorico(unittest.TestCase):
    def test_mes_passado_sem_retorno_vencido(self):
        """Revisor (14/12): com a base fictícia nova, o painel não mostra mais esse caso; a frase segue conferida aqui."""
        from servidor.nucleo import texto_retornos
        self.assertEqual(texto_retornos((0, 3), (0, 0), "1 a 7 de novembro"),
                         "Feitos até a data: 0% dos que venceram até hoje. 1 a 7 de novembro: nenhum venceu.")
        self.assertEqual(texto_retornos((0, 0), (1, 2), "1 de março"), "Nenhum retorno venceu neste mês ainda. 1 de março: 50%.")


if __name__ == "__main__":
    unittest.main()
