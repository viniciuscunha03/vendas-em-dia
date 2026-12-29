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


def aviso_certo(pg, conferir, quando):
    """O aviso das datas na tela é o que a conta dá para as datas que estão nos campos (não o de uma data de passagem)."""
    tela = pg.inner_text("[data-k=pt-datas]") if pg.locator("[data-k=pt-datas]").count() else ""
    conta = pg.evaluate("() => api('POST', '/api/clientes/' + PT.cid + '/proposta/calcular', ptCorpo()).then(c => c.aviso_datas)")
    conferir(tela == conta, "%s, o aviso das datas diz %r, mas para as datas da tela seria %r" % (quando, tela, conta))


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
    # usuária de teste (29/12): o calendário do aparelho não oferece dia passado nem validade além de 60 dias
    entre = pg.evaluate("() => api('GET', '/api/clientes/1/proposta').then(p => p.datas_entre)")
    conferir(bool(entre.get("validade_max")) and pg.get_attribute("[data-k=pt-validade]", "max") == entre["validade_max"]
             and pg.get_attribute("[data-k=pt-chegada]", "min") == entre["min"], "as datas não dizem ao calendário o intervalo aceito: %r" % entre)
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
    # o campo que recebe a primeira tecla (a tela pode se refazer entre o toque e a tecla, e aí o campo novo é o certo)
    pg.evaluate("() => { window._data = null; document.addEventListener('keydown', e => { window._data = e.target; }, {capture: true, once: true}); }")
    pg.keyboard.type("0")
    pg.evaluate("() => ptRefazer(ptRecalcular)")  # a conta pedida antes chega no meio da digitação, sem depender do relógio
    pg.wait_for_timeout(400)
    pg.keyboard.type("3")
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
    # usuária de teste (29/12): a data que voltou está certa; a frase avisa, o campo não fica marcado de vermelho
    conferir(pg.get_attribute("[data-k=pt-chegada]", "aria-invalid") != "true", "depois do 31/02, a data que voltou (certa) ficou marcada de vermelho")
    validade = pg.evaluate("() => document.querySelector('[data-k=pt-validade]').value")
    conferir(validade == "2027-04-28", "a Vale até ficou %r (esperado 2027-04-28)" % validade)
    conferir("Voltou a 20/02/2027" in erro, "a frase não diz qual data voltou (%r)" % erro)
    aviso_certo(pg, conferir, "depois do 31/02 e da Vale até")
    # revisor (29/12): 31/02 e saída pelo Enter e outro campo, ou pelo Guardar direto: o aviso ficava com a data de passagem
    pg.fill("[data-k=pt-validade]", "2027-01-31")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    for saida in ("enter", "guardar"):
        tocar(pg, "[data-k=pt-chegada]")
        pg.keyboard.type("0231")
        if saida == "enter":
            pg.keyboard.press("Enter")
            pg.focus("[data-k=pt-pagamento]")
        else:
            gd = pg.locator("[data-k=pt-guardar]").bounding_box()
            pg.mouse.click(gd["x"] + gd["width"] / 2, gd["y"] + gd["height"] / 2)
        pg.wait_for_timeout(700)
        chegada = pg.evaluate("() => document.querySelector('[data-k=pt-chegada]').value")
        erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
        conferir(chegada == "2027-02-20", "%s: depois do 31/02, a Chega até ficou %r" % (saida, chegada))
        conferir(erro == "Chega até: data inválida. Voltou a 20/02/2027.", "%s: a frase do erro foi %r" % (saida, erro))
        aviso_certo(pg, conferir, "%s, depois do 31/02" % saida)
    # revisor (29/12): o erro antigo da data voltava no lugar do erro do Guardar; usuária: o erro dos 60 dias marca a Vale até
    pg.fill("[data-k=pt-validade]", "2027-06-30")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    gd = pg.locator("[data-k=pt-guardar]").bounding_box()
    pg.mouse.click(gd["x"] + gd["width"] / 2, gd["y"] + gd["height"] / 2)
    pg.wait_for_timeout(700)
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    conferir(erro.startswith("A validade vai até 60 dias"), "o Guardar com a validade longe mostrou %r" % erro)
    conferir(pg.get_attribute("[data-k=pt-validade]", "aria-invalid") == "true", "o erro dos 60 dias não marcou a Vale até")
    pg.wait_for_timeout(1000)  # depois de um toque no pé, a conta espera 0,8 s (ptRefazer)
    pg.fill("[data-k=pt-frete]", "12")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(700)
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    conferir(not erro.startswith("Chega até"), "depois de mudar o frete, voltou o erro antigo da Chega até (%r)" % erro)
    # usuária de teste (29/12): digitando 31/02 por cima de 10/03, a data passa por 10/02 e 03/02, antes da chegada (20/02), e o
    # aviso mostrava essas datas que ela não escreveu; com a data impossível, o aviso sai
    pg.fill("[data-k=pt-validade]", "2027-03-10")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(1000)
    pg.locator("[data-k=pt-validade]").scroll_into_view_if_needed()
    tocar(pg, "[data-k=pt-validade]")
    pg.keyboard.type("0231")
    pg.wait_for_timeout(1000)
    aviso = pg.inner_text("[data-k=pt-datas]") if pg.locator("[data-k=pt-datas]").count() else ""
    conferir("10/02" not in aviso and "03/02" not in aviso, "enquanto digitava 31/02, o aviso mostrou uma data que ela não escreveu: %r" % aviso)
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(1000)
    # revisor (29/12): com a conta lenta (servidor de verdade), o aviso pedido na pausa chegava depois do 31/02 e voltava a data
    # de passagem. A conta da demonstração passa a demorar 400 ms e ela para depois do "3" o bastante para o aviso ser pedido
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    conferir(erro.startswith("Vale até: data inválida"), "o 31/02 de antes não deixou a frase do erro (%r)" % erro)
    pg.evaluate("""() => { window._api = window.api; window.api = function (m, u, c) { const r = window._api(m, u, c);
      return u.indexOf('/calcular') > 0 ? r.then(x => new Promise(ok => setTimeout(() => ok(x), 400))) : r; }; }""")
    pg.locator("[data-k=pt-validade]").scroll_into_view_if_needed()
    tocar(pg, "[data-k=pt-validade]")
    pg.keyboard.type("023")
    pg.wait_for_timeout(750)
    pg.keyboard.type("1")
    pg.wait_for_timeout(900)
    aviso = pg.inner_text("[data-k=pt-datas]") if pg.locator("[data-k=pt-datas]").count() else ""
    conferir("03/02" not in aviso, "com a conta lenta, o aviso voltou com a data de passagem: %r" % aviso)
    # usuária de teste (29/12): ela escreve uma data que existe e a frase vermelha antiga sai na hora, sem esperar ela sair
    pg.keyboard.type("2027")
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.press("ArrowLeft")
    pg.keyboard.type("15")
    pg.wait_for_timeout(300)
    conferir(pg.locator("[data-k=pt-erro]").count() == 0, "com uma data que existe no campo, a frase vermelha da data impossível continua")
    pg.evaluate("() => { window.api = window._api; }")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(1500)
    # usuária de teste (29/12): com o rascunho guardado, mudar a data com o cursor nela deixava o verde de guardado à vista
    pg.fill("[data-k=pt-validade]", "2027-01-20")
    pg.focus("[data-k=pt-pagamento]")
    pg.wait_for_timeout(600)
    gd = pg.locator("[data-k=pt-guardar]").bounding_box()
    pg.mouse.click(gd["x"] + gd["width"] / 2, gd["y"] + gd["height"] / 2)
    pg.wait_for_timeout(700)
    conferir(pg.locator("[data-k=pt-guardado]").count() == 1, "o rascunho não foi guardado para o teste do verde")
    pg.locator("[data-k=pt-validade]").scroll_into_view_if_needed()
    tocar(pg, "[data-k=pt-validade]")
    pg.keyboard.press("ArrowUp")
    pg.wait_for_timeout(300)
    conferir(pg.locator("[data-k=pt-guardado]").count() == 0, "com a data mudada e o cursor nela, o verde de guardado continua")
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
