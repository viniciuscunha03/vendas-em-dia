"""Giro por produto de um cliente, para a ficha "antes de ligar" (tarefa 12). Só contas, sem dado pessoal.

REGRA DO GIRO (a mesma em web/demo/backend-demo.js):
- Janela: pedidos dos últimos 365 dias até hoje (a mesma janela do "total em 12 meses" da ficha).
- Giro de um produto = soma das quantidades desse produto na janela, dividida pelos meses de histórico.
- Meses sem compra CONTAM, como zero: quem leva 200 a cada dois meses gira 100 por mês. É o que a loja
  consome, e é com isso que se compara um pedido fora do normal (1.500 caixas contra 100 por mês).
- Meses de histórico = dias do primeiro pedido do cliente na janela (de qualquer produto) até hoje, divididos
  por 30,4375 e arredondados para cima; no mínimo 1 e no máximo 12. Assim cliente novo, com 2 meses de casa,
  não parece girar menos do que gira.
- O giro é arredondado para o inteiro mais próximo (meio para cima) e só aparece com pelo menos 2 pedidos do
  produto na janela; com 1 pedido só ainda não há giro, só a última quantidade.
- Pedido sem quantidade (formato antigo, só o nome) não entra na conta: item que é só texto, item sem
  "quantidade", com quantidade vazia (None, "") ou que não é número, zero, negativa ou infinita é ignorado,
  sem erro. Quantidade escrita como texto numérico ("100") conta, como na demonstração.
"""
import math

DIAS_MES = 30.4375


def _redondo(x):
    return int(math.floor(x + 0.5))


def numero_rotulo(n):
    """1500 vira "1.500"; 2,5 vira "2,5"."""
    if n == int(n):
        return "{:,}".format(int(n)).replace(",", ".")
    return ("%.1f" % n).replace(".", ",")


def _quantidade(it):
    """Quantidade do item como número, ou 0 se não der para usar (item antigo só com o nome, vazio, texto)."""
    if not isinstance(it, dict):
        return 0
    q = it.get("quantidade")
    if isinstance(q, bool) or q is None:
        return 0
    if not isinstance(q, (int, float)):
        try:
            q = float(str(q).strip())
        except ValueError:
            return 0
        if math.isfinite(q) and q == int(q):
            q = int(q)
    if not math.isfinite(q) or q <= 0:
        return 0
    return q


def giro_por_produto(pedidos, hoje, dias_entre):
    """pedidos: [{data, itens: [{produto, quantidade, unidade, ...}]}] em qualquer ordem.
    Devolve a lista por produto, do mais girado para o menos."""
    janela = sorted([p for p in pedidos if 0 <= dias_entre(p["data"], hoje) <= 365], key=lambda p: p["data"])
    if not janela:
        return []
    meses = min(12, max(1, int(math.ceil(dias_entre(janela[0]["data"], hoje) / DIAS_MES))))
    por = {}
    for p in janela:
        for it in p["itens"]:
            q = _quantidade(it)
            if q <= 0 or not it.get("produto"):
                continue
            g = por.setdefault(it["produto"], {"produto": it["produto"], "unidade": it.get("unidade", ""), "total": 0, "pedidos": 0})
            g["total"] += q
            g["pedidos"] += 1
            g["ultima_quantidade"] = q
            g["ultima_data"] = p["data"]
    saida = []
    for g in por.values():
        media = _redondo(g["total"] / meses) if g["pedidos"] >= 2 else None
        saida.append({"produto": g["produto"], "unidade": g["unidade"], "pedidos": g["pedidos"], "meses": meses,
                      "total_12m": g["total"], "total_rotulo": numero_rotulo(g["total"]),
                      "por_mes": media, "por_mes_rotulo": (numero_rotulo(media) + " por mês") if media is not None else "",
                      "ultima_quantidade": g["ultima_quantidade"], "ultima_rotulo": numero_rotulo(g["ultima_quantidade"]),
                      "ultima_data": g["ultima_data"]})
    saida.sort(key=lambda g: (-(g["por_mes"] if g["por_mes"] is not None else -1), g["produto"]))
    return saida
