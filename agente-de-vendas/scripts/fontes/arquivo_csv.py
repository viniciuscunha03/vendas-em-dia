# -*- coding: utf-8 -*-
"""
Adaptador csv: exportação de pedidos em CSV, de qualquer sistema.

Uma linha por pedido. O separador é descoberto sozinho (ponto e vírgula, vírgula, tabulação
ou barra). As colunas são achadas pelos nomes mais comuns ou indicadas uma a uma (--col-data,
--col-total, --col-cliente e as outras). Colunas de documento, se existirem, não são lidas.

Colunas mínimas: data do pedido, valor total e a identificação do cliente (código ou nome).
Opcionais: número do pedido, situação, tipo de pessoa, telefone, e-mail e cidade.
"""
from __future__ import annotations

import csv
import os

import vendas_core as vc
import fontes

NOME = "csv"

APELIDOS = {
    "contato_id": ["contato_id", "id_contato", "id contato", "id do contato", "id cliente",
                   "id do cliente", "codigo do cliente", "cod_cliente", "codigo cliente"],
    "cliente": ["cliente", "nome", "nome do cliente", "nome cliente", "contato",
                "nome do contato", "razao social"],
    "data": ["data", "data do pedido", "data_pedido", "data pedido", "data de emissao",
             "data emissao", "data da venda", "data da proposta"],
    "total": ["total", "valor", "valor total", "valor_total", "total do pedido",
              "valor do pedido", "total da venda"],
    "situacao": ["situacao", "status", "situacao do pedido"],
    "id": ["id", "id do pedido", "id_pedido", "numero", "numero do pedido", "pedido",
           "n do pedido", "nº do pedido", "no do pedido"],
    "tipo_pessoa": ["tipo_pessoa", "tipo pessoa", "tipopessoa", "tipo de pessoa"],
    "telefone": ["telefone", "celular", "fone", "whatsapp"],
    "email": ["email", "e-mail", "e mail"],
    "cidade": ["cidade", "municipio"],
}


def ler_texto(caminho: str) -> str:
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except OSError as e:
        raise vc.ErroVendas(f'Não consegui abrir "{caminho}": {e.strerror}.') from None
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1", errors="replace")


def registros(caminho: str, mapa: dict = None, avisos: list = None) -> list:
    """Arquivo CSV -> lista de registros de fonte."""
    avisos = avisos if avisos is not None else []
    texto = ler_texto(caminho)
    linhas = texto.splitlines()
    if not linhas or not linhas[0].strip():
        raise vc.ErroVendas(f'O arquivo "{caminho}" está vazio ou sem linha de cabeçalho.')
    cab = linhas[0]
    delim = max((";", ",", "\t", "|"), key=lambda d: cab.count(d))
    leitor = csv.reader(linhas, delimiter=delim)
    cabecalho = [c.strip() for c in next(leitor)]
    por_norm = {}
    for idx, nome in enumerate(cabecalho):
        por_norm.setdefault(vc.normalizar_texto(nome), idx)

    col = {}
    for campo, apelidos in APELIDOS.items():
        pedido_pelo_usuario = (mapa or {}).get(campo)
        if pedido_pelo_usuario:
            idx = por_norm.get(vc.normalizar_texto(pedido_pelo_usuario))
            if idx is None:
                raise vc.ErroVendas(
                    f'Coluna "{pedido_pelo_usuario}" não encontrada no arquivo "{caminho}". '
                    f'Colunas que existem: {", ".join(cabecalho)}.'
                )
            col[campo] = idx
        else:
            for ap in apelidos:
                if ap in por_norm:
                    col[campo] = por_norm[ap]
                    break
    faltando = []
    if "data" not in col:
        faltando.append("data do pedido (--col-data)")
    if "total" not in col:
        faltando.append("valor total (--col-total)")
    if "contato_id" not in col and "cliente" not in col:
        faltando.append("identificação do cliente (--col-contato-id ou --col-cliente)")
    if faltando:
        raise vc.ErroVendas(
            f'No arquivo "{caminho}" não achei a coluna de: {"; ".join(faltando)}. '
            f'Colunas que existem: {", ".join(cabecalho)}. '
            "Informe o nome exato da coluna pelo parâmetro indicado."
        )
    if "situacao" not in col:
        avisos.append(
            f'O arquivo "{os.path.basename(caminho)}" não tem coluna de situação: '
            "todos os pedidos dele foram contados como válidos. Se houver cancelados, informe --col-situacao."
        )

    def pega(linha, campo):
        idx = col.get(campo)
        if idx is None or idx >= len(linha):
            return None
        return linha[idx].strip()

    saida = []
    for n, linha in enumerate(leitor, start=2):
        if not any(c.strip() for c in linha):
            continue
        situ = pega(linha, "situacao") if "situacao" in col else None
        saida.append(fontes.registro(
            pega(linha, "id"), pega(linha, "data"), pega(linha, "total"), situ,
            pega(linha, "contato_id"), pega(linha, "cliente") or "", pega(linha, "tipo_pessoa"),
            pega(linha, "telefone"), pega(linha, "email"), pega(linha, "cidade"),
            onde=f'arquivo "{os.path.basename(caminho)}", linha {n}'))
    return saida
