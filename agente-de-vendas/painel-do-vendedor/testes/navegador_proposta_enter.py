#!/usr/bin/env python3
"""Proposta: Enter na quantidade e no frete, e erro ao guardar (sobras do revisor de 25/12, idade 3, fechadas em 27/12).

1. Enter na quantidade: o cursor fica no campo e a conta é refeita. Antes, a tela nova voltava ao texto digitado ("007"),
   sem o formato da conta ("7"). Agora fica o formato da conta, com o cursor no fim e o total refeito. O mesmo no frete
   ("45" vira "45,00").
2. Erro ao guardar, no navegador (só havia teste do servidor): com uma quantidade que não serve, um toque em Guardar
   rascunho mostra o erro perto do pé, não guarda e o total à vista continua o da última conta boa.

Na demonstração, em 1280 (clique) e 390 (toque), proposta da Aurora (cliente 1). Sem erro na página e sem rede para fora.

Uso: python3 testes/navegador_proposta_enter.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

QTD = "[data-k='pt-q:SC-03']"


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    toque = (lambda sel: pg.click(sel)) if largo else (lambda sel: pg.tap(sel))
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-proposta]")
    toque("[data-k=f-proposta]")
    pg.wait_for_selector("[data-k=pt-total]")
    pg.wait_for_timeout(300)

    # 1. Enter na quantidade e no frete
    for sel, digitado, esperado in ((QTD, "007", "7"), ("[data-k=pt-frete]", "45", "45,00")):
        total_antes = pg.inner_text("[data-k=pt-total]")
        toque(sel)
        pg.keyboard.press("Control+A")
        pg.keyboard.type(digitado)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        valor = pg.input_value(sel)
        no_campo = pg.evaluate("s => document.activeElement === document.querySelector(s)", sel)
        cursor = pg.evaluate("s => { const e = document.querySelector(s); return [e.selectionStart, e.value.length]; }", sel)
        if valor != esperado:
            falhas.append("%s: Enter em %s deixou %r, e a conta entende %r" % (nome, sel, valor, esperado))
        if not no_campo or cursor[0] != cursor[1]:
            falhas.append("%s: depois do Enter em %s o cursor saiu do campo ou não ficou no fim (%r)" % (nome, sel, cursor))
        if pg.inner_text("[data-k=pt-total]") == total_antes:
            falhas.append("%s: Enter em %s não refez o total (%s)" % (nome, sel, total_antes))
    # digitar logo depois do Enter continua do fim do texto da conta
    pg.keyboard.type("0")
    if pg.input_value("[data-k=pt-frete]") != "45,000":
        falhas.append("%s: digitar depois do Enter não continuou do fim (%r)" % (nome, pg.input_value("[data-k=pt-frete]")))
    pg.keyboard.press("Control+A")
    pg.keyboard.type("45,00")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)

    # 2. erro ao guardar: quantidade que não serve
    total_bom = pg.inner_text("[data-k=pt-total]")
    antes = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
    toque(QTD)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("2.5")
    toque("[data-k=pt-guardar]")
    pg.wait_for_timeout(1200)
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    if "Quantidade inválida" not in erro:
        falhas.append("%s: Guardar com quantidade 2.5 não mostrou o erro (%r)" % (nome, erro))
    depois = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
    if depois.get("rascunho") != antes.get("rascunho") or depois["conta"].get("total_rotulo") != antes["conta"].get("total_rotulo"):
        falhas.append("%s: Guardar com erro mudou o que estava guardado" % nome)
    if pg.inner_text("[data-k=pt-total]") != total_bom:
        falhas.append("%s: com o erro, o total à vista mudou (%s, era %s)" % (nome, pg.inner_text("[data-k=pt-total]"), total_bom))
    if pg.input_value(QTD) != "2.5":
        falhas.append("%s: com o erro, a quantidade digitada sumiu da tela (%r)" % (nome, pg.input_value(QTD)))
    falhas += ["%s: erro na página: %s" % (nome, e) for e in erros if "400" not in e] + ["%s: requisição para fora: %s" % (nome, u) for u in fora]
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (True, False):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print("FALHA:", f)
    if falhas:
        sys.exit(1)
    print("OK: Enter na quantidade e no frete fica no formato da conta; Guardar com erro mostra o erro e não guarda (1280 e 390)")


if __name__ == "__main__":
    main()
