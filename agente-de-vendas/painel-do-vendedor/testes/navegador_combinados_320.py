#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 320 px (revisor, 26/12).

Na revisão da reunião, ao editar os Combinados, nada passa da borda: o campo Fim e os botões ficam dentro da tela, e o
cartão não rola para o lado.

Uso: python3 testes/navegador_combinados_320.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, ir_reunioes  # noqa: E402
from testes.navegador_reuniao_certa import colar_e_analisar  # noqa: E402
from testes.test_reuniao_certa import OUTRA  # noqa: E402

MEDIR = """() => {
  const ed = document.getElementById('edita-combinados'); if (!ed) return null;
  const fora = [...ed.querySelectorAll('input, select, button, textarea')].filter(e => e.offsetParent !== null)
    .map(e => [e.getAttribute('data-k') || e.id || e.tagName, Math.round(e.getBoundingClientRect().left), Math.round(e.getBoundingClientRect().right)])
    .filter(([, l, r]) => l < 0 || r > innerWidth);
  const rola = [...document.querySelectorAll('.rev, .rev-edita, .comb-ed, .comb-agenda')].some(e => e.scrollWidth > e.clientWidth + 1);
  return {fora, rola, pagina: document.documentElement.scrollWidth > innerWidth};
}"""


def main():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for tema in ("light", "dark"):
            c = b.new_context(viewport={"width": 320, "height": 640}, color_scheme=tema, has_touch=True, is_mobile=True,
                              device_scale_factor=2, locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.evaluate("window.ATRASO_ANALISE = 1")
            r = Roteiro(pg, "demo", False)
            pg.wait_for_timeout(400)
            if pg.locator("#dica").is_visible():
                r.toque("[data-k=dica-pular]")
            ir_reunioes(r, False)
            colar_e_analisar(r, OUTRA)
            pg.click("[data-k=ver-combinados]")
            pg.wait_for_timeout(300)
            m = pg.evaluate(MEDIR)
            if not m:
                falhas.append("%s: a edição dos combinados não abriu" % tema)
            elif m["fora"] or m["rola"] or m["pagina"]:
                falhas.append("%s: em 320 px algo passa da borda na edição dos combinados: %s (cartão rola: %s)" % (tema, m["fora"], m["rola"]))
            c.close()
        b.close()
    print("\n".join(falhas) if falhas else "Combinados em 320 px: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
