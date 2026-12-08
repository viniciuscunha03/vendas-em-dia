#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
placar.py: calcula os números do mês, cada um com a definição escrita ao lado.

Convenções (iguais para todos os números):
  - Só conta pedido válido (situação na lista situacoes_validas). Cancelado nunca conta.
  - "Mês" é o mês de referência inteiro, do dia 1 ao último dia.
  - "12 meses" são os 12 meses de calendário que terminam no mês de referência
    (para 11/2026: de 01/12/2025 a 30/11/2026).
  - "Nos últimos N dias até a data D" quer dizer 0 <= (D - data do pedido) < N.
  - Número que não dá para calcular aparece como "não medido", com o motivo. Nada é estimado.

O arquivo JSON gerado aqui serve como medição de partida (--partida) ou como mês
anterior (--anterior) em uma rodada futura.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, timedelta
from statistics import median

import vendas_core as vc

ROTEIROS = ("lojistas", "consumidor", "ambos")


def _pct(parte: int, todo: int):
    return round(parte * 100.0 / todo, 1) if todo else None


def calcular_placar(pedidos, base: dict, mes_inicio: date, mes_fim: date,
                    roteiro: str = "ambos", config: dict = None, avisos_iniciais=None) -> dict:
    """Calcula o placar. `pedidos` pode ser None (aí só saem os números da base)."""
    cfg = dict(config or base["config"])
    dias_ativo = cfg["dias_cliente_ativo"]
    dias_parado = cfg["dias_parado"]
    janela = cfg["janela_historico_dias"]
    dias_reat = cfg["dias_reativacao"]
    avisos = list(avisos_iniciais or []) + list(base.get("avisos", []))
    tem_pedidos = pedidos is not None
    ini12 = vc.somar_meses(mes_inicio, -11)
    periodo12 = f"{vc.fmt_data(ini12)} a {vc.fmt_data(mes_fim)}"
    periodo_mes = f"{vc.fmt_data(mes_inicio)} a {vc.fmt_data(mes_fim)}"
    SEM_PEDIDOS = "os pedidos não foram informados nesta rodada (--pedidos)"

    resolvedor = vc.Resolvedor(pedidos or [], base["clientes"])
    validos = {}
    for p in pedidos or []:
        if p["status"] == "valido":
            validos.setdefault(p["chave"], []).append(p)
    for lista in validos.values():
        lista.sort(key=lambda p: (p["data"], p["id"]))
    nome_de = {}
    for p in sorted(pedidos or [], key=lambda p: p["data"]):
        if p["cliente"]:
            nome_de[p["chave"]] = p["cliente"]

    indicadores = {}

    def por(chave, rotulo, grupo, valor, unidade, definicao, nao_medido=None, extra=None):
        ind = {"rotulo": rotulo, "grupo": grupo, "valor": valor, "unidade": unidade, "definicao": definicao}
        if valor is None:
            ind["situacao"] = "não medido"
            ind["motivo_nao_medido"] = nao_medido or "sem dados no período"
        if extra:
            ind.update(extra)
        indicadores[chave] = ind

    # ------------------------------------------------------------------ #
    # Números de pedidos
    # ------------------------------------------------------------------ #
    ativos, compraram, com_pedido_12m, com_2_ou_mais_12m = set(), set(), set(), set()
    pedidos_12m_dos_ativos = 0
    intervalos = []
    clientes_com_intervalo = 0
    if tem_pedidos:
        for chave, lista in validos.items():
            ate_fim = [p for p in lista if p["data"] <= mes_fim]
            if any(vc.nos_ultimos((mes_fim - p["data"]).days, dias_ativo) for p in ate_fim):
                ativos.add(chave)
            if any(mes_inicio <= p["data"] <= mes_fim for p in ate_fim):
                compraram.add(chave)
            em12 = [p for p in ate_fim if p["data"] >= ini12]
            if em12:
                com_pedido_12m.add(chave)
            if len(em12) >= 2:
                com_2_ou_mais_12m.add(chave)
            if chave in ativos:
                pedidos_12m_dos_ativos += len(em12)
                dias = sorted({p["data"] for p in em12})
                if len(dias) >= 2:
                    clientes_com_intervalo += 1
                    intervalos.extend((b - a).days for a, b in zip(dias, dias[1:]))

    def_ativos = (f"Clientes diferentes com pelo menos um pedido válido nos últimos {dias_ativo} dias, "
                  f"contados até {vc.fmt_data(mes_fim)} (último dia do mês).")
    def_compraram = f"Clientes diferentes com pelo menos um pedido válido de {periodo_mes}."
    def_freq = (f"Pedidos válidos de {periodo12} (12 meses) feitos pelos clientes ativos, "
                "divididos pelo número de clientes ativos.")
    def_interv = (f"Mediana dos dias entre um pedido e o seguinte, de {periodo12}, só dos clientes ativos "
                  "com pedidos válidos em 2 ou mais dias diferentes. Pedidos no mesmo dia contam como um.")
    def_recompra = (f"Clientes com 2 ou mais pedidos válidos de {periodo12} (12 meses), divididos pelos "
                    "clientes com pelo menos 1 pedido válido no mesmo período.")

    if roteiro in ("lojistas", "ambos"):
        g = "Roteiro lojistas"
        if tem_pedidos:
            por("clientes_ativos", "Clientes ativos", g, len(ativos), "clientes", def_ativos)
            por("clientes_que_compraram_no_mes", "Clientes que compraram no mês", g, len(compraram), "clientes", def_compraram)
            por("frequencia_media_pedidos_12m", "Frequência de compra: pedidos por cliente ativo em 12 meses", g,
                round(pedidos_12m_dos_ativos / len(ativos), 2) if ativos else None, "pedidos por cliente",
                def_freq, "não há cliente ativo no período",
                {"pedidos_considerados": pedidos_12m_dos_ativos, "clientes_considerados": len(ativos)})
            por("intervalo_mediano_entre_pedidos_dias", "Frequência de compra: intervalo mediano entre pedidos", g,
                round(float(median(intervalos)), 1) if intervalos else None, "dias",
                def_interv, "nenhum cliente ativo tem pedidos em 2 ou mais dias diferentes no período",
                {"clientes_considerados": clientes_com_intervalo, "intervalos_considerados": len(intervalos)})
        else:
            por("clientes_ativos", "Clientes ativos", g, None, "clientes", def_ativos, SEM_PEDIDOS)
            por("clientes_que_compraram_no_mes", "Clientes que compraram no mês", g, None, "clientes", def_compraram, SEM_PEDIDOS)
            por("frequencia_media_pedidos_12m", "Frequência de compra: pedidos por cliente ativo em 12 meses", g, None, "pedidos por cliente", def_freq, SEM_PEDIDOS)
            por("intervalo_mediano_entre_pedidos_dias", "Frequência de compra: intervalo mediano entre pedidos", g, None, "dias", def_interv, SEM_PEDIDOS)

    # ------------------------------------------------------------------ #
    # Números que saem sempre
    # ------------------------------------------------------------------ #
    g = "Sempre"
    contatos_mes = [c for c in base["contatos"] if mes_inicio <= c["data_contato"] <= mes_fim]
    respondidos = sum(1 for c in contatos_mes if c["respondeu"])

    def_reat = (f"Clientes diferentes que estavam parados na data de um contato registrado na base "
                f"(último pedido válido antes do contato feito há {dias_parado} dias ou mais, e dentro de "
                f"{janela} dias) e cujo primeiro pedido válido depois desse contato saiu em até {dias_reat} dias "
                f"e com data de {periodo_mes}. O contato pode ter sido feito no mês anterior.")
    detalhes_reat = []
    if tem_pedidos:
        reativados = {}
        for c in sorted(base["contatos"], key=lambda c: (c["data_contato"], c["linha"])):
            dc = c["data_contato"]
            if not (mes_inicio - timedelta(days=dias_reat) <= dc <= mes_fim):
                continue
            chave = resolvedor.chave(c["contato_id"], c["cliente"])
            if chave in reativados:
                continue
            lista = validos.get(chave) or []
            antes = [p for p in lista if p["data"] < dc]
            if not antes:
                continue
            dias_sem = (dc - antes[-1]["data"]).days
            if dias_sem < dias_parado or not vc.nos_ultimos(dias_sem, janela):
                continue  # não estava parado na data do contato
            depois = [p for p in lista if p["data"] >= dc]
            if not depois:
                continue
            primeiro = depois[0]
            if (primeiro["data"] - dc).days <= dias_reat and mes_inicio <= primeiro["data"] <= mes_fim:
                reativados[chave] = {
                    "cliente": nome_de.get(chave) or c["cliente"],
                    "contato_id": vc.id_para_saida(chave),
                    "data_contato": dc.isoformat(),
                    "dias_sem_pedido_no_contato": dias_sem,
                    "data_pedido": primeiro["data"].isoformat(),
                    "dias_ate_o_pedido": (primeiro["data"] - dc).days,
                    "valor_pedido": vc.dinheiro(primeiro["total"]),
                }
        detalhes_reat = sorted(reativados.values(), key=lambda d: (d["data_pedido"], d["cliente"]))
        por("clientes_reativados_no_mes", "Clientes reativados no mês", g, len(reativados), "clientes", def_reat)
    else:
        por("clientes_reativados_no_mes", "Clientes reativados no mês", g, None, "clientes", def_reat, SEM_PEDIDOS)

    por("contatos_feitos_no_mes", "Contatos feitos no mês", g, len(contatos_mes), "contatos",
        f"Linhas da aba Contatos com data_contato de {periodo_mes}.")
    por("taxa_de_resposta", "Taxa de resposta", g, _pct(respondidos, len(contatos_mes)), "%",
        "Contatos do mês com respondeu = sim, divididos por todos os contatos do mês. Vazio conta como não.",
        "não há contato registrado no mês",
        {"respondidos": respondidos, "contatos": len(contatos_mes)})

    # ------------------------------------------------------------------ #
    # Roteiro consumidor
    # ------------------------------------------------------------------ #
    if roteiro in ("consumidor", "ambos"):
        g = "Roteiro consumidor"
        novos = [c for c in contatos_mes if c["motivo"] == "novo contato"]
        novos_resp = sum(1 for c in novos if c["respondeu"])
        por("contatos_novos_no_mes", "Contatos novos no mês", g, len(novos), "contatos",
            f'Linhas da aba Contatos com motivo "novo contato" e data_contato de {periodo_mes}.')
        por("taxa_de_resposta_contatos_novos", "Taxa de resposta dos contatos novos", g,
            _pct(novos_resp, len(novos)), "%",
            'Contatos novos do mês com respondeu = sim, divididos por todos os contatos novos do mês.',
            "não há contato novo registrado no mês",
            {"respondidos": novos_resp, "contatos": len(novos)})
        if tem_pedidos:
            por("recompra", "Recompra", g, _pct(len(com_2_ou_mais_12m), len(com_pedido_12m)), "%",
                def_recompra, "não há pedido válido no período",
                {"clientes_com_2_ou_mais_pedidos": len(com_2_ou_mais_12m), "clientes_com_pedido": len(com_pedido_12m)})
        else:
            por("recompra", "Recompra", g, None, "%", def_recompra, SEM_PEDIDOS)

        def_tempo = ("Mediana, em minutos, entre recebido_em e respondido_em dos contatos do mês que têm "
                     "os dois horários preenchidos (colunas opcionais da aba Contatos).")
        tempos = []
        if base.get("tem_colunas_horario"):
            for c in contatos_mes:
                a, b = c.get("recebido_em"), c.get("respondido_em")
                if a and b and b >= a:
                    tempos.append((b - a).total_seconds() / 60.0)
        if tempos:
            por("tempo_de_resposta_minutos", "Tempo de resposta", g, round(float(median(tempos)), 1), "minutos",
                def_tempo, extra={"contatos_considerados": len(tempos)})
        else:
            motivo = ("a base não tem horário registrado (colunas recebido_em e respondido_em)"
                      if not base.get("tem_colunas_horario")
                      else "nenhum contato do mês tem os dois horários preenchidos")
            por("tempo_de_resposta_minutos", "Tempo de resposta", g, None, "minutos", def_tempo, motivo)

    if tem_pedidos and not any(mes_inicio <= p["data"] <= mes_fim for lista in validos.values() for p in lista):
        avisos.append(f"Não há pedido válido de {periodo_mes}. Confira se os pedidos do mês foram baixados.")
    if not contatos_mes:
        avisos.append(f"Não há contato registrado na base de {periodo_mes}.")

    return {
        "mes": f"{mes_inicio.year:04d}-{mes_inicio.month:02d}",
        "periodo": {"inicio": mes_inicio.isoformat(), "fim": mes_fim.isoformat(),
                    "inicio_12_meses": ini12.isoformat()},
        "roteiro": roteiro,
        "parametros": {
            "dias_cliente_ativo": dias_ativo, "dias_parado": dias_parado,
            "janela_historico_dias": janela, "dias_reativacao": dias_reat,
            "situacoes_validas": cfg.get("situacoes_validas", []),
            "situacoes_canceladas": cfg.get("situacoes_canceladas", []),
        },
        "indicadores": indicadores,
        "detalhes": {"clientes_reativados": detalhes_reat},
        "avisos": avisos,
    }


def _ler_medicao(caminho: str, nome: str) -> dict:
    """Lê uma medição anterior: saída do placar.py, {"indicadores": {...}} ou {"chave": número}."""
    if not os.path.isfile(caminho):
        raise vc.ErroVendas(f'Arquivo de {nome} não encontrado: "{caminho}".')
    try:
        with open(caminho, "r", encoding="utf-8-sig") as f:
            obj = json.load(f)
    except json.JSONDecodeError as e:
        raise vc.ErroVendas(f'O arquivo de {nome} "{caminho}" não é um JSON válido (linha {e.lineno}).') from None
    if not isinstance(obj, dict):
        raise vc.ErroVendas(f'O arquivo de {nome} "{caminho}" precisa ser um objeto JSON com os indicadores.')
    fonte = obj.get("indicadores", obj)
    if not isinstance(fonte, dict):
        raise vc.ErroVendas(f'No arquivo de {nome} "{caminho}", "indicadores" precisa ser um objeto.')
    valores = {}
    for chave, v in fonte.items():
        if isinstance(v, dict):
            v = v.get("valor")
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            valores[chave] = v
    rotulo = obj.get("mes") or obj.get("data_da_medicao") or obj.get("data") or ""
    return {"valores": valores, "referencia": str(rotulo)}


def aplicar_comparacao(placar: dict, medicao: dict, campo: str):
    """Acrescenta antes / depois / diferença em cada indicador. campo: 'partida' ou 'mes_anterior'."""
    placar.setdefault("comparacoes", {})[campo] = {"referencia": medicao["referencia"]}
    for chave, ind in placar["indicadores"].items():
        antes = medicao["valores"].get(chave)
        depois = ind["valor"]
        comp = {"antes": antes, "depois": depois, "diferenca": None}
        if antes is not None and depois is not None:
            comp["diferenca"] = round(depois - antes, 2)
            if ind["unidade"] == "%":
                comp["unidade_da_diferenca"] = "pontos percentuais"
        else:
            comp["observacao"] = ("sem valor na medição anterior" if antes is None else "não medido neste mês")
        ind[campo] = comp


def _fmt_valor(v, unidade: str) -> str:
    if v is None:
        return "não medido"
    if unidade == "%":
        return vc.fmt_numero(v, 1) + "%"
    return f"{vc.fmt_numero(v)} {unidade}"


def texto_resumo(r: dict) -> str:
    ini = vc.ler_data(r["periodo"]["inicio"])
    fim = vc.ler_data(r["periodo"]["fim"])
    linhas = [f"PLACAR DE {vc.MESES[ini.month - 1].upper()} DE {ini.year} ({vc.fmt_data(ini)} a {vc.fmt_data(fim)})"]
    grupo = None
    for ind in r["indicadores"].values():
        if ind["grupo"] != grupo:
            grupo = ind["grupo"]
            linhas += ["", grupo.upper()]
        valor = _fmt_valor(ind["valor"], ind["unidade"])
        if ind["valor"] is None:
            valor += f" ({ind['motivo_nao_medido']})"
        linhas.append(f"- {ind['rotulo']}: {valor}")
        linhas.append(f"    Como se conta: {ind['definicao']}")
        for campo, nome in (("partida", "Medição de partida"), ("mes_anterior", "Mês anterior")):
            comp = ind.get(campo)
            if not comp:
                continue
            ref = r["comparacoes"][campo]["referencia"]
            ref = f" ({ref})" if ref else ""
            if comp["diferenca"] is None:
                linhas.append(f"    {nome}{ref}: antes {_fmt_valor(comp['antes'], ind['unidade'])}, "
                              f"depois {_fmt_valor(comp['depois'], ind['unidade'])}, diferença não calculada ({comp['observacao']})")
            else:
                d = comp["diferenca"]
                sinal = "+" if d > 0 else ""
                un = " pontos percentuais" if ind["unidade"] == "%" else ""
                linhas.append(f"    {nome}{ref}: antes {_fmt_valor(comp['antes'], ind['unidade'])}, "
                              f"depois {_fmt_valor(comp['depois'], ind['unidade'])}, diferença {sinal}{vc.fmt_numero(d)}{un}")
    reat = r["detalhes"]["clientes_reativados"]
    if reat:
        linhas += ["", "CLIENTES REATIVADOS (para conferência)"]
        for d in reat:
            linhas.append(f"- {d['cliente']}: contato em {vc.fmt_data(vc.ler_data(d['data_contato']))}, "
                          f"pedido em {vc.fmt_data(vc.ler_data(d['data_pedido']))} "
                          f"({vc.plural(d['dias_ate_o_pedido'], 'dia', 'dias')} depois)")
    if r["avisos"]:
        linhas += ["", "AVISOS"]
        linhas.extend(f"- {a}" for a in r["avisos"])
    linhas += ["", "O placar mostra o que foi medido. Ele não prova que a rotina causou a mudança."]
    return "\n".join(linhas)


def principal():
    p = argparse.ArgumentParser(
        description=(
            "Calcula o placar do mês, com a definição de cada número escrita ao lado.\n"
            "Lê a base de acompanhamento (.xlsx) e, se informados, os pedidos (JSON do conector do Bling ou CSV).\n"
            "Sem os pedidos, só saem os números que dependem da base; os outros aparecem como não medido."
        ),
        epilog=(
            "Exemplos:\n"
            "  python3 placar.py --pedidos dados/pedidos/ --base base/base-de-acompanhamento.xlsx --mes 2026-11\n"
            "  python3 placar.py --pedidos pedidos.csv --base base.xlsx --mes 11/2026 --roteiro lojistas \\\n"
            "      --partida medicao-de-partida.json --anterior placar-2026-10.json\n"
            "O arquivo de partida pode ser a saída deste script em outra rodada, ou um JSON simples como\n"
            '  {"data_da_medicao": "2026-09-30", "clientes_ativos": 41, "clientes_que_compraram_no_mes": 18}'
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--base", required=True, metavar="ARQUIVO.xlsx", help="planilha da base de acompanhamento")
    p.add_argument("--pedidos", nargs="+", metavar="CAMINHO",
                   help="pasta com as páginas JSON do conector, ou arquivos .json/.csv de pedidos")
    p.add_argument("--mes", metavar="AAAA-MM", help="mês de referência (AAAA-MM ou MM/AAAA). Padrão: o mês passado")
    p.add_argument("--hoje", metavar="DATA",
                   help="data de hoje, usada para achar o mês passado quando --mes não é informado e para avisar quando o mês pedido ainda não terminou. Padrão: o relógio do computador")
    p.add_argument("--roteiro", choices=ROTEIROS, default="ambos",
                   help="quais números mostrar além dos que saem sempre (padrão: ambos)")
    p.add_argument("--partida", metavar="ARQUIVO.json", help="medição de partida, para mostrar antes, depois e diferença")
    p.add_argument("--anterior", metavar="ARQUIVO.json", help="placar do mês anterior, para a mesma comparação")
    p.add_argument("--saida", metavar="ARQUIVO.json", help="onde gravar o placar em JSON (padrão: placar-AAAA-MM.json na pasta atual)")
    vc.adicionar_argumentos_situacao(p)
    vc.adicionar_argumentos_csv(p)
    args = p.parse_args()

    d_hoje = vc.ler_data(args.hoje, "parâmetro --hoje") if args.hoje else date.today()
    if args.mes:
        ini, fim = vc.ler_mes(args.mes)
    else:
        ini = vc.somar_meses(d_hoje.replace(day=1), -1)
        fim = vc.ultimo_dia_do_mes(ini)

    base = vc.ler_base(args.base)
    cfg = dict(base["config"])
    if args.situacoes_validas is not None:
        cfg["situacoes_validas"] = vc.ler_lista_texto(args.situacoes_validas)
    if args.situacoes_canceladas is not None:
        cfg["situacoes_canceladas"] = vc.ler_lista_texto(args.situacoes_canceladas)

    pedidos, info, avisos = None, None, []
    if args.pedidos:
        pedidos, info = vc.ler_pedidos(args.pedidos, cfg["situacoes_validas"], cfg["situacoes_canceladas"],
                                       vc.mapa_csv_dos_argumentos(args))
        avisos = list(info["avisos"])
    if fim >= d_hoje:
        avisos.insert(0, f"O mês de {vc.MESES[ini.month - 1]} de {ini.year} ainda não terminou em {vc.fmt_data(d_hoje)}. "
                         "Os números são parciais e não valem como placar do mês.")
    partida = _ler_medicao(args.partida, "medição de partida") if args.partida else None
    anterior = _ler_medicao(args.anterior, "mês anterior") if args.anterior else None

    r = calcular_placar(pedidos, base, ini, fim, args.roteiro, cfg, avisos)
    if info:
        r["leitura_dos_pedidos"] = {k: v for k, v in info.items() if k != "avisos"}
    if partida:
        aplicar_comparacao(r, partida, "partida")
    if anterior:
        aplicar_comparacao(r, anterior, "mes_anterior")

    saida = args.saida or f"placar-{r['mes']}.json"
    vc.gravar_json(saida, r)
    print(texto_resumo(r))
    print()
    if info:
        print(f"Pedidos lidos: {info['pedidos']} ({info['validos']} válidos, {info['cancelados']} cancelados, "
              f"{info['duplicados_removidos']} repetidos removidos).")
    print(f"Placar gravado em: {saida}")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
