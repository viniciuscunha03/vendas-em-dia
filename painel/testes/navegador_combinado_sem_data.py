#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, item 2, sessão das 13h30 de 11/12), na demonstração, em 390 e 1280 px.

Gabarito da Boa Mesa: o "vamos ver isso semana que vem" não pode ganhar data inventada; o painel pergunta à vendedora.
1. Na revisão da reunião da Boa Mesa, o combinado vago vem sem data e com a pergunta escrita junto do campo.
2. Confirmar tudo não grava: o pé diz que falta a data desse combinado e o toque leva ao campo da data.
3. Escolhida a data, a pergunta some e Confirmar tudo grava.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_combinado_sem_data.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
BOA = "boa-mesa-2026-12-03.vtt"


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
    r.toque("[data-k='reg-arq:%s']" % BOA)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    pg.wait_for_timeout(200)

    falta = pg.locator("[data-k=pos-pe-falta]")
    perg = pg.locator(".comb-pergunta")
    if not perg.count() or "semana que vem" not in perg.first.inner_text():
        falhas.append("%s: o combinado vago não traz a pergunta da data" % nome)
    # antes de qualquer toque: os combinados já abertos, com a pergunta visível, e o pé já dizendo o que falta
    if not (perg.count() and perg.first.is_visible()):
        falhas.append("%s: a pergunta da data não aparece antes do primeiro toque" % nome)
    if not (falta.count() and falta.is_visible() and "Ligar para a Cecília" in falta.inner_text()):
        falhas.append("%s: o pé não avisa a data que falta antes do primeiro toque" % nome)
    pg.locator("[data-k=pos-tudo]").click()
    pg.wait_for_timeout(600)
    if pg.locator(".feito-tela").count():
        falhas.append("%s: Confirmar tudo gravou o combinado sem data" % nome)
    if not (falta.count() and falta.is_visible() and "Ligar para a Cecília" in falta.inner_text()):
        falhas.append("%s: o pé não diz que falta a data do combinado vago: %r" % (nome, falta.inner_text() if falta.count() else ""))
    foco = pg.evaluate("document.activeElement && document.activeElement.dataset.k")
    if not str(foco).startswith("comb-d-"):
        falhas.append("%s: Confirmar tudo não levou ao campo da data (foco em %r)" % (nome, foco))
    else:
        pg.fill("[data-k=%s]" % foco, "2026-12-09")
        pg.locator("[data-k=%s]" % foco).dispatch_event("change")
        if perg.count() and perg.first.is_visible():
            falhas.append("%s: escolhida a data, a pergunta continua na tela" % nome)
        pg.locator("[data-k=pos-tudo]").click()
        pg.wait_for_timeout(800)
        if not pg.locator(".feito-tela").count():
            falhas.append("%s: com a data escolhida, Confirmar tudo não gravou (%r)" % (nome, falta.inner_text() if falta.count() and falta.is_visible() else ""))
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
    print("OK: combinado sem data vira pergunta e não ganha data inventada, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
