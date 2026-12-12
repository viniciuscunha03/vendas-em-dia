"""Sobra de 11/12 (tarefa 10): com a mesma hora de espera, a Caixa e Tarefas desempatavam diferente. Agora as duas
desempatam pela conversa. O teste iguala a hora da primeira mensagem sem resposta de todas as conversas e confere
que a ordem dos e-mails em Tarefas é a mesma da Caixa. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def ordens(p):
    caixa = [c["id"] for g in chamar(p, "GET", "/api/caixa")[1]["grupos"] if g["chave"] == "precisa" for c in g["conversas"]]
    hoje = [it["acao"]["conversa_id"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails"
            for it in b["itens"] if it["acao"].get("tipo") == "email"]
    return caixa, hoje


class TestDesempate(unittest.TestCase):
    def test_mesma_hora_mesma_ordem(self):
        p = apoio.painel()
        with p.reg.grupo("teste"):
            for m in p.reg.todos("mensagens", "minha=0", ()):
                p.reg.atualizar("mensagens", m["id"], {"quando": "2026-12-04T17:45"})
        caixa, hoje = ordens(p)
        self.assertGreaterEqual(len(hoje), 2)
        self.assertEqual([c for c in caixa if c in hoje], hoje)


if __name__ == "__main__":
    unittest.main()
