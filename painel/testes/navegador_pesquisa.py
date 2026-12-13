#!/usr/bin/env python3
"""Teste no Chromium (tarefa 11, etapas 3 e 4, sessão das 10h de 12/12), na demonstração, em 390 e 1280 px.

Na ficha do Mercado Sol, "Pedir a nota pelo WhatsApp" abre a folha com as duas perguntas; Abrir no WhatsApp (simulado)
e Mandei registram o pedido; pedir de novo mostra só o motivo da trava, sem Abrir. Na ficha da Aurora (problema aberto),
a folha diz para resolver antes. Na Feira Fina (pediu para não ser chamada), o pedido nem aparece.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_pesquisa.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    # tarefa 11, etapa 6 (13/12): o pedido atendido há 4 dias aparece em Tarefas como "Pedir a nota"; o toque leva à ficha
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_timeout(800)
    if pg.locator("#dica").is_visible():
        pg.click("[data-k=dica-pular]")
    texto = pg.locator("main").inner_text()
    if "Pedir a nota" not in texto:
        falhas.append("%s: Tarefas não mostra o grupo Pedir a nota" % nome)
    else:
        grupo = pg.locator("summary, button, h2, h3", has_text="Pedir a nota").first
        if grupo.count():
            grupo.click()
            pg.wait_for_timeout(200)
        lin = pg.locator("a, button", has_text="Floricultura Jasmim").first
        if not lin.count() or not lin.is_visible():
            falhas.append("%s: Pedir a nota não mostra a Floricultura Jasmim" % nome)
        elif "atendido há 4 dias" not in lin.inner_text():
            falhas.append("%s: o item não diz de quando é o pedido: %r" % (nome, lin.inner_text()))
        else:
            # a caixa do item abre a mensagem pronta (nada conta como feito sem o Mandei)
            pg.locator("[data-k='marca:n-17']").click()
            pg.wait_for_timeout(300)
            if not pg.locator("[data-k=wa-texto]").count() or "de 0 a 10" not in pg.locator("[data-k=wa-texto]").input_value():
                falhas.append("%s: a caixa de Pedir a nota não abre a mensagem pronta" % nome)
            if pg.locator("[data-k='marca:n-17'][aria-checked=true]").count():
                falhas.append("%s: a caixa de Pedir a nota marcou feito sem o Mandei" % nome)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
            lin.click()  # o toque na linha leva à ficha
            pg.wait_for_timeout(400)
            if not pg.evaluate("location.hash").startswith("#/clientes/17"):
                falhas.append("%s: o toque em Pedir a nota não leva à ficha" % nome)
    pg.goto(DEMO + "#/clientes/5")
    pg.wait_for_selector("[data-k=f-pedir-nota]")
    caixa = pg.locator("[data-k=f-pedir-nota]").bounding_box()
    if not caixa or caixa["height"] < 44:
        falhas.append("%s: Pedir a nota menor que 44 px" % nome)
    pg.click("[data-k=f-pedir-nota]")
    pg.wait_for_selector("[data-k=wa-texto]")
    if "de 0 a 10" not in pg.locator("[data-k=wa-texto]").input_value():
        falhas.append("%s: a folha não traz as duas perguntas" % nome)
    pg.click("[data-k=wa-abrir]")
    pg.wait_for_selector("[data-k=wa-mandei]")
    pg.click("[data-k=wa-mandei]")
    pg.wait_for_timeout(600)
    if "Pedido da nota no WhatsApp" not in pg.locator("main").inner_text():
        falhas.append("%s: o Mandei não registrou o pedido na linha do tempo" % nome)
    if pg.locator("[data-k=f-pedir-nota]").count() or "você pediu a nota em" not in pg.locator("[data-k=f-pedir-trava]").inner_text():
        falhas.append("%s: depois do Mandei a ficha devia mostrar a trava de 90 dias" % nome)
    if "WhatsApp, WhatsApp" in pg.locator("main").inner_text():
        falhas.append("%s: a linha do tempo repete WhatsApp, WhatsApp" % nome)
    pg.wait_for_timeout(300)
    # usuária de teste (12/12, 10h20): a trava aparece na ficha antes de tocar, sem o link
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-nota]")
    if pg.locator("[data-k=f-pedir-nota]").count() or "problema aberto" not in pg.locator("[data-k=f-pedir-trava]").inner_text():
        falhas.append("%s: com problema aberto a ficha devia dizer a trava, sem o Pedir" % nome)
    if "WhatsApp, WhatsApp" in pg.locator("main").inner_text():
        falhas.append("%s: a linha do tempo repete WhatsApp, WhatsApp" % nome)
    pg.goto(DEMO + "#/clientes/20")
    pg.wait_for_selector("[data-k=f-nota]")
    if pg.locator("[data-k=f-pedir-nota]").count():
        falhas.append("%s: quem pediu para não ser chamado não pode ter Pedir a nota" % nome)
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
        falhas.append("%s: a ficha passa da largura da tela" % nome)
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
    print("OK: pedir a nota pelo WhatsApp, com trava e Mandei, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
