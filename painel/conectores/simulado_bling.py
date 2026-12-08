"""Bling simulado: devolve os pedidos fictícios de dados/ficticios.json, com os itens. Sem rede."""
from .pedidos import FontePedidos, normalizar_item


class Adaptador(FontePedidos):
    estado = "simulado"

    def __init__(self, ficticios=None, **_):
        self._pedidos = list((ficticios or {}).get("bling", {}).get("pedidos", []))

    def listar_pedidos(self, desde):
        return [dict(p, itens=[normalizar_item(i) for i in p.get("itens", [])]) for p in self._pedidos if p["data"] >= desde]
