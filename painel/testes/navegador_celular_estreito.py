#!/usr/bin/env python3
"""Teste no Chromium (revisor, 15/12): nenhuma tela passa da largura em celular de 360 e de 320 px, na demonstração.

Antes só se olhava 390 px, e a ficha de todos os clientes cortava o Copiar em 360 px. Passa por todas as telas, pela
ficha dos 30 clientes e pela leitura de uma reunião. O que rola de lado de propósito (quadro do Funil) não conta.

Uso: python3 testes/navegador_celular_estreito.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO  # noqa: E402

TELAS = ["inicio", "hoje", "caixa", "caixa/1", "agenda", "reunioes", "reunioes/1", "reunioes/6", "clientes", "funil", "bem-estar", "numeros", "conexoes"]
FORA = """() => {
  function rola(e) { for (var p = e.parentElement; p; p = p.parentElement) { if (/auto|scroll/.test(getComputedStyle(p).overflowX)) return true; } return false; }
  var l = Array.from(document.querySelectorAll("header *, main *, nav *")).filter(function (e) {
    var r = e.getBoundingClientRect(); return r.width && r.height && r.right > innerWidth + 1 && !rola(e) && !e.closest(".so-leitor"); });
  return l.slice(-2).map(function (e) { return (e.textContent || e.tagName).trim().slice(0, 40) + " até " + Math.round(e.getBoundingClientRect().right) + " px"; });
}"""


def checar(b):
    falhas = []
    for largura in (360, 320):
        c = b.new_context(viewport={"width": largura, "height": 740}, has_touch=True, is_mobile=True)
        pg = c.new_page()
        pg.goto(DEMO)
        pg.wait_for_selector("#titulo-tela")
        ids = pg.evaluate("async () => (await api('GET', '/api/clientes')).clientes.map(c => c.id)")
        for tela in TELAS + ["clientes/%d" % i for i in ids]:
            pg.evaluate("t => { location.hash = '#/' + t; }", tela)
            pg.wait_for_timeout(200)
            fora = pg.evaluate(FORA)
            if fora:
                falhas.append("%d px, %s: sai da tela: %s" % (largura, tela, fora))
        # sobra de 19/12: "Rascunho da proposta..." na Caixa cortava com reticências em 320 px
        cv = pg.evaluate("""async () => { await api('POST', '/api/clientes/12/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: 1000}],
            frete: '60,00', chegada: '2026-12-15', pagamento: 'Boleto em 28 dias', validade: '2026-12-30'});
            return (await api('POST', '/api/clientes/12/proposta/email', {})).conversa_id; }""")
        pg.evaluate("t => { location.hash = '#/caixa/' + t; }", cv)
        pg.wait_for_selector("[data-k=conv-rascunho]")
        if pg.evaluate("() => { var e = document.querySelector('[data-k=conv-rascunho]'); return e.scrollWidth > e.clientWidth + 1; }"):
            falhas.append("%d px: o aviso do rascunho da proposta corta com reticências" % largura)
        colados = pg.evaluate("""() => { var r = Array.from(document.querySelectorAll(".aba .rot")).map(e => [e.textContent, e.getBoundingClientRect()]);
          return r.slice(1).map((x, i) => [r[i][0] + " e " + x[0], x[1].left - r[i][1].right]).filter(x => x[1] < 2); }""")
        if colados:
            falhas.append("%d px: nomes colados na barra de abas: %s" % (largura, colados))
        c.close()
    return falhas


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: todas as telas e as fichas dos clientes cabem em 360 e 320 px.")


if __name__ == "__main__":
    main()
