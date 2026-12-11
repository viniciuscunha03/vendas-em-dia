#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, sobra aberta desde 10/12: tema escuro sem conferência), na demonstração.

Abre cada tela do produto no tema escuro, em 390 e 1280 px, e mede o contraste de todo texto visível contra o fundo
de verdade atrás dele (subindo até achar um fundo que não seja transparente). Falha se algum texto ficar abaixo de
4,5 para 1 (3 para 1 em texto grande, 24 px ou 18,66 px em negrito), ou se a página passar da largura da tela.
Capturas em /tmp/escuro-*.png. Também mede o tema claro, para comparar.

Uso: python3 testes/navegador_tema_escuro.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TELAS = ["#/inicio", "#/hoje", "#/caixa", "#/agenda", "#/reunioes", "#/clientes", "#/clientes/4", "#/funil", "#/bem-estar", "#/numeros", "#/conexoes"]

MEDIR = """() => {
  const lum = c => { const m = c.match(/[\\d.]+/g).map(Number); const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
  const alfa = c => { const m = c.match(/[\\d.]+/g); return m && m.length > 3 ? +m[3] : 1; };
  const fundo = el => { for(let e = el; e; e = e.parentElement){ const b = getComputedStyle(e).backgroundColor; if(b && alfa(b) > 0.5) return b; } return getComputedStyle(document.body).backgroundColor || "rgb(255,255,255)"; };
  const ruins = [], vistos = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while(w.nextNode()){
    const n = w.currentNode, el = n.parentElement; if(!el || !n.textContent.trim() || vistos.has(el)) continue; vistos.add(el);
    const s = getComputedStyle(el); if(s.visibility === "hidden" || s.display === "none" || +s.opacity === 0) continue;
    const r = el.getBoundingClientRect(); if(!r.width || !r.height || el.closest("[hidden],.so-leitor,.oculto")) continue;
    if(s.position === "absolute" && (r.width <= 1 || r.height <= 1)) continue;
    if(alfa(s.color) < 0.5) continue;
    const a = lum(s.color), b = lum(fundo(el)), c = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const grande = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.66 && +s.fontWeight >= 700);
    if(c < (grande ? 3 : 4.5)) ruins.push([n.textContent.trim().slice(0, 40), Math.round(c * 100) / 100, s.color, fundo(el)]);
  }
  return {ruins, largo: document.documentElement.scrollWidth > innerWidth + 1};
}"""


def checar(b):
    falhas, resumo = [], {}
    for tema in ("dark", "light"):
        for larg, alt in ((390, 844), (1280, 800)):
            c = b.new_context(viewport={"width": larg, "height": alt}, color_scheme=tema, locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_timeout(400)
            if pg.locator("#dica").is_visible():
                pg.locator("[data-k=dica-pular]").click()
            for tela in TELAS:
                pg.evaluate("location.hash = %r" % tela)
                pg.wait_for_timeout(350)
                m = pg.evaluate(MEDIR)
                chave = "%s %d %s" % ("escuro" if tema == "dark" else "claro", larg, tela)
                resumo[chave] = len(m["ruins"])
                if tema == "dark":
                    pg.screenshot(path="/tmp/escuro-%d-%s.png" % (larg, tela.strip("#/").replace("/", "-")), full_page=True)
                for x in m["ruins"][:5]:
                    falhas.append("%s: texto %r com contraste %s (%s sobre %s)" % (chave, x[0], x[1], x[2], x[3]))
                if m["largo"]:
                    falhas.append("%s: a página passa da largura da tela" % chave)
            c.close()
    return falhas, resumo


def principal():
    import gerar_demo
    gerar_demo.gerar()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        falhas, resumo = checar(b)
        b.close()
    print("Textos com pouco contraste por tela:", {k: v for k, v in resumo.items() if v})
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: todas as telas no tema escuro e no claro, 390 e 1280 px, com contraste de pelo menos 4,5 para 1.")


if __name__ == "__main__":
    principal()
