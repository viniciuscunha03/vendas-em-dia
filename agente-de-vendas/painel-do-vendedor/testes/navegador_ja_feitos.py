#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (usuária de teste, 22/12, nota 3).

Depois de cobrar a proposta pelo WhatsApp em Tarefas, a linha sai do bloco e vai para Feito. Tocar no contador Feito leva até
a lista "Já feitos" (antes ela ficava embaixo do cartão Agora, fora da tela), e a linha diz qual cobrança foi.

Uso: python3 testes/navegador_ja_feitos.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_proposta_cobrar import ENVIAR, RELOGIO  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(ENVIAR, "2027-01-30")
    pg.evaluate(RELOGIO, 7)
    pg.evaluate("() => { location.hash = '#/hoje/b-propostas'; }")
    pg.wait_for_selector("#itens-b-propostas [data-k^='abre:']")
    pg.click("#itens-b-propostas [data-k^='abre:']")
    pg.click("[data-k=wa-abrir]")
    pg.click("[data-k=wa-mandei]")
    pg.wait_for_timeout(800)
    pg.click("[data-k=conta-feito]")
    pg.wait_for_selector("section.filtro")
    pg.wait_for_timeout(300)
    # a lista à vista e sem nada por cima (o aviso do Mandei a tapava no celular)
    livre = pg.evaluate("""() => { const s = document.querySelector('section.filtro'), r = s.getBoundingClientRect();
        if (r.top < 0 || r.bottom > innerHeight) return 'fora da tela: ' + r.top + ' a ' + r.bottom;
        const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return e && e.closest('section.filtro') ? '' : 'tapada por ' + (e ? e.id || e.className : 'nada'); }""")
    if livre:
        falhas.append("%s: a lista Já feitos não ficou à vista: %s" % (nome, livre))
    # revisor (22/12): no celular o Desfazer do aviso é o único; ele entra na lista e continua funcionando
    if not pg.locator("section.filtro [data-k=filtro-aviso-desfazer]").is_visible():
        falhas.append("%s: o Desfazer do Mandei sumiu" % nome)
    texto = pg.inner_text("section.filtro")
    if "Cobrada hoje: cobrança 1 de 3" not in texto:
        falhas.append("%s: a linha em Já feitos não diz qual cobrança foi: %r" % (nome, texto[:200]))
    pg.click("section.filtro [data-k=filtro-aviso-desfazer]")
    pg.wait_for_timeout(800)
    if "Desfeito" not in pg.locator("#torrada").inner_text():
        falhas.append("%s: o Desfazer da lista não desfez: %r" % (nome, pg.locator("#torrada").inner_text()))
    if "Cobrada hoje" in pg.inner_text("main"):
        falhas.append("%s: depois do Desfazer, a cobrança continua feita" % nome)
    pg.click("[data-k=filtro-sair]")
    pg.wait_for_selector("section.filtro", state="detached")
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Feito leva à lista Já feitos, que diz qual cobrança foi, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
