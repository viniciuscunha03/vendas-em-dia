#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: tarefa 18, etapa 6 (aceita ou recusada).

1. Em Propostas, tocar numa proposta enviada abre Aceitou, Recusou e Ver a ficha.
2. Recusou: o motivo em um toque; a proposta sai da lista e a ficha diz "recusada em DD/MM (motivo)".
3. Aceitou: o valor final (em branco, vale o da proposta); a ficha diz "aceita em DD/MM por R$ X".
4. Na lista do dia, a cobrança da proposta também tem Aceitou e Recusou, e resolver conta como feito.
5. Toques de 44 px, nenhum erro no console.

Uso: python3 testes/navegador_proposta_resultado.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

MANDAR = """async () => { await api('POST', '/api/clientes/12/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: 1000}], frete: '60,00',
    chegada: '2026-12-15', pagamento: 'Boleto em 28 dias', validade: '2026-12-30'});
    const cv = (await api('POST', '/api/clientes/12/proposta/email', {})).conversa_id;
    await api('POST', '/api/caixa/' + cv + '/enviar', {corpo: 'Segue a proposta.'}); }"""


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

    def pequenos(sel):
        return pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().height < 44 && e.offsetParent).map(e => e.dataset.k || e.textContent)", sel)

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    # 1 e 2: o Bistrô respondeu; recusou pelo preço
    ir("#/propostas")
    pg.click("[data-k=pr-respondeu] a >> nth=0")
    pg.wait_for_selector("[data-k=pr-recusou]")
    conferir(pg.locator("[data-k=pr-aceitou]").count() == 1 and pg.locator("[data-k=pr-ficha]").count() == 1, "a proposta não abre Aceitou e Ver a ficha")
    pg.click("[data-k=pr-recusou]")
    pg.wait_for_selector("[data-k='rc:Preço']")
    conferir(not pequenos("dialog .opcao"), "motivo com toque pequeno: %s" % pequenos("dialog .opcao"))
    pg.click("[data-k='rc:Preço']")
    pg.wait_for_timeout(600)
    resto = pg.inner_text("main")
    conferir("Bistrô do Vale" not in resto, "o Bistrô segue em Propostas depois de recusar")
    conferir("recusada" in pg.inner_text("#torrada").lower(), "o aviso não diz que foi recusada")
    # o Bistrô recebeu a proposta antes do painel: a ficha mostra o registro na linha do tempo
    ir("#/clientes/3")
    pg.wait_for_selector("[data-k=f-registrar]")
    conferir("Proposta recusada: preço" in pg.inner_text("main"), "a ficha não registra a recusa com o motivo")
    # 3: a Camila aceitou com valor final
    ir("#/propostas")
    pg.click("[data-k=pr-respondeu] a >> nth=0")
    pg.click("[data-k=pr-aceitou]")
    pg.wait_for_selector("[data-k=ac-valor]")
    conferir("R$ 380,00" in pg.inner_text("dialog"), "a folha não diz o valor da proposta")
    pg.fill("[data-k=ac-valor]", "350,00")
    pg.click("[data-k=ac-ok]")
    pg.wait_for_timeout(600)
    conferir("Camila" not in pg.inner_text("main"), "a Camila segue em Propostas depois de aceitar")
    ir("#/clientes/21")
    pg.wait_for_selector("[data-k=f-registrar]")
    conferir("Proposta aceita: R$ 350,00" in pg.inner_text("main"), "a ficha não registra a venda com o valor final")
    # 4: na lista do dia, 7 dias depois, a cobrança tem Recusou e conta como feita
    pg.evaluate(MANDAR)
    pg.evaluate("() => api('POST', '/api/relogio', {dias: 7})")
    ir("#/hoje")
    pg.wait_for_selector("[data-k='bloco:b-propostas']")
    if not pg.locator("#itens-b-propostas li").first.is_visible():
        pg.click("[data-k='bloco:b-propostas']")
    linha = pg.locator("[data-k='marca:c-12']")
    if linha.count():
        linha.scroll_into_view_if_needed()
        linha.click()
        pg.wait_for_selector("[data-k=pr-aceitou]")
        pg.click("[data-k=pr-aceitou]")
        pg.wait_for_selector("[data-k=ac-valor]")
        pg.wait_for_timeout(300)
        conferir("R$ 4.860,00" in pg.inner_text("dialog"), "pela lista do dia, a folha do aceite não mostra o valor da proposta: " + pg.inner_text("dialog")[:120])
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        linha.click()
        pg.wait_for_selector("[data-k=pr-recusou]")
        pg.click("[data-k=pr-recusou]")
        pg.click("[data-k='rc:Comprou de outro']")
        pg.wait_for_timeout(600)
        estado = pg.evaluate("async () => (await api('GET', '/api/hoje')).blocos.flatMap(b => b.itens).filter(i => i.id === 'c-12').map(i => i.estado)")
        conferir(estado == ["feito"], "recusar pela lista do dia não conta como feito: %s" % estado)
        ir("#/clientes/12")
        pg.wait_for_selector("[data-k=f-proposta-enviada]")
        conferir("recusada em 14/12 (comprou de outro)" in pg.inner_text("[data-k=f-proposta-enviada]"), "a ficha não diz o motivo: " + pg.inner_text("[data-k=f-proposta-enviada]"))
    else:
        conferir(False, "não achei a linha da cobrança da proposta em Tarefas")
    # etapa 7 (usuária de teste, 19/12): a mensagem pronta da Aurora fala do problema e a nota de base aparece inteira
    ir("#/clientes/1")
    pg.wait_for_selector("[data-k=f-whats]")
    pg.click("[data-k=f-whats]")
    pg.wait_for_selector("[data-k=wa-origem]")
    pg.wait_for_timeout(300)
    conferir("Desculpa pelo problema" in pg.input_value("#wa-texto"), "a mensagem da Aurora não fala do problema")
    corte = pg.evaluate("() => { var e = document.querySelector('[data-k=wa-origem] span'); return e.scrollWidth > e.clientWidth + 1; }")
    conferir(not corte and "pedido incompleto" in pg.inner_text("[data-k=wa-origem]"), "a base da mensagem fica cortada")
    pg.keyboard.press("Escape")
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
    print("Proposta aceita ou recusada: tudo certo")


if __name__ == "__main__":
    main()
