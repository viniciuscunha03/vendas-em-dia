"""Tarefa 15, rodada das 17h de 10/12: Tarefas e Início usam o próximo passo da base de clientes que simula o CRM.
Um só ajudante (proximo_do_cliente): primeiro o registro; se vazio, a base; nunca para encerrado nem para quem
pediu para não ser chamado."""
import unittest

from testes import apoio


def por_nome(p, nome):
    return [c for c in p.reg.todos("contatos") if c["nome"] == nome][0]


def itens(plano, bloco):
    return [it for b in plano["blocos"] if b["id"] == bloco for it in b["itens"]]


class TestAjudante(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = apoio.painel()

    def test_registro_vazio_usa_a_base(self):
        c = por_nome(self.p, "Rafael Tavares")
        self.assertEqual(c["proximo_data"], "")
        # desde 11/12 a base usa o mesmo dia de exemplo do painel (07/12): a data mostrada é a da base
        self.assertEqual(self.p.proximo_do_cliente(c),
                         ("Responder o prazo das 100 caixas para presente", "2026-12-07"))

    def test_registro_vem_primeiro(self):
        c = dict(por_nome(self.p, "Rafael Tavares"))
        c["proximo_passo"], c["proximo_data"] = "Combinado no registro", "2026-12-20"
        self.assertEqual(self.p.proximo_do_cliente(c), ("Combinado no registro", "2026-12-20"))

    def test_encerrado_e_nao_chamar_nao_ganham_nada_da_base(self):
        c = dict(por_nome(self.p, "Rafael Tavares"))
        c["etapa"] = "Encerrado"
        self.assertEqual(self.p.proximo_do_cliente(c), ("", ""))
        c = dict(por_nome(self.p, "Rafael Tavares"))
        c["nao_chamar"] = 1
        self.assertEqual(self.p.proximo_do_cliente(c), ("", ""))


class TestPlanoDoDia(unittest.TestCase):
    def painel_em(self, dias):
        p = apoio.painel()
        p.desloc_dias = dias
        return p

    def test_retorno_de_hoje_vem_da_base(self):
        p = self.painel_em(0)  # 07/12, o dia de exemplo e o dia de referência da base
        self.assertEqual(p.hoje(), "2026-12-07")
        nomes = {it["titulo"]: it["motivo"] for it in itens(p.plano_hoje(), "b-retorno-hoje")}
        rafael = p.nome_cliente(por_nome(p, "Rafael Tavares"))
        self.assertEqual(nomes.get(rafael), "Responder o prazo das 100 caixas para presente")

    def test_retorno_atrasado_vem_da_base_e_conta_em_clientes(self):
        p = self.painel_em(2)  # 09/12: o retorno de 08/12 da Giovana na base está atrasado
        giovana = p.nome_cliente(por_nome(p, "Giovana Bellini"))
        atrasados = {it["titulo"]: it for it in itens(p.plano_hoje(), "b-atrasados")}
        self.assertIn(giovana, atrasados)
        self.assertEqual(atrasados[giovana]["motivo"], "Retorno combinado para 08/12: Ligar e reconhecer a troca atrasada das 40 caixas")
        # o contador de Clientes conta os mesmos atrasados que a lista de Clientes mostra
        lista = sum(1 for l in p.clientes()["clientes"] if l["atrasado"] and not l["nao_chamar"])
        self.assertEqual(p.contadores()["clientes"], lista)
        self.assertGreater(lista, 2)

    def test_quem_tem_retorno_marcado_na_base_nao_vira_parado(self):
        p = self.painel_em(0)
        parados = [it["titulo"] for b in ("b-parados-1", "b-parados-2") for it in itens(p.plano_hoje(), b)]
        livia = p.nome_cliente(por_nome(p, "Lívia Arantes"))  # retorno marcado na base para 15/12
        self.assertNotIn(livia, parados)

    def test_nao_chamar_da_base_fica_fora_do_dia(self):
        p = self.painel_em(0)
        rogerio = [c for c in p.reg.todos("contatos") if c["email"] == "rogerio@feirafina.example"][0]
        with p.reg.sem_diario():
            p.reg.atualizar("contatos", rogerio["id"], {"proximo_data": "2026-12-01", "etapa": "Parado", "nao_chamar": 0})
        ids = [it["acao"].get("contato_id") for b in p.plano_hoje()["blocos"] for it in b["itens"]]
        self.assertNotIn(rogerio["id"], ids)


if __name__ == "__main__":
    unittest.main()


class TestDiaPelaDataDaBase(unittest.TestCase):
    """Rodada das 18h de 10/12 (sobras da vendedora): o que vence hoje na base entra no dia, com o Marcos primeiro;
    o atraso segue a data da base; Início e Tarefas contam os mesmos atrasados. Desde 11/12 a base usa o mesmo dia
    de exemplo do painel (07/12) e a tela mostra a data da base sem deslocar nada."""
    def setUp(self):
        self.p = apoio.painel()   # dia de exemplo 07/12, o mesmo dia de referência da base

    def nomes(self, bloco):
        return [it["titulo"] for it in itens(self.p.plano_hoje(), bloco)]

    def test_o_que_vence_hoje_na_base_entra_com_o_marcos_primeiro(self):
        hoje = self.nomes("b-retorno-hoje")
        for nome in ("Marcos Vieira", "Rafael Tavares", "Júlia Fontes", "Ateliê Margarida"):
            self.assertIn(nome, hoje)
        self.assertEqual(hoje[0], "Marcos Vieira")   # nota 4, prazo de 48 horas

    def test_atraso_pela_data_da_base(self):
        atrasados = {it["titulo"]: it for it in itens(self.p.plano_hoje(), "b-atrasados")}
        # Casa Pimenta: 01/12 na base e na tela, 6 dias de atraso (nunca 28/11)
        self.assertEqual(atrasados["Casa Pimenta"]["selo"], "6 dias de atraso")
        self.assertTrue(atrasados["Casa Pimenta"]["motivo"].startswith("Retorno combinado para 01/12"))
        self.assertEqual(atrasados["Quitanda do Ipê"]["selo"], "3 dias de atraso")
        # Armazém Dona Rita: 07/12 na base, vence hoje; o e-mail dela (tabela nova) resolve o retorno
        self.assertNotIn("Armazém Dona Rita", atrasados)
        self.assertIn("Armazém Dona Rita", self.nomes("b-emails"))

    def test_a_tela_mostra_a_data_da_base(self):
        base = self.p.crm["joana@casapimenta.example"] if "joana@casapimenta.example" in self.p.crm else None
        c = por_nome(self.p, "Joana Pimentel")
        b = self.p.crm[(c["email"] or "").lower()] if base is None else base
        self.assertEqual(self.p.proximo_do_cliente(c)[1], b["proximo_data"])
        linha = [l for l in self.p.clientes()["clientes"] if l["pessoa"] == "Joana Pimentel"][0]
        self.assertEqual(linha["proximo_data"], b["proximo_data"])

    def test_atrasados_do_mais_atrasado_para_o_menos_com_o_motivo(self):
        ats = itens(self.p.plano_hoje(), "b-atrasados")
        self.assertEqual([it["titulo"] for it in ats][0], "Casa Pimenta")
        datas = [self.p.proximo_do_cliente(self.p.reg.um("contatos", it["acao"]["contato_id"]))[1] for it in ats]
        self.assertEqual(datas, sorted(datas))
        # a mesma ordem da lista de Clientes
        lista = [l["nome"] for l in self.p.clientes()["clientes"] if l["atrasado"] and not l["encerrado"]]
        self.assertEqual([it["titulo"] for it in ats], lista)
        self.assertIn("começo de dezembro", ats[0]["motivo"])

    def test_inicio_e_tarefas_contam_os_mesmos_atrasados(self):
        tarefas = len(itens(self.p.plano_hoje(), "b-atrasados"))
        lista = sum(1 for l in self.p.clientes()["clientes"] if l["atrasado"] and not l["encerrado"])
        self.assertEqual(self.p.contadores()["clientes"], tarefas)
        self.assertEqual(lista, tarefas)
        self.assertGreaterEqual(tarefas, 2)

    def test_registro_mudado_no_painel_vale_mais_que_a_base(self):
        rita = [c for c in self.p.reg.todos("contatos") if c["nome"] == "Rita Campos"][0]
        with self.p.reg.sem_diario():
            self.p.reg.atualizar("contatos", rita["id"], {"proximo_passo": "Ligar", "proximo_data": "2026-12-20"})
        self.assertEqual(self.p.proximo_do_cliente(self.p.reg.um("contatos", rita["id"])), ("Ligar", "2026-12-20"))
