#!/usr/bin/env python3
"""Teste no Chromium (tarefa 12, etapas 5 e 7, sessão das 13h30 de 11/12), na demonstração, em 390 e 1280 px.

Fluxo da usuária de teste: registra a conversa do Ateliê pela pasta, marca o lado pessoal "aberto em 2021" e o do
aniversário (11/12), leva para a ficha, confirma os dois no quadro Entrou agora e abre a ficha por Clientes.
1. O Antes de ligar mostra "Para lembrar na conversa" com os dois e o lembrete da promoção, o que tem data primeiro.
2. O que ela não confirmou não aparece; nada passa da largura da tela; sem erro e sem rede para fora.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_para_lembrar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
from testes.navegador_fora_da_agenda import ATELIE  # noqa: E402


def marcar(pg, largo, texto):
    pe = pg.locator(".pe-fixo label.pe-marca", has_text=texto)
    if not largo and pe.count():
        if not pe.is_visible():
            pg.locator("[data-k=pos-pe-pessoal-abre]").click()
        pe.click()
    else:
        pg.locator("label.ficha-marca", has_text=texto).click()


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 1")
    r = Roteiro(pg, "demo", largo)
    pg.wait_for_timeout(400)
    if pg.locator("#dica").is_visible():
        r.toque("[data-k=dica-pular]")
    ir_reunioes(r, largo)
    r.toque("[data-k=reg-pasta]")
    r.toque("[data-k='reg-arq:%s']" % ATELIE)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    pg.wait_for_timeout(300)
    marcar(pg, largo, "2021")
    marcar(pg, largo, "Aniversário da Simone")
    pg.locator("[data-k=pos-levar-pe]").click()
    pg.wait_for_selector("[data-k=f-entrou]", timeout=10000)
    pg.wait_for_timeout(400)
    for _ in range(2):
        sim = pg.locator("[data-k=f-entrou] [data-k^='entrou-pessoal-sim:']")
        if not sim.count():
            falhas.append("%s: faltou o Confirmar do lado pessoal no Entrou agora" % nome)
            break
        sim.first.click()
        pg.wait_for_timeout(700)
    pg.evaluate("location.hash = '#/clientes'")
    pg.wait_for_selector("main a.cli")
    pg.locator("main a.cli", has_text="Margarida").first.click()
    pg.wait_for_selector("[data-k=f-antes]", timeout=5000)
    pg.wait_for_timeout(300)
    bloco = pg.locator("[data-k=f-contou]")
    if not bloco.count():
        falhas.append("%s: a ficha não mostra Para lembrar na conversa" % nome)
    else:
        itens = [x.strip() for x in bloco.locator("li").all_inner_texts()]
        # o lembrete da promoção, marcado de início ao levar para a ficha, também entra (usuária de teste, 11/12 às 15h)
        if len(itens) != 3 or "2021" not in itens[-1] or not any("Promoção" in x for x in itens) or not any(x.startswith("Aniversário") for x in itens):
            falhas.append("%s: Para lembrar errado (o que tem data primeiro, só o confirmado): %r" % (nome, itens))
        if any("Alice" in x for x in itens):
            falhas.append("%s: entrou o que não foi confirmado: %r" % (nome, itens))
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
        falhas.append("%s: a ficha passa da largura da tela" % nome)
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def checar(b):
    falhas = []
    rodar(b, False, falhas)
    rodar(b, True, falhas)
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
    print("OK: Para lembrar na conversa com o lado pessoal confirmado, o que tem data primeiro, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
