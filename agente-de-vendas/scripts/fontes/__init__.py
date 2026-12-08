# -*- coding: utf-8 -*-
"""
fontes: a camada que liga o Vendas em Dia a qualquer sistema de pedidos (ERP ou CRM).

Cada fonte tem um adaptador nesta pasta. O adaptador só faz uma coisa: transformar o que o
sistema de origem entrega em "registros de fonte", todos com o mesmo desenho. Daí em diante
nenhum script sabe de onde o pedido veio: lista, placar, resumo e painel dependem só do
formato interno, descrito em implantacao/formato-de-pedidos.md.

Adaptadores que vêm no pacote:
  bling_conector   páginas que o agente salva a partir do conector do Bling (modo simples)
  bling_api        leitura direta da API v3 do Bling, feita pelo computador (modo protegido)
  csv              exportação em CSV de qualquer sistema (módulo arquivo_csv.py)
  modelo           adaptador-modelo comentado, para ligar um sistema novo

Dois desenhos de dado:

1. Registro de fonte (só na memória do computador; pode trazer dado pessoal):
     {"id": "9001", "data": "2026-11-30", "total": 1092.5, "situacao": "9",
      "cliente": {"id_origem": "1501", "nome": "Loja Exemplo", "tipo_pessoa": "J",
                  "telefone": "", "email": "", "cidade": ""}}
   O documento (CPF ou CNPJ) NUNCA entra no registro de fonte: não há campo para ele.

2. Pedido no formato interno (o que os scripts usam):
     {"id": "9001", "data": "2026-11-30", "total": 1092.5, "situacao": "9",
      "contato_id": "C0042", "cliente": "C0042", "tipo_pessoa": "J"}
   No modo protegido, contato_id e cliente são o código interno. No modo simples, são o
   código do cliente no sistema de origem e o nome.

Página no formato interno (arquivo em dados/pedidos/):
     {"_meta": {"formato": "vendas-em-dia/pedidos", "versao": 1, "fonte": "bling_api",
                "modo_dados": "protegido", "registros": 2, ...},
      "pedidos": [ <pedido no formato interno>, ... ]}

Só usa a biblioteca padrão do Python e o vendas_core.py.
"""
from __future__ import annotations

import importlib
import os
import re
import sys

_SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
import vendas_core as vc  # noqa: E402

FORMATO = "vendas-em-dia/pedidos"
VERSAO = 1
CAMPOS_DO_PEDIDO = ("id", "data", "total", "situacao", "contato_id", "cliente", "tipo_pessoa")
CAMPOS_DO_CLIENTE = ("id_origem", "nome", "tipo_pessoa", "telefone", "email", "cidade")
# nome usado na Config (fonte_pedidos) e na ficha -> módulo desta pasta
ADAPTADORES = {"bling_conector": "bling_conector", "bling_api": "bling_api", "csv": "arquivo_csv", "modelo": "modelo"}
RE_CODIGO = re.compile(r"^C\d{4,}$")


def e_codigo(valor) -> bool:
    """Diz se o texto tem o desenho de um código interno de cliente (C0042)."""
    return bool(RE_CODIGO.match(str(valor or "").strip()))


def carregar(nome: str):
    """Devolve o módulo do adaptador pelo nome."""
    chave = vc.normalizar_texto(nome).replace(" ", "_").replace("-", "_")
    if chave not in ADAPTADORES:
        raise vc.ErroVendas(
            f'Não conheço a fonte de pedidos "{nome}". As que existem: {", ".join(sorted(ADAPTADORES))}. '
            "Para ligar um sistema novo, veja implantacao/como-ligar-uma-fonte-nova.md."
        )
    return importlib.import_module("fontes." + ADAPTADORES[chave])


def tipo_pessoa(valor) -> str:
    """F, J ou vazio. Qualquer outro valor (por exemplo E, de estrangeiro) vira vazio."""
    s = vc.normalizar_texto(valor)
    if s in ("f", "pf", "fisica", "pessoa fisica"):
        return "F"
    if s in ("j", "pj", "juridica", "pessoa juridica"):
        return "J"
    return ""


def sem_documento(valor) -> str:
    """Tira de um texto qualquer trecho com formato de CPF ou CNPJ. Usado nos campos de pessoa."""
    texto = "" if valor is None else str(valor).strip()
    if not texto:
        return ""
    return re.sub(r"\s{2,}", " ", vc._RE_DOCUMENTO.sub(" ", texto)).strip()


def registro(id_pedido, data, total, situacao, id_origem, nome="", tipo="", telefone="", email="", cidade="",
             onde: str = "") -> dict:
    """Monta um registro de fonte. É a única porta de entrada: o documento não tem lugar aqui."""
    r = {
        "id": vc.normalizar_id(id_pedido),
        "data": data,
        "total": total,
        "situacao": situacao,
        "cliente": {
            "id_origem": vc.normalizar_id(id_origem),
            "nome": sem_documento(nome),
            "tipo_pessoa": tipo_pessoa(tipo),
            "telefone": sem_documento(telefone),
            "email": sem_documento(email),
            "cidade": sem_documento(cidade),
        },
    }
    if onde:
        r["_onde"] = onde
    return r


def pedido_simples(reg: dict) -> dict:
    """Registro de fonte -> pedido no formato interno, modo simples (código de origem e nome)."""
    cli = reg.get("cliente") or {}
    p = {"id": reg.get("id", ""), "data": reg.get("data"), "total": reg.get("total"), "situacao": reg.get("situacao"),
         "contato_id": cli.get("id_origem", ""), "cliente": cli.get("nome", ""), "tipo_pessoa": cli.get("tipo_pessoa", "")}
    if reg.get("_onde"):
        p["_onde"] = reg["_onde"]
    return p


def pedido_protegido(reg: dict, codigo: str) -> dict:
    """Registro de fonte -> pedido no formato interno, modo protegido (só o código interno)."""
    cli = reg.get("cliente") or {}
    return {"id": reg.get("id", ""), "data": _data_iso(reg.get("data")), "total": _total_json(reg.get("total")),
            "situacao": vc.normalizar_id(reg.get("situacao")) if reg.get("situacao") is not None else None,
            "contato_id": codigo, "cliente": codigo, "tipo_pessoa": cli.get("tipo_pessoa", "")}


def _data_iso(valor):
    d = vc.ler_data(valor)
    return d.isoformat() if d else None


def _total_json(valor):
    if valor is None or str(valor).strip() == "":
        return None
    return vc.dinheiro(vc.ler_numero(valor))


def normalizado(pedido: dict) -> dict:
    """Pedido no formato interno com data em AAAA-MM-DD, total em número e situação em texto.

    Serve para comparar o que adaptadores diferentes entregam para os mesmos pedidos.
    """
    return {
        "id": vc.normalizar_id(pedido.get("id")), "data": _data_iso(pedido.get("data")),
        "total": _total_json(pedido.get("total")),
        "situacao": vc.normalizar_id(pedido.get("situacao")) if pedido.get("situacao") is not None else None,
        "contato_id": vc.normalizar_id(pedido.get("contato_id")), "cliente": str(pedido.get("cliente") or "").strip(),
        "tipo_pessoa": tipo_pessoa(pedido.get("tipo_pessoa")),
    }


def pagina_interna(pedidos: list, fonte: str, modo_dados: str, **meta) -> dict:
    """Embrulha pedidos no formato interno, pronto para gravar em dados/pedidos/."""
    cab = {"formato": FORMATO, "versao": VERSAO, "fonte": fonte, "modo_dados": modo_dados, "registros": len(pedidos)}
    cab.update({k: v for k, v in meta.items() if v is not None})
    limpos = [{c: p.get(c) for c in CAMPOS_DO_PEDIDO} for p in pedidos]
    return {"_meta": cab, "pedidos": limpos}


def e_pagina_interna(obj) -> bool:
    return (isinstance(obj, dict) and isinstance(obj.get("pedidos"), list)
            and isinstance(obj.get("_meta"), dict) and obj["_meta"].get("formato") == FORMATO)


def pedidos_da_pagina_interna(obj: dict, caminho: str) -> list:
    """Página no formato interno -> pedidos no formato interno, com o lugar de cada um para as mensagens de erro."""
    versao = obj["_meta"].get("versao")
    if versao != VERSAO:
        raise vc.ErroVendas(
            f'O arquivo "{caminho}" está na versão {versao} do formato de pedidos, e este pacote lê a versão {VERSAO}. '
            "Refaça a leitura completa dos pedidos."
        )
    nome = os.path.basename(caminho)
    saida = []
    for i, p in enumerate(obj["pedidos"], start=1):
        if not isinstance(p, dict):
            raise vc.ErroVendas(f'No arquivo "{caminho}", o item {i} da lista "pedidos" não é um pedido.')
        saida.append({
            "id": vc.normalizar_id(p.get("id")), "contato_id": vc.normalizar_id(p.get("contato_id")),
            "cliente": str(p.get("cliente") or "").strip(), "tipo_pessoa": tipo_pessoa(p.get("tipo_pessoa")),
            "data": p.get("data"), "total": p.get("total"), "situacao": p.get("situacao"),
            "_onde": f'arquivo "{nome}", pedido id {p.get("id", "?")}',
        })
    return saida
