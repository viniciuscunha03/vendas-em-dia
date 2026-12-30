#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (tarefa 14, sobra da usuária de teste de 29/12).

No celular, ao abrir um campo da revisão da reunião que estava logo acima do pé fixo (Confirmar tudo e Descartar),
os botões "Confirmar depois" e "Confirmar só este" ficavam atrás do pé até ela rolar mais.
Para cada campo: rola até ele ficar logo acima do pé, toca como o mouse e confere que os dois botões estão à vista
e que o começo do campo aberto continua na tela.

Uso: python3 testes/navegador_confirmar_depois_a_vista.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import contexto, vigiar  # noqa: E402
from testes.navegador_confirmar_e_ficha import abrir_revisao  # noqa: E402


def a_vista(pg, sel):
    """O centro do elemento está na tela e nada o cobre."""
    cx = pg.locator(sel).bounding_box()
    return bool(cx) and pg.evaluate("([x, y, s]) => { var e = document.elementFromPoint(x, y); return !!e && !!e.closest(s); }",
                                    [cx["x"] + cx["width"] / 2, cx["y"] + cx["height"] / 2, sel])


def tocar_como_mouse(pg, sel):
    cx = pg.locator(sel).bounding_box()
    pg.mouse.click(cx["x"] + cx["width"] / 2, cx["y"] + cx["height"] / 2)
    pg.wait_for_timeout(350)


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, _ = vigiar(pg, "file://")
    abrir_revisao(pg, largo)
    campos = pg.evaluate("[...document.querySelectorAll('.revisao li.rev:not(.gravado):not(.aberto) button.rev-ver')].map(b => b.dataset.k.slice(4))")
    conferidos = 0
    for k in campos:
        if not pg.locator("[data-k=pronto-%s]" % k).count():
            continue
        # o campo fechado fica logo acima do pé fixo, como quando ela rola a lista até ele
        pg.evaluate("""k => { var v = document.querySelector('button.rev-ver[data-k=ver-' + k + ']'), pe = document.querySelector('.pe-fixo');
          var limite = pe.getBoundingClientRect().top - 8; window.scrollBy(0, v.getBoundingClientRect().bottom - limite); }""", k)
        pg.wait_for_timeout(150)
        tocar_como_mouse(pg, "button.rev-ver[data-k=ver-%s]" % k)
        conferidos += 1
        for bt in ("pronto-" + k, "conf-" + k):
            if not a_vista(pg, "[data-k=%s]" % bt):
                falhas.append("%s: depois de abrir %s, o botão %s ficou escondido" % (nome, k, bt))
        topo = pg.evaluate("""k => { var li = document.querySelector('li.rev[data-campo=' + k + ']'), t = document.querySelector('.topo');
          return li.getBoundingClientRect().top >= (t ? t.getBoundingClientRect().bottom : 0) - 1; }""", k)
        if not topo:
            falhas.append("%s: ao abrir %s, o começo do campo saiu da tela" % (nome, k))
        tocar_como_mouse(pg, "[data-k=pronto-%s]" % k)
    if not conferidos:
        falhas.append("%s: nenhum campo com Confirmar depois para conferir" % nome)
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    print("%s: %d campos conferidos (%s)" % (nome, conferidos, ", ".join(campos)))
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("FALHOU:")
        for f in falhas:
            print(" -", f)
        sys.exit(1)
    print("ok: Confirmar depois e Confirmar só este à vista ao abrir cada campo")


if __name__ == "__main__":
    main()
