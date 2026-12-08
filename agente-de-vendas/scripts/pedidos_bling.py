#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pedidos_bling.py: organiza a leitura dos pedidos do Bling feita pelo agente (MODO SIMPLES).

No modo protegido, que é o padrão, quem lê o Bling é o computador, pelo atualizar_pedidos.py, e os
comandos "plano" e "conferir" deste script recusam o uso. Os comandos "status" e "fechar" valem nos dois modos.

O agente consulta o Bling pelo conector (só leitura) e salva cada página em um arquivo.
Este script faz o resto, para que nenhuma conta ou conferência seja feita "de cabeça":

  status     diz se os pedidos em dados/pedidos/ estão atualizados para a data de hoje
  plano      diz o que pedir ao conector: varredura completa (primeira vez) ou só os
             pedidos desde a última atualização, com as datas já calculadas
  conferir   confere uma página salva (JSON válido, quantidade de registros), tira o
             CPF/CNPJ, grava com o nome certo e diz se é preciso pedir a próxima página
  fechar     confere a coleta inteira e atualiza dados/estado.json

Regras fixas, tiradas do comportamento do conector:
  - no máximo 100 registros por página e no máximo 365 dias por consulta;
  - a parada é sempre por página com menos registros que o limite (ou vazia). O campo
    has_more do conector não é confiável e não é usado;
  - o campo numeroDocumento (CPF/CNPJ) nunca é gravado.

Só usa a biblioteca padrão do Python e o vendas_core.py.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

import vendas_core as vc

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

LIMITE_PADRAO = 100
JANELA_MAXIMA_DIAS = 365
DIAS_PARA_NOVA_VARREDURA = 30
CAMPOS = ["id", "data", "total", "contato", "situacao"]
PASTA_PADRAO = os.path.join("dados", "pedidos")
ESTADO_PADRAO = os.path.join("dados", "estado.json")
PASTA_ANTERIORES = "anteriores"
PREFIXO = {"completa": "completa", "incremental": "novos"}
CAMPOS_PROIBIDOS = {"numerodocumento", "cpf", "cnpj", "cpfcnpj", "cpf_cnpj", "documento"}


def hoje_em_brasilia() -> date:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        except Exception:
            pass
    return datetime.now(timezone(timedelta(hours=-3))).date()


def _data_hoje(texto) -> date:
    return vc.ler_data(texto, "parâmetro --hoje") if texto else hoje_em_brasilia()


def ler_estado(caminho: str) -> dict:
    if not os.path.isfile(caminho):
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, json.JSONDecodeError):
        raise vc.ErroVendas(
            f'O arquivo de controle "{caminho}" está com problema e não pôde ser lido. '
            "Chame a Lumina. Para recomeçar do zero, renomeie esse arquivo e peça a atualização completa."
        ) from None
    return obj if isinstance(obj, dict) else {}


def _nome_arquivo(modo: str, pagina: int, data_inicial: str) -> str:
    if modo == "completa":
        return f"{PREFIXO[modo]}-p{pagina:02d}.json"
    return f"{PREFIXO[modo]}-{data_inicial}-p{pagina:02d}.json"


def _id_inteiro(valor, nome: str):
    if valor in (None, ""):
        return None
    s = vc.normalizar_id(valor)
    if not s.isdigit() or int(s) <= 0:
        raise vc.ErroVendas(f"{nome} precisa ser o número do Bling, maior que zero. Encontrei: \"{valor}\".")
    return int(s)


# --------------------------------------------------------------------------- #
# status
# --------------------------------------------------------------------------- #

def status(estado: dict, hoje: date, pasta: str) -> dict:
    ultima = vc.ler_data(estado.get("ultima_atualizacao")) if estado.get("ultima_atualizacao") else None
    completa = vc.ler_data(estado.get("ultima_varredura_completa")) if estado.get("ultima_varredura_completa") else None
    arquivos = 0
    if os.path.isdir(pasta):
        arquivos = sum(1 for n in os.listdir(pasta) if n.lower().endswith(".json") and not n.startswith("_")
                       and os.path.isfile(os.path.join(pasta, n)))
    em_andamento = bool(estado.get("coleta_em_andamento"))
    if ultima is None or arquivos == 0:
        situacao, frase = "nunca_atualizado", "Os pedidos ainda não foram lidos do Bling neste computador."
    elif em_andamento:
        situacao, frase = "coleta_incompleta", "A última leitura dos pedidos não foi terminada. É preciso refazer."
    elif ultima >= hoje:
        situacao, frase = "atualizado", f"Pedidos atualizados hoje, {vc.fmt_data(ultima)}."
    else:
        dias = (hoje - ultima).days
        situacao = "desatualizado"
        frase = f"Pedidos atualizados pela última vez em {vc.fmt_data(ultima)}, há {vc.plural(dias, 'dia', 'dias')}."
    return {
        "situacao": situacao, "frase": frase, "atualizado": situacao == "atualizado",
        "hoje": hoje.isoformat(),
        "ultima_atualizacao": ultima.isoformat() if ultima else None,
        "dias_desde_a_ultima_atualizacao": (hoje - ultima).days if ultima else None,
        "ultima_varredura_completa": completa.isoformat() if completa else None,
        "dias_desde_a_varredura_completa": (hoje - completa).days if completa else None,
        "arquivos_de_pedidos": arquivos,
        "pedidos_guardados": estado.get("pedidos_guardados"),
    }


# --------------------------------------------------------------------------- #
# plano
# --------------------------------------------------------------------------- #

def plano(estado: dict, hoje: date, config: dict, pasta: str, forcar_completa: bool = False,
          id_vendedor=None, id_loja=None, limite: int = LIMITE_PADRAO) -> dict:
    """Decide o que pedir ao conector e deixa a coleta anotada em estado['coleta_em_andamento']."""
    if not 1 <= limite <= LIMITE_PADRAO:
        raise vc.ErroVendas(f"O limite por página vai de 1 a {LIMITE_PADRAO}.")
    filtros = {"idVendedor": _id_inteiro(id_vendedor, "--id-vendedor"), "idLoja": _id_inteiro(id_loja, "--id-loja")}
    filtros = {k: v for k, v in filtros.items() if v is not None}
    st = status(estado, hoje, pasta)
    motivos = []
    if forcar_completa:
        motivos.append("foi pedida a atualização completa")
    if st["situacao"] in ("nunca_atualizado", "coleta_incompleta") or not estado.get("ultima_varredura_completa"):
        motivos.append("ainda não há uma varredura completa terminada")
    elif (estado.get("filtros") or {}) != filtros:
        motivos.append("o filtro de vendedor ou de loja mudou")
    elif st["dias_desde_a_varredura_completa"] is not None and st["dias_desde_a_varredura_completa"] >= DIAS_PARA_NOVA_VARREDURA:
        motivos.append(f"a última varredura completa tem {st['dias_desde_a_varredura_completa']} dias "
                       f"(refazer a cada {DIAS_PARA_NOVA_VARREDURA} dias pega cancelamentos e correções antigas)")
    modo = "completa" if motivos else "incremental"

    avisos = []
    if modo == "completa":
        janela = int(config.get("janela_historico_dias", JANELA_MAXIMA_DIAS))
        if janela > JANELA_MAXIMA_DIAS:
            avisos.append(f"A janela da Config ({janela} dias) passa do máximo do conector. Usei {JANELA_MAXIMA_DIAS} dias.")
            janela = JANELA_MAXIMA_DIAS
        inicio = hoje - timedelta(days=janela)
    else:
        inicio = vc.ler_data(estado["ultima_atualizacao"])
        if (hoje - inicio).days > JANELA_MAXIMA_DIAS:
            inicio = hoje - timedelta(days=JANELA_MAXIMA_DIAS)
    parametros = {
        "dataInicial": inicio.isoformat(), "dataFinal": hoje.isoformat(),
        "fields": list(CAMPOS), "limite": limite, "pagina": 1,
    }
    parametros.update(filtros)
    coleta = {
        "modo": modo, "hoje": hoje.isoformat(), "dataInicial": inicio.isoformat(), "dataFinal": hoje.isoformat(),
        "limite": limite, "filtros": filtros, "paginas": {},
    }
    estado["coleta_em_andamento"] = coleta
    return {
        "modo": modo,
        "motivo": "; ".join(motivos) if motivos else "já existe varredura completa recente; basta ler o que é novo",
        "consulta": "pedidos de venda (somente leitura)",
        "parametros": parametros,
        "salvar_pagina_em": os.path.join(pasta, "_recebido.json"),
        "proximo_comando": "conferir --pagina 1",
        "situacoes_validas": config.get("situacoes_validas", []),
        "situacoes_canceladas": config.get("situacoes_canceladas", []),
        "regras": [
            "Uma chamada por página. Nunca use busca completa automática nem intervalo maior que 365 dias.",
            "Não filtre por situação no Bling: a situação vem em cada pedido e é classificada pela aba Config.",
            "Ao salvar a página, não copie o campo numeroDocumento. O script também apaga esse campo.",
            f"Pare quando a página vier com menos de {limite} registros ou vazia. Não confie no has_more.",
        ],
        "avisos": avisos,
    }


# --------------------------------------------------------------------------- #
# conferir
# --------------------------------------------------------------------------- #

def _extrair_json(texto: str):
    """Lê o JSON de uma resposta do conector, que pode trazer notas de texto depois de '---'."""
    texto = texto.lstrip("﻿ \t\r\n")
    if not texto:
        raise vc.ErroVendas("O arquivo da página está vazio. Salve de novo a resposta do conector.")
    try:
        obj, _ = json.JSONDecoder().raw_decode(texto)
        return obj
    except json.JSONDecodeError:
        pass
    corte = re.split(r"\n\s*---", texto, maxsplit=1)[0]
    try:
        return json.loads(corte)
    except json.JSONDecodeError as e:
        raise vc.ErroVendas(
            f"A página salva não é um JSON válido (problema perto da linha {e.lineno}). "
            "Peça a mesma página de novo ao conector e salve sem alterar o conteúdo."
        ) from None


def _limpar(obj):
    """Remove CPF/CNPJ de qualquer nível do registro."""
    if isinstance(obj, dict):
        return {k: _limpar(v) for k, v in obj.items() if vc.normalizar_texto(k).replace(" ", "") not in CAMPOS_PROIBIDOS}
    if isinstance(obj, list):
        return [_limpar(x) for x in obj]
    return obj


def conferir(estado: dict, pasta: str, arquivo: str, pagina: int) -> dict:
    coleta = estado.get("coleta_em_andamento")
    if not coleta:
        raise vc.ErroVendas('Não há leitura de pedidos em andamento. Rode primeiro o comando "plano".')
    if coleta.get("leitura_local"):
        try:
            os.remove(arquivo)
        except OSError:
            pass
        raise vc.ErroVendas(
            "A leitura em andamento é a do modo protegido, feita pelo computador. Nela nenhuma página é salva pelo agente. "
            "Rode de novo: python3 scripts/atualizar_pedidos.py ler --base base/base-de-acompanhamento.xlsx"
        )
    if pagina < 1:
        raise vc.ErroVendas("O número da página começa em 1.")
    feitas = sorted(int(p) for p in coleta["paginas"])
    esperada = (feitas[-1] + 1) if feitas else 1
    if pagina > esperada:
        raise vc.ErroVendas(f"Falta conferir a página {esperada} antes da página {pagina}.")
    if not os.path.isfile(arquivo):
        raise vc.ErroVendas(f'Não achei o arquivo da página: "{arquivo}". Salve a resposta do conector nesse caminho.')
    try:
        with open(arquivo, "r", encoding="utf-8-sig") as f:
            texto = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise vc.ErroVendas(f'Não consegui ler "{arquivo}": {e}.') from None
    try:
        return _conferir_conteudo(estado, coleta, pasta, arquivo, pagina, texto)
    except vc.ErroVendas as e:
        # Página recusada: o rascunho pode conter CPF ou CNPJ e não serve para mais nada.
        try:
            os.remove(arquivo)
            raise vc.ErroVendas(f"{e} O rascunho recusado foi apagado.") from None
        except OSError:
            raise vc.ErroVendas(
                f'{e} Apague o rascunho "{arquivo}": ele pode conter CPF ou CNPJ.'
            ) from None


def _conferir_conteudo(estado: dict, coleta: dict, pasta: str, arquivo: str, pagina: int, texto: str) -> dict:
    obj = _extrair_json(texto)
    if isinstance(obj, dict) and isinstance(obj.get("data"), list):
        itens, meta = obj["data"], (obj.get("_meta") if isinstance(obj.get("_meta"), dict) else {})
    elif isinstance(obj, list):
        itens, meta = obj, {}
    else:
        raise vc.ErroVendas('A página salva não tem a lista "data" com os pedidos. Salve a resposta inteira do conector.')
    if meta.get("busca_completa") is False:
        raise vc.ErroVendas(
            "O Bling devolveu um resultado parcial, porque o intervalo de datas passou de 1 ano. "
            'Rode o "plano" de novo e use exatamente as datas que ele informar.'
        )
    limite = coleta["limite"]
    if len(itens) > limite:
        raise vc.ErroVendas(f"A página veio com {len(itens)} registros, mais que o limite de {limite}. Peça de novo com limite {limite}.")
    inicio, fim = vc.ler_data(coleta["dataInicial"]), vc.ler_data(coleta["dataFinal"])
    fora, sem_id, datas = 0, 0, []
    for i, it in enumerate(itens, start=1):
        if not isinstance(it, dict):
            raise vc.ErroVendas(f"O item {i} da página não é um pedido. Salve de novo a resposta do conector.")
        d = vc.ler_data(it.get("data"), f"página {pagina}, item {i}")
        if d is None:
            raise vc.ErroVendas(f"O item {i} da página {pagina} está sem data. Peça a página de novo com os campos do plano.")
        datas.append(d)
        if not inicio <= d <= fim:
            fora += 1
        if not vc.normalizar_id(it.get("id")):
            sem_id += 1
        contato = it.get("contato")
        if not isinstance(contato, dict) or not vc.normalizar_id(contato.get("id")):
            raise vc.ErroVendas(f"O item {i} da página {pagina} está sem o cliente (contato). Peça a página de novo com os campos do plano.")
    avisos = []
    if fora:
        avisos.append(f"{vc.plural(fora, 'pedido está', 'pedidos estão')} fora do período pedido "
                      f"({vc.fmt_data(inicio)} a {vc.fmt_data(fim)}). Confira se as datas da consulta foram as do plano.")
    if sem_id:
        avisos.append(f"{vc.plural(sem_id, 'pedido veio', 'pedidos vieram')} sem o campo id. Sem ele, pedido repetido "
                      "entre páginas pode ser contado duas vezes. Peça a página de novo com os campos do plano.")

    continuar = len(itens) == limite
    limpo = {
        "_meta": {"modo": coleta["modo"], "has_more": continuar, "registros": len(itens),
                  "dataInicial": coleta["dataInicial"], "dataFinal": coleta["dataFinal"]},
        "data": _limpar(itens),
    }
    # Só a varredura completa leva pagina_atual: é o que a conferência de páginas faltando usa.
    limpo["_meta"]["pagina_atual" if coleta["modo"] == "completa" else "pagina"] = pagina
    nome = _nome_arquivo(coleta["modo"], pagina, coleta["dataInicial"])
    destino = os.path.join(pasta, nome)
    vc.gravar_json(destino, limpo)
    if os.path.abspath(arquivo) != os.path.abspath(destino):
        try:
            os.remove(arquivo)  # o rascunho pode conter CPF/CNPJ: não fica guardado
        except OSError:
            avisos.append(f'Não consegui apagar o rascunho "{arquivo}". Apague esse arquivo: ele pode conter CPF ou CNPJ.')
    coleta["paginas"][str(pagina)] = {
        "arquivo": nome, "registros": len(itens),
        "data_mais_nova": max(datas).isoformat() if datas else None,
        "data_mais_antiga": min(datas).isoformat() if datas else None,
    }
    for p in [p for p in coleta["paginas"] if int(p) > pagina]:
        del coleta["paginas"][p]  # página refeita: as seguintes precisam ser conferidas de novo
    return {
        "pagina": pagina, "registros": len(itens), "limite": limite, "gravado_em": destino,
        "continuar": continuar,
        "proximo_passo": (f"Peça a página {pagina + 1} com os mesmos parâmetros, salve e rode: conferir --pagina {pagina + 1}"
                          if continuar else 'A coleta terminou. Rode o comando "fechar".'),
        "avisos": avisos,
    }


# --------------------------------------------------------------------------- #
# fechar
# --------------------------------------------------------------------------- #

def fechar(estado: dict, pasta: str, config: dict = None) -> dict:
    coleta = estado.get("coleta_em_andamento")
    if not coleta:
        raise vc.ErroVendas('Não há leitura de pedidos em andamento para fechar. Rode primeiro o comando "plano".')
    numeros = sorted(int(p) for p in coleta["paginas"])
    if not numeros:
        raise vc.ErroVendas("Nenhuma página foi conferida ainda. Peça a página 1 ao conector e rode o comando \"conferir\".")
    faltam = [n for n in range(1, numeros[-1] + 1) if n not in numeros]
    if faltam:
        raise vc.ErroVendas("Faltam páginas: " + ", ".join(map(str, faltam)) + ". Peça essas páginas e confira antes de fechar.")
    ultima = coleta["paginas"][str(numeros[-1])]
    if ultima["registros"] == coleta["limite"]:
        raise vc.ErroVendas(
            f"A página {numeros[-1]} veio cheia ({coleta['limite']} registros), então pode haver mais pedidos. "
            f"Peça a página {numeros[-1] + 1} e confira antes de fechar."
        )
    for n in numeros:
        arq = os.path.join(pasta, coleta["paginas"][str(n)]["arquivo"])
        if not os.path.isfile(arq):
            raise vc.ErroVendas(f'O arquivo da página {n} sumiu da pasta ("{arq}"). Refaça a leitura a partir do "plano".')

    desta_coleta = {coleta["paginas"][str(n)]["arquivo"] for n in numeros}
    movidos = 0
    if coleta["modo"] == "completa":
        destino = os.path.join(pasta, PASTA_ANTERIORES)
        for nome in sorted(os.listdir(pasta)):
            caminho = os.path.join(pasta, nome)
            if (nome in desta_coleta or nome.startswith("_") or not os.path.isfile(caminho)
                    or not nome.lower().endswith(".json")):
                continue
            os.makedirs(destino, exist_ok=True)
            os.replace(caminho, os.path.join(destino, nome))
            movidos += 1

    lidos_agora = sum(coleta["paginas"][str(n)]["registros"] for n in numeros)
    cfg = config or {}
    pedidos, info = vc.ler_pedidos(pasta, cfg.get("situacoes_validas"), cfg.get("situacoes_canceladas"))
    datas = [p["data"] for p in pedidos]
    estado.pop("coleta_em_andamento")
    estado["ultima_atualizacao"] = coleta["hoje"]
    if coleta["modo"] == "completa":
        estado["ultima_varredura_completa"] = coleta["hoje"]
        estado["inicio_da_janela"] = coleta["dataInicial"]
    estado["filtros"] = coleta["filtros"]
    estado["pedidos_guardados"] = info["pedidos"]
    estado["data_do_pedido_mais_novo"] = max(datas).isoformat() if datas else None
    estado["ultima_coleta"] = {"modo": coleta["modo"], "paginas": len(numeros), "registros": lidos_agora,
                               "dataInicial": coleta["dataInicial"], "dataFinal": coleta["dataFinal"]}
    return {
        "modo": coleta["modo"], "paginas_lidas": len(numeros), "registros_lidos_agora": lidos_agora,
        "pedidos_guardados": info["pedidos"], "validos": info["validos"], "cancelados": info["cancelados"],
        "repetidos_removidos": info["duplicados_removidos"],
        "situacoes_que_nao_contaram": info["ignorados_por_situacao"],
        "data_do_pedido_mais_novo": estado["data_do_pedido_mais_novo"],
        "arquivos_antigos_guardados_em_anteriores": movidos,
        "ultima_atualizacao": estado["ultima_atualizacao"],
        "avisos": info["avisos"],
    }


# --------------------------------------------------------------------------- #
# Linha de comando
# --------------------------------------------------------------------------- #

def _mostrar(r: dict, em_json: bool, linhas):
    if em_json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("\n".join(linhas))
        for a in r.get("avisos", []):
            print(f"AVISO: {a}")


def principal(argumentos=None):
    p = argparse.ArgumentParser(
        description=(
            "Organiza a leitura dos pedidos do Bling: diz o que pedir ao conector, confere cada página salva\n"
            "e guarda a data da última atualização em dados/estado.json. Não acessa o Bling: quem consulta é o agente."
        ),
        epilog=(
            "Exemplo de sequência de uso:\n"
            "  python3 scripts/pedidos_bling.py status\n"
            "  python3 scripts/pedidos_bling.py plano --base base/base-de-acompanhamento.xlsx\n"
            "  (o agente pede a página ao conector e salva em dados/pedidos/_recebido.json)\n"
            "  python3 scripts/pedidos_bling.py conferir --pagina 1\n"
            "  (repete até o script dizer que a coleta terminou)\n"
            "  python3 scripts/pedidos_bling.py fechar --base base/base-de-acompanhamento.xlsx"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--pasta", default=PASTA_PADRAO, metavar="PASTA", help=f"pasta das páginas de pedidos (padrão: {PASTA_PADRAO})")
    comum.add_argument("--estado", default=ESTADO_PADRAO, metavar="ARQUIVO.json", help=f"arquivo de controle (padrão: {ESTADO_PADRAO})")
    comum.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")

    sp = sub.add_parser("status", parents=[comum], help="diz se os pedidos estão atualizados")
    sp.add_argument("--hoje", metavar="DATA", help="data de referência (padrão: hoje em Brasília)")

    sp = sub.add_parser("plano", parents=[comum], help="diz o que pedir ao conector e começa uma coleta")
    sp.add_argument("--base", required=True, metavar="ARQUIVO.xlsx", help="base de acompanhamento (a janela e as situações vêm da aba Config)")
    sp.add_argument("--hoje", metavar="DATA", help="data de referência (padrão: hoje em Brasília)")
    sp.add_argument("--completa", action="store_true", help="refaz a varredura completa da janela, mesmo que já exista uma recente")
    sp.add_argument("--id-vendedor", metavar="NÚMERO", help="opcional: só os pedidos deste vendedor (idVendedor do Bling)")
    sp.add_argument("--id-loja", metavar="NÚMERO", help="opcional: só os pedidos desta loja de origem (idLoja do Bling)")
    sp.add_argument("--limite", type=int, default=LIMITE_PADRAO, metavar="N", help=f"registros por página (padrão e máximo: {LIMITE_PADRAO})")

    sp = sub.add_parser("conferir", parents=[comum], help="confere e guarda uma página salva")
    sp.add_argument("--pagina", type=int, required=True, metavar="N", help="número da página que foi pedida ao conector")
    sp.add_argument("--arquivo", metavar="ARQUIVO", help="onde a resposta do conector foi salva (padrão: _recebido.json na pasta de pedidos)")

    sp = sub.add_parser("fechar", parents=[comum], help="confere a coleta inteira e atualiza o arquivo de controle")
    sp.add_argument("--base", metavar="ARQUIVO.xlsx", help="base de acompanhamento, para contar válidos e cancelados pela aba Config")

    args = p.parse_args(argumentos)
    estado = ler_estado(args.estado)

    if args.comando == "status":
        r = status(estado, _data_hoje(args.hoje), args.pasta)
        _mostrar(r, args.json, [r["frase"]])
        return 0

    if args.comando == "plano":
        cfg = vc.ler_config(args.base)
        if cfg.get("modo_dados") == vc.MODO_PROTEGIDO:
            raise vc.ErroVendas(
                "Esta empresa está no modo protegido: o conector do Bling não é usado e nenhuma página de pedidos "
                "passa pelo agente. Para atualizar os pedidos, rode: python3 scripts/atualizar_pedidos.py ler "
                "--base base/base-de-acompanhamento.xlsx"
            )
        r = plano(estado, _data_hoje(args.hoje), cfg, args.pasta, args.completa, args.id_vendedor, args.id_loja, args.limite)
        vc.gravar_json(args.estado, estado)
        par = r["parametros"]
        linhas = [
            f"LEITURA DOS PEDIDOS: {'varredura completa' if r['modo'] == 'completa' else 'só o que é novo'}",
            f"Motivo: {r['motivo']}.",
            f"Período: {vc.fmt_data(vc.ler_data(par['dataInicial']))} a {vc.fmt_data(vc.ler_data(par['dataFinal']))}.",
            "Parâmetros da consulta: " + json.dumps(par, ensure_ascii=False),
            f"Salve cada página em: {r['salvar_pagina_em']}",
            "Depois de salvar, rode: " + r["proximo_comando"],
        ] + [f"- {x}" for x in r["regras"]]
        _mostrar(r, args.json, linhas)
        return 0

    if args.comando == "conferir":
        arquivo = args.arquivo or os.path.join(args.pasta, "_recebido.json")
        r = conferir(estado, args.pasta, arquivo, args.pagina)
        vc.gravar_json(args.estado, estado)
        _mostrar(r, args.json, [
            f"Página {r['pagina']}: {vc.plural(r['registros'], 'registro', 'registros')} (limite {r['limite']}). Gravada em {r['gravado_em']}.",
            r["proximo_passo"],
        ])
        return 0

    cfg = vc.ler_config(args.base) if args.base else None
    r = fechar(estado, args.pasta, cfg)
    vc.gravar_json(args.estado, estado)
    _mostrar(r, args.json, [
        f"Leitura terminada: {vc.plural(r['paginas_lidas'], 'página', 'páginas')}, {vc.plural(r['registros_lidos_agora'], 'registro lido', 'registros lidos')} agora.",
        f"Pedidos guardados: {r['pedidos_guardados']} ({r['validos']} válidos, {r['cancelados']} cancelados, {r['repetidos_removidos']} repetidos removidos).",
        f"Pedido mais novo: {vc.fmt_data(vc.ler_data(r['data_do_pedido_mais_novo'])) if r['data_do_pedido_mais_novo'] else 'nenhum'}.",
    ])
    return 0


if __name__ == "__main__":
    vc.executar(principal)
