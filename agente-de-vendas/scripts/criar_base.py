#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
criar_base.py: gera a planilha modelo "base de acompanhamento" (sem macros).

Abas: Contatos, Clientes, Config e Leia-me.
"""
from __future__ import annotations

import argparse
import os

import vendas_core as vc

LINHAS_VALIDACAO = 5000  # as listas suspensas valem da linha 2 até esta linha

LARGURAS_CONTATOS = {
    "data_contato": 14, "contato_id": 16, "cliente": 30, "motivo": 20, "canal": 14,
    "mensagem": 22, "respondeu": 11, "resposta": 44, "etapa": 18,
    "proximo_passo": 34, "data_proximo_contato": 21, "responsavel": 16,
}
LARGURAS_CLIENTES = {
    "contato_id": 16, "cliente": 30, "telefone": 18, "cidade": 20,
    "observacoes": 46, "nao_contatar": 14,
}
COMENTARIOS_CONTATOS = {
    "data_contato": "Dia em que a mensagem foi enviada. Formato DD/MM/AAAA.",
    "contato_id": "Código do cliente no ERP (Bling). Se não souber, deixe vazio e preencha o nome igual ao do ERP.",
    "cliente": "Nome do cliente, igual ao do ERP.",
    "motivo": "Por que o contato foi feito. Escolha na lista.",
    "canal": "Por onde a mensagem foi. A lista vem da aba Config.",
    "mensagem": "Qual modelo de mensagem foi usado (por exemplo L1 ou C4).",
    "respondeu": "sim ou não. Vazio conta como não.",
    "resposta": "O que o cliente respondeu, com as palavras de quem atendeu.",
    "etapa": "Etapa do cliente depois deste contato. A lista vem da aba Config.",
    "proximo_passo": "O que ficou combinado.",
    "data_proximo_contato": "Preencha quando combinar um retorno. Nesse dia o cliente volta para o topo da lista.",
    "responsavel": "Quem fez o contato.",
}

LEIA_ME = [
    ("Base de acompanhamento do Vendas em Dia", "titulo"),
    ("Esta planilha guarda os contatos feitos com os clientes. O agente lê daqui para montar a lista do dia e o placar do mês.", None),
    ("", None),
    ("Como usar no dia a dia", "subtitulo"),
    ("1. Depois de enviar cada mensagem, preencha uma linha nova na aba Contatos. Uma linha por contato feito.", None),
    ("2. Quando o cliente responder, marque respondeu = sim, escreva a resposta e ajuste a etapa.", None),
    ("3. Se combinou de falar de novo em um dia certo, preencha data_proximo_contato. Nesse dia o cliente aparece no topo da lista.", None),
    ("4. Se preferir, dite o registro para o agente. Ele mostra como vai ficar e só grava depois da sua confirmação.", None),
    ("", None),
    ("O que é cada aba", "subtitulo"),
    ("Contatos: o histórico. Nunca apague linhas antigas, o placar depende delas.", None),
    ("Clientes: cadastro de apoio. Marque nao_contatar = sim para quem não deve ser chamado. Essa pessoa nunca entra na lista.", None),
    ("No modo protegido (linha modo_dados da aba Config), esta planilha guarda só o código do cliente (por exemplo C0042) nas colunas contato_id e cliente. Não escreva nome, telefone, e-mail nem cidade de cliente aqui: esses dados ficam só na pasta privado, no computador, e aparecem no painel com senha.", None),
    ("No modo simples, a aba Clientes também guarda telefone e cidade de quem não tem esses dados no ERP.", None),
    ("Config: regras da empresa (dias para cliente parado, tamanho da lista, recorte de clientes parados, situações de pedido que contam) e as listas de etapas e canais. Quem altera é a Lumina, junto com o dono.", None),
    ("", None),
    ("Cuidados", "subtitulo"),
    ("Não mude o nome das abas nem os nomes das colunas (linha 1).", None),
    ("Datas no formato DD/MM/AAAA. Nas colunas com lista, escolha um valor da lista.", None),
    ("No modo simples, use o contato_id do ERP sempre que souber. Sem ele, escreva o nome do cliente igual ao do ERP.", None),
    ("Feche a planilha antes de pedir ao agente para registrar um contato.", None),
    ("CPF e CNPJ não devem ser escritos aqui.", None),
    ("", None),
    ("Colunas opcionais para medir tempo de resposta (roteiro consumidor)", "subtitulo"),
    ("Se a empresa quiser medir o tempo de resposta, crie na aba Contatos as colunas recebido_em e respondido_em, com data e hora (DD/MM/AAAA HH:MM). Sem elas, o placar mostra o tempo de resposta como não medido.", None),
    ("", None),
    ("Motivos aceitos na aba Contatos: " + "; ".join(vc.MOTIVOS) + ".", None),
    ("Esta planilha pode ser gerada de novo com o script criar_base.py.", None),
]


def criar_base(caminho: str, forcar: bool = False, modo: str = vc.MODO_PROTEGIDO) -> str:
    """Cria a planilha modelo em `caminho`. Não sobrescreve sem forcar=True.

    modo: "protegido" (padrão) ou "simples". Vai para a linha modo_dados da aba Config.
    """
    if modo not in (vc.MODO_PROTEGIDO, vc.MODO_SIMPLES):
        raise vc.ErroVendas(f'O modo de dados precisa ser {vc.MODO_PROTEGIDO} ou {vc.MODO_SIMPLES}. Encontrei: "{modo}".')
    try:
        from openpyxl import Workbook
        from openpyxl.comments import Comment
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        raise vc.ErroVendas("Falta instalar a biblioteca openpyxl (pip install openpyxl).") from None

    if not caminho.lower().endswith(".xlsx"):
        raise vc.ErroVendas('O nome do arquivo precisa terminar em ".xlsx".')
    if os.path.exists(caminho) and not forcar:
        raise vc.ErroVendas(
            f'Já existe um arquivo em "{caminho}". Para não apagar registros por engano, nada foi feito. '
            "Use --forcar se quiser mesmo criar uma base nova, vazia, por cima."
        )

    fonte_cab = Font(bold=True, color="FFFFFF")
    fundo_cab = PatternFill("solid", fgColor="1F4E5F")
    alinh_cab = Alignment(horizontal="center", vertical="center", wrap_text=True)
    borda = Border(bottom=Side(style="thin", color="999999"))

    def cabecalho(ws, colunas, larguras):
        for i, nome in enumerate(colunas, start=1):
            c = ws.cell(row=1, column=i, value=nome)
            c.font, c.fill, c.alignment, c.border = fonte_cab, fundo_cab, alinh_cab, borda
            ws.column_dimensions[get_column_letter(i)].width = larguras.get(nome, 16)
        ws.row_dimensions[1].height = 30
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(colunas))}1"

    def faixa(colunas, nome):
        letra = get_column_letter(colunas.index(nome) + 1)
        return f"{letra}2:{letra}{LINHAS_VALIDACAO}"

    def lista_fixa(valores, titulo):
        dv = DataValidation(type="list", formula1='"' + ",".join(valores) + '"', allow_blank=True)
        dv.showErrorMessage = True
        dv.errorTitle = titulo
        dv.error = "Escolha um valor da lista: " + ", ".join(valores) + "."
        return dv

    def lista_da_config(letra, titulo):
        dv = DataValidation(
            type="list", allow_blank=True,
            formula1=f"={vc.ABA_CONFIG}!${letra}$2:${letra}${vc.CONFIG_MAX_LINHA_LISTA}",
        )
        dv.showErrorMessage = True
        dv.errorTitle = titulo
        dv.error = "Escolha um valor da lista. A lista fica na aba Config."
        return dv

    def validacao_data():
        dv = DataValidation(type="date", operator="greaterThan", formula1="36526", allow_blank=True)
        dv.showErrorMessage = True
        dv.errorStyle = "warning"
        dv.errorTitle = "Data"
        dv.error = "Digite a data no formato DD/MM/AAAA, por exemplo 03/12/2026."
        return dv

    wb = Workbook()

    # ---- Contatos ---------------------------------------------------------
    ws = wb.active
    ws.title = vc.ABA_CONTATOS
    cols = vc.COLUNAS_CONTATOS
    cabecalho(ws, cols, LARGURAS_CONTATOS)
    for i, nome in enumerate(cols, start=1):
        ws.cell(row=1, column=i).comment = Comment(COMENTARIOS_CONTATOS[nome], "Vendas em Dia")
        letra = get_column_letter(i)
        if nome in ("data_contato", "data_proximo_contato"):
            ws.column_dimensions[letra].number_format = "DD/MM/YYYY"
        elif nome == "contato_id":
            ws.column_dimensions[letra].number_format = "0"
    regras = [
        (lista_fixa(vc.MOTIVOS, "Motivo"), "motivo"),
        (lista_fixa(vc.SIM_NAO, "Respondeu"), "respondeu"),
        (lista_da_config("E", "Etapa"), "etapa"),
        (lista_da_config("F", "Canal"), "canal"),
        (validacao_data(), "data_contato"),
        (validacao_data(), "data_proximo_contato"),
    ]
    for dv, nome in regras:
        ws.add_data_validation(dv)
        dv.add(faixa(cols, nome))

    # ---- Clientes ---------------------------------------------------------
    ws = wb.create_sheet(vc.ABA_CLIENTES)
    cols = vc.COLUNAS_CLIENTES
    cabecalho(ws, cols, LARGURAS_CLIENTES)
    ws.column_dimensions["A"].number_format = "0"
    ws.column_dimensions["C"].number_format = "@"
    dv = lista_fixa(vc.SIM_NAO, "Não contatar")
    ws.add_data_validation(dv)
    dv.add(faixa(cols, "nao_contatar"))

    # ---- Config -----------------------------------------------------------
    ws = wb.create_sheet(vc.ABA_CONFIG)
    for i, (nome, larg) in enumerate((("chave", 32), ("valor", 22), ("o que é", 96)), start=1):
        c = ws.cell(row=1, column=i, value=nome)
        c.font, c.fill, c.alignment, c.border = fonte_cab, fundo_cab, alinh_cab, borda
        ws.column_dimensions[get_column_letter(i)].width = larg
    ws.column_dimensions["D"].width = 4
    for r, (chave, valor, descricao) in enumerate(vc.CONFIG_PADRAO, start=2):
        ws.cell(row=r, column=1, value=chave).font = Font(bold=True)
        if chave == "modo_dados":
            valor = modo
        c = ws.cell(row=r, column=2, value=valor)
        c.alignment = Alignment(horizontal="left")
        if isinstance(valor, str):
            c.number_format = "@"  # texto, para o Excel não transformar "6, 9, 15" em outra coisa
        ws.cell(row=r, column=3, value=descricao).alignment = Alignment(wrap_text=True, vertical="top")
    for col, titulo, itens, larg in (
        (vc.CONFIG_COL_ETAPAS, "etapas", vc.ETAPAS_PADRAO, 24),
        (vc.CONFIG_COL_CANAIS, "canais", vc.CANAIS_PADRAO, 18),
    ):
        c = ws.cell(row=1, column=col, value=titulo)
        c.font, c.fill, c.alignment, c.border = fonte_cab, fundo_cab, alinh_cab, borda
        ws.column_dimensions[get_column_letter(col)].width = larg
        for r, item in enumerate(itens, start=2):
            ws.cell(row=r, column=col, value=item)
    ws.cell(row=1, column=vc.CONFIG_COL_ETAPAS).comment = Comment(
        f"Lista de etapas aceitas na aba Contatos. Um valor por linha, até a linha {vc.CONFIG_MAX_LINHA_LISTA}. "
        "Deixe só as etapas do roteiro da empresa.", "Vendas em Dia")
    ws.cell(row=1, column=vc.CONFIG_COL_CANAIS).comment = Comment(
        "Lista de canais aceitos na aba Contatos. Um valor por linha.", "Vendas em Dia")
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "A2"

    # ---- Leia-me ----------------------------------------------------------
    ws = wb.create_sheet(vc.ABA_LEIA_ME)
    ws.column_dimensions["A"].width = 118
    ws.sheet_view.showGridLines = False
    for r, (texto, estilo) in enumerate(LEIA_ME, start=1):
        c = ws.cell(row=r, column=1, value=texto)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if estilo == "titulo":
            c.font = Font(bold=True, size=14, color="1F4E5F")
        elif estilo == "subtitulo":
            c.font = Font(bold=True, size=11, color="1F4E5F")

    wb.active = 0
    pasta = os.path.dirname(os.path.abspath(caminho))
    try:
        os.makedirs(pasta, exist_ok=True)
        wb.save(caminho)
    except PermissionError:
        raise vc.ErroVendas(f'Não consegui gravar "{caminho}". Feche a planilha no Excel e tente de novo.') from None
    except OSError as e:
        raise vc.ErroVendas(f'Não consegui gravar "{caminho}": {e.strerror}.') from None
    return caminho


def principal():
    padrao = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "base", "base-de-acompanhamento.xlsx"))
    p = argparse.ArgumentParser(
        description="Gera a planilha modelo da base de acompanhamento (abas Contatos, Clientes, Config e Leia-me), sem macros.",
        epilog="Exemplo: python3 scripts/criar_base.py --saida base/base-de-acompanhamento.xlsx",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--saida", default=padrao, metavar="ARQUIVO.xlsx",
                   help=f"onde gravar a planilha (padrão: {padrao})")
    p.add_argument("--modo", choices=[vc.MODO_PROTEGIDO, vc.MODO_SIMPLES], default=vc.MODO_PROTEGIDO,
                   help="modo de dados gravado na aba Config. protegido (padrão): o agente vê só o código do cliente. "
                        "simples: os pedidos passam pelo conector do Bling e o agente vê o nome")
    p.add_argument("--forcar", action="store_true",
                   help="sobrescreve se o arquivo já existir (apaga os registros que estiverem nele)")
    args = p.parse_args()
    caminho = criar_base(args.saida, args.forcar, args.modo)
    print(f"Base criada: {caminho}")
    print(f"Modo de dados: {args.modo}")
    print("Abas: " + ", ".join([vc.ABA_CONTATOS, vc.ABA_CLIENTES, vc.ABA_CONFIG, vc.ABA_LEIA_ME]))
    return 0


if __name__ == "__main__":
    vc.executar(principal)
