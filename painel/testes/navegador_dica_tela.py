#!/usr/bin/env python3
"""Teste no Chromium (recado do Vini, 10/12 18h: "ajustar as telas com a caixa de dicas"), na demonstração.

Em 1280x800 e 390x844, para cada tela do menu e cada uma das 3 dicas de uso: a dica só aparece na tela de que fala
(cartão Agora no Início e em Tarefas, nome do cliente em Clientes, transcrição em Reuniões). Nas outras telas ela
fica escondida, sem contar como vista, e não cobre o título. A tela não rola para o lado.

Uso: python3 testes/navegador_dica_tela.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402

TELAS = ["inicio", "hoje", "caixa", "agenda", "reunioes", "clientes", "funil", "pos", "numeros", "bem-estar", "conexoes"]
ONDE = {0: {"inicio", "hoje"}, 1: {"clientes"}, 2: {"reunioes"}}

OLHAR = """(n) => { const d = document.getElementById('dica'); const t = document.getElementById('titulo-tela');
  const r = d.getBoundingClientRect(), tr = t ? t.getBoundingClientRect() : null;
  return { vis: !d.hidden, texto: d.innerText, vista: ESTADO.inicio.prefs.dicas,
    agora: !!document.querySelector('section.agora'),
    cobre: !d.hidden && tr && r.bottom > tr.top + 1 && r.top < tr.bottom,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth } }"""


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (390, 844)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            for n in (0, 1, 2):
                for tela in TELAS:
                    pg.evaluate("""([n, tela]) => { ESTADO.inicio.prefs.dicas = n; ESTADO.dica = false;
                      document.getElementById('dica').hidden = true; location.hash = '#/' + tela; }""", [n, tela])
                    pg.wait_for_selector("#titulo-tela")
                    pg.wait_for_timeout(250)
                    pg.evaluate("() => proximaDica()")
                    pg.wait_for_timeout(100)
                    x = pg.evaluate(OLHAR, n)
                    nome = "%d %s dica %d" % (w, tela, n + 1)
                    if x["vis"] != (tela in ONDE[n]):
                        falhas.append("%s: dica %s" % (nome, "aparece fora da tela de que fala" if x["vis"] else "não aparece na tela certa"))
                    if x["vis"] and "Agora" in x["texto"] and not x["agora"]:
                        falhas.append("%s: fala do cartão Agora numa tela sem ele" % nome)
                    if x["vista"] != n:
                        falhas.append("%s: a dica contou como vista sem toque" % nome)
                    if x["cobre"]:
                        falhas.append("%s: a dica cobre o título" % nome)
                    if x["sw"] > x["cw"]:
                        falhas.append("%s: rola para o lado" % nome)
            falhas += ["%d: erro na página: %s" % (w, e) for e in erros]
            falhas += ["%d: pedido para fora: %s" % (w, e) for e in fora]
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n- " + "\n- ".join(falhas[:30]))
        sys.exit(1)
    print("OK: cada dica de uso só aparece na tela de que fala, não cobre o título e não conta como vista sem toque (1280, 390)")


if __name__ == "__main__":
    principal()
