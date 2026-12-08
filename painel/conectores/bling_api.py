"""Bling real (API v3, só leitura). Vai fazer: ler os pedidos de venda pela API, com o token que a própria pessoa
guarda em privado/ (conectar_bling.py do projeto), sem CPF ou CNPJ, e devolver no mesmo formato do simulado."""
from ._base import AindaNaoConectado
from .pedidos import FontePedidos


class Adaptador(FontePedidos):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def listar_pedidos(self, desde):
        raise AindaNaoConectado(self.sistema)
