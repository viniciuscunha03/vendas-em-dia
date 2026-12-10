#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade da Bem-estar, 09/12 21h), na demonstração.

Em 1280x800, 960x800 e 390x844: a tela não rola para o lado; três cartões (Seu dia, Dica do dia, Conversa),
com Seu dia primeiro; no máximo uma ação principal (botão cheio); botões com pelo menos 44 px;
a dica de uso não fica empilhada sobre a Dica do dia e volta, sem contar como vista, ao sair da tela.

Uso: python3 testes/navegador_bem_estar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (960, 800), (390, 844)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_selector("#dica:not([hidden])")
            pg.evaluate("location.hash = '#/bem-estar'")
            pg.wait_for_selector(".bem-grade")
            pg.wait_for_timeout(300)
            x = pg.evaluate("""() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
              dica: !document.getElementById('dica').hidden,
              cartoes: [...document.querySelectorAll('.bem')].map(s => s.getAttribute('aria-label')),
              cheios: document.querySelectorAll('.bem .bt.cheio').length,
              baixos: [...document.querySelectorAll('.bem .bt')].filter(b => b.getBoundingClientRect().height < 44).map(b => b.textContent) })""")
            nome = str(w)
            if x["sw"] > x["cw"]:
                falhas.append("%s: rola para o lado (%d/%d)" % (nome, x["sw"], x["cw"]))
            if x["cartoes"] != ["Seu dia", "Dica do dia", "Conversa"]:
                falhas.append("%s: cartões fora do esperado: %r" % (nome, x["cartoes"]))
            if x["cheios"] > 1:
                falhas.append("%s: mais de uma ação principal (%d)" % (nome, x["cheios"]))
            if x["baixos"]:
                falhas.append("%s: botões com menos de 44 px: %r" % (nome, x["baixos"]))
            if x["dica"]:
                falhas.append("%s: dica de uso empilhada sobre a Dica do dia" % nome)
            pg.evaluate("location.hash = '#/inicio'")
            try:
                pg.wait_for_selector("#dica:not([hidden])", timeout=3000)
            except Exception:
                falhas.append("%s: a dica de uso não voltou ao sair da Bem-estar" % nome)
            falhas += ["%s: erro na página: %s" % (nome, e) for e in erros]
            falhas += ["%s: pedido para fora: %s" % (nome, e) for e in fora]
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n- " + "\n- ".join(falhas))
        sys.exit(1)
    print("OK: Bem-estar sem rolar de lado, três cartões com Seu dia primeiro, uma ação principal, botões de 44 px, sem dica empilhada (1280, 960, 390)")


if __name__ == "__main__":
    principal()
