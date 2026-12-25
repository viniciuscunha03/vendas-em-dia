#!/usr/bin/env python3
"""Caixa no computador com tela baixa (usuária de teste, 24/12): em 1280x600 o Enviar ficava abaixo da dobra ao abrir a
conversa. Agora a página sobe o que falta para o Enviar aparecer, sem esconder o começo da última mensagem da cliente.

Na demonstração, em 1280x520, 560, 580 e 600, cada conversa da Caixa aberta de novo (página recarregada): o começo da última mensagem da cliente
abaixo do topo fixo (revisor, 25/12), também pelo Abrir a próxima (usuária de teste, 25/12), e, de 580 para cima, o Enviar inteiro na tela (abaixo disso, ler o pedido vem primeiro). Em 1280x800, onde já cabia, a página não rola. Sem erro na página.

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
  const t = document.querySelector('.topo'), acima = t ? Math.max(t.getBoundingClientRect().bottom, 0) : 0;
  return {enviar_base: r.bottom, msg_topo: e ? e.getBoundingClientRect().top : null, acima: acima, rolou: scrollY, h: innerHeight};
}"""


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for altura in (520, 560, 580, 600, 800):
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
                if m["enviar_base"] > altura + 0.5 and altura >= 580:
                    falhas.append("1280x%d, conversa %d: o Enviar fica abaixo da dobra (base %.0f)" % (altura, cid, m["enviar_base"]))
                # revisor (25/12): o começo da mensagem fica abaixo do topo fixo, não só dentro da tela
                if m["msg_topo"] is not None and m["msg_topo"] < m["acima"] - 0.5:
                    falhas.append("1280x%d, conversa %d: o começo da mensagem da cliente fica sob o topo (%.0f, topo %.0f)"
                                  % (altura, cid, m["msg_topo"], m["acima"]))
                if altura == 800 and m["rolou"] > 0:
                    falhas.append("1280x800, conversa %d: a página rolou sem precisar (%d)" % (cid, m["rolou"]))
            # usuária de teste (25/12): pelo Abrir a próxima a página vinha descida e a mensagem nova ficava escondida
            if altura in (560, 580):
                pg.goto(DEMO + "#/caixa")
                pg.reload()
                pg.wait_for_selector("#titulo-tela")
                if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
                    pg.click("[data-k=dica-pular]")
                pg.goto(DEMO + "#/caixa/1")
                pg.wait_for_selector("[data-k=enviar]")
                for vez in range(2):
                    pg.click("[data-k=enviar]")
                    pg.wait_for_timeout(500)
                    pg.click("[data-k=conv-proxima]")
                    pg.wait_for_selector("[data-k=enviar]")
                    pg.wait_for_timeout(500)
                    m = pg.evaluate(MEDIR)
                    if m["msg_topo"] is not None and m["msg_topo"] < m["acima"] - 0.5:
                        falhas.append("1280x%d, Abrir a próxima %d: a mensagem da cliente fica sob o topo (%.0f, topo %.0f)"
                                      % (altura, vez + 1, m["msg_topo"], m["acima"]))
            falhas += ["1280x%d: erro na página: %s" % (altura, e) for e in erros] + ["1280x%d: rede: %s" % (altura, u) for u in fora]
            c.close()
        b.close()
    for f in falhas:
        print("  FALHOU:", f)
    print("Enviar à vista no computador:", "tudo certo" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
