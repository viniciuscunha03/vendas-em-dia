#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: sobra de 18/12, o texto da proposta mudado à mão na Caixa.

1. A Bia muda o texto da proposta da Rita na Caixa, sai da conversa e volta: o texto dela continua lá.
2. Ela muda a proposta e toca em Leve de novo, sem sair da caixa de texto: a proposta nova entra, a frase dela aparece
   sozinha com "Pôr de volta no texto" (usuária de teste, 19/12), e um toque a põe logo depois do "Oi". Toques de 44 px,
   nada cortado.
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
    auto = pg.input_value("#resposta").split("\n")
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
    frase = "Como combinamos por telefone, qualquer coisa me chama."
    pg.fill("#resposta", "\n".join([auto[0] + " " + frase] + auto[1:]))  # desistiu do texto curto e voltou ao da proposta
    pg.click("[data-k=conv-prop-levar]")
    pg.wait_for_selector("[data-k=pt-email]")
    pg.click("[data-k=pt-email]")
    pg.wait_for_selector("[data-k=conv-mao]")
    conferir(frase not in pg.input_value("#resposta"), "a proposta nova não trocou o texto")
    conferir("Sua frase ficou de fora" in pg.inner_text("[data-k=conv-rascunho]"), "a linha de cima não avisa da frase de fora")
    conferir(pg.inner_text("[data-k=conv-mao-texto]") == frase, "não aparece só a frase dela: " + pg.inner_text("[data-k=conv-mao-texto]"))
    conferir("Ver o texto antigo inteiro" in pg.inner_text("[data-k=conv-anterior] summary"), "falta o texto antigo inteiro na dobra")
    for sel in ("[data-k=conv-mao-por]", "[data-k=conv-anterior] summary"):
        conferir(pg.locator(sel).bounding_box()["height"] >= 44, "toque menor que 44 px: " + sel)
    corte = pg.evaluate("() => [...document.querySelectorAll('[data-k=conv-mao], [data-k=conv-anterior]')].some(e => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth)")
    conferir(not corte, "a frase ou o texto guardado sai da tela")
    pg.click("[data-k=conv-mao-por]")
    pg.wait_for_timeout(500)
    v = pg.input_value("#resposta").split("\n")
    conferir(v[2] == frase and "90 unidades" in "\n".join(v), "a frase não voltou logo depois do Oi: " + "|".join(v[:4]))
    conferir(pg.locator("[data-k=conv-mao]").count() == 0, "a frase segue oferecida depois de voltar")
    conferir("Confira e toque em Enviar." in pg.inner_text("[data-k=conv-rascunho]"), "depois de pôr de volta, a linha de cima não volta ao Confira")
    ir("#/inicio")
    ir("#/caixa/%d" % cv)
    pg.wait_for_selector("#resposta")
    conferir(frase in pg.input_value("#resposta"), "a frase posta de volta não ficou guardada")
    # revisor (19/12): mudança no meio de uma linha não vira frase; a dobra diz que o texto foi trocado
    v = pg.input_value("#resposta").replace("\n\n" + frase, "").replace("Tudo bem?", "Tudo bem, querida?")  # só a mudança no meio
    pg.fill("#resposta", v)
    pg.locator("#resposta").blur()
    pg.wait_for_timeout(300)
    pg.evaluate(PROPOSTA, 80)
    pg.evaluate("() => api('POST', '/api/clientes/7/proposta/email', {})")
    ir("#/inicio")
    ir("#/caixa/%d" % cv)
    pg.wait_for_selector("[data-k=conv-anterior]")
    conferir(pg.locator("[data-k=conv-mao]").count() == 0, "mudança no meio da linha virou frase solta")
    pg.click("[data-k=conv-anterior] summary")
    pg.wait_for_timeout(200)
    conferir("A proposta nova trocou o texto. O seu ficou aqui" in pg.inner_text("[data-k=conv-anterior]"), "a dobra não diz que o texto foi trocado")
    conferir("querida" in pg.inner_text("[data-k=conv-anterior-texto]"), "o texto antigo inteiro não ficou na dobra")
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
