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
        self.assertEqual(self.p.proximo_do_cliente(c),
                         ("Responder o prazo das 100 caixas para presente", "2026-12-10"))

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
        p = self.painel_em(3)  # 10/12
        self.assertEqual(p.hoje(), "2026-12-10")
        nomes = {it["titulo"]: it["motivo"] for it in itens(p.plano_hoje(), "b-retorno-hoje")}
        rafael = p.nome_cliente(por_nome(p, "Rafael Tavares"))
        self.assertEqual(nomes.get(rafael), "Responder o prazo das 100 caixas para presente")

    def test_retorno_atrasado_vem_da_base_e_conta_em_clientes(self):
        p = self.painel_em(5)  # 12/12: o retorno de 11/12 da Giovana está atrasado
        giovana = p.nome_cliente(por_nome(p, "Giovana Bellini"))
        atrasados = {it["titulo"]: it for it in itens(p.plano_hoje(), "b-atrasados")}
        self.assertIn(giovana, atrasados)
        self.assertEqual(atrasados[giovana]["motivo"], "Retorno combinado para 11/12")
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
