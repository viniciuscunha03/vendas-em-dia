"""Interface de pedidos de venda (hoje: Bling). Só leitura."""
from ._base import descricao


class FontePedidos:
    sistema, le, grava, ia, passos = descricao("pedidos")
    estado = "desligado"

    def listar_pedidos(self, desde):
        """Pedidos com data a partir de `desde` (AAAA-MM-DD). Cada um:
        {bling_id, numero, cliente_bling_id, data, valor, situacao, itens}. Nunca devolve documento."""
        raise NotImplementedError
