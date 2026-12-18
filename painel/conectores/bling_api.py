"""Bling real (API v3, só leitura). Vai fazer: ler os pedidos de venda pela API, com o token que a própria pessoa
guarda em privado/ (conectar_bling.py do projeto), sem CPF ou CNPJ, e devolver no mesmo formato do simulado.

Hoje só tem a forma dos itens (itens_do_pedido): converte a resposta de "ver um pedido de venda" para o formato
do painel. Não chama a rede e não usa conta. A listagem de pedidos do Bling não traz itens; eles vêm pedido a
pedido (agente-de-vendas/implantacao/guia-do-bling.md), por isso a ideia é guardar o histórico uma vez.

Campos lidos de cada item, todos "a confirmar" na referência oficial (https://developer.bling.com.br/referencia,
consulta GET /pedidos/vendas/{idPedidoVenda}), pois a página não pôde ser aberta em 08/12:
data.itens[].codigo, .descricao, .quantidade, .unidade, .valor (preço unitário) e .produto.id.
"""
from ._base import AindaNaoConectado
from .pedidos import FontePedidos, normalizar_item


def _numero(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def itens_do_pedido(resposta):
    """Itens no formato do painel a partir do JSON de um pedido de venda do Bling v3 (campos a confirmar).
    Item sem descrição e sem código é ignorado; quantidade que não é número vira 0."""
    dados = (resposta or {}).get("data") or {}
    saida = []
    for it in dados.get("itens") or []:
        if not isinstance(it, dict):
            continue
        produto = it.get("produto") if isinstance(it.get("produto"), dict) else {}
        codigo = str(it.get("codigo") or produto.get("id") or "")
        nome = str(it.get("descricao") or "").strip()
        if not nome and not codigo:
            continue
        saida.append(normalizar_item({"codigo": codigo, "produto": nome or codigo, "quantidade": _numero(it.get("quantidade")),
                                      "unidade": it.get("unidade") or "", "valor_unitario": _numero(it.get("valor"))}))
    return saida


class Adaptador(FontePedidos):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def listar_pedidos(self, desde):
        raise AindaNaoConectado(self.sistema)

    def tabela_de_precos(self):
        raise AindaNaoConectado(self.sistema)  # tarefa 18, etapa 8: preço e estoque do Bling, só leitura (a confirmar na documentação)
