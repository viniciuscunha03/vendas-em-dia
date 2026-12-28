#!/usr/bin/env python3
"""Proposta: Enter na quantidade e no frete, e erro ao guardar (sobras do revisor de 25/12, idade 3, fechadas em 27/12).

1. Enter na quantidade: o cursor fica no campo e a conta é refeita. Antes, a tela nova voltava ao texto digitado ("007"),
   sem o formato da conta ("7"). Agora fica o formato da conta, com o cursor no fim e o total refeito. O mesmo no frete
   ("45" vira "45,00").
2. Erro ao guardar, no navegador (só havia teste do servidor): com uma quantidade que não serve, um toque em Guardar
   rascunho mostra o erro no pé, à vista, não guarda e o total à vista continua o da última conta boa. A quantidade
   errada fica marcada, com o cursor, à vista e fora do pé (usuária de teste, 27/12: no celular o erro ficava atrás do pé);
   o aviso diz o produto, e corrigir o número tira a marca e o aviso na hora.

Na demonstração, em 1280 (clique) e 390 (toque), proposta da Aurora (cliente 1). Sem erro na página e sem rede para fora.

Uso: python3 testes/navegador_proposta_enter.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

QTD = "[data-k='pt-q:SC-03']"
ONDE = """s => { const e = document.querySelector(s); const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return [Math.round(r.top), Math.round(r.bottom), innerHeight, t ? t.tagName + '.' + t.className : null, document.activeElement.dataset.k || document.activeElement.tagName]; }"""
# inteiro na tela e nada por cima (o pé fixo, por exemplo): o meio e o alto e o baixo do meio, 4 px para dentro, são dele
VISIVEL = """s => { const e = document.querySelector(s); if (!e) return false; const r = e.getBoundingClientRect();
  if (r.top < 0 || r.bottom > innerHeight || r.height === 0) return false;
  return [[r.left + r.width / 2, r.top + r.height / 2], [r.left + r.width / 2, r.top + 4], [r.left + r.width / 2, r.bottom - 4]].every(([x, y]) => {
    const t = document.elementFromPoint(x, y); return !!t && (t === e || e.contains(t)); }); }"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    toque = (lambda sel: pg.click(sel)) if largo else (lambda sel: pg.tap(sel))
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-proposta]")
    toque("[data-k=f-proposta]")
    pg.wait_for_selector("[data-k=pt-total]")
    pg.wait_for_timeout(300)

    # 1. Enter na quantidade e no frete
    for sel, digitado, esperado in ((QTD, "007", "7"), ("[data-k=pt-frete]", "45", "45,00")):
        total_antes = pg.inner_text("[data-k=pt-total]")
        toque(sel)
        pg.keyboard.press("Control+A")
        pg.keyboard.type(digitado)
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(800)
        valor = pg.input_value(sel)
        no_campo = pg.evaluate("s => document.activeElement === document.querySelector(s)", sel)
        cursor = pg.evaluate("s => { const e = document.querySelector(s); return [e.selectionStart, e.value.length]; }", sel)
        if valor != esperado:
            falhas.append("%s: Enter em %s deixou %r, e a conta entende %r" % (nome, sel, valor, esperado))
        if not no_campo or cursor[0] != cursor[1]:
            falhas.append("%s: depois do Enter em %s o cursor saiu do campo ou não ficou no fim (%r)" % (nome, sel, cursor))
        if pg.inner_text("[data-k=pt-total]") == total_antes:
            falhas.append("%s: Enter em %s não refez o total (%s)" % (nome, sel, total_antes))
    # digitar logo depois do Enter continua do fim do texto da conta
    pg.keyboard.type("0")
    if pg.input_value("[data-k=pt-frete]") != "45,000":
        falhas.append("%s: digitar depois do Enter não continuou do fim (%r)" % (nome, pg.input_value("[data-k=pt-frete]")))
    pg.keyboard.press("Control+A")
    pg.keyboard.type("45,00")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)

    # 2. erro ao guardar: quantidade que não serve
    total_bom = pg.inner_text("[data-k=pt-total]")
    antes = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
    toque(QTD)
    pg.keyboard.press("Control+A")
    pg.keyboard.type("2.5")
    toque("[data-k=pt-guardar]")
    pg.wait_for_timeout(1200)
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    if "Quantidade inválida" not in erro:
        falhas.append("%s: Guardar com quantidade 2.5 não mostrou o erro (%r)" % (nome, erro))
    depois = pg.evaluate("() => api('GET', '/api/clientes/1/proposta')")
    if depois.get("rascunho") != antes.get("rascunho") or depois["conta"].get("total_rotulo") != antes["conta"].get("total_rotulo"):
        falhas.append("%s: Guardar com erro mudou o que estava guardado" % nome)
    if pg.inner_text("[data-k=pt-total]") != total_bom:
        falhas.append("%s: com o erro, o total à vista mudou (%s, era %s)" % (nome, pg.inner_text("[data-k=pt-total]"), total_bom))
    if pg.input_value(QTD) != "2.5":
        falhas.append("%s: com o erro, a quantidade digitada sumiu da tela (%r)" % (nome, pg.input_value(QTD)))
    # usuária de teste (27/12): no celular o erro ficava atrás da barra do Total, e no computador a quantidade errada fora da tela
    for sel, rotulo in (("[data-k=pt-erro]", "o erro"), (QTD, "a quantidade errada")):
        v = pg.evaluate(VISIVEL, sel)
        if not v:
            falhas.append("%s: depois do Guardar com erro, %s não está à vista (fora da tela ou coberto): %s" % (nome, rotulo, pg.evaluate(ONDE, sel)))
    if pg.get_attribute(QTD, "aria-invalid") != "true" or not pg.evaluate("s => document.activeElement === document.querySelector(s)", QTD):
        falhas.append("%s: a quantidade errada não ficou marcada nem com o cursor" % nome)
    if pg.locator(".pt-qtd[aria-invalid=true]").count() != 1:
        falhas.append("%s: marcou como errada uma quantidade que está certa" % nome)
    produto = pg.evaluate("s => document.querySelector(s).getAttribute('aria-label').replace('Quantidade de ', '')", QTD)
    if not pg.inner_text("[data-k=pt-erro]").startswith("Quantidade inválida em " + produto + ":"):
        falhas.append("%s: o erro não diz de qual produto é a quantidade (%r)" % (nome, pg.inner_text("[data-k=pt-erro]")))
    # corrigindo o número, a marca e o aviso saem na hora, sem sair do campo
    pg.keyboard.press("Control+A")
    pg.keyboard.type("25")
    pg.wait_for_timeout(200)
    if pg.get_attribute(QTD, "aria-invalid") == "true" or pg.locator("[data-k=pt-erro]").is_visible():
        falhas.append("%s: com a quantidade corrigida, a marca ou o aviso continuam" % nome)
    # 3. erro do frete (sobra do revisor, 27/12): marcado ao guardar; com um valor certo, a marca e o aviso saem enquanto ela digita
    toque("[data-k=pt-frete]")
    pg.keyboard.press("Control+A")
    pg.keyboard.type("abc")
    toque("[data-k=pt-guardar]")
    pg.wait_for_timeout(1200)
    if pg.get_attribute("[data-k=pt-frete]", "aria-invalid") != "true" or not pg.evaluate(VISIVEL, "[data-k=pt-erro]"):
        falhas.append("%s: frete errado ao guardar não ficou marcado ou o aviso não está à vista" % nome)
    if not pg.inner_text("[data-k=pt-erro]").startswith("Frete inválido:"):
        falhas.append("%s: o aviso do frete errado não diz que é o frete (%r)" % (nome, pg.inner_text("[data-k=pt-erro]")))
    pg.keyboard.press("Control+A")
    pg.keyboard.type("12")
    pg.wait_for_timeout(900)
    if pg.get_attribute("[data-k=pt-frete]", "aria-invalid") == "true" or pg.locator("[data-k=pt-erro]").is_visible():
        falhas.append("%s: com o frete corrigido, a marca ou o aviso continuam" % nome)
    if not pg.locator("[data-k=pt-lembrete]").is_visible():
        falhas.append("%s: com o erro corrigido, o lembrete \"Guardar não envia nada\" não voltou ao pé" % nome)
    falhas += ["%s: erro na página: %s" % (nome, e) for e in erros if "400" not in e] + ["%s: requisição para fora: %s" % (nome, u) for u in fora]
    c.close()


def data_impossivel(b, largo, falhas):
    """Usuária de teste (28/12): 31/02 digitado no Vale até vazio sumia ao guardar, sem erro; agora diz qual campo, marca e não guarda."""
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    pg.goto(DEMO + "#/proposta/1")
    pg.wait_for_selector("[data-k=pt-validade]")
    pg.wait_for_timeout(300)
    pg.locator("[data-k=pt-validade]").scroll_into_view_if_needed()
    pg.locator("[data-k=pt-validade]").focus()
    pg.keyboard.type("02312026")
    pg.wait_for_timeout(300)
    gd = pg.locator("[data-k=pt-guardar]").bounding_box()
    pg.mouse.click(gd["x"] + gd["width"] / 2, gd["y"] + gd["height"] / 2)
    pg.wait_for_timeout(500)
    erro = pg.inner_text("[data-k=pt-erro]") if pg.locator("[data-k=pt-erro]").count() else ""
    if erro != "Vale até: data inválida." or pg.get_attribute("[data-k=pt-validade]", "aria-invalid") != "true":
        falhas.append("%s: 31/02 no Vale até não deu erro marcado (%r)" % (nome, erro))
    if pg.evaluate("() => api('GET', '/api/clientes/1/proposta')").get("rascunho"):
        falhas.append("%s: com a data impossível, guardou mesmo assim" % nome)
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (True, False):
            rodar(b, largo, falhas)
            data_impossivel(b, largo, falhas)
        b.close()
    for f in falhas:
        print("FALHA:", f)
    if falhas:
        sys.exit(1)
    print("OK: Enter na quantidade e no frete fica no formato da conta; Guardar com erro mostra o erro e não guarda (1280 e 390)")


if __name__ == "__main__":
    main()
