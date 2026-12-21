#!/usr/bin/env python3
"""Teste no Chromium (tarefa 1, etapa 8, usuária de teste em 21/12): ao trazer a conversa pela pasta, a folha diz onde
fica a pasta no computador, com o caminho inteiro e Copiar o caminho. Na reunião (Adicionar transcrição, Já está na
pasta) e em Reuniões (Registrar conversa da pasta), em 320, 390 e 1280 px, nos temas claro e escuro, sem nada cortado.

Uso: python3 testes/navegador_onde_fica.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

CAMINHO = "privado/reunioes-entrada"


def conferir(pg, nome, onde, falhas):
    pg.wait_for_selector("[data-k=onde-fica]")
    bloco = pg.locator("[data-k=onde-fica]")
    if CAMINHO not in bloco.inner_text() or "/" not in bloco.locator(".caminho").inner_text().split(CAMINHO)[0]:
        falhas.append("%s, %s: o caminho inteiro da pasta não aparece: %r" % (nome, onde, bloco.inner_text()))
    bt = pg.locator("[data-k=copiar-caminho]")
    bt.scroll_into_view_if_needed()
    caixa = bt.bounding_box()
    if not caixa or caixa["height"] < 44:
        falhas.append("%s, %s: Copiar o caminho com menos de 44 px de altura" % (nome, onde))
    topo = pg.locator("#folha .nota", has_text="Arquivos novos").first.inner_text()
    if CAMINHO in topo:
        falhas.append("%s, %s: a pasta aparece duas vezes (em cima e no caminho): %r" % (nome, onde, topo))
    altos = pg.evaluate("""() => [...document.querySelectorAll('#folha .opcao .sub')].map(s => s.getClientRects().length)""")
    if any(n > 1 for n in altos):
        falhas.append("%s, %s: o tamanho do arquivo quebra a linha" % (nome, onde))
    largo = pg.evaluate("""() => { const f = document.querySelector('[data-k=onde-fica]');
        return [f.scrollWidth, f.clientWidth, document.documentElement.scrollWidth, window.innerWidth]; }""")
    if largo[0] > largo[1] + 1 or largo[2] > largo[3] + 1:
        falhas.append("%s, %s: o caminho passa da largura da tela: %s" % (nome, onde, largo))


def rodar(b, largura, tema, falhas):
    nome = "%d px, tema %s" % (largura, "escuro" if tema == "dark" else "claro")
    c = contexto(b, largura >= 1000, tema)
    pg = c.new_page()
    pg.set_viewport_size({"width": largura, "height": 800 if largura >= 1000 else 844})
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    if pg.locator("#dica").is_visible():
        pg.click("[data-k=dica-pular]")

    pg.evaluate("location.hash = '#/reunioes/1'")
    pg.wait_for_selector("[data-k=tx-adicionar]")
    pg.click("[data-k=tx-adicionar]")
    pg.click("[data-k=tx-de-pasta]")
    conferir(pg, nome, "Da pasta do computador", falhas)
    # sem licença para copiar: o caminho fica marcado, para copiar pelo menu
    pg.evaluate("Object.defineProperty(navigator, 'clipboard', { value: { writeText: function () { return Promise.reject(new Error('negado')); } } })")
    pg.click("[data-k=copiar-caminho]")
    pg.wait_for_timeout(200)
    if CAMINHO not in pg.evaluate("String(window.getSelection())"):
        falhas.append("%s: sem licença para copiar, o caminho não ficou marcado" % nome)
    pg.click("[data-k=fechar-folha]")

    pg.evaluate("location.hash = '#/reunioes'")
    pg.wait_for_selector("[data-k=reg-pasta]")
    pg.click("[data-k=reg-pasta]")
    conferir(pg, nome, "Registrar conversa da pasta", falhas)
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largura in (320, 390, 1280):
            rodar(b, largura, "light", falhas)
        rodar(b, 390, "dark", falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: a folha da pasta diz onde fica a pasta no computador, 320, 390 e 1280 px, claro e escuro.")


if __name__ == "__main__":
    principal()
