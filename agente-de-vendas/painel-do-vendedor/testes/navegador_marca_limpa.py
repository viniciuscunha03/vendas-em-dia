#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, sobra do revisor de 12/12 às 11h21), na demonstração, em 390 e 1280 px.

O lado pessoal marcado na revisão fica guardado enquanto a página está aberta (para não sumir no Confirmar tudo).
Quando a conversa é analisada de novo, a análise é outra: as marcas antigas não podem voltar marcadas.
1. Na revisão da Cantina, ela marca "assumiu a cozinha".
2. Ela apaga a transcrição e escolhe o mesmo arquivo de novo.
3. Guardar e analisar: o lado pessoal volta desmarcado, e etapa e lembretes voltam marcados.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_marca_limpa.py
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


def caixa(pg, texto):
    return pg.locator(".pos-main label.ficha-marca", has_text=texto).locator("input")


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
    eid = pg.evaluate("location.hash.split('/')[2]")

    # 1. marca o lado pessoal
    marcar(pg, largo, "assumiu a cozinha")
    if not caixa(pg, "assumiu a cozinha").is_checked():
        falhas.append("%s: não deu para marcar o lado pessoal" % nome)

    # 2. apaga a transcrição e escolhe o mesmo arquivo de novo
    pg.evaluate("location.hash = '#/reunioes/%s'" % eid)
    pg.wait_for_selector("[data-k=tx-apagar]", timeout=5000)
    r.toque("[data-k=tx-apagar]")
    r.toque("[data-k=tx-apagar-sim]")
    pg.wait_for_selector("[data-k=tx-adicionar]", timeout=5000)
    r.toque("[data-k=tx-adicionar]")
    # o arquivo já saiu da pasta; ela escolhe o mesmo arquivo do computador
    pg.locator("[data-k=tx-arquivo]").set_input_files(os.path.join(RAIZ, "testes", "conversas-de-exemplo", CANTINA))
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")

    # 3. analisa de novo: o lado pessoal volta desmarcado; etapa e lembretes, marcados
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    pg.wait_for_timeout(300)
    if caixa(pg, "assumiu a cozinha").is_checked():
        falhas.append("%s: analisada de novo, a marca antiga do lado pessoal voltou" % nome)
    for k in ("ficha-etapa", "ficha-lembretes"):
        if not pg.locator("[data-k=%s] input[type=checkbox]" % k).first.is_checked():
            falhas.append("%s: analisada de novo, %s devia vir marcado" % (nome, k))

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
    print("OK: analisada de novo, a conversa volta com o lado pessoal desmarcado, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
