#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 e 390 px: sobra do revisor (28/12, sessão das 04h).

Na proposta, mudar pelo teclado uma data já preenchida (Chega até, Vale até) redesenhava a tela a cada parte da data, e o
cursor saía do campo: para mudar dia e mês, ela tinha que voltar ao campo a cada número. Agora, enquanto o cursor está na data,
a tela não é redesenhada (o aviso das datas muda no lugar); ao sair do campo, a tela se refaz com a data nova.

Uso: python3 testes/navegador_data_pelo_teclado.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def tocar(pg, seletor):
    """Toca como o mouse na primeira parte da data (o mês, no navegador de teste em mm/dd/aaaa), sem rolar a página."""
    caixa = pg.locator(seletor).bounding_box()
    pg.mouse.click(caixa["x"] + 12, caixa["y"] + caixa["height"] / 2)


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    pg.goto(DEMO + "#/proposta/1")
    pg.wait_for_selector("[data-k=pt-validade]")
    pg.wait_for_timeout(300)
    pg.fill("[data-k=pt-validade]", "2026-12-14")
    pg.focus("[data-k=pt-pagamento]")  # o Tab dentro da data só passa de uma parte para a outra
    pg.wait_for_timeout(500)
    campo = pg.locator("[data-k=pt-validade]")
    campo.scroll_into_view_if_needed()
    campo.focus()
    pg.evaluate("() => { window._data = document.querySelector('[data-k=pt-validade]'); }")
    valores = []
    for _ in range(2):
        pg.keyboard.press("ArrowUp")
        pg.wait_for_timeout(500)
        ficou = pg.evaluate("() => !!window._data && window._data.isConnected && document.activeElement === window._data")
        conferir(ficou, "mudar a data pelo teclado redesenhou a tela e tirou o cursor do campo")
        valores.append(pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value"))
    conferir(len(set(valores + ["2026-12-14"])) == 3, "as duas setas não mudaram a data duas vezes: %s" % valores)
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    depois = pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value")
    conferir(depois == valores[-1], "ao sair do campo a data voltou para %s (era %s)" % (depois, valores[-1]))
    conferir(pg.locator("[data-k=pt-texto-guardar]").count() == 1, "depois de mudar a data, a tela não pede para guardar o rascunho")
    # usuária de teste (28/12, 10h): no meio da digitação a data passa por um dia que não existe e o cursor saía do campo
    pg.fill("[data-k=pt-validade]", "2027-01-31")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(500)
    pg.locator("[data-k=pt-validade]").focus()
    pg.evaluate("() => { window._data = document.querySelector('[data-k=pt-validade]'); }")
    pg.keyboard.type("02")  # o mês primeiro (navegador de teste em mm/dd/aaaa): 31/02 por um instante
    pg.wait_for_timeout(500)
    ficou = pg.evaluate("() => !!window._data && window._data.isConnected && document.activeElement === window._data")
    conferir(ficou, "uma data que não existe no meio da digitação tirou o cursor do campo")
    pg.keyboard.type("28")
    pg.wait_for_timeout(500)
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    depois2 = pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value")
    conferir(depois2 == "2027-02-28", "depois de acertar o dia, a data ficou %r" % depois2)
    # usuária de teste (28/12, 10h): mudou a Chega até e tocou direto na Vale até para digitar o mês; a tela se refazia (pela
    # saída da primeira data) já com o cursor na segunda, e o campo era trocado no meio da digitação
    pg.fill("[data-k=pt-chegada]", "2027-01-20")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    pg.locator("[data-k=pt-validade]").scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    tocar(pg, "[data-k=pt-chegada]")
    pg.keyboard.press("ArrowUp")
    tocar(pg, "[data-k=pt-validade]")
    pg.evaluate("() => { window._data = document.querySelector('[data-k=pt-validade]'); }")
    pg.keyboard.type("03")
    pg.wait_for_timeout(600)
    ficou = pg.evaluate("() => !!window._data && window._data.isConnected && document.activeElement === window._data")
    conferir(ficou, "ao passar de uma data para a outra, o campo novo foi trocado no meio da digitação")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    chegada = pg.evaluate("() => document.querySelector('[data-k=pt-chegada]').value")
    validade = pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value")
    conferir(chegada == "2027-02-20", "a Chega até ficou %r depois da seta (esperado 2027-02-20)" % chegada)
    conferir(validade == "2027-03-28", "a Vale até ficou %r depois de digitar o mês 03 (esperado 2027-03-28)" % validade)
    # revisor (29/12): 31/02 na Chega até e direto para a Vale até; o erro se perdia e ficava a data de passagem (03/02)
    tocar(pg, "[data-k=pt-chegada]")
    pg.keyboard.type("0231")
    tocar(pg, "[data-k=pt-validade]")
    pg.keyboard.type("04")
    pg.wait_for_timeout(300)
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(700)
    chegada = pg.evaluate("() => document.querySelector('[data-k=pt-chegada]').value")
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    conferir(chegada == "2027-02-20", "depois do 31/02, a Chega até ficou %r (esperado voltar a 2027-02-20)" % chegada)
    conferir(erro.startswith("Chega até: data inválida"), "depois do 31/02, o erro da Chega até não apareceu (%r)" % erro)
    conferir(pg.get_attribute("[data-k=pt-chegada]", "aria-invalid") == "true", "depois do 31/02, a Chega até não ficou marcada")
    validade = pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value")
    conferir(validade == "2027-04-28", "a Vale até ficou %r (esperado 2027-04-28)" % validade)
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (True, False):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Data da proposta pelo teclado: tudo certo")


if __name__ == "__main__":
    main()
