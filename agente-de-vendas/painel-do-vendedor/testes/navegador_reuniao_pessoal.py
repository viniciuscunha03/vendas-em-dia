#!/usr/bin/env python3
"""Teste no Chromium (tarefa 19, etapa 6; usuária de teste, 23/12), na demonstração, em 390 e 1280 px.

Na revisão da conversa da Aurora: combinado editado com parte pessoal é recusado com o número dele, sem repetir o texto; ao
corrigir, o aviso sai; o resumo com uma frase pessoal grava sem ela, e a tela Reunião registrada diz que uma parte pessoal saiu.

Uso: python3 testes/navegador_reuniao_pessoal.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280 px" if largo else "390 px"
    c = contexto(b, largo)
    pg = c.new_page()
    pg.set_viewport_size({"width": 1280, "height": 800} if largo else {"width": 390, "height": 844})
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/reunioes")
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 0")
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    pg.click("[data-k='reu:1']")
    pg.click("[data-k=tx-adicionar]")
    pg.click("[data-k=tx-de-pasta]")
    pg.get_by_text("aurora-2026-12-07.vtt").click()
    pg.click("label.consente")
    pg.click("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    # usuária de teste (23/12): fechado, o campo não parecia editável; agora diz Editar, e aberto a palavra some
    if pg.inner_text("[data-k=ver-resumo] .rev-editar") != "Editar" or not pg.locator("[data-k=ver-resumo] .rev-editar").is_visible():
        falhas.append("%s: o campo fechado não diz Editar" % nome)
    pg.click("[data-k=ver-combinados]")
    original = pg.input_value("[data-k=comb-t-1]")
    pg.fill("[data-k=comb-t-0]", "")  # revisor (23/12): com uma linha em branco antes, a recusa diz "combinado 1" e marca a linha certa
    pg.fill("[data-k=comb-t-1]", "Ligar depois da cirurgia dela")
    # usuária de teste (24/12): "nada avisa antes de gravar"; o aviso aparece junto do campo enquanto ela digita
    aviso_comb = pg.locator("fieldset.comb-ed[data-i='1'] .aviso-pessoal")
    try:
        aviso_comb.wait_for(state="visible", timeout=3000)
        if not aviso_comb.inner_text().startswith("Este texto tem uma parte pessoal. Tire antes de gravar"):
            falhas.append("%s: aviso do combinado antes de gravar: %r" % (nome, aviso_comb.inner_text()))
    except Exception:
        falhas.append("%s: nada avisa da parte pessoal no combinado antes de gravar" % nome)
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_timeout(500)
    aviso = pg.inner_text(".pos-main .erro-campo")
    if not aviso.startswith("Tire a parte pessoal do combinado 1:") or "cirurgia" in aviso:
        falhas.append("%s: recusa do combinado: %r" % (nome, aviso))
    # revisor (25/12): com a recusa, o aviso junto do campo não repete a mesma coisa
    if pg.locator(".pos-main .aviso-pessoal:visible").count():
        falhas.append("%s: depois da recusa, o aviso do campo repete a recusa" % nome)
    # revisor (25/12): ao digitar de novo, a recusa sai e o aviso volta
    pg.fill("[data-k=comb-t-1]", "Ligar depois da cirurgia dela, sem pressa")
    pg.wait_for_timeout(800)
    if pg.inner_text(".pos-main .erro-campo").strip() or not pg.locator("fieldset.comb-ed[data-i='1'] .aviso-pessoal").is_visible():
        falhas.append("%s: ao digitar de novo, a recusa não saiu ou o aviso não voltou" % nome)
    # revisor (25/12): digitou e confirmou na hora, antes do aviso chegar: um recado só, também depois da espera
    pg.fill("[data-k=comb-t-1]", "Ligar depois da cirurgia")
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_timeout(900)
    if not pg.inner_text(".pos-main .erro-campo").startswith("Tire a parte pessoal") or pg.locator(".pos-main .aviso-pessoal:visible").count():
        falhas.append("%s: confirmando na hora, recusa e aviso ficaram juntos" % nome)
    # revisor (25/12): outro erro no lugar da recusa (aqui, o painel sem responder uma vez) solta os avisos de novo
    pg.evaluate("""() => { const t = window.BackendDemo.tratar; window.BackendDemo.tratar = function () {
        window.BackendDemo.tratar = t; return Promise.reject(new ErroApi("O painel não respondeu.", 0)); }; }""")
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_timeout(600)
    if pg.evaluate("PESSOAL_RECUSA_NA_TELA") or not pg.locator("fieldset.comb-ed[data-i='1'] .aviso-pessoal").is_visible():
        falhas.append("%s: depois de outro erro, o aviso do combinado não voltou" % nome)
    pg.click("[data-k=pos-tudo]")  # a recusa de volta, para as conferências seguintes
    pg.wait_for_timeout(500)
    # usuária de teste (23/12): a linha recusada fica marcada e com o foco, mesmo com uma linha em branco antes (revisor)
    if pg.get_attribute("[data-k=comb-t-1]", "aria-invalid") != "true" or not pg.evaluate("document.activeElement.id === 'comb-t-1'"):
        falhas.append("%s: o combinado recusado não ficou marcado com o foco" % nome)
    pg.fill("[data-k=comb-t-1]", original)
    pg.wait_for_timeout(700)
    if pg.locator("fieldset.comb-ed[data-i='1'] .aviso-pessoal").is_visible():
        falhas.append("%s: o aviso da parte pessoal do combinado ficou depois de corrigir" % nome)
    if pg.inner_text(".pos-main .erro-campo").strip():
        falhas.append("%s: o aviso da parte pessoal ficou depois de corrigir" % nome)
    pg.click("[data-k=ver-resumo]")
    if pg.locator("[data-k=ver-resumo] .rev-editar").is_visible():
        falhas.append("%s: o campo aberto ainda diz Editar" % nome)
    t = pg.locator("[data-k=pos-resumo]")
    aviso_resumo = pg.locator("#edita-resumo .aviso-pessoal")
    if aviso_resumo.is_visible():
        falhas.append("%s: o resumo sem parte pessoal já mostra o aviso" % nome)
    t.fill(t.input_value() + " Ela contou que está fazendo quimioterapia.")
    try:
        aviso_resumo.wait_for(state="visible", timeout=3000)
        if aviso_resumo.inner_text() != "Este campo tem uma parte pessoal. Ela sai ao gravar: o painel não guarda dado sensível.":
            falhas.append("%s: aviso do resumo antes de gravar: %r" % (nome, aviso_resumo.inner_text()))
        if pg.evaluate("getComputedStyle(document.querySelector('#edita-resumo .aviso-pessoal')).fontSize") != "16px":
            falhas.append("%s: o aviso do resumo está miúdo" % nome)
        # usuária de teste (25/12): no celular o aviso ficava atrás do pé fixo do Confirmar tudo
        pg.wait_for_timeout(300)
        cobre = pg.evaluate("""() => { const a = document.querySelector('#edita-resumo .aviso-pessoal').getBoundingClientRect();
            const pes = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e); return (s.position === 'fixed' || s.position === 'sticky')
              && e.offsetHeight && e.getBoundingClientRect().top > innerHeight / 2; });
            return a.bottom > innerHeight || pes.some(e => e.getBoundingClientRect().top < a.bottom); }""")
        if cobre:
            falhas.append("%s: o aviso do resumo fica atrás do pé ou fora da tela" % nome)
    except Exception:
        falhas.append("%s: nada avisa da parte pessoal no resumo antes de gravar" % nome)
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_selector("[data-k=pos-pessoal]", timeout=5000)
    txt = pg.inner_text("[data-k=pos-pessoal]")
    # usuária de teste (23/12): a frase diz o campo e não fica miúda (letra do corpo, 16 px)
    if "Uma parte pessoal saiu de \u201cResumo\u201d" not in txt:
        falhas.append("%s: a tela Reunião registrada não diz de qual campo a parte pessoal saiu: %r" % (nome, txt))
    tam = pg.evaluate("getComputedStyle(document.querySelector('[data-k=pos-pessoal]')).fontSize")
    if tam != "16px":
        falhas.append("%s: a frase da parte pessoal está miúda: %s" % (nome, tam))
    if "quimioterapia" in pg.evaluate("async () => JSON.stringify(await api('GET', '/api/clientes/1'))"):
        falhas.append("%s: a frase pessoal foi para a ficha" % nome)
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, [x for x in erros if "400" not in x] or "só a recusa esperada"))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: reunião com parte pessoal: combinado recusado pelo número, aviso some ao corrigir, resumo grava sem a frase e a tela diz, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
