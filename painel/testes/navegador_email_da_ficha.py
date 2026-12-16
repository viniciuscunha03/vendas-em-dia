#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (descoberta de 16/12, defeitos 3, 4 e 5).

Fechar o e-mail no meio guarda o texto, por cliente; enviado, o texto guardado some; a ficha pergunta se a mensagem resolve
o próximo passo, e um toque dá baixa; Ver no funil abre a aba do cliente.

Uso: python3 testes/navegador_email_da_ficha.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def abrir_email(pg, cid):
    pg.goto(DEMO + "#/clientes/%d" % cid)
    pg.wait_for_selector("[data-k=f-email]")
    pg.wait_for_timeout(500)
    pg.click("[data-k=f-email]")
    pg.wait_for_selector("[data-k=em-corpo]")


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    abrir_email(pg, 30)
    pg.click("[data-k=fechar-folha]")
    pg.wait_for_timeout(200)
    conferir("Texto guardado" not in pg.inner_text("body"), "guardou um e-mail que ela nem começou")
    pg.click("[data-k=f-email]")
    pg.fill("[data-k=em-assunto]", "Proposta das 200 sacolas")
    pg.fill("[data-k=em-corpo]", "Oi, segue a proposta.")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    conferir("Texto guardado" in pg.inner_text("body"), "fechar no meio não diz que guardou o texto")
    pg.click("[data-k=f-email]")
    conferir(pg.input_value("[data-k=em-assunto]") == "Proposta das 200 sacolas" and pg.input_value("[data-k=em-corpo]") == "Oi, segue a proposta.",
             "o texto do e-mail se perdeu ao fechar")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    conferir(pg.locator("[data-k=f-email-meio]").count() == 1, "a ficha não mostra que há e-mail começado")
    conferir(pg.evaluate("Math.max(...[...document.querySelectorAll('.porque-f *')].map(e => e.getBoundingClientRect().right)) <= innerWidth"), "algo da ficha sai da tela")
    pg.screenshot(path="/tmp/email-meio-%s.png" % nome)
    pg.click("[data-k=f-email-meio]")
    conferir("Continue o texto" in pg.inner_text("#folha"), "a folha não diz que é o texto começado")
    pg.click("[data-k=em-enviar]")
    pg.wait_for_selector("[data-k=f-passo-feito]")
    conferir("E-mail enviado" in pg.inner_text("body") and "Texto guardado" not in pg.inner_text("body"), "depois de enviar, o aviso não é o do envio")
    caixa = pg.locator("[data-k=f-passo-feito-sim]").bounding_box()
    conferir(caixa["height"] >= 44, "o botão Resolve tem menos de 44 px")
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "a ficha rola de lado")
    pg.screenshot(path="/tmp/email-ficha-%s.png" % nome)
    pg.click("[data-k=f-passo-feito-sim]")
    pg.wait_for_timeout(500)
    conferir("Próximo passo feito" in pg.inner_text("body"), "o passo não foi dado como feito")
    conferir(not pg.locator("[data-k=f-passo-feito]").count(), "a pergunta continua depois da baixa")
    pg.click("[data-k=f-email]")
    conferir(not pg.locator("[data-k=f-email-meio]").count() and pg.input_value("[data-k=em-assunto]") == "", "o e-mail enviado voltou como rascunho")
    pg.click("[data-k=fechar-folha]")

    # usuária de teste (16/12): o contato registrado por engano sai pela linha do tempo, com um toque
    pg.goto(DEMO + "#/clientes/4")
    pg.wait_for_timeout(500)
    antes = pg.inner_text("[data-k=f-ultimo]")
    pg.evaluate("agir('POST', '/api/clientes/4/registrar', { tipo: 'whatsapp', resultado: 'respondeu' })")
    tirar = pg.locator("[data-k^='f-tirar:']")
    tirar.wait_for()
    conferir(tirar.count() == 1 and tirar.bounding_box()["height"] >= 44, "Tirar, foi engano devia aparecer uma vez, com 44 px")
    conferir(pg.evaluate("e => Math.abs(e.getBoundingClientRect().left - e.closest('.ev-t').querySelector('.l1').getBoundingClientRect().left) < 2", tirar.element_handle()), "Tirar fora da coluna do texto")
    tirar.scroll_into_view_if_needed()
    pg.screenshot(path="/tmp/tirar-%s.png" % nome)
    tirar.evaluate("e => e.click()")
    pg.wait_for_timeout(500)
    conferir(not pg.locator("[data-k^='f-tirar:']").count() and pg.inner_text("[data-k=f-ultimo]") == antes, "tirar o contato não devolveu o último contato")
    conferir("Contato tirado da ficha. O próximo passo de antes voltou" in pg.inner_text("body"), "o aviso não diz que o contato saiu")

    for cid, aba in ((21, "consumidor"), (1, "lojistas")):
        pg.goto(DEMO + "#/clientes/%d" % cid)
        pg.wait_for_timeout(500)
        pg.click("[data-k=f-funil]")
        pg.wait_for_selector("[data-k=funil-%s]" % aba)
        pg.wait_for_timeout(300)
        conferir(pg.get_attribute("[data-k=funil-%s]" % aba, "aria-pressed") == "true", "Ver no funil não abre a aba %s" % aba)
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    print("\n".join(falhas) or "E-mail da ficha: OK")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
