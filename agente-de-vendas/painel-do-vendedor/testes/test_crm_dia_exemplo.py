"""Tarefa 15, rodada das 5h de 11/12 (vendedora, 04h18): a base de clientes não tem contato nem reunião depois do
dia de exemplo do painel (07/12). Antes, 6 contatos tinham data de 08/12 e 09/12 e ficavam de fora do último contato."""
import csv
import os
import unittest

from testes import apoio

HIST = os.path.join(apoio.RAIZ, "dados", "crm", "historico.csv")


class TestHistoricoNoDiaDeExemplo(unittest.TestCase):
    def test_nada_depois_do_dia_de_exemplo(self):
        hoje = apoio.painel().hoje()
        self.assertEqual(hoje, "2026-12-07")
        with open(HIST, encoding="utf-8") as f:
            depois = [(l["id"], l["data"]) for l in csv.DictReader(f) if l["data"] > hoje]
        self.assertEqual(depois, [])

    def test_contato_novo_vira_ultimo_contato(self):
        # Marcos respondeu a pesquisa (nota 4) dois dias antes do dia de exemplo: é o último contato dele
        st, r = apoio.chamar(apoio.painel(), "GET", "/api/clientes")
        m = [x for x in r["clientes"] if x["pessoa"] == "Marcos Vieira"][0]
        self.assertEqual(m["ultimo_contato"], "2026-12-05")


if __name__ == "__main__":
    unittest.main()
