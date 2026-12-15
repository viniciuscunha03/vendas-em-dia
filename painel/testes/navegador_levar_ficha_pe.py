#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, rodada das 6h de 11/12), na demonstração, no celular (390 px) e no computador (1280 px).

A vendedora (rodada das 5h): "o pé não diz se Levar para a ficha também confirma as tarefas"; "Confirmar e Não é
isso ficam no meio da linha do tempo, longe do quadro Entrou agora"; "o ícone de Tarefas diz 16 e o Início diz 15".
1. O pé fixo da revisão diz, sem rolar, o que cada botão faz.
2. O lado pessoal marcado entra confirmado (sem um segundo Confirmar), e o quadro Entrou agora mostra o que entrou.
3. Depois de levar para a ficha, o número de Tarefas do menu é o mesmo do Início.
4. O aviso "Levado para a ficha" não cobre "Por que falar hoje", no celular e no computador (rodada das 10h de 11/12).
5. No celular a caixa do lado pessoal (2021) também fica no pé, visível sem rolar.
6. O número do aviso é o de caixas marcadas (rodada das 10h de 11/12: "diz 6 itens, mas marquei 4").
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_levar_ficha_pe.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
from testes.navegador_fora_da_agenda import ATELIE  # noqa: E402


def numero_menu(pg, largo):
    sel = "[data-k=lat-hoje] .conta-nav" if largo else "[data-k=aba-hoje] .conta-nav"
    return pg.locator(sel).inner_text() if pg.locator(sel).count() else "0"


def rodar(b, largo, falhas, parte):
    nome = ("1280" if largo else "390") + " " + parte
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
    r.toque("[data-k='reg-arq:%s']" % ATELIE)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)

    # 1. o pé fixo diz o que cada botão faz, visível sem rolar
    pg.evaluate("window.scrollTo(0, 0)")
    diz = pg.locator("[data-k=pos-pe-diz]")
    if not diz.count():
        falhas.append("%s: o pé da revisão não diz o que cada botão faz" % nome)
    else:
        t = diz.inner_text()
        for esperado in ("Confirmar tudo", "com as tarefas", "Levar para a ficha", "não confirma as tarefas"):
            if esperado not in t:
                falhas.append("%s: falta %r na frase do pé: %r" % (nome, esperado, t))
        cx, alto = diz.bounding_box(), pg.viewport_size["height"]
        if not cx or cx["y"] < 0 or cx["y"] + cx["height"] > alto:
            falhas.append("%s: a frase do pé não aparece sem rolar" % nome)
        bt = pg.locator("[data-k=pos-levar-pe]").bounding_box()
        if bt and cx and bt["y"] + bt["height"] > alto:
            falhas.append("%s: com a frase, Levar para a ficha saiu da tela" % nome)

    # 5. (rodada das 10h de 11/12) no celular a caixa do lado pessoal (2021) fica no pé, visível sem rolar, e marca a
    # mesma coisa do bloco; no computador o pé não repete a caixa
    pe = pg.locator(".pe-fixo label.pe-marca", has_text="2021")
    if largo:
        if pe.count() and pe.is_visible():
            falhas.append("%s: no computador o pé repete a caixa do lado pessoal" % nome)
        pg.locator("label.ficha-marca", has_text="2021").click()
    elif not pe.count():
        falhas.append("%s: a caixa do lado pessoal (2021) não está no pé" % nome)
        pg.locator("label.ficha-marca", has_text="2021").click()
    else:
        pg.evaluate("window.scrollTo(0, 0)")
        # rodada das 11h de 11/12: as caixas ficam numa linha que abre e fecha (navegador_pe_baixo.py)
        if not pe.is_visible():
            pg.locator("[data-k=pos-pe-pessoal-abre]").click()
        cx, alto = pe.bounding_box(), pg.viewport_size["height"]
        if not cx or cx["y"] < 0 or cx["y"] + cx["height"] > alto:
            falhas.append("%s: a caixa do lado pessoal no pé não aparece sem rolar" % nome)
        bt = pg.locator("[data-k=pos-levar-pe]").bounding_box()
        if bt and bt["y"] + bt["height"] > alto:
            falhas.append("%s: com a caixa no pé, Levar para a ficha saiu da tela" % nome)
        pe.click()
        if not pg.locator("label.ficha-marca", has_text="2021").locator("input").is_checked():
            falhas.append("%s: marcar no pé não marcou o lado pessoal no bloco" % nome)
    marcadas = pg.locator("label.ficha-marca input:checked").count()
    pg.locator("[data-k=pos-levar-pe]").click()
    pg.wait_for_selector("[data-k=f-entrou]", timeout=10000)
    if parte == "contador":
        # 3. logo depois de levar para a ficha (que tira um item do dia), o número de Tarefas do menu é o do Início
        pg.evaluate("location.hash = '#/inicio'")
        pg.wait_for_selector(".w-tarefas .wn")
        pg.wait_for_timeout(200)
        ini, menu = pg.locator(".w-tarefas .wn").inner_text(), numero_menu(pg, largo)
        if ini != menu:
            falhas.append("%s: Início diz %s tarefas e o menu diz %s" % (nome, ini, menu))
        c.close()
        if erros:
            falhas.append("%s: erros no console: %s" % (nome, erros))
        return
    # 4. (rodada das 7h de 11/12; computador na rodada das 10h) o aviso "Levado para a ficha" não cobre "Por que falar hoje"
    pg.wait_for_timeout(300)
    porque = pg.locator(".porque-f").bounding_box()
    for sel in ("#torrada", "[data-k=f-entrou-aviso]"):
        loc = pg.locator(sel)
        if not loc.count() or not loc.is_visible():
            continue
        cx = loc.bounding_box()
        if porque and cx and cx["y"] < porque["y"] + porque["height"] and porque["y"] < cx["y"] + cx["height"]:
            falhas.append("%s: o aviso %s cobre Por que falar hoje" % (nome, sel))
    if not pg.locator("[data-k=f-entrou-aviso]").is_visible() or not pg.locator("[data-k=f-entrou-aviso-desfazer]").count():
        falhas.append("%s: o aviso Levado para a ficha, com Desfazer, não aparece no quadro Entrou agora" % nome)
    else:
        # 6. o aviso diz o que ela marcou, por tipo (sessão das 13h30 de 11/12, usuária de teste: "diz 4, marquei 2");
        #    neste roteiro ela marcou só o 2021 do lado pessoal; etapa e lembrete já vêm marcados
        t = pg.locator("[data-k=f-entrou-aviso]").inner_text()
        if "1 do lado pessoal" not in t or "itens marcados" in t or ("a etapa" not in t and marcadas > 2):
            falhas.append("%s: marcou %d caixas (1 do lado pessoal) e o aviso diz %r" % (nome, marcadas, t))
    # 2. sessão das 13h30 de 11/12 (usuária de teste: "confirmei a mesma coisa duas vezes"): o que ela marcou entra
    #    confirmado; o quadro Entrou agora diz isso e não pede um segundo Confirmar
    if pg.locator("[data-k=f-entrou-ver]").count():
        pg.locator("[data-k=f-entrou-ver]").click()  # 15/12: com mais de 4 itens a lista vem dobrada
    if pg.locator("[data-k=f-entrou] [data-k^='entrou-pessoal-sim:']").count():
        falhas.append("%s: o quadro Entrou agora ainda pede Confirmar no lado pessoal já marcado" % nome)
    elif "Lado pessoal: " not in pg.locator("[data-k=f-entrou]").inner_text():
        falhas.append("%s: o quadro Entrou agora não mostra o lado pessoal que entrou" % nome)
    tl = pg.locator("[aria-label='Linha do tempo']").inner_text()
    if "2021" not in tl or "a confirmar" in tl:
        falhas.append("%s: o lado pessoal marcado não entrou confirmado na linha do tempo" % nome)
    # revisor (14/12): aos 7 s o aviso sumia e a ficha pulava; fica o texto, sai só o Desfazer (no computador, o Desfazer é tocado antes)
    if not largo:
        y0 = pg.locator(".porque-f").bounding_box()["y"]
        pg.wait_for_timeout(7500)
        if abs(pg.locator(".porque-f").bounding_box()["y"] - y0) > 1 or pg.locator("[data-k=f-entrou-aviso-desfazer]").is_visible():
            falhas.append("%s: depois de 7 s a ficha pulou ou o Desfazer do aviso continuou" % nome)
    # usuária de teste (11/12, 15h36): depois do Desfazer, o quadro Entrou agora não segue listando o que saiu
    if largo:
        pg.locator("[data-k=f-entrou-aviso-desfazer]").first.click()
        pg.wait_for_timeout(800)
        if pg.locator("[data-k=f-entrou]").count():
            falhas.append("%s: depois do Desfazer, o quadro Entrou agora continua na tela" % nome)

    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def checar(b):
    """Roda as checagens com o navegador já aberto e devolve as falhas (usado também por testes/navegador.py)."""
    falhas = []
    for parte in ("entrou", "contador"):
        rodar(b, False, falhas, parte)
        rodar(b, True, falhas, parte)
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
    print("OK: pé da revisão explica os botões, lado pessoal marcado entra confirmado, Tarefas igual no menu e no Início, aviso sem cobrir e com o número marcado, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
