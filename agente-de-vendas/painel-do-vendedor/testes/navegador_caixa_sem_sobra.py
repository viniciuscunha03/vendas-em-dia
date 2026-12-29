#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 px: sobra da usuária de teste (27/12, idade 4).

No computador, a caixa da resposta da Caixa cresce com o texto, mas nunca ficava menor que 8 linhas: com uma sugestão curta
(a do Bistrô), sobravam duas linhas vazias embaixo e o Enviar descia sem precisar. Agora a caixa tem a altura do texto (com o
mínimo de sempre), e o texto longo continua rolando dentro dela no limite em que o Enviar cabe na tela.

Uso: python3 testes/navegador_caixa_sem_sobra.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

MEDIR = """() => {
  const t = document.getElementById('resposta'); if (!t) return null;
  const caixa = t.clientHeight, antes = t.style.height;
  t.style.height = '0px'; const texto = t.scrollHeight; t.style.height = antes;
  return {caixa: caixa, texto: texto, rola: t.scrollHeight > t.clientHeight + 2};
}"""


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = contexto(b, True)
        pg = c.new_page()
        erros, fora = vigiar(pg, "file://")
        pg.goto(DEMO + "#/caixa")
        pg.wait_for_selector("[data-k^='conv:']")
        ids = pg.evaluate("() => [...document.querySelectorAll(\"[data-k^='conv:']\")].map(e => e.dataset.k)")
        for k in ids:
            caixa = pg.locator("[data-k='%s']" % k).bounding_box()
            pg.mouse.click(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
            pg.wait_for_timeout(400)
            m = pg.evaluate(MEDIR)
            if not m:
                continue
            # texto que cabe: a caixa não passa da altura do texto (2 px de borda); texto que não cabe: rola dentro dela
            if not m["rola"] and m["caixa"] > m["texto"] + 4:
                falhas.append("%s: a caixa da resposta tem %d px para um texto de %d px (espaço sobrando)" % (k, m["caixa"], m["texto"]))
        if erros:
            falhas.append("erros no console: %s" % erros)
        if fora:
            falhas.append("pedidos para fora: %s" % fora)
        c.close()
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Caixa da resposta sem espaço sobrando: tudo certo")


if __name__ == "__main__":
    main()
