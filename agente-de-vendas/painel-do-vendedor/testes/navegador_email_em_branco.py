#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, sessão das 13h30 de 11/12), na demonstração, em 390 e 1280 px.

A vendedora (11h21): "o e-mail de acompanhamento vem com assunto e texto em branco, então Confirmar tudo nunca passa
de primeira". Na conversa de teste do Ateliê a cliente prefere WhatsApp (gabarito), então o assistente não sugere e-mail.
1. Com o e-mail todo em branco, o pé não pede o assunto nem o texto do e-mail.
2. Confirmar tudo grava a revisão de primeira, sem criar rascunho de e-mail.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_email_em_branco.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
from testes.navegador_fora_da_agenda import ATELIE  # noqa: E402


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
    pg.wait_for_timeout(200)

    falta = pg.locator("[data-k=pos-pe-falta]")
    # usuária de teste (11/12): "Confirmar tudo (6)" não dizia o que era o 6; sem nada gravado, o botão é só "Confirmar tudo"
    rot = pg.locator("[data-k=pos-tudo]").inner_text().strip()
    if rot != "Confirmar tudo":
        falhas.append("%s: o botão diz %r, não Confirmar tudo" % (nome, rot))
    pg.locator("[data-k=pos-tudo]").click()
    pg.wait_for_timeout(600)
    if falta.count() and falta.is_visible() and "e-mail" in falta.inner_text():
        falhas.append("%s: com o e-mail todo em branco, o pé ainda pede o e-mail: %r" % (nome, falta.inner_text()))
    if not pg.locator(".feito-tela").count():
        txt = falta.inner_text() if falta.count() and falta.is_visible() else ""
        falhas.append("%s: Confirmar tudo não gravou de primeira (%r)" % (nome, txt))
    if pg.locator("[data-k=pos-rascunho]").count():
        falhas.append("%s: criou rascunho de e-mail em branco" % nome)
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
    print("OK: e-mail em branco não trava Confirmar tudo, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
