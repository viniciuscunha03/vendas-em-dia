#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 320, 390 e 1280 px (sobras de 15 e 16/12).

1. Registrar um contato por engano e tirar com um toque, na linha do tempo; o retorno volta. O próximo passo que ela já mudou fica.
2. Em tela baixa (320 x 568), a frase que explica o resultado fica à vista, não atrás do Salvar.
3. Com dois combinados abertos, Antes de ligar mostra o último; com um só, não repete o que Combinados já diz.

Uso: python3 testes/navegador_tirar_contato.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_passo_da_reuniao import CAPTURAS, a_vista, pedir  # noqa: E402


def abrir(pg, cid):
    pg.goto(DEMO + "#/clientes/%d" % cid)
    pg.wait_for_selector("[data-k=f-registrar]")
    pg.wait_for_timeout(400)


def rodar(b, largo, falhas, tamanho=None):
    nome = "%dx%d" % tamanho if tamanho else "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    if tamanho:
        pg.set_viewport_size({"width": tamanho[0], "height": tamanho[1]})
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def foto(qual):
        if CAPTURAS:
            pg.screenshot(path=os.path.join(CAPTURAS, "%s-%s.png" % (qual, nome)))

    def largura_do_texto(quando):
        """Revisor (17/12): o Tirar caía na coluna do ícone e espremia o texto do contato em uma palavra por linha."""
        li, tx = pg.evaluate("() => { var l = document.querySelector('.ev-t:has([data-k^=f-tirar])'); return [l.offsetWidth, l.querySelector('.l1').offsetWidth]; }")
        conferir(tx > li * .7, "%s, o texto do contato fica espremido: %d de %d" % (quando, tx, li))

    abrir(pg, 4)
    pg.click("[data-k=f-registrar]")
    for res, frase in (("respondeu", "fica feito"), ("sem_resposta", "continua esperando"), ("anotar", "Fica só a anotação")):
        # volta ao alto da folha e muda sem rolar, como o dedo dela na opção que está à vista
        pg.evaluate("r => { FOLHA.scrollTop = 0; document.querySelector('[data-k=reg-res-' + r + ']').click(); }", res)
        pg.wait_for_timeout(400)
        cx, sv = pg.locator("[data-k=reg-venceu]").bounding_box(), pg.locator("[data-k=reg-salvar]").bounding_box()
        conferir(cx["y"] + cx["height"] <= sv["y"], "a frase do resultado %s fica atrás do Salvar" % res)
        conferir(frase in pg.inner_text("[data-k=reg-venceu]") and a_vista(pg, "[data-k=reg-venceu]"), "a frase do resultado %s não está à vista" % res)
    foto("registrar")
    pg.locator("label:has([data-k=reg-res-respondeu])").click()
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("[data-k=f-tirar]")
    conferir(pg.locator("[data-k=f-tirar]").count() == 1, "mais de um Tirar na ficha")
    pg.locator("[data-k=f-tirar]").scroll_into_view_if_needed()
    pg.wait_for_timeout(200)
    foto("tirar")
    largura_do_texto("com o Tirar")
    cx = pg.locator("[data-k=f-tirar]").bounding_box()
    conferir(largo or cx["height"] >= 44, "Tirar com alvo pequeno: %s" % cx)
    pg.click("[data-k=f-tirar]")
    pg.wait_for_timeout(400)
    conferir("Contato tirado. Voltou o próximo passo: Chamar no começo de dezembro" in pg.inner_text("#torrada"), "aviso do Tirar: " + pg.inner_text("#torrada"))
    conferir(pedir(pg, "GET", "/api/clientes/4")["dados"]["atrasado"] and not pg.locator("[data-k=f-tirar]").count(), "o retorno não voltou")
    pedir(pg, "POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "resultado": "respondeu"})
    pedir(pg, "POST", "/api/clientes/4/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"})
    pg.evaluate("atualizar()")
    pg.wait_for_selector("[data-k=f-tirar]")
    # usuária de teste (25/12): "Ligação" duas vezes na linha do tempo, no título e na linha de baixo
    ev = pg.inner_text(".ev-t:has([data-k=f-tirar])")
    conferir(ev.count("Ligação") == 1 and "Você" in ev, "a linha da ligação repete o tipo ou perdeu quem registrou: " + ev.replace("\n", " | "))
    pg.click("[data-k=f-tirar]")
    pg.wait_for_timeout(400)
    conferir("Contato tirado. O próximo passo de agora continua" in pg.inner_text("#torrada"), "com o passo já mudado, o aviso é: " + pg.inner_text("#torrada"))

    comb = [{"quem": "Nós", "tipo": "tarefa", "texto": "Mandar o orçamento das caixas", "data": "2026-12-09"},
            {"quem": "Nós", "tipo": "tarefa", "texto": "Confirmar a entrega em duas vezes", "data": "2026-12-11"}]
    pedir(pg, "POST", "/api/pos/6/confirmar", {"campos": {"combinados": comb}, "quais": ["combinados"]})
    abrir(pg, 5)
    antes = pg.inner_text("[data-k=f-antes]")
    conferir("Último combinado: você deve, até 11/12" in antes and "Confirmar a entrega em duas vezes" in antes and "Mandar o orçamento" not in antes,
             "com dois combinados abertos, Antes de ligar não mostra o último")
    kid = pedir(pg, "GET", "/api/clientes/5")["dados"]["combinados"]["nos"]["abertos"][0]["id"]
    pedir(pg, "POST", "/api/combinados/%d" % kid, {"cumprido": True})
    pg.evaluate("atualizar()")
    pg.wait_for_timeout(400)
    conferir("Último combinado" not in pg.inner_text("[data-k=f-antes]"), "com um combinado só, o Último combinado repete o bloco Combinados")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()


def main():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        rodar(b, False, falhas)
        rodar(b, True, falhas)
        rodar(b, False, falhas, (320, 568))
        b.close()
    print("\n".join(falhas) if falhas else "Tirar contato: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
