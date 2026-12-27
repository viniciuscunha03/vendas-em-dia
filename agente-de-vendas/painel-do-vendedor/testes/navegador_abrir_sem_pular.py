"""Computador: tocar numa linha da lista à esquerda (Caixa e Clientes) não faz a página pular.

Sobra da usuária de teste (idade 3, fechada em 27/12): no computador a tela subia um pouco ao abrir cada conversa. A causa
era a ferramenta do teste: o clique automático (pg.click) rola a página antes de clicar. Com o mouse de verdade, a página
não pula. Este teste clica como o mouse, no meio da linha, e guarda que continue assim.
Para cada linha da lista, em 1280x800 e 1280x720, compara a rolagem depois do clique com a rolagem de abrir a mesma
conversa (ou ficha) pelo endereço: tem de ser igual. A subida que a Caixa faz de propósito, para o Enviar caber na
tela baixa, acontece nos dois jeitos e por isso não conta. Sem rede para fora.

Uso: python3 testes/navegador_abrir_sem_pular.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TELAS = (("caixa", ".lado-lista a.conv"), ("clientes", ".lado-lista a[href^='#/clientes/']"))


def abrir(pg, endereco):
    pg.goto(DEMO + endereco)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(350)


def conferir(pg, altura):
    falhas = []
    for tela, seletor in TELAS:
        abrir(pg, "#/" + tela)
        # só as linhas que aparecem na lista sem rolar por dentro dela (é o que a vendedora toca de primeira)
        alvos = pg.eval_on_selector_all(seletor, """es => es.filter(e => {
          const l = e.closest('.lado-lista').getBoundingClientRect(), r = e.getBoundingClientRect();
          return r.top >= l.top && r.top < Math.min(l.bottom, innerHeight) - 20;
        }).map(e => e.getAttribute('href'))""")
        assert alvos, "%s: lista vazia" % tela
        for alvo in alvos:
            abrir(pg, "#/" + tela)
            pg.evaluate("scrollTo(0, 0)")
            # clique pelo mouse, no meio da linha: o pg.click() rola a página antes de clicar e inventa o pulo
            r = pg.evaluate("h => { const q = document.querySelector(`.lado-lista a[href='${h}']`).getBoundingClientRect(); "
                            "return [q.left + q.width / 2, q.top + q.height / 2]; }", alvo)
            pg.mouse.click(r[0], r[1])
            pg.wait_for_timeout(600)
            pelo_clique = pg.evaluate("scrollY")
            abrir(pg, "#/" + tela)
            pg.evaluate("scrollTo(0, 0)")
            pg.evaluate("h => { location.hash = h; }", alvo)
            pg.wait_for_timeout(600)
            pelo_endereco = pg.evaluate("scrollY")
            if abs(pelo_clique - pelo_endereco) > 1:
                falhas.append("1280x%d, %s: a página pulou %d px ao tocar na linha (pelo endereço, %d px)"
                              % (altura, alvo, pelo_clique, pelo_endereco))
    return falhas


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for altura in (800, 720):
            pg = b.new_page(viewport={"width": 1280, "height": altura})
            abrir(pg, "#/caixa")
            if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
                pg.click("[data-k=dica-pular]")
            falhas += conferir(pg, altura)
            pg.close()
        b.close()
    for f in falhas:
        print("FALHA:", f)
    if falhas:
        sys.exit(1)
    print("OK: tocar na lista não faz a página pular (Caixa e Clientes, 1280x800 e 1280x720)")


if __name__ == "__main__":
    main()
