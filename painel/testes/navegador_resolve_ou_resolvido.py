#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: sobra de 19/12 (nomes na ficha com problema aberto).

A Bia manda WhatsApp para a Aurora, que tem problema aberto. Depois do Mandei, a ficha pergunta se a mensagem cumpre o
próximo passo e mostra o botão do problema. Os dois não podem parecer a mesma coisa: o do passo diz "Passo feito", o do
problema segue "Resolvido" (cabe no celular), e a pergunta diz que o problema continua aberto e aponta o Resolvido. Toques de 44 px.

Uso: python3 testes/navegador_resolve_ou_resolvido.py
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
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-problema-aberto]")
    pg.click("[data-k=f-whats]")
    pg.wait_for_selector("[data-k=wa-abrir]")
    pg.click("[data-k=wa-abrir]")
    pg.wait_for_selector("[data-k=wa-mandei]")
    pg.click("[data-k=wa-mandei]")
    pg.wait_for_selector("[data-k=f-passo-feito]")
    passo = pg.inner_text("[data-k=f-passo-feito]")
    conferir("Passo feito" in pg.inner_text("[data-k=f-passo-feito-sim]"), "o botão do passo não diz Passo feito: " + pg.inner_text("[data-k=f-passo-feito-sim]"))
    conferir("problema continua aberto" in passo, "a pergunta do passo não diz que o problema continua aberto: " + passo)
    conferir(pg.inner_text("[data-k=f-resolvido]").strip() == "Resolvido" and "Resolvido" in passo, "a pergunta do passo não aponta o Resolvido do problema")
    for sel in ("[data-k=f-passo-feito-sim]", "[data-k=f-resolvido]", "[data-k=f-ver-problema]"):
        conferir(pg.locator(sel).bounding_box()["height"] >= 44, "toque menor que 44 px: " + sel)
    # usuária de teste (19/12): no celular o Resolvido ficava sob o título; Ver o problema leva até ele, à vista
    pg.click("[data-k=f-ver-problema]")
    pg.wait_for_timeout(800)
    vis = pg.evaluate("""() => { var r = document.querySelector('[data-k=f-resolvido]').getBoundingClientRect(),
        t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!t && !!t.closest('[data-k=f-resolvido]'); }""")
    conferir(vis, "depois de Ver o problema, o Resolvido não fica à vista")
    conferir(pg.evaluate("document.activeElement && document.activeElement.dataset.k") == "f-resolvido", "o foco não vai para o Resolvido")
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "a ficha rola de lado")
    pg.screenshot(path="/tmp/resolve-%s.png" % nome)
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Passo feito e Resolvido: tudo certo")


if __name__ == "__main__":
    main()
