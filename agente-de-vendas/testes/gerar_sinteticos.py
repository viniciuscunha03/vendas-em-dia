#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gerar_sinteticos.py: gera dados de mentira para testar o Vendas em Dia.

Semente fixa: rodar de novo gera exatamente os mesmos arquivos.
Cerca de 120 clientes ("Cliente 001"...), 14 meses de pedidos (10/2025 a 12/2026),
alguns cancelados, alguns clientes parados e alguns contatos já registrados.
Nenhum nome, telefone ou documento é real.

Arquivos gerados na pasta de saída:
  pedidos_json/pagina_01.json ...  páginas no formato do conector do Bling (com repetidos entre páginas)
  pedidos.csv                      os mesmos pedidos em CSV (DD/MM/AAAA, vírgula decimal, situação em texto)
  propostas.csv                    propostas em aberto
  base-sintetica.xlsx              base de acompanhamento preenchida
  partida.json                     medição de partida de exemplo
"""
import argparse
import csv
import json
import os
import random
import sys
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)

import openpyxl  # noqa: E402
import criar_base  # noqa: E402
import vendas_core as vc  # noqa: E402

SEMENTE = 20261203
HOJE = date(2026, 12, 3)
INICIO = date(2025, 10, 1)
FIM = date(2026, 12, 2)
POR_PAGINA = 100
TEXTO_SITUACAO = {9: "Atendido", 6: "Em aberto", 15: "Em andamento", 12: "Cancelado", 21: "Em digitação"}
CIDADES = ["Cidade A", "Cidade B", "Cidade C", "Cidade D"]


def _cid(i):
    return 9000000 + i


def _nome(i):
    return f"Cliente {i:03d}"


def gerar(pasta: str) -> dict:
    rnd = random.Random(SEMENTE)
    os.makedirs(os.path.join(pasta, "pedidos_json"), exist_ok=True)
    pedidos = []  # (cliente, data, total, situacao)

    def situacao():
        x = rnd.random()
        return 9 if x < 0.85 else 6 if x < 0.90 else 15 if x < 0.93 else 12 if x < 0.98 else 21

    def valor():
        return round(rnd.uniform(80, 2500), 2)

    def serie(i, inicio, fim, passo_min, passo_max):
        d = inicio + timedelta(days=rnd.randint(0, passo_max))
        while d <= fim:
            pedidos.append((i, d, valor(), situacao()))
            d += timedelta(days=rnd.randint(passo_min, passo_max))

    for i in range(1, 46):        # frequentes
        serie(i, INICIO, FIM, 20, 40)
    for i in range(46, 81):       # ocasionais
        serie(i, INICIO, FIM, 50, 85)
    for i in range(81, 106):      # parados: compravam e pararam
        if i <= 92:
            parou = date(2026, 5, 1) + timedelta(days=rnd.randint(0, 110))
        else:
            parou = HOJE - timedelta(days=rnd.randint(65, 220))
        serie(i, INICIO, parou, 25, 50)
        pedidos.append((i, parou, valor(), 9))
    for i in range(106, 114):     # antigos: fora da janela de 365 dias
        serie(i, INICIO, date(2025, 11, 25), 15, 30)
        pedidos.append((i, date(2025, 11, 1) + timedelta(days=i - 106), valor(), 9))
    for i in range(114, 121):     # um pedido só
        pedidos.append((i, INICIO + timedelta(days=rnd.randint(0, (FIM - INICIO).days)), valor(), 9))

    # contatos e pedidos de reativação
    contatos = []

    def contato(dia, i, motivo, respondeu, resposta="", etapa="Em retomada", passo="", prox=None, nome=None, canal="WhatsApp"):
        contatos.append({
            "data_contato": dia, "contato_id": _cid(i) if i else None, "cliente": nome or _nome(i),
            "motivo": motivo, "canal": canal, "mensagem": "L1" if motivo == "cliente parado" else "C1",
            "respondeu": respondeu, "resposta": resposta, "etapa": etapa, "proximo_passo": passo,
            "data_proximo_contato": prox, "responsavel": "Responsável Teste",
        })

    for k, i in enumerate(range(81, 87)):      # reativados: pedido em até 30 dias, dentro de novembro
        dia = date(2026, 11, 3) + timedelta(days=k)
        contato(dia, i, "cliente parado", "sim", "Vou fazer um pedido", passo="Aguardar pedido")
        pedidos.append((i, dia + timedelta(days=5 + 3 * k), valor(), 9))
    for k, i in enumerate(range(87, 90)):      # pedido depois de 30 dias: não conta
        dia = date(2026, 10, 5) + timedelta(days=k)
        contato(dia, i, "cliente parado", "sim", "Mais para frente")
        pedidos.append((i, dia + timedelta(days=35 + k), valor(), 9))
    for k, i in enumerate(range(90, 93)):      # contatados há pouco, sem pedido
        contato(date(2026, 11, 22) + timedelta(days=2 * k), i, "cliente parado", "não" if k else "sim",
                "Vai ver com o sócio" if not k else "")
    contato(date(2026, 11, 10), 93, "retorno combinado", "sim", "Pediu para chamar em dezembro",
            passo="Chamar no começo de dezembro", prox=date(2026, 12, 1))
    contato(date(2026, 11, 12), 94, "cliente parado", "sim", "Falar dia 3", passo="Mandar a tabela nova", prox=HOJE)
    contato(date(2026, 11, 25), 95, "cliente parado", "sim", "Só depois do Natal", passo="Chamar depois do Natal",
            prox=date(2026, 12, 28))
    contato(date(2026, 10, 14), 96, "cliente parado", "sim", "Fechou a loja", etapa="Encerrado")
    for k in range(10):                          # contatos de outubro
        i = 46 + 3 * k
        contato(date(2026, 10, 6) + timedelta(days=2 * k), i, "cliente parado", "sim" if k % 3 == 0 else "não")
    for k in range(5):                           # contatos novos, sem código no ERP
        contato(date(2026, 11, 5) + timedelta(days=4 * k), None, "novo contato", "sim" if k < 3 else "não",
                "Pediu a tabela" if k < 3 else "", etapa="Novo contato", nome=f"Contato novo {k + 1:02d}",
                canal="Instagram" if k % 2 else "WhatsApp")
    contatos.sort(key=lambda c: c["data_contato"])

    # ---- pedidos em páginas JSON e em CSV --------------------------------
    pedidos.sort(key=lambda p: (p[1], p[0]))
    itens = []
    for n, (i, d, total, situ) in enumerate(pedidos, start=1):
        contato_json = {"id": _cid(i), "nome": _nome(i), "numeroDocumento": f"00.000.{i:03d}/0001-00",
                        "tipoPessoa": "J" if i % 10 < 7 else "F"}
        if i % 40 == 0:
            del contato_json["nome"]
        if i % 17 == 0:
            del contato_json["numeroDocumento"]
        itens.append({"contato": contato_json, "data": d.isoformat(), "id": 5000000 + n,
                      "numero": 1000 + n, "situacao": {"id": situ, "valor": 1}, "total": total})
    paginas = [itens[k:k + POR_PAGINA] for k in range(0, len(itens), POR_PAGINA)]
    repetidos = 0
    for n, pag in enumerate(paginas, start=1):
        dados = list(pag)
        if n == 3:  # simula paginação que andou: os 4 últimos da página 2 voltam na 3
            dados = paginas[1][-4:] + dados
            repetidos = 4
        obj = {"_meta": {"has_more": n < len(paginas), "pagina_atual": n,
                         "proxima_pagina": n + 1 if n < len(paginas) else None}, "data": dados}
        with open(os.path.join(pasta, "pedidos_json", f"pagina_{n:02d}.json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    def br(v):
        return vc.fmt_moeda(v).replace("R$ ", "")

    with open(os.path.join(pasta, "pedidos.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Número", "Data", "Cliente", "Código do cliente", "Valor total", "Situação", "Tipo pessoa"])
        for it in itens:
            i = it["contato"]["id"] - 9000000
            w.writerow([it["numero"], date.fromisoformat(it["data"]).strftime("%d/%m/%Y"), _nome(i),
                        it["contato"]["id"], br(it["total"]), TEXTO_SITUACAO[it["situacao"]["id"]],
                        it["contato"]["tipoPessoa"]])

    with open(os.path.join(pasta, "propostas.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Número", "Data", "Cliente", "Código do cliente", "Valor total", "Situação"])
        for n, (i, d, total, situ) in enumerate([
            (114, date(2026, 11, 10), 3200.0, "Pendente"), (115, date(2026, 11, 18), 1850.5, "Pendente"),
            (116, date(2026, 11, 30), 990.0, "Pendente"), (117, date(2026, 11, 5), 4100.0, "Recusada"),
            (99, date(2026, 11, 12), 760.0, "Pendente"),
        ], start=1):
            w.writerow([500 + n, d.strftime("%d/%m/%Y"), _nome(i), _cid(i), br(total), situ])

    # ---- base de acompanhamento -------------------------------------------
    caminho_base = os.path.join(pasta, "base-sintetica.xlsx")
    criar_base.criar_base(caminho_base, forcar=True, modo="simples")   # dados sintéticos com nome: modo simples
    wb = openpyxl.load_workbook(caminho_base)
    ws = wb[vc.ABA_CONTATOS]
    for r, c in enumerate(contatos, start=2):
        for col, campo in enumerate(vc.COLUNAS_CONTATOS, start=1):
            if c[campo] is not None and c[campo] != "":
                cel = ws.cell(row=r, column=col, value=c[campo])
                if campo.startswith("data_"):
                    cel.number_format = "DD/MM/YYYY"
    ws = wb[vc.ABA_CLIENTES]
    for r, i in enumerate(list(range(81, 101)) + [47], start=2):
        linha = [_cid(i), _nome(i), f"(00) 90000-0{i:03d}", CIDADES[i % 4],
                 "Prefere contato de manhã" if i % 5 == 0 else "", "sim" if i in (97, 98, 47) else "não"]
        for col, v in enumerate(linha, start=1):
            if v != "":
                ws.cell(row=r, column=col, value=v)
    wb.save(caminho_base)

    with open(os.path.join(pasta, "partida.json"), "w", encoding="utf-8") as f:
        json.dump({"data_da_medicao": "2026-09-30", "clientes_ativos": 70, "clientes_que_compraram_no_mes": 38,
                   "frequencia_media_pedidos_12m": 6.1, "clientes_reativados_no_mes": 0,
                   "contatos_feitos_no_mes": 0}, f, ensure_ascii=False, indent=2)

    return {"pasta": pasta, "clientes": 120, "pedidos": len(itens), "paginas": len(paginas),
            "repetidos_entre_paginas": repetidos, "contatos": len(contatos),
            "cancelados": sum(1 for p in pedidos if p[3] == 12)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gera os dados sintéticos de teste do Vendas em Dia (semente fixa).")
    ap.add_argument("--saida", default=os.path.join(AQUI, "sinteticos", "dados"), help="pasta de saída (padrão: testes/sinteticos/dados)")
    a = ap.parse_args()
    print(json.dumps(gerar(a.saida), ensure_ascii=False, indent=2))
