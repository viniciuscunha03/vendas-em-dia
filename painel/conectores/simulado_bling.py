"""Bling simulado: devolve os pedidos fictícios de dados/ficticios.json. Sem rede."""
from .pedidos import FontePedidos


class Adaptador(FontePedidos):
    estado = "simulado"

    def __init__(self, ficticios=None, **_):
        self._pedidos = list((ficticios or {}).get("bling", {}).get("pedidos", []))

    def listar_pedidos(self, desde):
        return [dict(p) for p in self._pedidos if p["data"] >= desde]
