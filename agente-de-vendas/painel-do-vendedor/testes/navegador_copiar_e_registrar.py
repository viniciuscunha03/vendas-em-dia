#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 e 390 px: sobra da usuária de teste (21/12, sessão das 04h).

Ela ligou para a cliente e o Registrar contato veio em WhatsApp. No computador, ela não toca em Ligar: copia o número e liga
do celular. Agora Copiar o telefone também faz o Registrar contato vir em Ligação; abrir sem ter tocado em nada segue em
WhatsApp, e depois de salvar, o próximo registro volta ao normal.

Uso: python3 testes/navegador_copiar_e_registrar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    c.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def ficha(cid):
        pg.evaluate("h => { location.hash = h; }", "#/inicio")
        pg.wait_for_timeout(200)
        pg.evaluate("h => { location.hash = h; }", "#/clientes/%d" % cid)
        pg.wait_for_selector("[data-k=f-registrar]")
        pg.wait_for_timeout(200)

    def como_foi():
        pg.click("[data-k=f-registrar]")
        pg.wait_for_selector("[data-k=reg-salvar]")
        v = pg.evaluate("() => (document.querySelector('input[name=reg-tipo]:checked') || {}).value")
        return v

    def fechar():
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    ficha(4)
    conferir(como_foi() == "whatsapp", "sem tocar em nada, o Registrar contato não veio em WhatsApp")
    fechar()
    ficha(4)
    pg.click("[data-k=f-copiar]")
    v = como_foi()
    conferir(v == "ligacao", "depois de Copiar o telefone, o Registrar contato veio em %s, e não em Ligação" % v)
    pg.fill("#reg-texto", "Liguei, vai pensar")
    pg.click("[data-k=reg-res-respondeu]")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_timeout(500)
    if pg.locator("[data-k=reg-salvar]").count() and pg.locator("[data-k=reg-salvar]").first.is_visible():
        pg.click("[data-k=reg-salvar]")  # Salvar sem data, se o passo ficou sem data
        pg.wait_for_timeout(500)
    ficha(4)
    v = como_foi()
    conferir(v == "whatsapp", "depois de salvar, o registro seguinte ainda veio em %s" % v)
    fechar()
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (True, False):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Copiar o telefone e registrar a ligação: tudo certo")


if __name__ == "__main__":
    main()
