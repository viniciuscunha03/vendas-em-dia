#!/usr/bin/env python3
"""Caixa no computador com tela baixa (usuária de teste, 24/12): em 1280x600 o Enviar ficava abaixo da dobra ao abrir a
conversa. Agora a página sobe o que falta para o Enviar aparecer, sem esconder o começo da última mensagem da cliente.

Na demonstração, em 1280x600, cada conversa da Caixa aberta de novo (página recarregada): o Enviar inteiro na tela e o começo
da última mensagem da cliente à vista. Em 1280x800, onde já cabia, a página não rola. Sem erro na página.

Uso: python3 testes/navegador_enviar_dobra.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402

MEDIR = """() => {
  const env = document.querySelector('[data-k=enviar]'), e = [...document.querySelectorAll('.leitor-conv .msg:not(.minha) .corpo')].pop();
  const r = env.getBoundingClientRect();
  return {enviar_base: r.bottom, msg_topo: e ? e.getBoundingClientRect().top : null, rolou: scrollY, h: innerHeight};
}"""


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for altura in (600, 800):
            c = b.new_context(viewport={"width": 1280, "height": altura}, locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO + "#/caixa")
            pg.wait_for_selector("#titulo-tela")
            ids = [x["id"] for g in pg.evaluate("() => api('GET', '/api/caixa')")["grupos"] for x in g["conversas"]]
            for cid in ids:
                pg.goto(DEMO + "#/caixa")
                pg.reload()  # cada conversa abre como a primeira, com a página no alto
                pg.wait_for_selector("#titulo-tela")
                pg.goto(DEMO + "#/caixa/%d" % cid)
                pg.wait_for_timeout(400)
                if not pg.locator("[data-k=enviar]").count():
                    continue  # quem pediu para não ser chamado não tem resposta
                m = pg.evaluate(MEDIR)
                if m["enviar_base"] > altura + 0.5:
                    falhas.append("1280x%d, conversa %d: o Enviar fica abaixo da dobra (base %.0f)" % (altura, cid, m["enviar_base"]))
                if m["msg_topo"] is not None and m["msg_topo"] < 0:
                    falhas.append("1280x%d, conversa %d: o começo da mensagem da cliente sumiu em cima (%.0f)" % (altura, cid, m["msg_topo"]))
                if altura == 800 and m["rolou"] > 0:
                    falhas.append("1280x800, conversa %d: a página rolou sem precisar (%d)" % (cid, m["rolou"]))
            falhas += ["1280x%d: erro na página: %s" % (altura, e) for e in erros] + ["1280x%d: rede: %s" % (altura, u) for u in fora]
            c.close()
        b.close()
    for f in falhas:
        print("  FALHOU:", f)
    print("Enviar à vista no computador:", "tudo certo" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
