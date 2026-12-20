#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, rodada das 11h de 11/12), na demonstração, no celular (390 px) e no computador (1280 px).

A vendedora (10h21): "o pé ocupa 44% da tela em 390 px; não sei se Confirmar tudo leva o pessoal junto" e
"Confirmar tudo parece não fazer nada: o aviso Preencha o assunto fica muito abaixo, no e-mail".
1. No celular o pé fixo da revisão ocupa no máximo 30% da tela; o lado pessoal fica numa linha que abre e fecha.
2. A frase do pé diz se Confirmar tudo leva o lado pessoal (desde 13/12: só o marcado).
3. Faltando o assunto do e-mail, o pé diz o que falta, visível sem rolar, antes e depois de tocar em Confirmar tudo,
   e o toque abre o campo que falta. Também no computador.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_pe_baixo.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
from testes.navegador_fora_da_agenda import ATELIE  # noqa: E402

MAX_PE = 0.30
ALTURAS = {}


def na_tela(pg, loc):
    if not loc.count() or not loc.first.is_visible():
        return False
    cx, alto = loc.first.bounding_box(), pg.viewport_size["height"]
    return bool(cx) and cx["y"] >= 0 and cx["y"] + cx["height"] <= alto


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
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(200)

    # 1. altura do pé e o lado pessoal numa linha que abre
    alto = pg.viewport_size["height"]
    pe = pg.locator(".pe-fixo").bounding_box()
    ALTURAS[nome] = (round(pe["height"]), round(100.0 * pe["height"] / alto)) if pe else None
    if not largo:
        if not pe or pe["height"] > MAX_PE * alto:
            falhas.append("%s: o pé ocupa %s px de %d (mais de %d%%)" % (nome, pe and round(pe["height"]), alto, MAX_PE * 100))
        caixa = pg.locator(".pe-fixo label.pe-marca", has_text="2021")
        abre = pg.locator("[data-k=pos-pe-pessoal-abre]")
        if caixa.count() and caixa.is_visible():
            falhas.append("%s: as caixas do lado pessoal já vêm abertas no pé" % nome)
        if not abre.count() or not na_tela(pg, abre):
            falhas.append("%s: falta a linha do lado pessoal que abre, visível sem rolar" % nome)
        else:
            if abre.bounding_box()["height"] < 44:
                falhas.append("%s: a linha do lado pessoal tem menos de 44 px" % nome)
            abre.click()
            if not na_tela(pg, caixa):
                falhas.append("%s: abrir a linha não mostrou a caixa do 2021 sem rolar" % nome)
            if not na_tela(pg, pg.locator("[data-k=pos-levar-pe]")):
                falhas.append("%s: com a linha aberta, Levar para a ficha saiu da tela" % nome)
            caixa.click()
            if "1 de" not in abre.inner_text():
                falhas.append("%s: a linha não diz quantas marcou: %r" % (nome, abre.inner_text()))
            abre.click()
            if caixa.is_visible():
                falhas.append("%s: a linha do lado pessoal não fecha" % nome)

    # 2. a frase do pé responde se Confirmar tudo leva o pessoal
    diz = pg.locator("[data-k=pos-pe-diz]")
    if not na_tela(pg, diz) or "lado pessoal" not in diz.inner_text():
        falhas.append("%s: o pé não diz, sem rolar, se Confirmar tudo leva o lado pessoal" % nome)

    # 3. o que falta aparece perto do botão
    r.toque("[data-k=ver-email]")
    # e-mail começado (texto sem assunto): Confirmar tudo pede o assunto; todo em branco ele segue sem o e-mail
    pg.fill("[data-k=pos-email-c]", "Oi, Simone, tudo bem?")
    pg.fill("[data-k=pos-email-a]", "")
    pg.evaluate("window.scrollTo(0, 0)")
    falta = pg.locator("[data-k=pos-pe-falta]")
    if not na_tela(pg, falta) or "assunto do e-mail" not in falta.inner_text():
        falhas.append("%s: sem o assunto, o pé não diz o que falta sem rolar" % nome)
    pg.locator("[data-k=pos-tudo]").click()
    pg.wait_for_timeout(400)
    if pg.locator(".feito-tela").count():
        falhas.append("%s: Confirmar tudo gravou sem o assunto" % nome)
    if not na_tela(pg, falta) or "assunto do e-mail" not in falta.inner_text():
        falhas.append("%s: depois de Confirmar tudo, o que falta não fica visível perto do botão" % nome)
    if pg.evaluate("document.activeElement && document.activeElement.dataset.k") != "pos-email-a":
        falhas.append("%s: Confirmar tudo não levou ao campo que falta" % nome)
    pg.fill("[data-k=pos-email-a]", "Tabela nova")
    if falta.count() and falta.is_visible() and "assunto" in falta.inner_text():
        falhas.append("%s: preenchido o assunto, o aviso ainda pede o assunto: %r" % (nome, falta.inner_text()))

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
    print("Altura do pé (px, %% da tela): %s" % ALTURAS)
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: pé baixo no celular, lado pessoal numa linha que abre, o que falta perto de Confirmar tudo, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
