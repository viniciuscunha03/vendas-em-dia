# -*- coding: utf-8 -*-
"""
Adaptador-modelo: ponto de partida para ligar um CRM ou ERP novo ao Vendas em Dia.

Copie este arquivo com o nome do sistema (por exemplo fontes/tiny_api.py), troque o que está
marcado com TROCAR e registre o nome em ADAPTADORES, no fontes/__init__.py. O guia completo
está em implantacao/como-ligar-uma-fonte-nova.md.

O que todo adaptador entrega: uma lista de "registros de fonte", montados SEMPRE pela função
fontes.registro(). Ela não tem campo para documento: CPF e CNPJ não entram nem por engano.
Daí em diante o resto do sistema não sabe de onde o pedido veio.

Este modelo lê um arquivo JSON de exemplo com o desenho abaixo (um sistema inventado):

  {"vendas": [
     {"codigo": "A-1", "emitida_em": "30/11/2026", "valor": "1.092,50", "status": "faturada",
      "comprador": {"ref": "77", "razao": "Loja Exemplo", "pf_pj": "PJ", "fone": "(11) 3000-0000",
                    "mail": "contato@exemplo.invalid", "municipio": "Campinas", "cnpj": "nunca lido"}}
  ]}

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import json
import os

import vendas_core as vc
import fontes

NOME = "modelo"   # TROCAR: o nome curto do sistema, igual ao registrado em ADAPTADORES


def registros(caminho: str) -> list:
    """Arquivo de exemplo -> lista de registros de fonte.

    Num adaptador de API, esta função recebe a resposta de uma página já convertida em dicionário,
    e quem cuida de autenticação, paginação e limite de requisições é outra função (veja bling_api.py).
    """
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            obj = json.load(f)
    except (OSError, ValueError):
        # Erro sempre em linguagem simples, sem rastro do Python: a pessoa precisa saber o que fazer.
        raise vc.ErroVendas(f'Não consegui ler o arquivo "{os.path.basename(caminho)}". Exporte de novo e tente outra vez.') from None
    itens = obj.get("vendas") if isinstance(obj, dict) else None   # TROCAR: onde fica a lista de pedidos
    if not isinstance(itens, list):
        raise vc.ErroVendas('O arquivo não tem a lista "vendas". Confira se a exportação é a de pedidos de venda.')
    saida = []
    for i, it in enumerate(itens, start=1):
        if not isinstance(it, dict):
            raise vc.ErroVendas(f"O item {i} do arquivo não é um pedido.")
        comprador = it.get("comprador") if isinstance(it.get("comprador"), dict) else {}
        # TROCAR: um campo do sistema de origem para cada campo do registro de fonte.
        # Regras que valem para qualquer sistema (aprendidas no Bling):
        #  - id do pedido: obrigatório para tirar pedido repetido entre páginas ou leituras;
        #  - id do cliente no sistema (id_origem): é por ele que o cliente ganha o código interno estável.
        #    Sem ele, o nome vira a chave, e cliente com o nome trocado vira cliente novo;
        #  - situação: entregue como o sistema manda (código ou texto). Quem decide o que conta é a aba Config;
        #  - data: AAAA-MM-DD ou DD/MM/AAAA. Valor: número ou texto com vírgula, o vendas_core entende os dois;
        #  - documento (CPF, CNPJ, RG, inscrição): NUNCA passe adiante. Nem leia o campo, se der.
        saida.append(fontes.registro(
            id_pedido=it.get("codigo"),
            data=it.get("emitida_em"),
            total=it.get("valor"),
            situacao=it.get("status"),
            id_origem=comprador.get("ref"),
            nome=comprador.get("razao"),
            tipo=comprador.get("pf_pj"),
            telefone=comprador.get("fone"),
            email=comprador.get("mail"),
            cidade=comprador.get("municipio"),
            onde=f'arquivo "{os.path.basename(caminho)}", item {i}',
        ))
    return saida
