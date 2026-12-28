#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 320 px: as janelinhas de opções cabem na tela (usuária de teste e revisor, 28/12).

1. Mais, Relógio da demonstração, Tema, Depois (no Agora do Início) e a da proposta em Propostas: nenhuma passa da borda,
   o nome de cada opção fica numa linha só, e cada opção tem pelo menos 44 px.
2. Adicionar transcrição: "Guardar e analisar" e "Só guardar" ficam numa linha cada.

Uso: python3 testes/navegador_janelinhas.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

MEDIR = """() => {
  const d = document.querySelector('dialog[open]'); if (!d) return null;
  const umaLinha = e => { const r = document.createRange(); r.selectNodeContents(e);
    return new Set([...r.getClientRects()].filter(x => x.width).map(x => Math.round(x.bottom))).size <= 1; };
  return {
    fora: [...d.querySelectorAll('.opcao, .opcao span, .bt')].filter(e => { const r = e.getBoundingClientRect();
      return r.width && (r.right > innerWidth + 0.5 || r.left < -0.5); }).map(e => e.textContent),
    quebra: [...d.querySelectorAll('.opcao > span:first-child, .tx-botoes > .bt')].filter(e => !umaLinha(e)).map(e => e.textContent),
    pequenos: [...d.querySelectorAll('.opcao')].filter(e => e.getBoundingClientRect().height < 44).map(e => e.textContent),
    opcoes: d.querySelectorAll('.opcao').length};
}"""


def tocar(pg, sel):
    alvo = pg.locator(sel).first
    alvo.scroll_into_view_if_needed()
    c = alvo.bounding_box()
    pg.mouse.click(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)
    pg.wait_for_timeout(400)


def fechar(pg):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def rodar(b, largura, falhas):
    c = contexto(b, False)
    pg = c.new_page()
    pg.set_viewport_size({"width": largura, "height": 844})
    erros, fora = vigiar(pg, "file://")

    def conferir(nome, minimo=1):
        m = pg.evaluate(MEDIR)
        if not m:
            falhas.append("%d px, %s: a janelinha não abriu" % (largura, nome))
            return
        if m["opcoes"] < minimo:
            falhas.append("%d px, %s: só %d opções" % (largura, nome, m["opcoes"]))
        for chave, frase in (("fora", "passa da borda"), ("quebra", "nome quebra linha"), ("pequenos", "opção menor que 44 px")):
            if m[chave]:
                falhas.append("%d px, %s: %s: %s" % (largura, nome, frase, m[chave][:3]))

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    if pg.locator("[data-k=dica-pular]").is_visible():
        tocar(pg, "[data-k=dica-pular]")
    for nome, passos, minimo in (("Mais", ["[data-k=topo-mais]"], 6),
                                 ("Relógio", ["[data-k=topo-mais]", "[data-k=mais-relogio]"], 2),
                                 ("Tema", ["[data-k=topo-mais]", "[data-k=mais-tema]"], 3),
                                 ("Depois", ["[data-k=ag-depois]"], 2)):
        for s in passos:
            pg.wait_for_selector(s)
            tocar(pg, s)
        if nome == "Mais" and "Relógio da demonstração" not in pg.inner_text("dialog[open]"):
            falhas.append("%d px: o Mais não tem o Relógio da demonstração" % largura)
        conferir(nome, minimo)
        fechar(pg)
        fechar(pg)
    pg.evaluate("location.hash = '#/propostas'")
    pg.wait_for_selector("[data-k=pr-respondeu] .pr-lin")
    tocar(pg, "[data-k=pr-respondeu] .pr-lin")
    pg.wait_for_selector("[data-k=pr-resposta]")
    conferir("proposta do Bistrô", 4)
    fechar(pg)
    pg.evaluate("location.hash = '#/reunioes'")
    pg.wait_for_selector("[data-k='reu:6']")
    tocar(pg, "[data-k='reu:6']")
    pg.wait_for_selector("[data-k=tx-adicionar]")
    tocar(pg, "[data-k=tx-adicionar]")
    pg.wait_for_selector("[data-k=tx-guardar]")
    conferir("Adicionar transcrição", 2)
    fechar(pg)
    for e in erros:
        falhas.append("%d px: console: %s" % (largura, e))
    for u in fora:
        falhas.append("%d px: rede para fora: %s" % (largura, u))
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largura in (390, 320):
            rodar(b, largura, falhas)
        b.close()
    if falhas:
        print("Janelinhas: %d problema(s)" % len(falhas))
        for f in falhas:
            print(" - " + f)
        sys.exit(1)
    print("Janelinhas: tudo certo")


if __name__ == "__main__":
    main()
