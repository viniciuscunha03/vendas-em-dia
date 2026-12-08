#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lista_diaria.py: monta a lista de quem contatar hoje, em ordem de prioridade.

Regras (os números vêm da aba Config da base):
  Prioridade 1   retorno combinado: o último contato registrado do cliente tem
                 data_proximo_contato vencida ou de hoje.
  Prioridade 1,5 proposta em aberto (só com --propostas): proposta aberta há MAIS de
                 dias_proposta_aberta dias, sem pedido válido do cliente desde a proposta.
  Prioridade 2   cliente parado: tem pedido válido dentro de janela_historico_dias e
                 nenhum pedido válido nos últimos dias_parado dias. Ordem: quem mais
                 comprou na janela primeiro.
  Recorte        dos clientes parados, só entra quem tem pelo menos recorte_min_pedidos
                 pedidos válidos na janela OU é pessoa jurídica (quando recorte_incluir_pj
                 = sim). Sem tipo de pessoa informado, vale só a regra de pedidos. Com
                 recorte_min_pedidos = 1 o recorte fica desligado. O resumo diz quantos
                 ficaram de fora pelo recorte.
  Ficam de fora: nao_contatar = sim (sempre); quem está em etapa de etapas_fora_da_lista;
                 quem foi contatado há menos de intervalo_minimo_contato_dias (não vale para
                 retorno combinado); quem tem retorno combinado para uma data futura.
  Corte:         no máximo max_contatos_dia nomes. O script informa quantos ficaram de fora.

PONTO DE EXTENSÃO "propostas em aberto"
  A entrada --propostas aceita o mesmo padrão dos pedidos (páginas JSON do conector ou
  CSV com as mesmas opções --col-*). A implementação é simples de propósito e fica toda
  na função candidatos_de_propostas(). Para mudar a regra (dias úteis, limite de
  tentativas, situações da proposta), altere só essa função: ela recebe as propostas já
  lidas e devolve a lista de candidatos, e o resto do script (exclusões, ordem, corte)
  continua igual.

A saída não inclui CPF nem CNPJ: esse campo nunca é lido.
"""
from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal

import vendas_core as vc

PRIORIDADE_RETORNO = 1
PRIORIDADE_PROPOSTA = 1.5
PRIORIDADE_PARADO = 2
ROTULO_PRIORIDADE = {1: "1", 1.5: "1,5", 2: "2"}


def _texto_janela(dias: int) -> str:
    return "12 meses" if dias == 365 else f"{dias} dias"


def _frase_pedidos(dias_sem, ultimo, n_janela, janela_dias) -> str:
    vezes = "1 vez" if n_janela == 1 else f"{n_janela} vezes"
    return (
        f"sem pedido há {vc.plural(dias_sem, 'dia', 'dias')}, "
        f"último pedido em {vc.fmt_data(ultimo['data'])} de {vc.fmt_moeda(ultimo['total'])}, "
        f"comprou {vezes} em {_texto_janela(janela_dias)}"
    )


def candidatos_de_propostas(propostas, validos_por_cliente, resolvedor, hoje: date, dias_proposta: int) -> list:
    """PONTO DE EXTENSÃO. Devolve [(chave, dados)] das propostas em aberto que passaram do prazo.

    Regra atual: conta a proposta com status 'valido' (situação aberta, ver
    --situacoes-proposta-aberta), feita há MAIS de dias_proposta dias corridos, de
    cliente que não fez pedido válido na data da proposta ou depois dela.
    Um cliente com várias propostas aparece uma vez, com a de maior valor.
    """
    por_cliente = {}
    for p in propostas:
        if p["status"] != "valido" or p["data"] > hoje:
            continue
        dias = (hoje - p["data"]).days
        if dias <= dias_proposta:
            continue
        chave = resolvedor.chave(p["contato_id"], p["cliente"])
        if any(ped["data"] >= p["data"] for ped in validos_por_cliente.get(chave, [])):
            continue  # já virou pedido
        por_cliente.setdefault(chave, []).append(p)
    saida = []
    for chave, lista in por_cliente.items():
        maior = max(lista, key=lambda p: (p["total"], p["data"]))
        saida.append((chave, {
            "proposta_data": maior["data"], "proposta_valor": maior["total"],
            "proposta_dias_em_aberto": (hoje - maior["data"]).days,
            "propostas_em_aberto": len(lista), "nome": maior["cliente"],
        }))
    saida.sort(key=lambda x: (-x[1]["proposta_valor"], x[1]["proposta_data"], x[0]))
    return saida


def montar_lista(pedidos, base: dict, hoje: date, propostas=None, tipo_pessoa: str = None,
                 config: dict = None, avisos_iniciais=None) -> dict:
    """Calcula a lista do dia. Função pura: não lê nem grava arquivos."""
    cfg = dict(config or base["config"])
    dias_parado = cfg["dias_parado"]
    intervalo = cfg["intervalo_minimo_contato_dias"]
    maximo = cfg["max_contatos_dia"]
    janela = cfg["janela_historico_dias"]
    dias_proposta = cfg["dias_proposta_aberta"]
    recorte_min = max(1, int(cfg.get("recorte_min_pedidos", 1)))
    recorte_pj = bool(cfg.get("recorte_incluir_pj", True))
    limite_sem_resposta = int(cfg.get("tentativas_sem_resposta", 0) or 0)
    etapas_fora = {vc.normalizar_texto(e) for e in cfg.get("etapas_fora_da_lista", [])}
    avisos = list(avisos_iniciais or []) + list(base.get("avisos", []))

    resolvedor = vc.Resolvedor(pedidos, base["clientes"], propostas or [])

    # ---- pedidos válidos por cliente -------------------------------------
    validos = {}
    futuros = 0
    for p in pedidos:
        if p["status"] != "valido":
            continue
        if p["data"] > hoje:
            futuros += 1
            continue
        validos.setdefault(p["chave"], []).append(p)
    for lista in validos.values():
        lista.sort(key=lambda p: (p["data"], p["id"]))
    if futuros:
        avisos.append(f"{vc.plural(futuros, 'pedido com data depois de', 'pedidos com data depois de')} "
                      f"{vc.fmt_data(hoje)} {'não entrou' if futuros == 1 else 'não entraram'} na conta.")

    tipo_de = {}
    nome_pedido = {}
    for p in sorted(pedidos, key=lambda p: p["data"]):
        if p["tipo_pessoa"]:
            tipo_de[p["chave"]] = p["tipo_pessoa"]
        if p["cliente"]:
            nome_pedido[p["chave"]] = p["cliente"]

    # ---- cadastro e contatos ---------------------------------------------
    cadastro = {}
    for c in base["clientes"]:
        chave = resolvedor.chave(c["contato_id"], c["cliente"])
        if chave in cadastro:  # linha repetida: nao_contatar = sim prevalece
            c = dict(c, nao_contatar=c["nao_contatar"] or cadastro[chave]["nao_contatar"])
        cadastro[chave] = c
    # Marcação de não contatar feita só pelo nome (sem código): vale para todo cliente com esse nome,
    # mesmo quando o nome se repete em mais de um código. Na dúvida, o cliente fica fora da lista.
    nomes_nao_contatar = {vc.normalizar_texto(c["cliente"]) for c in base["clientes"]
                          if c["nao_contatar"] and not c["contato_id"] and c["cliente"]}

    contatos = {}
    contatos_futuros = 0
    for c in base["contatos"]:
        if c["data_contato"] > hoje:
            contatos_futuros += 1
            continue
        contatos.setdefault(resolvedor.chave(c["contato_id"], c["cliente"]), []).append(c)
    for lista in contatos.values():
        lista.sort(key=lambda c: (c["data_contato"], c["linha"]))
    if contatos_futuros:
        avisos.append(f"{vc.plural(contatos_futuros, 'contato registrado', 'contatos registrados')} "
                      f"com data depois de {vc.fmt_data(hoje)} "
                      f"{'não foi considerado' if contatos_futuros == 1 else 'não foram considerados'}. Confira a data na base.")

    def nome(chave, alternativa=""):
        return (nome_pedido.get(chave) or (cadastro.get(chave) or {}).get("cliente")
                or alternativa or resolvedor.nome_de.get(chave) or f"(sem nome, código {vc.id_para_saida(chave)})")

    def resumo_pedidos(chave):
        lista = validos.get(chave) or []
        if not lista:
            return None
        ultimo = lista[-1]
        na_janela = [p for p in lista if vc.nos_ultimos((hoje - p["data"]).days, janela)]
        return {
            "ultimo": ultimo, "dias_sem": (hoje - ultimo["data"]).days,
            "n_janela": len(na_janela), "valor_janela": sum((p["total"] for p in na_janela), Decimal("0")),
        }

    # ---- candidatos, na ordem de prioridade ------------------------------
    candidatos = []  # (prioridade, motivo, chave, extra)

    retornos = []
    for chave, lista in contatos.items():
        ult = lista[-1]
        prox = ult["data_proximo_contato"]
        if prox and prox <= hoje:
            rp = resumo_pedidos(chave)
            retornos.append((prox, -(rp["valor_janela"] if rp else Decimal("0")), nome(chave, ult["cliente"]), chave))
    retornos.sort()
    for prox, _, _, chave in retornos:
        candidatos.append((PRIORIDADE_RETORNO, "retorno combinado", chave, {}))

    if propostas:
        for chave, extra in candidatos_de_propostas(propostas, validos, resolvedor, hoje, dias_proposta):
            candidatos.append((PRIORIDADE_PROPOSTA, "proposta em aberto", chave, extra))

    parados = []
    fora_recorte = set()
    for chave in validos:
        rp = resumo_pedidos(chave)
        if rp["n_janela"] >= 1 and rp["dias_sem"] >= dias_parado:
            # Recorte: mínimo de pedidos na janela OU pessoa jurídica. Sem tipo, só a regra de pedidos.
            if rp["n_janela"] < recorte_min and not (recorte_pj and tipo_de.get(chave) == "J"):
                fora_recorte.add(chave)
                continue
            parados.append((-rp["valor_janela"], -rp["dias_sem"], nome(chave), chave))
    parados.sort()
    # Quem já está na lista por retorno combinado ou proposta não conta como "fora pelo recorte".
    fora_recorte -= {chave for _, _, chave, _ in candidatos}
    for _, _, _, chave in parados:
        candidatos.append((PRIORIDADE_PARADO, "cliente parado", chave, {}))

    # ---- exclusões --------------------------------------------------------
    fora = {"nao_contatar": 0, "etapa_encerrada": 0, "tipo_pessoa": 0,
            "intervalo_minimo": 0, "retorno_em_data_futura": 0, "recorte": len(fora_recorte)}
    ha_tipo = bool(tipo_de)
    if tipo_pessoa and not ha_tipo:
        avisos.append("O filtro por tipo de pessoa foi ignorado: os pedidos não trazem esse dado.")
    sem_tipo_mantidos = 0
    aprovados = []
    ja_na_lista = set()
    for prioridade, motivo, chave, extra in candidatos:
        if chave in ja_na_lista:
            continue  # o cliente aparece uma vez só, no motivo de maior prioridade
        ja_na_lista.add(chave)
        cad = cadastro.get(chave) or {}
        hist = contatos.get(chave) or []
        ult = hist[-1] if hist else None
        if cad.get("nao_contatar") or (nomes_nao_contatar and vc.normalizar_texto(nome(chave)) in nomes_nao_contatar):
            fora["nao_contatar"] += 1
            continue
        if ult and etapas_fora and vc.normalizar_texto(ult["etapa"]) in etapas_fora:
            fora["etapa_encerrada"] += 1
            continue
        if tipo_pessoa and ha_tipo:
            t = tipo_de.get(chave, "")
            if t and t != tipo_pessoa:
                fora["tipo_pessoa"] += 1
                continue
            if not t:
                sem_tipo_mantidos += 1
        if prioridade != PRIORIDADE_RETORNO and ult:
            if ult["data_proximo_contato"] and ult["data_proximo_contato"] > hoje:
                fora["retorno_em_data_futura"] += 1
                continue
            if (hoje - ult["data_contato"]).days < intervalo:
                fora["intervalo_minimo"] += 1
                continue
        aprovados.append((prioridade, motivo, chave, extra))
    if sem_tipo_mantidos:
        avisos.append(f"{vc.plural(sem_tipo_mantidos, 'cliente sem tipo de pessoa informado foi mantido', 'clientes sem tipo de pessoa informado foram mantidos')} na lista, apesar do filtro.")

    # ---- corte e montagem -------------------------------------------------
    escolhidos, cortados = aprovados[:maximo], aprovados[maximo:]

    def contar(lista):
        saida = {m: 0 for m in ("retorno combinado", "proposta em aberto", "cliente parado")}
        for _, motivo, _, _ in lista:
            saida[motivo] += 1
        return saida

    itens = []
    for ordem, (prioridade, motivo, chave, extra) in enumerate(escolhidos, start=1):
        cad = cadastro.get(chave) or {}
        hist = contatos.get(chave) or []
        ult = hist[-1] if hist else None
        rp = resumo_pedidos(chave)
        sem_resposta = 0
        for c in reversed(hist):
            if c["respondeu"]:
                break
            sem_resposta += 1

        frase_ped = _frase_pedidos(rp["dias_sem"], rp["ultimo"], rp["n_janela"], janela) if rp else "sem pedido registrado"
        if motivo == "retorno combinado":
            prox = ult["data_proximo_contato"]
            atraso = (hoje - prox).days
            quando = "para hoje" if atraso == 0 else f"para {vc.fmt_data(prox)}, vencido há {vc.plural(atraso, 'dia', 'dias')}"
            frase = f"retorno combinado {quando}, último contato em {vc.fmt_data(ult['data_contato'])}"
            if ult["proximo_passo"]:
                frase += f', combinado: "{ult["proximo_passo"]}"'
            frase += "; " + frase_ped
        elif motivo == "proposta em aberto":
            frase = (f"proposta de {vc.fmt_moeda(extra['proposta_valor'])} em aberto há "
                     f"{vc.plural(extra['proposta_dias_em_aberto'], 'dia', 'dias')}, enviada em {vc.fmt_data(extra['proposta_data'])}")
            if extra["propostas_em_aberto"] > 1:
                frase += f" (o cliente tem {extra['propostas_em_aberto']} propostas em aberto)"
            frase += "; " + frase_ped
        else:
            frase = frase_ped
            if ult:
                frase += f"; último contato em {vc.fmt_data(ult['data_contato'])}"
        atingiu_limite = bool(limite_sem_resposta) and sem_resposta >= limite_sem_resposta
        if atingiu_limite:
            frase += (f"; já são {sem_resposta} contatos seguidos sem resposta "
                      f"(limite da empresa: {limite_sem_resposta}), avalie encerrar")

        item = {
            "ordem": ordem,
            "prioridade": prioridade,
            "motivo": motivo,
            "contato_id": vc.id_para_saida(chave),
            "cliente": nome(chave, extra.get("nome") or (ult["cliente"] if ult else "")),
            "frase": frase,
            "tipo_pessoa": tipo_de.get(chave, ""),
            "telefone": cad.get("telefone", ""),
            "cidade": cad.get("cidade", ""),
            "observacoes": cad.get("observacoes", ""),
            "dias_sem_pedido": rp["dias_sem"] if rp else None,
            "ultimo_pedido_data": rp["ultimo"]["data"].isoformat() if rp else None,
            "ultimo_pedido_valor": vc.dinheiro(rp["ultimo"]["total"]) if rp else None,
            "pedidos_na_janela": rp["n_janela"] if rp else 0,
            "valor_na_janela": vc.dinheiro(rp["valor_janela"]) if rp else 0.0,
            "ultimo_contato_data": ult["data_contato"].isoformat() if ult else None,
            "ultimo_contato_etapa": ult["etapa"] if ult else "",
            "ultimo_contato_respondeu": ("sim" if ult["respondeu"] else "não") if ult else "",
            "ultima_resposta": ult["resposta"] if ult else "",
            "proximo_passo": ult["proximo_passo"] if ult else "",
            "data_proximo_contato": ult["data_proximo_contato"].isoformat() if (ult and ult["data_proximo_contato"]) else None,
            "contatos_seguidos_sem_resposta": sem_resposta,
            "atingiu_limite_sem_resposta": atingiu_limite,
        }
        if motivo == "retorno combinado":
            item["dias_de_atraso_do_retorno"] = (hoje - ult["data_proximo_contato"]).days
        if motivo == "proposta em aberto":
            item["proposta_data"] = extra["proposta_data"].isoformat()
            item["proposta_valor"] = vc.dinheiro(extra["proposta_valor"])
            item["proposta_dias_em_aberto"] = extra["proposta_dias_em_aberto"]
        itens.append(item)

    return {
        "data_referencia": hoje.isoformat(),
        "parametros": {
            "dias_parado": dias_parado, "intervalo_minimo_contato_dias": intervalo,
            "max_contatos_dia": maximo, "janela_historico_dias": janela,
            "dias_proposta_aberta": dias_proposta if propostas else None,
            "tentativas_sem_resposta": limite_sem_resposta,
            "recorte_min_pedidos": recorte_min, "recorte_incluir_pj": recorte_pj,
            "etapas_fora_da_lista": cfg.get("etapas_fora_da_lista", []),
            "situacoes_validas": cfg.get("situacoes_validas", []),
            "situacoes_canceladas": cfg.get("situacoes_canceladas", []),
            "filtro_tipo_pessoa": tipo_pessoa or "",
        },
        "resumo": {
            "na_lista": len(itens),
            "na_lista_por_motivo": contar(escolhidos),
            "ficaram_de_fora_pelo_limite": len(cortados),
            "ficaram_de_fora_pelo_limite_por_motivo": contar(cortados),
            "nao_entraram": fora,
            "definicoes": {
                "ficaram_de_fora_pelo_limite": "Clientes que cumpriam as regras mas passaram do máximo de contatos por dia. Voltam nas próximas listas.",
                "nao_contatar": "Marcados com nao_contatar = sim na aba Clientes.",
                "etapa_encerrada": "Último contato registrado em etapa que não entra na lista (etapas_fora_da_lista).",
                "tipo_pessoa": "Tipo de pessoa diferente do filtro pedido.",
                "intervalo_minimo": "Contatados há menos dias que o intervalo mínimo.",
                "retorno_em_data_futura": "Têm retorno combinado para uma data que ainda não chegou.",
                "recorte": ("Clientes parados que ficaram fora pelo recorte: menos pedidos válidos na janela que "
                            "recorte_min_pedidos e não são pessoa jurídica (ou recorte_incluir_pj = não)."),
            },
        },
        "lista": itens,
        "avisos": avisos,
    }


def texto_resumo(r: dict) -> str:
    hoje = vc.ler_data(r["data_referencia"])
    res = r["resumo"]
    pm = res["na_lista_por_motivo"]
    linhas = [f"LISTA DO DIA {vc.fmt_data(hoje)}"]
    if not r["lista"]:
        linhas.append("Ninguém para contatar hoje pelas regras atuais.")
    else:
        partes = []
        if pm["retorno combinado"]:
            partes.append(vc.plural(pm["retorno combinado"], "retorno combinado", "retornos combinados"))
        if pm["proposta em aberto"]:
            partes.append(vc.plural(pm["proposta em aberto"], "proposta em aberto", "propostas em aberto"))
        if pm["cliente parado"]:
            partes.append(vc.plural(pm["cliente parado"], "cliente parado", "clientes parados"))
        linhas.append(f"{vc.plural(res['na_lista'], 'contato', 'contatos')} na lista: " + ", ".join(partes) + ".")
    limite = r["parametros"]["max_contatos_dia"]
    n = res["ficaram_de_fora_pelo_limite"]
    if n:
        linhas.append(f"Ficaram de fora pelo limite de {limite} por dia: {n}. Eles voltam nas próximas listas.")
    else:
        linhas.append(f"Ninguém ficou de fora pelo limite de {limite} por dia.")
    nomes = {
        "nao_contatar": "marcados como não contatar", "etapa_encerrada": "em etapa encerrada",
        "tipo_pessoa": "de outro tipo de pessoa", "intervalo_minimo": "contatados há pouco tempo",
        "retorno_em_data_futura": "com retorno combinado para outra data",
    }
    ne = [f"{v} {nomes[k]}" for k, v in res["nao_entraram"].items() if v and k in nomes]
    if ne:
        linhas.append("Não entraram: " + "; ".join(ne) + ".")
    par = r["parametros"]
    n_rec = res["nao_entraram"].get("recorte", 0)
    if par.get("recorte_min_pedidos", 1) > 1:
        regra = f"menos de {par['recorte_min_pedidos']} pedidos em {_texto_janela(par['janela_historico_dias'])}"
        regra += " e não são pessoa jurídica" if par.get("recorte_incluir_pj") else ""
        linhas.append(f"Ficaram de fora pelo recorte de clientes parados: {n_rec} ({regra}).")
    linhas.append("")
    for it in r["lista"]:
        cid = f" (código {it['contato_id']})" if it["contato_id"] else ""
        linhas.append(f"{it['ordem']:>2}. [{it['motivo']}] {it['cliente']}{cid}")
        linhas.append(f"    {it['frase']}")
    if r["avisos"]:
        linhas.append("")
        linhas.append("AVISOS")
        linhas.extend(f"- {a}" for a in r["avisos"])
    return "\n".join(linhas)


def principal():
    p = argparse.ArgumentParser(
        description=(
            "Monta a lista de quem contatar hoje, em ordem de prioridade, com o motivo escrito em frase.\n"
            "Lê os pedidos (páginas JSON do conector do Bling ou CSV) e a base de acompanhamento (.xlsx).\n"
            "As regras (dias parado, intervalo mínimo, máximo por dia) vêm da aba Config da base."
        ),
        epilog=(
            "Exemplos:\n"
            "  python3 lista_diaria.py --pedidos dados/pedidos/ --base base/base-de-acompanhamento.xlsx\n"
            "  python3 lista_diaria.py --pedidos pedidos.csv --col-data \"Data\" --col-total \"Valor total\" \\\n"
            "      --col-cliente \"Cliente\" --col-situacao \"Situação\" --situacoes-validas \"Atendido,Em aberto\" \\\n"
            "      --situacoes-canceladas \"Cancelado\" --base base.xlsx --hoje 03/12/2026\n"
            "A saída não inclui CPF nem CNPJ."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--pedidos", nargs="+", required=True, metavar="CAMINHO",
                   help="pasta com as páginas JSON do conector, ou um ou mais arquivos .json/.csv de pedidos")
    p.add_argument("--base", required=True, metavar="ARQUIVO.xlsx", help="planilha da base de acompanhamento")
    p.add_argument("--hoje", metavar="DATA", help="data de referência (AAAA-MM-DD ou DD/MM/AAAA). Padrão: hoje")
    p.add_argument("--saida", metavar="ARQUIVO.json",
                   help="onde gravar a lista em JSON (padrão: lista-do-dia-AAAA-MM-DD.json na pasta atual)")
    p.add_argument("--tipo-pessoa", choices=["F", "J", "f", "j"],
                   help="mostra só pessoa física (F) ou jurídica (J), quando os pedidos trazem esse dado")
    p.add_argument("--max-contatos", type=int, metavar="N", help="troca, só nesta rodada, o máximo de contatos do dia")
    p.add_argument("--recorte-min-pedidos", type=int, metavar="N",
                   help="troca, só nesta rodada, o mínimo de pedidos do recorte de cliente parado (1 desliga o recorte)")
    g = p.add_argument_group("propostas em aberto (opcional)")
    g.add_argument("--propostas", nargs="+", metavar="CAMINHO",
                   help="pasta ou arquivos de propostas, no mesmo padrão dos pedidos (JSON do conector ou CSV)")
    g.add_argument("--dias-proposta", type=int, metavar="X",
                   help="proposta em aberto há mais de X dias entra na lista (padrão: dias_proposta_aberta da Config)")
    g.add_argument("--situacoes-proposta-aberta", metavar="LISTA",
                   help='situações que contam como proposta em aberto, separadas por vírgula. Sem isso, todas as propostas do arquivo contam')
    vc.adicionar_argumentos_situacao(p)
    vc.adicionar_argumentos_csv(p)
    args = p.parse_args()

    hoje = vc.ler_data(args.hoje, "parâmetro --hoje") if args.hoje else date.today()
    base = vc.ler_base(args.base)
    cfg = dict(base["config"])
    if args.situacoes_validas is not None:
        cfg["situacoes_validas"] = vc.ler_lista_texto(args.situacoes_validas)
    if args.situacoes_canceladas is not None:
        cfg["situacoes_canceladas"] = vc.ler_lista_texto(args.situacoes_canceladas)
    if args.max_contatos is not None:
        if args.max_contatos < 0:
            raise vc.ErroVendas("--max-contatos não pode ser negativo.")
        cfg["max_contatos_dia"] = args.max_contatos
    if args.recorte_min_pedidos is not None:
        if args.recorte_min_pedidos < 1:
            raise vc.ErroVendas("--recorte-min-pedidos começa em 1.")
        cfg["recorte_min_pedidos"] = args.recorte_min_pedidos
    if args.dias_proposta is not None:
        if args.dias_proposta < 0:
            raise vc.ErroVendas("--dias-proposta não pode ser negativo.")
        cfg["dias_proposta_aberta"] = args.dias_proposta

    mapa = vc.mapa_csv_dos_argumentos(args)
    pedidos, info = vc.ler_pedidos(args.pedidos, cfg["situacoes_validas"], cfg["situacoes_canceladas"], mapa)
    avisos = list(info["avisos"])
    propostas = None
    info_prop = None
    if args.propostas:
        propostas, info_prop = vc.ler_pedidos(args.propostas, args.situacoes_proposta_aberta, None, mapa,
                                              avisar_situacao_ignorada=False)
        avisos += [f"Propostas: {a}" for a in info_prop["avisos"]]

    r = montar_lista(pedidos, base, hoje, propostas=propostas,
                     tipo_pessoa=(args.tipo_pessoa or "").upper() or None, config=cfg, avisos_iniciais=avisos)
    r["leitura_dos_pedidos"] = {k: v for k, v in info.items() if k != "avisos"}
    if info_prop:
        r["leitura_das_propostas"] = {k: v for k, v in info_prop.items() if k != "avisos"}

    saida = args.saida or f"lista-do-dia-{hoje.isoformat()}.json"
    vc.gravar_json(saida, r)
    print(texto_resumo(r))
    print()
    print(f"Pedidos lidos: {info['pedidos']} ({info['validos']} válidos, {info['cancelados']} cancelados, "
          f"{info['duplicados_removidos']} repetidos removidos).")
    print(f"Lista gravada em: {saida}")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
