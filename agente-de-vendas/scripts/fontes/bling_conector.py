# -*- coding: utf-8 -*-
"""
Adaptador bling_conector: páginas de pedidos de venda que o agente salva a partir do conector
do Bling (modo simples). Formato de entrada, como o conector entrega:

  {"_meta": {...}, "data": [{"id": 1, "data": "2026-11-30", "total": 1092.5,
     "contato": {"id": 1501, "nome": "Loja Exemplo", "tipoPessoa": "J", "numeroDocumento": "..."},
     "situacao": {"id": 9, "valor": 1}}]}

O campo numeroDocumento (CPF ou CNPJ) é ignorado de propósito: nunca é lido.
Neste modo o nome do cliente passa pelo agente de IA. Para evitar isso, use o modo protegido.
"""
from __future__ import annotations

import os

import vendas_core as vc
import fontes

NOME = "bling_conector"


def e_pagina(obj) -> bool:
    """Página do conector: dicionário com a lista "data", ou a lista solta."""
    return (isinstance(obj, dict) and isinstance(obj.get("data"), list)) or isinstance(obj, list)


def itens_e_meta(obj):
    if isinstance(obj, dict) and isinstance(obj.get("data"), list):
        return obj["data"], (obj.get("_meta") if isinstance(obj.get("_meta"), dict) else {})
    return obj, {}


def registro_do_item(it: dict, onde: str = "") -> dict:
    """Um pedido do Bling (do conector ou da API, o desenho é o mesmo) -> registro de fonte."""
    contato = it.get("contato") if isinstance(it.get("contato"), dict) else {}
    situ = it.get("situacao")
    if isinstance(situ, dict):
        situ = situ.get("id", situ.get("valor"))
    # Atenção: numeroDocumento (CPF/CNPJ) é ignorado de propósito. Nunca é lido.
    return fontes.registro(
        vc.normalizar_id(it.get("id")) or vc.normalizar_id(it.get("numero")), it.get("data"), it.get("total"), situ,
        contato.get("id"), contato.get("nome"), contato.get("tipoPessoa"), onde=onde)


def registros(obj, caminho: str = "") -> list:
    """Página do conector já carregada -> lista de registros de fonte."""
    itens, _ = itens_e_meta(obj)
    nome = os.path.basename(caminho) if caminho else "página do conector"
    saida = []
    for i, it in enumerate(itens, start=1):
        if not isinstance(it, dict):
            raise vc.ErroVendas(f'No arquivo "{caminho}", o item {i} da lista "data" não é um pedido.')
        saida.append(registro_do_item(it, f'arquivo "{nome}", pedido id {it.get("id", "?")}'))
    return saida
