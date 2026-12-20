#!/usr/bin/env python3
"""Teste no Chromium (tarefa 10, etapa 5, sessão das 04h de 12/12), na demonstração, em 390 e 1280 px.

Em Bem-estar, "Mudar meu horário" abre a folha do horário de trabalho. Horário errado mostra o motivo na folha e não
salva; horário certo fecha a folha e o cartão Seu dia passa a dizer o horário novo. Sem almoço, a linha do almoço some.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_horario.py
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
    pg.goto(DEMO + "#/bem-estar")
    pg.wait_for_selector("[data-k=bem-horario]")
    pg.click("[data-k=bem-horario]")
    pg.wait_for_selector("[data-k=hor-salvar]")
    pg.fill("[data-k=hor-fim]", "08:30")
    pg.click("[data-k=hor-salvar]")
    pg.wait_for_timeout(300)
    if "pelo menos 1 hora" not in pg.locator("#folha .erro-campo").inner_text():
        falhas.append("%s: horário errado não mostra o motivo na folha" % nome)
    pg.fill("[data-k=hor-ini]", "09:00")
    pg.fill("[data-k=hor-fim]", "17:00")
    pg.click("[data-k=hor-tem-almoco]")
    pg.click("[data-k=hor-salvar]")
    pg.wait_for_timeout(600)
    if pg.locator("#folha[open]").count():
        falhas.append("%s: horário certo não fechou a folha" % nome)
    dia = pg.locator("[data-k=bem-dia]").inner_text()
    if "Das 09:00 às 17:00" not in dia or "Almoço" in dia:
        falhas.append("%s: o cartão Seu dia não mostra o horário novo sem almoço: %s" % (nome, dia))
    botao = pg.locator("[data-k=bem-horario]").bounding_box()
    if not botao or botao["height"] < 44:
        falhas.append("%s: botão Mudar meu horário menor que 44 px" % nome)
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
    print("OK: horário de trabalho em Bem-estar, com motivo quando errado, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
