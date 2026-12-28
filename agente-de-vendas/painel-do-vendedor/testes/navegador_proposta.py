#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: tarefa 18, etapa 1, segunda parte (montar a proposta na ficha).

1. Da ficha da Aurora, Montar proposta abre com o que ela compra, o preço da tabela com a data e o total certo.
2. O problema aberto aparece no alto: resolver vem antes de vender.
3. Mudar a quantidade, acrescentar e tirar produto e pôr frete refazem a conta; valor estranho mostra o erro, sem quebrar.
4. Produto sem preço trava (diz o que falta); abaixo do pedido mínimo só avisa.
5. Guardar rascunho guarda e volta igual; nada é enviado; Descartar volta ao começo.
6. Nada cortado: valores, nomes e o botão cabem na tela. Quem pediu para não ser chamado não tem o botão.

Uso: python3 testes/navegador_proposta.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

FOTOS = os.environ.get("FOTOS")


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def total():
        return pg.inner_text("[data-k=pt-total]")

    def mudar(k, valor):
        pg.fill("[data-k='%s']" % k, valor)
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(300)

    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-proposta]")
    pg.click("[data-k=f-proposta]")
    pg.wait_for_selector("[data-k=pt-total]")
    conferir(total() == "R$ 1.425,00", "o total inicial da Aurora: " + total())
    conferir("tabela de 01/12/2026" in pg.inner_text("[data-k=pt-origem]"), "a tela não diz a data da tabela")
    conferir(pg.locator("[data-k=pt-problema]").count() == 1, "o problema aberto da Aurora não aparece no alto")
    conferir(pg.locator("[data-k=pt-aviso]").count() == 0 and pg.locator("[data-k=pt-trava]").count() == 0, "a proposta da Aurora já começa com aviso")
    if FOTOS:
        pg.screenshot(path="%s/proposta-%s.png" % (FOTOS, nome))

    mudar("pt-q:SC-03", "1000")
    conferir(pg.locator("[data-k=pt-mudou]").count() == 1, "mudança não guardada não é dita")
    conferir("R$ 4,80 por unidade" in pg.inner_text("main"), "o preço não diz por unidade")
    conferir(total() == "R$ 5.745,00", "mudar a quantidade não refez a conta: " + total())
    conferir("100 por mês" in pg.inner_text("[data-k='pt-giro:SC-03']") and pg.input_value("[data-k='pt-q:SC-03']") == "1000",
             "1.000 caixas não avisou do giro, ou mudou o número")
    pg.select_option("[data-k=pt-produto]", "SC-04")
    pg.click("[data-k=pt-acrescentar]")
    pg.wait_for_timeout(300)
    # usuária de teste (24/12): o cursor vai para a quantidade do produto novo, com o 1 marcado para digitar por cima
    conferir(pg.evaluate("() => { const a = document.activeElement; return a.dataset.k === 'pt-q:SC-04' && a.selectionStart === 0 && a.selectionEnd === a.value.length; }"),
             "depois de Acrescentar, o cursor não está na quantidade do produto novo")
    mudar("pt-frete", "abc")
    conferir(pg.locator("[data-k=pt-erro]").count() == 1 and total() == "R$ 5.745,35", "frete estranho não mostrou o erro ou mudou o total")
    mudar("pt-frete", "80,00")
    conferir(pg.locator("[data-k=pt-erro]").count() == 0 and total() == "R$ 5.825,35", "o frete não entrou no total: " + total())
    # usuária de teste (24/12): o total muda enquanto ela digita o frete, sem sair do campo e sem fechar o teclado
    pg.click("[data-k=pt-frete]")
    pg.keyboard.press("End")
    for _ in range(5):
        pg.keyboard.press("Backspace")
    pg.keyboard.type("95,00")
    pg.wait_for_timeout(800)
    conferir(total() == "R$ 5.840,35", "o total não mudou enquanto digitava o frete: " + total())
    conferir(pg.inner_text("[data-k=pt-frete-valor]") == "R$ 95,00", "a linha do frete não mudou enquanto digitava")
    conferir(pg.evaluate("() => document.activeElement && document.activeElement.dataset.k") == "pt-frete",
             "o campo do frete perdeu o foco enquanto digitava")
    pg.keyboard.press("Backspace")
    pg.keyboard.type(",")  # "95,0," incompleto: sem erro na hora, o total fica no último que valeu
    pg.wait_for_timeout(800)
    conferir(pg.locator("[data-k=pt-erro]").count() == 0 and total() == "R$ 5.840,35", "valor incompleto mostrou erro ou mudou o total")
    mudar("pt-frete", "80,00")

    # cortes no celular e no computador
    cortes = pg.evaluate("() => [...document.querySelectorAll('.pt-item b, .pt-item .m, .pt-valor, .pt-soma dd, [data-k=pt-guardar]')]"
                         ".filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)")
    conferir(not cortes, "cortado na proposta: %s" % cortes)
    caixa = pg.locator("[data-k=pt-total]").bounding_box()
    conferir(caixa and caixa["y"] + caixa["height"] <= pg.viewport_size["height"], "o total não está à vista sem rolar")
    alvos = pg.evaluate("() => [...document.querySelectorAll('.pt-item input, .pt-item button, [data-k=pt-guardar], [data-k=pt-acrescentar]')]"
                        ".filter(e => e.getBoundingClientRect().height < 44).map(e => e.dataset.k)")
    conferir(not alvos, "toque menor que 44 px: %s" % alvos)

    # parte 3: com as condições guardadas, a tela mostra o texto que o cliente vai ler
    conferir(pg.locator("[data-k=pt-texto]").count() == 0, "o texto aparece antes de guardar")
    pg.fill("[data-k=pt-chegada]", "2026-12-15")
    pg.fill("[data-k=pt-pagamento]", "Boleto em 28 dias")
    pg.keyboard.press("Tab")
    pg.fill("[data-k=pt-validade]", "2026-12-14")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(300)
    # guardar e voltar: igual; recomeçar a tela lê do rascunho
    pg.click("[data-k=pt-guardar]")
    pg.wait_for_timeout(300)
    conferir(pg.locator("[data-k=pt-guardado]").count() == 1 and "Nada foi enviado" in pg.inner_text("[data-k=pt-guardado]"),
             "o aviso de guardar, no pé, não diz que nada foi enviado")
    # usuária de teste (idade 3): no celular o aviso flutuante cobria o campo de data; ele fica no pé, sem aviso por cima
    conferir(pg.locator("#torrada").is_hidden(), "depois de guardar, o aviso flutuante aparece por cima dos campos")
    # revisor (28/12): o leitor de tela ouve o guardado, num lugar que já existia antes de guardar
    conferir("Nada foi enviado" in pg.inner_text("#anuncio"), "o leitor de tela não ouve que o rascunho foi guardado")
    pg.wait_for_timeout(6300)
    conferir(pg.locator("[data-k=pt-guardado]").count() == 0 and pg.locator("[data-k=pt-lembrete]").count() == 1,
             "6 segundos depois de guardar, o pé não voltou ao lembrete")
    conferir(pg.locator("[data-k=pt-mudou]").count() == 0, "depois de guardar, ainda diz que não guardou")
    texto = pg.inner_text("[data-k=pt-texto]") if pg.locator("[data-k=pt-texto]").count() else ""
    conferir(texto.startswith("Oi, Marta! Tudo bem?") and "Total: R$ 5.825,35" in texto and "Proposta válida até 14/12/2026." in texto, "o texto da proposta: %r" % texto[:200])
    corte = pg.evaluate("() => { var e = document.querySelector('[data-k=pt-texto]'); return e ? e.scrollWidth > e.clientWidth + 1 : false; }")
    conferir(not corte, "o texto da proposta sai da caixa")
    # levar para o e-mail: abre a conversa da Marta na Caixa com o texto, para ela conferir e enviar; nada saiu
    pg.click("[data-k=pt-email]")
    pg.wait_for_selector("[data-k=resposta]")
    conferir(pg.input_value("[data-k=resposta]") == texto, "a Caixa não abriu com o texto da proposta")
    pg.wait_for_timeout(300)
    conferir(pg.inner_text("[data-k=conv-rascunho]").startswith("Rascunho da proposta"), "a Caixa chama a proposta de pós-reunião")
    conferir("Proposta Serra Clara" in pg.inner_text("main"), "a conversa não tem o assunto da proposta")
    env = pg.locator("[data-k=enviar]").bounding_box()
    conferir(env and env["y"] + env["height"] <= pg.viewport_size["height"] and pg.locator("#torrada").is_hidden(), "o Enviar não está à vista ou há aviso por cima")
    conferir(pg.evaluate("async () => (await api('GET', '/api/clientes/1')).nome") == "Empório Aurora", "abriu a conversa de outro cliente")
    # revisor (18/12): mudou e levou de novo, a Caixa fica com o texto novo, na mesma conversa
    pg.evaluate("() => { location.hash = '#/proposta/1'; }")
    pg.wait_for_selector("[data-k=pt-total]")
    mudar("pt-frete", "70,00")
    pg.click("[data-k=pt-guardar]")
    pg.wait_for_selector("[data-k=pt-email]")
    pg.click("[data-k=pt-email]")
    pg.wait_for_selector("[data-k=resposta]")
    pg.wait_for_timeout(300)
    conferir("Frete: R$ 70,00" in pg.input_value("[data-k=resposta]"), "levar de novo não trocou o texto na Caixa")
    pg.evaluate("() => { location.hash = '#/proposta/1'; }")
    pg.wait_for_selector("[data-k=pt-total]")
    pg.evaluate("() => { PT.cid = null; location.hash = '#/clientes/1'; }")
    pg.wait_for_selector("[data-k=f-proposta]")
    conferir(pg.inner_text("[data-k=f-proposta]").startswith("Continuar a proposta de "), "a ficha não diz que há rascunho")
    pg.click("[data-k=f-proposta]")
    pg.wait_for_selector("[data-k=pt-total]")
    conferir(total() == "R$ 5.815,35" and "Rascunho guardado" in pg.inner_text("[data-k=pt-origem]"), "o rascunho não voltou igual: " + total())

    # pouco: abaixo do mínimo só avisa; tirar tudo trava
    for cod in ("SC-02", "SC-03", "SC-09"):
        pg.click("[data-k='pt-tirar:%s']" % cod)
        pg.wait_for_timeout(250)
    conferir("Abaixo do pedido mínimo" in pg.inner_text("[data-k=pt-aviso]") and pg.locator("[data-k=pt-trava]").count() == 0, "abaixo do mínimo não avisou só")
    pg.click("[data-k='pt-tirar:SC-04']")
    pg.wait_for_timeout(250)
    conferir("nenhum item" in pg.inner_text("[data-k=pt-trava]"), "sem itens, a proposta não diz que trava")
    conferir(pg.inner_text("main").lower().count("nenhum item") == 1, "sem itens, a tela diz \"nenhum item\" mais de uma vez")
    pg.click("[data-k=pt-descartar]")
    pg.wait_for_timeout(300)
    conferir(total() == "R$ 1.425,00", "descartar não voltou ao começo: " + total())

    # produto sem preço na tabela trava e diz qual
    pg.evaluate("() => { PT.itens.push({codigo: 'SC-99', produto: 'Caixa redonda', quantidade: '3'}); return ptRecalcular(); }")
    pg.wait_for_selector("[data-k=pt-trava]")
    conferir("Caixa redonda não tem preço na tabela" in pg.inner_text("[data-k=pt-trava]"), "item sem preço não travou")
    conferir(pg.inner_text("[data-k=pt-total-rot]") == "Total, falta preço de 1 item", "o total do pé parece completo com item sem preço")

    # etapa 2: ela envia na Caixa; a ficha diz que a proposta saiu e o Funil mostra o valor
    cv = pg.evaluate("""async () => { await api('POST', '/api/clientes/1/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: 1000}], frete: '60,00',
        chegada: '2026-12-15', pagamento: 'Boleto em 28 dias', validade: '2026-12-14'}); return (await api('POST', '/api/clientes/1/proposta/email', {})).conversa_id; }""")
    pg.evaluate("i => { location.hash = '#/caixa/' + i; }", cv)
    pg.wait_for_selector("[data-k=enviar]")
    pg.click("[data-k=enviar]")
    pg.wait_for_timeout(600)
    conferir(pg.locator("[data-k=conv-passo-sim]").count() == 0 and "cumpre o próximo passo" not in pg.inner_text("main").lower(), "depois de mandar a proposta, pergunta se resolveu o atraso")
    pg.evaluate("() => { location.hash = '#/clientes/1'; }")
    pg.wait_for_selector("[data-k=f-proposta-enviada]")
    conferir(pg.inner_text("[data-k=f-proposta-enviada]") == "Proposta de R$ 4.860,00 enviada em 07/12." and pg.inner_text("[data-k=f-proposta]") == "Montar outra proposta",
             "a ficha não diz que a proposta saiu: %s" % pg.inner_text("[data-k=f-proposta]"))
    conferir("4.860" in pg.inner_text("main"), "o valor da proposta não aparece na ficha")
    # quem pediu para não ser chamado não tem o botão
    nao = pg.evaluate("async () => (await api('GET', '/api/clientes')).clientes.filter(x => x.nao_chamar).map(x => x.id)")
    if nao:
        pg.evaluate("i => { location.hash = '#/clientes/' + i; }", nao[0])
        pg.wait_for_selector("[data-k=f-registrar]")
        conferir(pg.locator("[data-k=f-proposta]").count() == 0, "quem pediu para não ser chamado tem Montar proposta")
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
    print("Proposta: tudo certo")


if __name__ == "__main__":
    main()
