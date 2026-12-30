#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (tarefa 14, sobra da usuária de teste de 29/12).

No celular, ao abrir um campo da revisão da reunião que estava logo acima do pé fixo (Confirmar tudo e Descartar),
os botões "Confirmar depois" e "Confirmar só este" ficavam atrás do pé até ela rolar mais.
Para cada campo: rola até ele ficar logo acima do pé, toca como o mouse e confere que os dois botões estão à vista
e que o começo do campo aberto continua na tela.
Usuária de teste (30/12): em Combinados o botão diz "Confirmar todos", porque grava todos; em 360 px fica na mesma linha do Confirmar depois.
Usuária de teste (30/12): com o aviso "Campo gravado / Desfazer" na tela, o campo aberto em seguida tem os botões à vista.
Revisor (30/12): andando com Tab por cada campo aberto, nenhum campo com foco fica atrás da fila grudada ou do pé.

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
    # usuária de teste (30/12): em Combinados o botão diz que grava todos os combinados
    if pg.locator("[data-k=conf-combinados]").count() and pg.locator("[data-k=conf-combinados]").text_content().strip() != "Confirmar todos":
        falhas.append("%s: o botão dos Combinados diz %r" % (nome, pg.locator("[data-k=conf-combinados]").text_content()))
    if pg.locator("[data-k=conf-combinados]").count() and "Confirmar todos" not in (pg.locator("[data-k=conf-combinados]").get_attribute("aria-label") or ""):
        falhas.append("%s: o nome lido do botão dos Combinados não contém o texto da tela" % nome)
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
    # pelo teclado: Tab por cada campo aberto; o que recebe o foco não pode ficar coberto
    focos = 0
    for k in campos:
        if not pg.locator("button.rev-ver[data-k=ver-%s]" % k).count():
            continue
        if not pg.evaluate("k => document.querySelector('li.rev[data-campo=' + k + ']').classList.contains('aberto')", k):
            pg.locator("button.rev-ver[data-k=ver-%s]" % k).click()  # aqui o que se confere é o Tab, não o jeito de abrir
            pg.wait_for_timeout(300)
        for _ in range(60):
            pg.keyboard.press("Tab")
            pg.wait_for_timeout(40)
            r = pg.evaluate("""k => { const a = document.activeElement, li = document.querySelector('li.rev[data-campo=' + k + ']');
              if (!li || !li.contains(a)) return null; const q = a.getBoundingClientRect();
              const e = document.elementFromPoint(q.x + q.width / 2, q.y + Math.min(q.height / 2, 12));
              return [a.tagName + (a.dataset.k ? ':' + a.dataset.k : ''), !!e && (e === a || a.contains(e))]; }""", k)
            if r is None:
                break
            focos += 1
            if not r[1]:
                falhas.append("%s: com Tab em %s, %s ficou coberto" % (nome, k, r[0]))
        if pg.locator("[data-k=pronto-%s]" % k).is_visible():
            pg.locator("[data-k=pronto-%s]" % k).click()
            pg.wait_for_timeout(300)
    # com o aviso de campo gravado na tela, abrir outro campo: os botões dele não ficam atrás do aviso
    ultimo = [k for k in campos if pg.locator("[data-k=conf-%s]" % k).count()][-1]
    primeiro, segundo = campos[0], campos[1]
    # revisor (30/12): um campo de cima fica aberto (a fila dele também é grudada) e o aviso não pode olhar só para ela
    pg.locator("button.rev-ver[data-k=ver-%s]" % segundo).click()
    pg.wait_for_timeout(300)
    pg.locator("button.rev-ver[data-k=ver-%s]" % primeiro).click()
    pg.wait_for_timeout(300)
    pg.locator("[data-k=conf-%s]" % primeiro).click()
    pg.wait_for_selector("#torrada:not([hidden])", timeout=5000)
    pg.evaluate("""k => { var v = document.querySelector('button.rev-ver[data-k=ver-' + k + ']'), pe = document.querySelector('.pe-fixo');
      window.scrollBy(0, v.getBoundingClientRect().bottom - (pe.getBoundingClientRect().top - 8)); }""", ultimo)
    pg.wait_for_timeout(150)
    tocar_como_mouse(pg, "button.rev-ver[data-k=ver-%s]" % ultimo)
    if pg.locator("#torrada").is_hidden():
        falhas.append("%s: o aviso sumiu antes da conferência" % nome)
    for bt in ("pronto-" + ultimo, "conf-" + ultimo):
        if not a_vista(pg, "[data-k=%s]" % bt):
            falhas.append("%s: com o aviso de gravado na tela, o botão %s ficou coberto" % (nome, bt))
    if not focos:
        falhas.append("%s: o Tab não passou por nenhum campo aberto" % nome)
    if not conferidos:
        falhas.append("%s: nenhum campo com Confirmar depois para conferir" % nome)
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    print("%s: %d campos conferidos (%s), %d focos com Tab" % (nome, conferidos, ", ".join(campos), focos))
    c.close()


def numa_linha_360(b, falhas):
    """Revisor (30/12): em 360 px (muitos celulares Android), Confirmar depois e o botão dos Combinados na mesma linha."""
    c = b.new_context(viewport={"width": 360, "height": 780}, has_touch=True, is_mobile=True, locale="pt-BR", timezone_id="America/Sao_Paulo")
    pg = c.new_page()
    abrir_revisao(pg, False)
    if not pg.evaluate("document.querySelector('li.rev[data-campo=combinados]').classList.contains('aberto')"):
        pg.locator("button.rev-ver[data-k=ver-combinados]").click()
        pg.wait_for_timeout(300)
    topos = pg.evaluate("['pronto-combinados', 'conf-combinados'].map(k => Math.round(document.querySelector('[data-k=' + k + ']').getBoundingClientRect().top))")
    if abs(topos[0] - topos[1]) > 4:
        falhas.append("360: Confirmar depois e o botão dos Combinados em linhas diferentes (%s)" % topos)
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        numa_linha_360(b, falhas)
        b.close()
    if falhas:
        print("FALHOU:")
        for f in falhas:
            print(" -", f)
        sys.exit(1)
    print("ok: Confirmar depois e Confirmar só este à vista ao abrir cada campo")


if __name__ == "__main__":
    main()
