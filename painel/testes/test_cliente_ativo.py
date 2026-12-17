"""Tarefa 1, etapa 7: cliente ativo e cliente parado com a mesma régua no painel e no agente de vendas. E, em Números, a linha
do retorno diz quando ela só tentou (usuária de teste, 17/12)."""
import importlib.util
import os
import shutil
import sys
import unittest

from servidor import util as u
from servidor.nucleo import pedido_recente
from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

HOJE = "2026-12-07"


def nucleo_do_agente():
    """scripts/vendas_core.py do agente de vendas, sem misturar a pasta dele com a do painel."""
    c = os.path.join(os.path.dirname(apoio.RAIZ), "agente-de-vendas", "scripts", "vendas_core.py")
    spec = importlib.util.spec_from_file_location("vendas_core_do_agente", c)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


class TestClienteAtivo(unittest.TestCase):
    def test_mesma_regua_do_agente(self):
        vc = nucleo_do_agente()
        padrao = {k: v for k, v, *_ in next(x for x in vars(vc).values() if isinstance(x, (list, tuple)) and any(isinstance(i, tuple) and i[0] == "dias_cliente_ativo" for i in x))}
        n = apoio.painel().regras["dias_parado"]
        self.assertEqual((padrao["dias_cliente_ativo"], padrao["dias_parado"]), (n, n))
        for dias in (-1, 0, 1, n - 1, n, n + 1, 400):
            self.assertEqual(pedido_recente(u.mais_dias(HOJE, -dias), HOJE, n), vc.nos_ultimos(dias, n), dias)

    def test_no_dia_60_deixa_de_ser_ativo_e_vira_parado(self):
        """Antes, com 60 dias certos, o painel dizia ativo e o agente dizia parado."""
        for dias, ativo in ((59, True), (60, False)):
            p = apoio.painel()
            with p.reg.sem_diario():
                for x in p.pedidos_de(13):
                    p.reg.atualizar("pedidos", x["id"], {"data": min(x["data"], u.mais_dias(HOJE, -dias))})
                p.reg.atualizar("pedidos", p.ultimo_pedido(13)["id"], {"data": u.mais_dias(HOJE, -dias)})
                p.reg.atualizar("contatos", 13, {"proximo_passo": "", "proximo_data": "", "proximo_desde": "2026-11-01T09:00"})
            numeros = chamar(p, "GET", "/api/numeros")[1]["numeros"]
            faltam = [c["id"] for c in next(x for x in numeros if x["nome"] == "Compraram no mês")["faltam"]]
            parados = [i["acao"]["contato_id"] for b in p.plano_hoje()["blocos"] if b["categoria"] == "cliente_parado" for i in b["itens"]]
            self.assertEqual((13 in faltam, 13 in parados), (ativo, not ativo), dias)


class TestTentativaEmNumeros(unittest.TestCase):
    PASSOS = [["POST", "/api/clientes/%d/registrar" % c, {"tipo": "ligacao", "resultado": r, "texto": ""}] for c, r in ((22, "sem_resposta"), (4, "sem_resposta"), (16, "respondeu"))]

    def test_a_linha_diz_que_ela_so_tentou(self):
        p = apoio.painel()
        for x in self.PASSOS:
            self.assertEqual(chamar(p, *x)[0], 200)
        itens = next(n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Retornos em dia")["itens"]
        s = {x["contato_id"]: x["situacao"] for x in itens}
        self.assertEqual((s[22], s[4], s[16]), ("Em dia: tentou, sem resposta", "Tentou em 07/12, depois do dia: não conta como em dia", "Em dia"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        p = apoio.painel()
        passos = self.PASSOS + [["GET", "/api/numeros"]]
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
