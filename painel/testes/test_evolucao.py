"""Tarefa 6, etapa 5 (sessão das 04h de 14/12): evolução do placar da vendedora por quinzena e por mês, na tela Números
(documento do produto, item 6 da proposta de 08/12): positivação, retornos em dia e tempo de resposta em cada período,
do mais novo para o mais antigo. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import unittest

from testes import apoio
from testes.apoio import chamar
from servidor import util as u
from servidor.nucleo import periodos_evolucao, retornos_em_dia

DATAS = ["2026-12-07", "2026-12-15", "2026-12-16", "2026-12-31", "2026-03-01", "2026-03-16", "2027-01-01", "2028-02-29"]


class TestPeriodos(unittest.TestCase):
    def test_quinzenas_e_meses_de_07_12(self):
        p = periodos_evolucao("2026-12-07")
        self.assertEqual(p["quinzenas"], [("1 a 7 de dezembro, até hoje", "2026-12-01", "2026-12-07"),
                                          ("16 a 30 de novembro", "2026-11-16", "2026-11-30"),
                                          ("1 a 15 de novembro", "2026-11-01", "2026-11-15"),
                                          ("16 a 31 de outubro", "2026-10-16", "2026-10-31")])
        self.assertEqual(p["meses"], [("Dezembro, até dia 7", "2026-12-01", "2026-12-07"),
                                      ("Novembro", "2026-11-01", "2026-11-30"), ("Outubro", "2026-10-01", "2026-10-31")])

    def test_virada_de_mes_e_fevereiro(self):
        p = periodos_evolucao("2026-03-01")
        self.assertEqual(p["quinzenas"][0], ("1 de março, até hoje", "2026-03-01", "2026-03-01"))
        self.assertEqual(periodos_evolucao("2026-12-15")["quinzenas"][0][0], "1 a 15 de dezembro")  # inteira, sem "até hoje"
        self.assertEqual(p["quinzenas"][1], ("16 a 28 de fevereiro", "2026-02-16", "2026-02-28"))
        self.assertEqual(periodos_evolucao("2028-03-05")["quinzenas"][1][2], "2028-02-29")
        self.assertEqual(periodos_evolucao("2026-12-31")["meses"][0][0], "Dezembro")  # mês inteiro, sem "até dia"
        self.assertEqual(periodos_evolucao("2027-01-01")["meses"][1], ("Dezembro", "2026-12-01", "2026-12-31"))

    def test_periodos_seguidos_sem_buraco(self):
        for d in DATAS:
            for lista in periodos_evolucao(d).values():
                for novo, velho in zip(lista, lista[1:]):
                    self.assertEqual(u.mais_dias(velho[2], 1), novo[1], (d, novo, velho))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);process.stdout.write(JSON.stringify(%s.map(function(d){return window.BackendDemo.periodosEvolucao(d);})))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(DATAS)))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        py = [{k: [list(x) for x in v] for k, v in periodos_evolucao(d).items()} for d in DATAS]
        self.assertEqual(json.loads(saida), py)


class TestFrasePlacar(unittest.TestCase):
    """Usuária de teste (14/12): a resposta pronta de "estou melhor ou pior", contra o mesmo período do mês passado."""
    CASOS = [
        [[2, 9], [1, 7], [300, 500, 700], [600, 900], [3, 4], [1, 2], "1 a 7 de novembro"],
        [[1, 4], [1, 2], [480], [470], [0, 3], [0, 0], "1 a 7 de novembro"],
        [[0, 0], [1, 2], [], [60], [1, 1], [1, 1], "1 de março"],
        [[2, 9], [2, 9], [30], [90], [1, 2], [1, 1], "1 a 7 de novembro"],
    ]
    ESPERADO = [
        "Comparado com 1 a 7 de novembro: compraram 2 de 9 clientes ativos (22%), contra 1 de 7 (14%); tempo de resposta melhor (8 h contra 13 h); 3 de 4 retornos no prazo, contra 1 de 2.",
        "Comparado com 1 a 7 de novembro: compraram 1 de 4 clientes ativos (25%), contra 1 de 2 (50%); tempo de resposta igual (8 h contra 8 h); retornos no prazo sem dado para comparar.",
        "Comparado com 1 de março: clientes que compraram, sem dado para comparar; tempo de resposta sem dado para comparar; o único retorno foi feito no prazo, contra 1 de 1.",
        "Comparado com 1 a 7 de novembro: compraram 2 de 9 clientes ativos (22%), contra 2 de 9 (22%); tempo de resposta melhor (30 min contra 2 h); 1 de 2 retornos no prazo, contra 1 de 1.",
    ]

    def test_frases(self):
        from servidor.nucleo import frase_placar
        self.assertEqual([frase_placar(*c) for c in self.CASOS], self.ESPERADO)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);process.stdout.write(JSON.stringify(%s.map(function(c){return window.BackendDemo.frasePlacar.apply(null,c);})))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(self.CASOS)))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), self.ESPERADO)

    def test_na_tela_da_demonstracao(self):
        r = chamar(apoio.painel(), "GET", "/api/numeros")[1]
        self.assertEqual(r["evolucao"]["resumo"], "Comparado com 1 a 7 de novembro: compraram 2 de 9 clientes ativos (22%), contra 2 de 13 (15%); "
                         "tempo de resposta sem dado para comparar; nenhum dos 3 retornos foi feito no prazo, contra 1 de 1.")


class TestRespostaDoMes(unittest.TestCase):
    """Usuária de teste e revisor (15/12): a primeira linha de Números, em todos os casos, no servidor e na demonstração."""
    CASOS = [[1010.18, 1497.17, "novembro", 7], [500.1, 400.0, "março", 1], [300.0, 300.0, "março", 0], [0.0, 0.0, "março", 2]]
    ESPERADO = [
        "Você vendeu R$ 486,99 a menos que nos mesmos dias de novembro. 7 clientes ativos ainda não compraram neste mês.",
        "Você vendeu R$ 100,10 a mais que nos mesmos dias de março. 1 cliente ativo ainda não comprou neste mês.",
        "Você vendeu o mesmo que nos mesmos dias de março.",
        "Você vendeu o mesmo que nos mesmos dias de março. 2 clientes ativos ainda não compraram neste mês.",
    ]

    def test_frases(self):
        from servidor.nucleo import resposta_do_mes
        self.assertEqual([resposta_do_mes(*c) for c in self.CASOS], self.ESPERADO)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);process.stdout.write(JSON.stringify(%s.map(function(c){return window.BackendDemo.respostaDoMes.apply(null,c);})))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(self.CASOS)))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), self.ESPERADO)


class TestEvolucaoNaTela(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()   # relógio em 07/12/2026
        self.r = chamar(self.p, "GET", "/api/numeros")[1]

    def test_tem_quinzenas_e_meses(self):
        e = self.r["evolucao"]
        self.assertEqual([x["periodo"] for x in e["quinzenas"]], ["1 a 7 de dezembro, até hoje", "16 a 30 de novembro", "1 a 15 de novembro", "16 a 31 de outubro"])
        self.assertEqual([x["periodo"] for x in e["meses"]], ["Dezembro, até dia 7", "Novembro", "Outubro"])

    def test_periodo_atual_bate_com_os_cartoes(self):
        """O mês até hoje na evolução é o mesmo número dos cartões de cima (uma conta só)."""
        nums = {n["nome"]: n for n in self.r["numeros"]}
        mes = self.r["evolucao"]["meses"][0]
        self.assertIn("%s clientes ativos (%s)." % (mes["positivacao_de"], mes["positivacao"]), nums["Compraram no mês"]["positivacao"])
        self.assertEqual(mes["retornos"], nums["Retornos em dia"]["valor"] if nums["Retornos em dia"]["valor"] != "Nenhum" else "Nenhum venceu")
        self.assertEqual(mes["resposta"], nums["Tempo de resposta"]["valor"])
        self.assertEqual(self.r["evolucao"]["meses"][1]["resposta"], "Nenhuma mensagem")  # revisor (14/12): não "Sem resposta"
        p = apoio.painel()
        p.reg.db.execute("DELETE FROM mensagens")
        nums = {n["nome"]: n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"]}
        self.assertEqual(nums["Tempo de resposta"]["valor"], "Nenhuma mensagem")  # o cartão diz o mesmo que a tabela
        self.assertEqual(self.r["evolucao"]["quinzenas"][0]["positivacao"], mes["positivacao"])  # 1 a 7 de dezembro, o mesmo período

    def test_novembro_com_a_conta_do_periodo(self):
        reg = self.p.reg
        dono = {x["id"]: reg.primeiro("pedido", x["id"], "contato") for x in reg.todos("pedidos")}
        comp = len({dono[x["id"]] for x in reg.todos("pedidos") if dono[x["id"]] and "2026-11-01" <= x["data"] <= "2026-11-30"})
        at = len({dono[x["id"]] for x in reg.todos("pedidos") if dono[x["id"]] and 0 <= u.dias_entre(x["data"], "2026-11-30") <= 60})
        nov = self.r["evolucao"]["meses"][1]
        self.assertEqual((nov["positivacao"], nov["positivacao_de"]), ("%d%%" % u.porcentagem(comp, at), "%d de %d" % (comp, at)))
        rt = retornos_em_dia(reg.todos("atividades", "tipo='tarefa'"), self.p._retornos_de_clientes(), "2026-11-01", "2026-11-30")
        self.assertEqual(nov["retornos"], ("%d de %d" % rt) if rt[1] else "Nenhum venceu")
        self.assertEqual(nov["retornos"], "4 de 5")  # 14/12: tarefas fictícias de novembro, uma feita depois do dia
        self.assertEqual(self.r["evolucao"]["meses"][2]["retornos"], "1 de 2")  # outubro

    def test_tela_mostra_a_evolucao(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "06-numeros-conexoes.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('k: "evolucao"', js)
        self.assertIn('"Por quinzena"', js)
        self.assertIn('k: "evo-resumo"', js)


if __name__ == "__main__":
    unittest.main()
