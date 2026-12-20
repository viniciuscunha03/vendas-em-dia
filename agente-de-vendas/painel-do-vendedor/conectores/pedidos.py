"""Interface de pedidos de venda (hoje: Bling). Só leitura."""
from ._base import descricao


def normalizar_item(it):
    """Item de pedido no formato do painel: {codigo, produto, quantidade, unidade, valor_unitario}.
    Aceita o formato antigo (só o nome do produto, sem quantidade)."""
    if isinstance(it, str):
        return {"codigo": "", "produto": it, "quantidade": 0, "unidade": "", "valor_unitario": 0}
    return {"codigo": str(it.get("codigo") or ""), "produto": str(it.get("produto") or ""),
            "quantidade": float(it.get("quantidade") or 0), "unidade": str(it.get("unidade") or ""),
            "valor_unitario": float(it.get("valor_unitario") or 0)}


class FontePedidos:
    sistema, le, grava, ia, passos = descricao("pedidos")
    estado = "desligado"

    def listar_pedidos(self, desde):
        """Pedidos com data a partir de `desde` (AAAA-MM-DD). Cada um:
        {bling_id, numero, cliente_bling_id, data, valor, situacao, itens}. Nunca devolve documento.
        `itens` é uma lista de {codigo, produto, quantidade, unidade, valor_unitario} (veja normalizar_item)."""
        raise NotImplementedError

    def tabela_de_precos(self):
        """Tabela de preços em vigor (tarefa 18): {"em": AAAA-MM-DD, "itens": [{codigo, produto, unidade, preco_centavos}]}.
        Só leitura. O painel nunca inventa preço: produto fora da tabela trava a proposta."""
        raise NotImplementedError
