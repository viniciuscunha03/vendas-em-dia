#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, sobra de 11/12), na demonstração, no celular (390 px) e no computador (1280 px).

Sobra da usuária de teste na ligação da Cantina da Nonna: "a etapa sugerida não muda a etapa do cliente".
Causa: Confirmar tudo grava a revisão e abre a tela "Reunião registrada", e o bloco "Para conferir na ficha"
(etapa sugerida, lado pessoal, lembretes) sumia sem ter sido levado. Agora ele continua nessa tela até ela levar.
1. Depois de Confirmar tudo, o bloco "Para conferir na ficha" aparece com a etapa sugerida.
2. Levar para a ficha dali muda a etapa da Cantina de Parado para Em retomada.
3. Já levado, a tela de reunião registrada não mostra o bloco de novo.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_confirmar_e_ficha.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador_para_lembrar import marcar  # noqa: E402
from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402

CANTINA = "cantina-da-nonna-2026-12-03.txt"


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 1")
    r = Roteiro(pg, "demo", largo)
    pg.wait_for_timeout(400)
    if pg.locator("#dica").is_visible():
        r.toque("[data-k=dica-pular]")
    ir_reunioes(r, largo)
    r.toque("[data-k=reg-pasta]")
    r.toque("[data-k='reg-arq:%s']" % CANTINA)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    pg.wait_for_timeout(300)
    marcar(pg, largo, "assumiu a cozinha")  # usuária de teste (12/12, 11h): a marca não pode sumir no Confirmar tudo
    r.toque("[data-k=pos-tudo]")
    pg.wait_for_selector(".feito-tela", timeout=5000)
    caixa_pessoal = pg.locator(".pos-main label.ficha-marca", has_text="assumiu a cozinha").locator("input")
    if not caixa_pessoal.count() or not caixa_pessoal.is_checked():
        falhas.append("%s: o lado pessoal marcado antes de Confirmar tudo voltou desmarcado" % nome)

    # 1. o bloco continua depois de Confirmar tudo
    bloco = pg.locator(".pos-main [data-k=pos-ficha-sugere]")
    if not bloco.count():
        falhas.append("%s: depois de Confirmar tudo, a etapa sugerida e o lado pessoal somem sem ir para a ficha" % nome)
        c.close()
        return
    if "A conversa sugere Em retomada" not in bloco.inner_text():
        falhas.append("%s: o bloco depois de Confirmar tudo não mostra a etapa sugerida" % nome)

    # 1b. usuária de teste (12/12): "achei que tinha acabado". O que falta aparece sem rolar, e o bloco com as caixas
    # começa logo abaixo, ainda na primeira tela (revisor, 04h49: um botão só de levar, sem o bloco lá embaixo)
    altura = pg.viewport_size["height"]
    caixa = pg.locator("[data-k=pos-falta-ficha]").bounding_box()
    if not caixa or caixa["y"] + caixa["height"] > altura:
        falhas.append("%s: o que falta levar para a ficha não aparece sem rolar depois de Confirmar tudo" % nome)
    topo = bloco.bounding_box()
    if not topo or topo["y"] > altura:
        falhas.append("%s: o bloco com as caixas não começa na primeira tela" % nome)
    if "A etapa sugerida, 1 dado novo e 2 lembretes" not in pg.locator("[data-k=pos-falta-ficha]").inner_text():
        falhas.append("%s: a tela não diz o que falta levar para a ficha" % nome)
    if pg.locator("main button:has-text('Levar para a ficha')").count() != 1:
        falhas.append("%s: mais de um botão Levar para a ficha na tela" % nome)

    # 1c. revisor (12/12, 04h49): tarefa com prazo vencido (até 4/12, relógio em 7/12) não aparece como se estivesse em dia
    criados = pg.locator(".feito-criados li.rev-it")
    vencidos = [criados.nth(i).inner_text() for i in range(criados.count()) if "Prazo já passou" in criados.nth(i).inner_text()]
    if len(vencidos) != 3 or any("8/12" in v for v in vencidos):
        falhas.append("%s: as 3 tarefas até 4/12 deviam dizer Prazo já passou, e a de 8/12 não: %s" % (nome, vencidos))

    # 2. Levar para a ficha dali muda a etapa
    r.toque(".pos-main [data-k=pos-levar-ficha]")
    pg.wait_for_selector("[data-k=f-entrou]", timeout=5000)
    ficha = pg.locator("main").inner_text()
    if "Etapa: Em retomada" not in ficha:
        falhas.append("%s: Levar para a ficha depois de Confirmar tudo não mudou a etapa da Cantina" % nome)
    if "assumiu a cozinha" not in ficha:  # revisor (12/12, 11h16): o pessoal marcado chega à ficha
        falhas.append("%s: o lado pessoal marcado antes de Confirmar tudo não chegou à ficha" % nome)
    # sessão das 10h de 12/12 (sobra da tarefa 16): o Pietro, só para entrega, vira segundo contato com Ligar
    outro = pg.locator("[data-k=f-outros]")
    if not outro.count() or "Pietro" not in outro.inner_text() or not pg.locator("[data-k='f-outro-ligar:0']").count():
        falhas.append("%s: a ficha da Cantina não mostra o Pietro como segundo contato com Ligar" % nome)
    elif pg.locator("[data-k='f-outro-ligar:0']").get_attribute("href") != "tel:00900000313":
        falhas.append("%s: o Ligar do Pietro não aponta para o telefone dele" % nome)
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
        falhas.append("%s: a ficha da Cantina passa da largura da tela" % nome)

    # 3. já levado, a reunião registrada não mostra o bloco de novo
    pg.evaluate("history.back()")
    pg.wait_for_selector(".feito-tela", timeout=5000)
    if pg.locator(".pos-main [data-k=pos-levar-ficha]").count():
        falhas.append("%s: já levado para a ficha, a tela ainda oferece Levar para a ficha" % nome)

    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def checar(b):
    """Roda as checagens com o navegador já aberto e devolve as falhas (usado também por testes/navegador.py)."""
    falhas = []
    rodar(b, False, falhas)
    rodar(b, True, falhas)
    return falhas


def principal():
    import gerar_demo
    gerar_demo.gerar()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: depois de Confirmar tudo, a etapa sugerida e o lado pessoal continuam para levar à ficha, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
