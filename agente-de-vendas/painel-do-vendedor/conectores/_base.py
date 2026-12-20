"""Peças comuns aos conectores: o que cada tipo de sistema lê, grava e passa pela IA (texto da tela Conexões),
e o adaptador "desligado". O painel nunca importa um adaptador direto: usa conectores.carregar()."""
import json
import os

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "descricoes.json"), encoding="utf-8") as _f:
    DESCRICOES = json.load(_f)


def descricao(tipo):
    d = DESCRICOES[tipo]
    return d["sistema"], d["le"], d["grava"], d["ia"], d["passos"]


class Desligado:
    """Adaptador usado quando a configuração diz "desligado": não lê nem grava nada."""
    estado = "desligado"

    def __init__(self, tipo, **_):
        self.tipo = tipo

    def __getattr__(self, nome):
        # listar_* devolve lista vazia; qualquer ação de gravar avisa que está desligado
        if nome.startswith("listar"):
            return lambda *a, **k: []
        def recusar(*a, **k):
            raise ConectorDesligado(self.tipo)
        return recusar


class ConectorDesligado(Exception):
    def __init__(self, tipo):
        super().__init__("Conexão desligada: " + tipo)
        self.tipo = tipo


class AindaNaoConectado(NotImplementedError):
    """Lançada pelos adaptadores reais enquanto a conexão não foi implementada."""
    def __init__(self, sistema):
        super().__init__(sistema + " ainda não está conectado. Veja docs/conexoes.md.")
