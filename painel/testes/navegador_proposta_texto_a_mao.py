#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: sobra de 18/12, o texto da proposta mudado à mão na Caixa.

1. A Bia muda o texto da proposta da Rita na Caixa, sai da conversa e volta: o texto dela continua lá.
2. Ela muda a proposta e toca em Leve de novo, sem sair da caixa de texto: a proposta nova entra, e o texto dela fica em
   "Ver o texto que você tinha mudado", com toque de 44 px e nada cortado.
3. Nenhum erro no console, nenhum pedido para fora.

Uso: python3 testes/navegador_proposta_texto_a_mao.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

PROPOSTA = """q => api('POST', '/api/clientes/7/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: q}], frete: '60,00',
    chegada: '2026-12-15', pagamento: 'Boleto em 28 dias', validade: '2026-12-30'})"""
MAO = "Oi, Rita! Como combinamos por telefone, segue a proposta. Abraço."


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def ir(h):
        pg.evaluate("h => { location.hash = h; }", h)
        pg.wait_for_timeout(500)

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate(PROPOSTA, 100)
    cv = pg.evaluate("async () => (await api('POST', '/api/clientes/7/proposta/email', {})).conversa_id")
    ir("#/caixa/%d" % cv)
    pg.wait_for_selector("#resposta")
    pg.fill("#resposta", MAO)
    pg.locator("#resposta").blur()
    pg.wait_for_timeout(300)
    ir("#/inicio")
    ir("#/caixa/%d" % cv)
    pg.wait_for_selector("#resposta")
    conferir(pg.input_value("#resposta") == MAO, "o texto mudado à mão sumiu ao sair da conversa")
    # muda a proposta; a Caixa avisa; ela mexe no texto e toca em Leve de novo sem sair da caixa de texto
    pg.evaluate(PROPOSTA, 90)
    ir("#/inicio")
    ir("#/caixa/%d" % cv)
    pg.wait_for_selector("[data-k=conv-prop-levar]")
    pg.fill("#resposta", MAO + " Até logo.")
    pg.click("[data-k=conv-prop-levar]")
    pg.wait_for_selector("[data-k=pt-email]")
    pg.click("[data-k=pt-email]")
    pg.wait_for_selector("[data-k=conv-anterior]")
    conferir("Até logo." not in pg.input_value("#resposta"), "a proposta nova não trocou o texto")
    resumo = pg.locator("[data-k=conv-anterior] summary")
    resumo.scroll_into_view_if_needed()
    conferir(resumo.bounding_box()["height"] >= 44, "o Ver o texto tem toque menor que 44 px")
    resumo.click()
    pg.wait_for_timeout(200)
    conferir(pg.inner_text("[data-k=conv-anterior-texto]") == MAO + " Até logo.", "o texto dela não ficou guardado: " + pg.inner_text("[data-k=conv-anterior-texto]"))
    corte = pg.evaluate("() => { var e = document.querySelector('[data-k=conv-anterior]'); return e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth; }")
    conferir(not corte, "o texto guardado sai da tela")
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Texto da proposta mudado à mão: tudo certo")


if __name__ == "__main__":
    main()
