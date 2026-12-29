#!/usr/bin/env python3
"""Usuária de teste (25/12): com o cursor ainda no frete, o primeiro toque em Guardar rascunho não guardava. Sair do campo
redesenhava a tela e o botão tocado sumia; só o segundo toque guardava.

Na demonstração, em 390 (toque) e 1280 (clique): abre a proposta da Aurora, digita o frete e, sem sair do campo, toca uma vez em
Guardar rascunho. Confere o aviso de guardado, que o rascunho guardado tem o frete digitado e que o total diz o frete. O mesmo com a
quantidade e o pagamento. Da quantidade, um toque no frete: o que ela digita entra no frete. Tocar no total do pé, ou
arrastar para fora do Guardar, não guarda e refaz a conta logo depois (o total, em menos de 0,4 s). Sem erro.

Uso: python3 testes/navegador_frete_guardar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-proposta]")
    pg.click("[data-k=f-proposta]")
    pg.wait_for_selector("[data-k=pt-total]")
    pg.click("[data-k=pt-frete]")
    pg.keyboard.type("45,90")
    if largo:
        pg.click("[data-k=pt-guardar]")
    else:
        pg.tap("[data-k=pt-guardar]")
    pg.wait_for_timeout(600)
    aviso = pg.inner_text("[data-k=pt-guardado]") if pg.locator("[data-k=pt-guardado]").count() else ""
    if "guardado" not in aviso:
        falhas.append("%s: um toque em Guardar com o cursor no frete não guardou (aviso: %r)" % (nome, aviso))
    guardado = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
    if not guardado.get("rascunho") or guardado["conta"].get("frete_rotulo") != "R$ 45,90":
        falhas.append("%s: o rascunho guardado não tem o frete digitado: %r" % (nome, guardado["conta"].get("frete_rotulo")))
    if pg.inner_text("[data-k=pt-total]") != "R$ 1.470,90":
        falhas.append("%s: o total depois de guardar: %s" % (nome, pg.inner_text("[data-k=pt-total]")))
    # o mesmo com a quantidade e o pagamento: o cursor no campo e um toque só em Guardar
    for campo, valor, confere in (("pt-q:SC-03", "20", lambda g: [i["quantidade"] for i in g["itens"] if i["codigo"] == "SC-03"] == [20]),
                                  ("pt-pagamento", "boleto em 14 dias", lambda g: g["condicoes"]["pagamento"] == "boleto em 14 dias")):
        pg.wait_for_timeout(300)
        pg.fill("[data-k='%s']" % campo, valor)  # fill não tira o cursor do campo
        if largo:
            pg.click("[data-k=pt-guardar]")
        else:
            pg.tap("[data-k=pt-guardar]")
        pg.wait_for_timeout(600)
        if not confere(pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")):
            falhas.append("%s: um toque em Guardar com o cursor em %s não guardou" % (nome, campo))
    # usuária de teste (25/12): da quantidade, um toque no frete; o que ela digita entra no frete e o total refaz as duas
    toque = (lambda sel: pg.click(sel)) if largo else (lambda sel: pg.tap(sel))
    toque("[data-k='pt-q:SC-03']")
    pg.keyboard.press("Control+A")
    pg.keyboard.type("30")
    toque("[data-k=pt-frete]")
    pg.keyboard.press("Control+A")
    pg.keyboard.type("50,00")
    pg.wait_for_timeout(800)
    if pg.input_value("[data-k=pt-frete]") != "50,00":
        falhas.append("%s: da quantidade para o frete, o que ela digitou não entrou no frete (%r)" % (nome, pg.input_value("[data-k=pt-frete]")))
    # sessão de 29/12 (este teste falhava às vezes com '45,9050,00'): ela entrou no frete e marcou tudo (Control+A), e a tela
    # se refez antes de ela digitar; a tela nova punha o cursor no fim e o que ela digitava se juntava ao valor velho
    pg.evaluate("""() => { const f = document.querySelector('[data-k=pt-frete]'); f.focus(); f.select(); ptRefazer(ptRecalcular); }""")
    pg.wait_for_timeout(600)
    marcado = pg.evaluate("""() => { const a = document.activeElement; return a.dataset.k === 'pt-frete' && a.value.length > 0
      && a.selectionStart === 0 && a.selectionEnd === a.value.length; }""")
    if not marcado:
        falhas.append("%s: com o frete todo marcado, a tela refeita tirou a marca (o que ela digitar se junta ao valor velho)" % nome)
    # revisor (25/12, falhou 1 vez no navegador_todos): o que ela digita no campo novo antes de a tela se refazer não se perde.
    # No mesmo instante do toque (antes da tela nova), sai da quantidade, entra no frete e troca o valor
    toque("[data-k='pt-q:SC-03']")
    pg.evaluate("""() => { const q = document.querySelector("[data-k='pt-q:SC-03']"); q.value = '31';
      q.dispatchEvent(new Event('input', {bubbles: true})); const f = document.querySelector('[data-k=pt-frete]');
      q.dispatchEvent(new Event('change', {bubbles: true})); f.focus(); f.select(); f.value = '55,00';
      f.dispatchEvent(new Event('input', {bubbles: true})); }""")
    pg.wait_for_timeout(800)
    if pg.input_value("[data-k=pt-frete]") != "55,00" or pg.input_value("[data-k='pt-q:SC-03']") != "31":
        falhas.append("%s: o que ela digitou antes de a tela se refazer se perdeu (frete %r, quantidade %r)"
                      % (nome, pg.input_value("[data-k=pt-frete]"), pg.input_value("[data-k='pt-q:SC-03']")))
    pg.keyboard.press("Control+A")
    pg.keyboard.type("50,00")
    pg.wait_for_timeout(800)
    total_antes = pg.inner_text("[data-k=pt-total]")
    # revisor (25/12): tocar no total do pé (sem guardar) refaz a conta logo depois
    pg.keyboard.press("Control+A")
    pg.keyboard.type("60,00")
    toque("[data-k=pt-total]")
    # usuária de teste (27/12): o total demorava um segundo; agora vem logo depois do toque
    pg.wait_for_timeout(400)
    if pg.inner_text("[data-k=pt-total]") == total_antes:
        falhas.append("%s: depois de tocar no total do pé, a conta demorou mais de 0,4 s" % nome)
    pg.wait_for_timeout(1100)
    if pg.inner_text("[data-k=pt-total]") == total_antes or pg.locator("[data-k=pt-mudou]").count() != 1:
        falhas.append("%s: depois de tocar no total do pé, a conta não foi refeita (%s)" % (nome, pg.inner_text("[data-k=pt-total]")))
    if largo:  # arrastar para fora do Guardar: não guarda, e a conta é refeita
        pg.click("[data-k=pt-frete]")
        pg.keyboard.press("Control+A")
        pg.keyboard.type("70,00")
        caixa = pg.locator("[data-k=pt-guardar]").bounding_box()
        pg.mouse.move(caixa["x"] + 10, caixa["y"] + 10)
        pg.mouse.down()
        pg.mouse.move(caixa["x"] + 10, caixa["y"] - 200)
        pg.mouse.up()
        pg.wait_for_timeout(1500)
        g = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
        if g["conta"].get("frete_rotulo") == "R$ 70,00":
            falhas.append("%s: arrastar para fora do Guardar guardou" % nome)
        if pg.inner_text("[data-k=pt-frete-valor]") != "R$ 70,00":
            falhas.append("%s: depois de arrastar para fora do Guardar, a conta não foi refeita" % nome)
    falhas += ["%s: erro na página: %s" % (nome, e) for e in erros] + ["%s: requisição para fora: %s" % (nome, u) for u in fora]
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print("  FALHOU:", f)
    print("Guardar com o cursor no frete:", "tudo certo" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
