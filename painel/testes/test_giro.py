"""Tarefa 12: itens dos pedidos do Bling (simulado e forma do real) e giro por produto na ficha. Sem rede."""
import json
import os
import shutil
import subprocess
import unittest

from conectores import bling_api
from conectores.pedidos import normalizar_item
from servidor import giro
from servidor import util as u
from testes import apoio


def ped(data, qtd, produto="Caixa para presente"):
    return {"data": data, "itens": [{"produto": produto, "quantidade": qtd, "unidade": "un"}]}


class TestRegraDoGiro(unittest.TestCase):
    def test_meses_sem_compra_contam(self):
        # 200 a cada dois meses, desde 12 meses atrás: gira 100 por mês, não 200
        ps = [ped(d, 200) for d in ("2025-12-10", "2026-02-10", "2026-04-10", "2026-06-10", "2026-08-10", "2026-10-10")]
        g = giro.giro_por_produto(ps, "2026-12-08", u.dias_entre)[0]
        self.assertEqual((g["meses"], g["total_12m"], g["por_mes"], g["por_mes_rotulo"]), (12, 1200, 100, "100 por mês"))

    def test_cliente_novo_conta_so_os_meses_de_casa(self):
        g = giro.giro_por_produto([ped("2026-10-09", 100), ped("2026-11-09", 100)], "2026-12-08", u.dias_entre)[0]
        self.assertEqual((g["meses"], g["por_mes"]), (2, 100))

    def test_um_pedido_so_nao_tem_giro_e_fora_da_janela_nao_conta(self):
        g = giro.giro_por_produto([ped("2024-01-10", 900), ped("2026-11-09", 40)], "2026-12-08", u.dias_entre)
        self.assertEqual(len(g), 1)
        self.assertEqual((g[0]["por_mes"], g[0]["por_mes_rotulo"], g[0]["ultima_quantidade"]), (None, "", 40))

    def test_item_antigo_sem_quantidade_fica_fora(self):
        ps = [{"data": "2026-11-01", "itens": [normalizar_item("Papel de seda")]}]
        self.assertEqual(giro.giro_por_produto(ps, "2026-12-08", u.dias_entre), [])

    def test_rotulo_com_milhar(self):
        self.assertEqual(giro.numero_rotulo(1500), "1.500")


# pedidos antigos e novos misturados, para a correção do revisor (item antigo só com o nome não quebra o giro)
MISTURA = [
    {"data": "2026-10-09", "itens": ["Papel de seda", {"produto": "Caixa para presente", "quantidade": 100, "unidade": "un"}]},
    {"data": "2026-11-09", "itens": [{"produto": "Caixa para presente", "quantidade": "100", "unidade": "un"},
                                     {"produto": "Papel de seda"}, {"produto": "Fita", "quantidade": None},
                                     {"produto": "Fita", "quantidade": ""}, {"produto": "Fita", "quantidade": "abc"},
                                     {"produto": "Fita", "quantidade": True}, {"produto": "Fita", "quantidade": [3]},
                                     {"produto": "Fita", "quantidade": "Infinity"}, {"produto": "Fita", "quantidade": -4},
                                     {"produto": "", "quantidade": 50}, None, 7]},
    {"data": "2026-12-01", "itens": [{"produto": "Sacola kraft", "quantidade": 300.0, "unidade": "un"}]},
]


class TestItemAntigoSoComNome(unittest.TestCase):
    """Correção do revisor (15h26): pedido antigo, só com o nome do produto, não pode quebrar a conta."""

    def test_pedido_antigo_so_com_nome_em_texto(self):
        ps = [{"data": "2026-11-01", "itens": ["Papel de seda", "Fita"]}]
        self.assertEqual(giro.giro_por_produto(ps, "2026-12-08", u.dias_entre), [])

    def test_quantidade_vazia_ou_nao_numerica(self):
        for q in (None, "", "  ", "abc", "nan", "Infinity", True, [3], {}, 0, -2):
            ps = [{"data": "2026-11-01", "itens": [{"produto": "Fita", "quantidade": q}]},
                  {"data": "2026-11-20", "itens": [{"produto": "Fita"}]}]
            self.assertEqual(giro.giro_por_produto(ps, "2026-12-08", u.dias_entre), [], repr(q))

    def test_mistura_de_antigo_e_novo(self):
        g = {x["produto"]: x for x in giro.giro_por_produto(MISTURA, "2026-12-08", u.dias_entre)}
        self.assertEqual(sorted(g), ["Caixa para presente", "Sacola kraft"])
        caixa = g["Caixa para presente"]
        # 200 caixas em 2 meses de casa (09/10 até 08/12): 100 por mês; "100" em texto conta como número
        self.assertEqual((caixa["meses"], caixa["pedidos"], caixa["total_12m"], caixa["por_mes"]), (2, 2, 200, 100))
        self.assertEqual((g["Sacola kraft"]["por_mes"], g["Sacola kraft"]["ultima_rotulo"]), (None, "300"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_paridade_com_a_demonstracao(self):
        casos = [MISTURA, [{"data": "2026-11-01", "itens": ["Papel de seda"]}],
                 [ped(d, 200) for d in ("2025-12-10", "2026-04-10", "2026-08-10")] + MISTURA]
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "giro_runner.js")
        saida = subprocess.run(["node", script], input=json.dumps({"hoje": "2026-12-08", "casos": casos}),
                               capture_output=True, text=True, timeout=60, check=True).stdout
        js = json.loads(saida)
        self.assertEqual(len(js), len(casos))
        for i, caso in enumerate(casos):
            self.assertEqual(json.loads(json.dumps(giro.giro_por_produto(caso, "2026-12-08", u.dias_entre))), js[i], i)


class TestFormaDoBlingReal(unittest.TestCase):
    def test_itens_do_pedido(self):
        resp = {"data": {"id": 1, "itens": [
            {"codigo": "SC-03", "descricao": "Caixa para presente", "quantidade": 100, "unidade": "un", "valor": 4.8,
             "produto": {"id": 77}},
            {"descricao": "", "codigo": ""}, "lixo",
            {"descricao": "Fita", "quantidade": "abc", "produto": {"id": 9}}]}}
        its = bling_api.itens_do_pedido(resp)
        self.assertEqual(its[0], {"codigo": "SC-03", "produto": "Caixa para presente", "quantidade": 100.0, "unidade": "un",
                                  "valor_unitario": 4.8})
        self.assertEqual((len(its), its[1]["codigo"], its[1]["quantidade"]), (2, "9", 0.0))
        self.assertEqual(bling_api.itens_do_pedido(None), [])


class TestFichaDaMarta(unittest.TestCase):
    def test_ficha_traz_ultimo_pedido_com_itens_e_giro_das_caixas(self):
        p = apoio.painel()
        st, f = apoio.chamar(p, "GET", "/api/clientes/1")
        self.assertEqual(st, 200)
        self.assertEqual(f["pessoa"], "Marta Lins")
        ult = {i["produto"]: i["quantidade"] for i in f["pedidos"]["ultimo"]["itens"]}
        self.assertEqual(ult["Caixa para presente"], 100)
        caixas = [g for g in f["pedidos"]["giro"] if g["produto"] == "Caixa para presente"][0]
        self.assertEqual((caixas["por_mes"], caixas["por_mes_rotulo"], caixas["total_12m"], caixas["meses"]),
                         (100, "100 por mês", 1200, 12))
        # 1.500 caixas pedidas na reunião contra o giro: 15 vezes
        self.assertEqual(1500 / caixas["por_mes"], 15)

    def test_simulado_devolve_itens_no_formato_do_conector(self):
        p = apoio.painel()
        for ped_ in p.con["pedidos"].listar_pedidos("2026-01-01"):
            for it in ped_["itens"]:
                self.assertEqual(set(it), {"codigo", "produto", "quantidade", "unidade", "valor_unitario"})
                self.assertGreater(it["quantidade"], 0)


if __name__ == "__main__":
    unittest.main()
