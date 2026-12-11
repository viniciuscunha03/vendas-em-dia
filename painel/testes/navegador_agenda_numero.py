#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, rodada das 11h de 11/12), na demonstração, no celular (390 px) e no computador (1280 px).

A vendedora (10h21): "a Agenda mostra 3 contas diferentes (3 na tela, 2 no Início, nada no menu)". O número da Agenda é
um só: o do menu, o do cartão Agenda do Início e o "N para registrar" da tela da Agenda são iguais ao /api/contadores.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_agenda_numero.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def texto(pg, sel):
    loc = pg.locator(sel)
    return loc.first.inner_text().strip() if loc.count() else ""


def checar(b):
    falhas = []
    for largo in (False, True):
        tam = "1280" if largo else "390"
        c = contexto(b, largo)
        pg = c.new_page()
        erros, fora = vigiar(pg, "file://")
        pg.goto(DEMO)
        pg.wait_for_selector(".w-agenda")
        n = pg.evaluate("() => ESTADO.contadores.agenda")
        if not n:
            falhas.append("%s: a demonstração começa sem reunião para registrar; o teste não confere nada" % tam)
        menu = texto(pg, ("[data-k=lat-agenda]" if largo else "[data-k=aba-agenda]") + " .conta-nav")
        inicio = texto(pg, ".w-agenda .wn")
        pg.evaluate("location.hash = '#/agenda'")
        pg.wait_for_selector("[data-k=ag-reunioes]")
        tela = texto(pg, "[data-k=ag-reunioes] .q-reu").split(" ")[0]
        if [menu, inicio, tela] != [str(n)] * 3:
            falhas.append("%s: Agenda com números diferentes: menu %r, Início %r, tela %r (deveria ser %s)" % (tam, menu, inicio, tela, n))
        if erros or fora:
            falhas.append("%s: erros %s, rede %s" % (tam, erros, fora))
        c.close()
    return falhas


def principal():
    import gerar_demo
    gerar_demo.gerar()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: a Agenda tem um número só (menu, Início e tela), em 390 e 1280 px.")


if __name__ == "__main__":
    principal()
