#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
resumo_periodo.py: conta o que está registrado na base de acompanhamento em um dia ou em uma semana.

Serve para o fechamento do dia e para a revisão da semana. O placar.py só calcula
o mês inteiro; este script cobre o dia e a semana, só com o que está na aba Contatos.

Ele responde, sempre com a definição de cada número ao lado:
  - quantos contatos foram registrados no período, por motivo, e quantos tiveram resposta;
  - quais retornos combinados estão vencidos, vencem hoje ou caem no período;
  - quais clientes estão sem próximo passo.

Com --cliente, mostra o histórico de um cliente só (últimos contatos e números de compra),
para preparar uma reunião.

Também informa a data e a hora de agora no horário de Brasília (--agora), para o
agente não depender do relógio do computador nem fazer conta de data de cabeça.

Só lê. Não grava nada na base. Usa o vendas_core.py do projeto para ler a planilha.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
               "sexta-feira", "sábado", "domingo"]
JANELA_SEM_PROXIMO_PASSO = 30


def agora_brasilia() -> datetime:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("America/Sao_Paulo"))
        except Exception:
            pass
    return datetime.now(timezone(timedelta(hours=-3)))


def info_agora() -> dict:
    a = agora_brasilia()
    segunda = a.date() - timedelta(days=a.weekday())
    return {
        "data": a.date().isoformat(),
        "data_por_extenso": a.strftime("%d/%m/%Y"),
        "dia_da_semana": DIAS_SEMANA[a.weekday()],
        "hora": a.strftime("%H:%M"),
        "fuso": "America/Sao_Paulo",
        "semana": {"segunda": segunda.isoformat(), "domingo": (segunda + timedelta(days=6)).isoformat()},
        "amanha": (a.date() + timedelta(days=1)).isoformat(),
        "proximo_dia_util": _proximo_dia_util(a.date()).isoformat(),
    }


def calendario(inicio: date, dias: int = 21) -> dict:
    """Lista os próximos dias com o dia da semana, para transformar "sexta que vem" em data sem fazer conta de cabeça."""
    dias = max(1, min(int(dias), 92))
    return {
        "a_partir_de": inicio.isoformat(),
        "dias": [
            {"data": (inicio + timedelta(days=i)).isoformat(),
             "data_por_extenso": (inicio + timedelta(days=i)).strftime("%d/%m/%Y"),
             "dia_da_semana": DIAS_SEMANA[(inicio + timedelta(days=i)).weekday()],
             "dias_a_partir_do_inicio": i}
            for i in range(dias)
        ],
        "observacao": "Feriados não são considerados.",
    }


def _ler_data_simples(texto: str) -> date:
    import re
    s = str(texto).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    raise ValueError(s)


def _proximo_dia_util(d: date) -> date:
    """Próximo dia de segunda a sexta. Não considera feriados."""
    x = d + timedelta(days=1)
    while x.weekday() >= 5:
        x += timedelta(days=1)
    return x


def resumir(base: dict, inicio: date, fim: date, hoje: date) -> dict:
    """Recebe a base já lida (vendas_core.ler_base) e devolve os números do período."""
    cfg = base.get("config", {})
    etapas_fora = {str(e).strip().lower() for e in cfg.get("etapas_fora_da_lista", ["Encerrado"])}
    contatos = sorted(base["contatos"], key=lambda c: (c["data_contato"], c["linha"]))

    def chave(c):
        return c["contato_id"] or ("nome:" + c["cliente"].strip().lower())

    no_periodo = [c for c in contatos if inicio <= c["data_contato"] <= fim]
    por_motivo = {}
    for c in no_periodo:
        por_motivo[c["motivo"] or "sem motivo"] = por_motivo.get(c["motivo"] or "sem motivo", 0) + 1

    ultimo = {}
    for c in contatos:
        if c["data_contato"] <= hoje:
            ultimo[chave(c)] = c

    def item(c, extra=None):
        d = {
            "contato_id": c["contato_id"], "cliente": c["cliente"], "data_contato": c["data_contato"].isoformat(),
            "motivo": c["motivo"], "etapa": c["etapa"], "respondeu": "sim" if c["respondeu"] else "não",
            "proximo_passo": c["proximo_passo"],
            "data_proximo_contato": c["data_proximo_contato"].isoformat() if c["data_proximo_contato"] else None,
        }
        d.update(extra or {})
        return d

    # Quem está marcado como não contatar na aba Clientes não aparece como retorno nem como pendência.
    nc_ids = {str(c.get("contato_id") or "").strip() for c in base.get("clientes", []) if c.get("nao_contatar")} - {""}
    nc_nomes = {_sem_acento(c.get("cliente")) for c in base.get("clientes", []) if c.get("nao_contatar")} - {""}
    fora_nao_contatar = 0

    vencidos, de_hoje, no_resto_do_periodo, sem_passo = [], [], [], []
    for c in ultimo.values():
        if c["etapa"].strip().lower() in etapas_fora:
            continue
        if (c["contato_id"] and c["contato_id"] in nc_ids) or _sem_acento(c["cliente"]) in nc_nomes:
            if c["data_proximo_contato"] is not None:
                fora_nao_contatar += 1
            continue
        prox = c["data_proximo_contato"]
        if prox is not None:
            if prox < hoje:
                vencidos.append(item(c, {"dias_de_atraso": (hoje - prox).days}))
            elif prox == hoje:
                de_hoje.append(item(c))
            elif prox <= fim:
                no_resto_do_periodo.append(item(c, {"dias_ate_la": (prox - hoje).days}))
        elif not c["proximo_passo"] and 0 <= (hoje - c["data_contato"]).days < JANELA_SEM_PROXIMO_PASSO:
            sem_passo.append(item(c, {"dias_desde_o_contato": (hoje - c["data_contato"]).days}))
    vencidos.sort(key=lambda i: -i["dias_de_atraso"])
    no_resto_do_periodo.sort(key=lambda i: i["data_proximo_contato"])
    sem_passo.sort(key=lambda i: -i["dias_desde_o_contato"])

    dias_com_registro = sorted({c["data_contato"].isoformat() for c in no_periodo})
    return {
        "hoje": hoje.isoformat(),
        "periodo": {"inicio": inicio.isoformat(), "fim": fim.isoformat(),
                    "dias": (fim - inicio).days + 1},
        "numeros": {
            "contatos_registrados": len(no_periodo),
            "clientes_contatados": len({chave(c) for c in no_periodo}),
            "contatos_com_resposta": sum(1 for c in no_periodo if c["respondeu"]),
            "contatos_sem_resposta_registrada": sum(1 for c in no_periodo if not c["respondeu"]),
            "dias_com_registro": len(dias_com_registro),
            "retornos_vencidos": len(vencidos),
            "retornos_de_hoje": len(de_hoje),
            "retornos_ate_o_fim_do_periodo": len(no_resto_do_periodo),
            "clientes_sem_proximo_passo": len(sem_passo),
            "retornos_fora_por_nao_contatar": fora_nao_contatar,
        },
        "contatos_por_motivo": por_motivo,
        "definicoes": {
            "contatos_registrados": "Linhas da aba Contatos com data_contato dentro do período. Contato não registrado não aparece.",
            "clientes_contatados": "Clientes diferentes entre os contatos registrados no período.",
            "contatos_com_resposta": 'Contatos do período com "respondeu" igual a sim.',
            "contatos_sem_resposta_registrada": 'Contatos do período com "respondeu" igual a não ou vazio. Pode ser resposta que ainda não foi anotada.',
            "dias_com_registro": "Dias do período que têm pelo menos um contato registrado.",
            "retornos_vencidos": "Clientes cujo último contato registrado tem data de próximo contato anterior a hoje. Etapas encerradas e clientes marcados como não contatar ficam de fora.",
            "retornos_fora_por_nao_contatar": "Clientes com data de próximo contato registrada que não aparecem nos retornos porque estão com nao_contatar = sim na aba Clientes.",
            "retornos_de_hoje": "Clientes cujo último contato registrado tem data de próximo contato igual a hoje.",
            "retornos_ate_o_fim_do_periodo": "Clientes com data de próximo contato depois de hoje e até o fim do período.",
            "clientes_sem_proximo_passo": (
                f"Clientes com contato nos últimos {JANELA_SEM_PROXIMO_PASSO} dias cujo último registro não tem próximo passo "
                "nem data de próximo contato, fora das etapas encerradas."
            ),
        },
        "contatos_do_periodo": [item(c) for c in no_periodo],
        "retornos_vencidos": vencidos,
        "retornos_de_hoje": de_hoje,
        "retornos_ate_o_fim_do_periodo": no_resto_do_periodo,
        "clientes_sem_proximo_passo": sem_passo,
        "dias_com_registro": dias_com_registro,
        "avisos": list(base.get("avisos", [])),
    }


def _sem_acento(texto) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).strip().lower()


def resumo_cliente(base: dict, pedidos, alvo: str, hoje: date, max_contatos: int = 3) -> dict:
    """Histórico de um cliente: últimos contatos da base e, se houver pedidos, os números de compra.

    `pedidos` é a lista devolvida por vendas_core.ler_pedidos, ou None.
    `alvo` é o código do cliente (contato_id) ou parte do nome.
    """
    cfg = base.get("config", {})
    janela = int(cfg.get("janela_historico_dias", 365))
    alvo_txt = _sem_acento(alvo)
    if not alvo_txt:
        return {"encontrado": False, "motivo": "Cliente não informado."}

    candidatos = {}
    def ver(cid, nome):
        cid = str(cid or "").strip()
        if cid and cid == str(alvo).strip():
            candidatos[("id", cid)] = nome or candidatos.get(("id", cid), "")
        elif alvo_txt in _sem_acento(nome) and not str(alvo).strip().isdigit():
            chave = ("id", cid) if cid else ("nome", _sem_acento(nome))
            candidatos[chave] = nome
    for c in base.get("clientes", []):
        ver(c.get("contato_id"), c.get("cliente"))
    for c in base.get("contatos", []):
        ver(c.get("contato_id"), c.get("cliente"))
    for p in pedidos or []:
        ver(p.get("contato_id"), p.get("cliente"))
    if not candidatos:
        return {"encontrado": False, "motivo": f'Não achei cliente com "{alvo}" na base nem nos pedidos.'}
    if len(candidatos) > 1:
        return {"encontrado": False, "motivo": f'"{alvo}" bate com mais de um cliente. Escolha um.',
                "opcoes": [{"contato_id": k[1] if k[0] == "id" else "", "cliente": v} for k, v in sorted(candidatos.items(), key=lambda kv: kv[1])][:10]}
    (tipo, valor), nome = next(iter(candidatos.items()))

    def e_ele(cid, nm):
        if tipo == "id":
            return str(cid or "").strip() == valor
        return _sem_acento(nm) == valor

    contatos = sorted((c for c in base.get("contatos", []) if e_ele(c.get("contato_id"), c.get("cliente")) and c["data_contato"] <= hoje),
                      key=lambda c: (c["data_contato"], c["linha"]))
    cad = next((c for c in base.get("clientes", []) if e_ele(c.get("contato_id"), c.get("cliente"))), None)
    saida = {
        "encontrado": True,
        "hoje": hoje.isoformat(),
        "contato_id": valor if tipo == "id" else "",
        "cliente": nome or (cad or {}).get("cliente", ""),
        "nao_contatar": bool((cad or {}).get("nao_contatar")),
        "observacoes_do_cadastro": (cad or {}).get("observacoes", ""),
        "contatos_registrados": len(contatos),
        "etapa_atual": contatos[-1]["etapa"] if contatos else "",
        "dias_desde_o_ultimo_contato": (hoje - contatos[-1]["data_contato"]).days if contatos else None,
        "ultimos_contatos": [
            {"data_contato": c["data_contato"].isoformat(), "motivo": c["motivo"], "canal": c.get("canal", ""),
             "respondeu": "sim" if c["respondeu"] else "não", "resposta": c.get("resposta", ""),
             "etapa": c["etapa"], "proximo_passo": c["proximo_passo"],
             "data_proximo_contato": c["data_proximo_contato"].isoformat() if c["data_proximo_contato"] else None}
            for c in reversed(contatos[-max_contatos:])
        ],
        "pedidos": None,
        "definicoes": {
            "ultimos_contatos": f"Os {max_contatos} registros mais recentes deste cliente na aba Contatos, do mais novo para o mais antigo.",
            "etapa_atual": "Etapa escrita no registro mais recente da aba Contatos. Vazio se não houver registro.",
            "dias_sem_pedido": "Dias corridos entre o último pedido válido e hoje.",
            "pedidos_na_janela": f"Pedidos válidos nos últimos {janela} dias (janela_historico_dias da aba Config). Cancelado não conta.",
            "valor_na_janela": "Soma do valor total desses pedidos.",
        },
    }
    if pedidos is not None:
        validos = sorted((p for p in pedidos if p.get("status") == "valido" and e_ele(p.get("contato_id"), p.get("cliente")) and p["data"] <= hoje),
                         key=lambda p: p["data"])
        na_janela = [p for p in validos if 0 <= (hoje - p["data"]).days < janela]
        saida["pedidos"] = {
            "pedidos_validos_lidos": len(validos),
            "ultimo_pedido_data": validos[-1]["data"].isoformat() if validos else None,
            "ultimo_pedido_valor": float(round(validos[-1]["total"], 2)) if validos else None,
            "dias_sem_pedido": (hoje - validos[-1]["data"]).days if validos else None,
            "pedidos_na_janela": len(na_janela),
            "valor_na_janela": float(round(sum(p["total"] for p in na_janela), 2)) if na_janela else 0.0,
            "janela_dias": janela,
        }
    return saida


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="resumo_periodo.py",
        description=(
            "Conta o que está registrado na base de acompanhamento em um dia ou em uma semana "
            "(segunda a domingo), com a definição de cada número. Só lê a base."
        ),
        epilog=(
            "Exemplos:\n"
            "  python3 scripts/resumo_periodo.py --agora\n"
            "  python3 scripts/resumo_periodo.py --calendario 02/12/2026\n"
            "  python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --dia 03/12/2026\n"
            "  python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --semana 2026-12-03\n"
            "  python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --cliente 1501 --pedidos dados/pedidos/\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--agora", action="store_true", help="só informa a data, o dia da semana e a hora de agora em Brasília")
    p.add_argument("--calendario", metavar="DATA", nargs="?", const="hoje",
                   help='lista os 21 dias a partir de uma data (padrão: hoje), com o dia da semana. '
                        'Use para transformar "sexta que vem" em data')
    p.add_argument("--base", metavar="ARQUIVO.xlsx", help="planilha da base de acompanhamento")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dia", metavar="DATA", help="resumo deste dia (AAAA-MM-DD ou DD/MM/AAAA). Padrão: hoje")
    g.add_argument("--semana", metavar="DATA", help="resumo da semana (segunda a domingo) que contém este dia")
    p.add_argument("--hoje", metavar="DATA", help="data de referência para atrasos (padrão: hoje em Brasília)")
    p.add_argument("--cliente", metavar="CODIGO_OU_NOME",
                   help="em vez do período, mostra o histórico de um cliente: últimos contatos e, com --pedidos, os números de compra")
    p.add_argument("--pedidos", nargs="+", metavar="CAMINHO",
                   help="só com --cliente: pasta com as páginas JSON do conector do Bling, ou arquivos .json/.csv de pedidos")
    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if args.agora:
        print(json.dumps(info_agora(), ensure_ascii=False, indent=2))
        return 0
    if args.calendario:
        try:
            inicio = agora_brasilia().date() if args.calendario == "hoje" else _ler_data_simples(args.calendario)
        except ValueError:
            print(f'ERRO: data inválida: "{args.calendario}". Use AAAA-MM-DD (2026-12-03) ou DD/MM/AAAA (03/12/2026).', file=sys.stderr)
            return 2
        print(json.dumps(calendario(inicio), ensure_ascii=False, indent=2))
        return 0
    if not args.base:
        print("ERRO: informe a planilha da base com --base, ou use --agora para saber só a data de hoje.", file=sys.stderr)
        return 2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import vendas_core as vc
    except ImportError:
        print("ERRO: não achei o arquivo vendas_core.py na pasta scripts. Avise a Lumina.", file=sys.stderr)
        return 2
    try:
        hoje = vc.ler_data(args.hoje, "parâmetro --hoje") if args.hoje else agora_brasilia().date()
        if args.semana:
            d = vc.ler_data(args.semana, "parâmetro --semana")
            inicio = d - timedelta(days=d.weekday())
            fim = inicio + timedelta(days=6)
        else:
            inicio = fim = vc.ler_data(args.dia, "parâmetro --dia") if args.dia else hoje
        base = vc.ler_base(args.base)
        if args.cliente:
            pedidos = None
            avisos = list(base.get("avisos", []))
            if args.pedidos:
                cfg = base["config"]
                pedidos, info = vc.ler_pedidos(args.pedidos, cfg.get("situacoes_validas"), cfg.get("situacoes_canceladas"))
                avisos += list(info.get("avisos", []))
            r = resumo_cliente(base, pedidos, args.cliente, hoje)
            r["avisos"] = avisos
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0
        r = resumir(base, inicio, fim, hoje)
        r["agora"] = info_agora()
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    except vc.ErroVendas as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
