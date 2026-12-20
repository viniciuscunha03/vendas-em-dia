#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel_analise.py: o agente responde aos pedidos de análise de reunião do painel (tarefa 1, etapa 5).

O painel grava o pedido em <painel>/sugestoes/pedidos/<código>.json e a conversa, uma fala por linha, em
<painel>/reunioes/analise/<código>.txt. No modo protegido, nome, telefone, e-mail e site do cliente já chegam
trocados por marcas ({cliente}, {nome}, {numero_1}...). O formato da resposta está em painel-do-vendedor/sugestoes/LEIA-ME.md.

Comandos:
  pendentes --painel <pasta>                     lista os pedidos esperando resposta (só código, data e tamanho)
  conferir  --painel <pasta> <código> <resposta> confere a resposta escrita pelo agente, sem gravar nada
  gravar    --painel <pasta> <código> <resposta> confere e, se estiver tudo certo, grava onde o painel lê

O que a conferência recusa, antes de o painel ler:
  - resposta fora do formato, de outro pedido, ou maior que 64 KB;
  - marca que não veio no pedido nem na conversa (o painel mostraria "[conferir]" no lugar); só {cliente} e {nome}
    valem sempre, porque {nome_completo} e {sobrenome} não existem quando a pessoa tem um nome só;
  - trecho que aponta para fala que não existe na conversa;
  - data que não é data de verdade, ou fora de um ano a partir da reunião;
  - CPF, CNPJ, e-mail, telefone ou site escritos por extenso (no modo protegido, só marcas).

O painel confere tudo de novo quando lê (filtro de dado sensível, trechos e formato): esta conferência existe para o
agente corrigir antes, e não substitui a do painel. Nada aqui imprime a conversa nem o que o cliente disse.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date

LIMITE = 64 * 1024
CODIGO = re.compile(r"^R\d{1,9}-\d{8}T\d{4}(-\d{1,3})?$")  # igual a painel-do-vendedor/sugestoes/__init__.py
MARCA = re.compile(r"\{([a-z_]+?)(_\d+)?\}", re.I)
TIPOS_DE_MARCA = {"cliente", "nome", "nome_completo", "sobrenome", "numero", "email", "site"}  # igual a painel-do-vendedor/servidor/protegido.py
# {cliente} e {nome} o painel sempre tem; {nome_completo} e {sobrenome} só quando a pessoa tem sobrenome, então só valem se vieram
MARCAS_DE_SEMPRE = {"{cliente}", "{nome}"}
FALA = re.compile(r"^(f\d{1,5}) ")
HORA = re.compile(r"^\d{2}:\d{2}:\d{2}$")
DOC = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b|\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")
EMAIL = re.compile(r"[^\s@{}]+@[^\s@{}]+\.[a-z]{2,}", re.I)
SITE = re.compile(r"(?:https?://|\bwww\.)\S+|\b[a-z0-9-]+\.(?:com|net|org)(?:\.br)?\b", re.I)
TELEFONE = re.compile(r"(?<!\d)(?:\+?\d(?:[\s.()-]{0,2}|,(?=\d))){8,}(?!\d)")  # vírgula só entre algarismos, como no painel
CAMPOS = {"resumo", "quer", "quer_itens", "objecoes", "objecoes_itens", "combinados", "etapa", "tarefa", "email"}
QUEM_TIPO = {"Nós": {"tarefa", "bloco", "reuniao"}, "Cliente": {"aguardando"}}


class ErroPedido(Exception):
    pass


def _pastas(painel):
    """As pastas que o painel usa. A das reuniões pode mudar em config/conectores.json (pasta_reunioes), como no painel."""
    reunioes = "reunioes"
    try:
        with open(os.path.join(painel, "config", "conectores.json"), encoding="utf-8") as f:
            reunioes = json.load(f).get("pasta_reunioes") or reunioes
    except (OSError, ValueError):
        pass
    return (os.path.join(painel, "sugestoes", "pedidos"), os.path.join(painel, reunioes, "analise"),
            os.path.join(painel, "sugestoes", "entrada"))


def _ler(caminho, limite=LIMITE * 16):
    if os.path.islink(caminho) or not os.path.isfile(caminho):
        raise ErroPedido("Arquivo não encontrado: " + os.path.basename(caminho))
    if os.path.getsize(caminho) > limite:
        raise ErroPedido("Arquivo grande demais: " + os.path.basename(caminho))
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def ler_pedido(painel, codigo):
    if not CODIGO.match(codigo or ""):
        raise ErroPedido("Código de pedido inválido.")
    pedidos, analise, _ = _pastas(painel)
    try:
        pedido = json.loads(_ler(os.path.join(pedidos, codigo + ".json")))
    except ValueError:
        raise ErroPedido("O pedido não é um JSON válido.")
    if not isinstance(pedido, dict) or pedido.get("codigo") != codigo or pedido.get("tipo") != "analise_reuniao":
        raise ErroPedido("O pedido está fora do formato.")
    conversa = _ler(os.path.join(analise, codigo + ".txt"))
    return pedido, conversa


def pendentes(painel):
    pedidos, _, entrada = _pastas(painel)
    if not os.path.isdir(pedidos):
        return []
    saida = []
    for nome in sorted(os.listdir(pedidos)):
        codigo = nome[:-5] if nome.endswith(".json") else ""
        if not CODIGO.match(codigo):
            continue
        try:
            pedido, conversa = ler_pedido(painel, codigo)
        except ErroPedido as e:
            saida.append({"codigo": codigo, "problema": str(e)})
            continue
        saida.append({"codigo": codigo, "reuniao": str((pedido.get("reuniao") or {}).get("inicio", ""))[:10],
                      "falas": sum(1 for l in conversa.splitlines() if FALA.match(l)),
                      "respondido": os.path.exists(os.path.join(entrada, codigo + ".json"))})
    return saida


def _textos(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _textos(v)
    elif isinstance(o, list):
        for v in o:
            yield from _textos(v)
    elif isinstance(o, str):
        yield o


DATA_HORA_VALOR = re.compile(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2})?|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}:\d{2}(?::\d{2})?|(?<![\d.])(?:\d{1,2}(?:\.\d{3}){2}|\d{1,3}\.\d{3})(?:,\d{1,3})?(?![\d]|[.,]\d)")  # milhar até 99 milhões, como no painel


def _sem_marcas(t):
    """O texto sem as marcas, as datas, as horas e os valores, para a busca de telefone não confundir data com número."""
    return DATA_HORA_VALOR.sub(" ", MARCA.sub(" ", t))


def _conferir_trecho(onde, trecho, falas, problemas):
    if trecho is None:
        return
    if not isinstance(trecho, dict):
        problemas.append("%s: o trecho precisa ser {\"fala\": \"f12\"}, {\"falas\": [...]} ou {\"inicio\", \"fim\"}." % onde)
        return
    if "fala" in trecho:
        lista = [trecho["fala"]]
    elif "falas" in trecho:
        lista = trecho["falas"] if isinstance(trecho["falas"], list) and 0 < len(trecho["falas"]) <= 20 else [None]
    elif "inicio" in trecho or "fim" in trecho:
        if not (HORA.match(str(trecho.get("inicio", ""))) and HORA.match(str(trecho.get("fim", ""))) and trecho["inicio"] <= trecho["fim"]):
            problemas.append("%s: o trecho de início e fim precisa ser HH:MM:SS, com o início antes do fim." % onde)
        return
    else:
        lista = [None]
    fora = [str(x) for x in lista if x not in falas]
    if fora:
        problemas.append("%s: o trecho aponta para fala que não existe na conversa (%s)." % (onde, ", ".join(fora[:3])))


def _conferir_data(onde, valor, base, problemas, obrigatoria=False):
    if valor in (None, "") and not obrigatoria:
        return
    try:
        d = date.fromisoformat(str(valor))
    except ValueError:
        problemas.append("%s: a data precisa ser AAAA-MM-DD de verdade (veio %r)." % (onde, str(valor)[:20]))
        return
    if base and not 0 <= (d - base).days <= 366:
        problemas.append("%s: a data %s está antes da reunião ou mais de um ano depois." % (onde, d.isoformat()))


def conferir(pedido, conversa, resposta):
    """Lista de problemas da resposta, em português simples. Lista vazia: pode gravar."""
    problemas = []
    texto = json.dumps(resposta, ensure_ascii=False)
    if len(texto.encode("utf-8")) > LIMITE:
        return ["A resposta passa de 64 KB: encurte o resumo e o e-mail."]
    if not isinstance(resposta, dict) or resposta.get("tipo") != "pos_reuniao" or not isinstance(resposta.get("conteudo"), dict):
        return ["A resposta precisa ter \"tipo\": \"pos_reuniao\" e \"conteudo\" com os campos da análise."]
    if resposta.get("pedido") != pedido["codigo"]:
        problemas.append("O campo \"pedido\" precisa ser %s, o código deste pedido." % pedido["codigo"])
    if not isinstance(resposta.get("alvo"), dict) or not isinstance(resposta.get("fontes", []), list):
        problemas.append("Faltam \"alvo\" (objeto) ou \"fontes\" (lista).")
    c = resposta["conteudo"]
    estranhos = sorted(set(c) - CAMPOS)
    if estranhos:
        problemas.append("Campos que o painel não conhece: %s." % ", ".join(estranhos))

    # marcas: só as que vieram no pedido ou na conversa, e as de sempre
    conhecidas = MARCAS_DE_SEMPRE | {m.group(0).lower() for m in MARCA.finditer(json.dumps(pedido, ensure_ascii=False) + conversa)
                                     if m.group(1).lower() in TIPOS_DE_MARCA}
    inventadas = sorted({m.group(0) for t in _textos(c) for m in MARCA.finditer(t)
                         if m.group(1).lower() in TIPOS_DE_MARCA and m.group(0).lower() not in conhecidas})
    if inventadas:
        problemas.append("Marcas que não vieram no pedido: %s. Copie as marcas da conversa, não crie novas." % ", ".join(inventadas[:5]))

    soltos = [t for t in _textos(c)]
    if any(DOC.search(t) for t in soltos):
        problemas.append("A resposta tem CPF ou CNPJ: tire.")
    if any(EMAIL.search(_sem_marcas(t)) or SITE.search(_sem_marcas(t)) for t in soltos):
        problemas.append("A resposta tem e-mail ou site escrito por extenso: use a marca que veio na conversa.")
    if any(TELEFONE.search(_sem_marcas(t)) for t in soltos):
        problemas.append("A resposta tem número com 8 algarismos ou mais (telefone?): use a marca que veio na conversa.")

    falas = {m.group(1) for m in map(FALA.match, conversa.splitlines()) if m}
    try:
        base = date.fromisoformat(str((pedido.get("reuniao") or {}).get("inicio", ""))[:10])
    except ValueError:
        base = None
    for campo in ("quer_itens", "objecoes_itens"):
        for i, it in enumerate(c.get(campo) or []):
            if not isinstance(it, dict) or not str(it.get("texto", "")).strip():
                problemas.append("%s %d: cada item precisa de \"texto\"." % (campo, i + 1))
                continue
            _conferir_trecho("%s %d" % (campo, i + 1), it.get("trecho"), falas, problemas)
    combinados = c.get("combinados") or []
    if not isinstance(combinados, list):
        problemas.append("\"combinados\" precisa ser uma lista.")
        combinados = []
    for i, k in enumerate(combinados):
        onde = "Combinado %d" % (i + 1)
        if not isinstance(k, dict) or not str(k.get("texto", "")).strip():
            problemas.append(onde + ": precisa de \"texto\".")
            continue
        if k.get("tipo") not in QUEM_TIPO.get(k.get("quem"), set()):
            problemas.append(onde + ": \"quem\" é Nós (tarefa, bloco ou reuniao) ou Cliente (aguardando).")
        _conferir_data(onde, k.get("data"), base, problemas)
        if k.get("tipo") == "reuniao" and k.get("data") and not re.match(r"^\d{2}:\d{2}$", str(k.get("hora", ""))):
            problemas.append(onde + ": reunião com data precisa de \"hora\" HH:MM.")
        _conferir_trecho(onde, k.get("trecho"), falas, problemas)
    t = c.get("tarefa")
    if t is not None:
        if not isinstance(t, dict) or not str(t.get("titulo", "")).strip():
            problemas.append("Próxima tarefa: precisa de \"titulo\".")
        else:
            _conferir_data("Próxima tarefa", t.get("data"), base, problemas)
            _conferir_trecho("Próxima tarefa", t.get("trecho"), falas, problemas)
    etapas = ((pedido.get("reuniao") or {}).get("negocio") or {}).get("etapas") or []
    if c.get("etapa") and etapas and c["etapa"] not in etapas:
        problemas.append("A etapa precisa ser uma das do pedido: %s." % ", ".join(etapas))
    return problemas


def gravar(painel, codigo, resposta):
    """Confere e grava em <painel>/sugestoes/entrada/<código>.json, só se não houver problema. Devolve os problemas."""
    pedido, conversa = ler_pedido(painel, codigo)
    problemas = conferir(pedido, conversa, resposta)
    if problemas:
        return problemas
    _, _, entrada = _pastas(painel)
    try:
        os.makedirs(entrada, mode=0o700, exist_ok=True)
        destino = os.path.join(entrada, codigo + ".json")
        if os.path.islink(entrada) or os.path.islink(destino):
            return ["Há um atalho no lugar da pasta ou da resposta: não gravei."]
        # nome novo, criado só por este programa (mkstemp não segue atalho), e depois a troca: o painel nunca lê pela metade
        fd, temporario = tempfile.mkstemp(dir=entrada, prefix="." + codigo + "-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(resposta, f, ensure_ascii=False, indent=1)
            os.replace(temporario, destino)
        except BaseException:
            os.unlink(temporario)
            raise
    except OSError:
        return ["Não consegui gravar na pasta do painel (sem permissão ou sem espaço). Nada foi gravado."]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description="Responde aos pedidos de análise de reunião do painel, com conferência antes de gravar.")
    ap.add_argument("comando", choices=["pendentes", "conferir", "gravar"])
    ap.add_argument("codigo", nargs="?")
    ap.add_argument("resposta", nargs="?", help="arquivo .json com a resposta escrita pelo agente")
    ap.add_argument("--painel", required=True, help="pasta do painel")
    a = ap.parse_args(argv)
    try:
        if a.comando == "pendentes":
            lista = pendentes(a.painel)
            print(json.dumps(lista, ensure_ascii=False, indent=1) if lista else "Nenhum pedido de análise esperando.")
            return 0
        if not a.codigo or not a.resposta:
            print("Diga o código do pedido e o arquivo da resposta.")
            return 2
        try:
            resposta = json.loads(_ler(a.resposta, LIMITE))
        except ValueError:
            print("A resposta não é um JSON válido.")
            return 1
        if a.comando == "conferir":
            pedido, conversa = ler_pedido(a.painel, a.codigo)
            problemas = conferir(pedido, conversa, resposta)
        else:
            problemas = gravar(a.painel, a.codigo, resposta)
    except ErroPedido as e:
        print(str(e))
        return 1
    if problemas:
        print("Não está pronto. Corrija e confira de novo:")
        for p in problemas:
            print("- " + p)
        return 1
    print("Tudo certo." + (" Gravado; o painel mostra a análise na próxima atualização." if a.comando == "gravar" else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
