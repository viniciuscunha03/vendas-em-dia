#!/usr/bin/env python3
"""Falha inesperada na demonstração oferece Recomeçar, em vez de só dizer "Pedido inválido".

Recado do Vini em 21/12: depois do conserto do estado antigo, trocar a mensagem genérica por uma que ofereça Recomeçar.
O teste estraga o estado guardado de um jeito que a leitura aceita (um combinado vazio no meio da tabela) e abre o Início.

Uso: python3 testes/navegador_erro_recomecar.py
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")


def estragar(pg):
    pg.evaluate("""() => { const k = Object.keys(localStorage).find(c => c.startsWith('vendas-em-dia:demo'));
        const s = JSON.parse(localStorage.getItem(k)); s.t.combinados.push(null);
        localStorage.setItem(k, JSON.stringify(s)); }""")


def main():
    erros = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for largura in (1280, 390):
            pg = nav.new_page(viewport={"width": largura, "height": 800})
            pg.goto(DEMO + "#/inicio")
            pg.wait_for_timeout(1200)
            estragar(pg)
            pg.reload()
            pg.wait_for_timeout(1500)
            corpo = pg.inner_text("body")
            if "Pedido inválido" in corpo:
                erros.append("%d: ainda diz Pedido inválido" % largura)
            bt = pg.locator("[data-k=erro-recomecar]")
            if not bt.count():
                erros.append("%d: sem botão Recomeçar na tela de erro (%s)" % (largura, corpo[:120].replace("\n", " ")))
                pg.close()
                continue
            caixa = bt.first.bounding_box()
            if caixa["height"] < 44 or caixa["x"] + caixa["width"] > largura:
                erros.append("%d: botão Recomeçar pequeno ou cortado" % largura)
            bt.first.click()
            pg.locator("[data-k=recomecar-sim]").click()
            pg.wait_for_timeout(1500)
            if pg.locator(".erro-tela").count():
                erros.append("%d: depois de Recomeçar, segue com erro" % largura)
            pg.close()
        # a falha no meio (menu de pé): só a tela Clientes quebra, e ela também oferece Recomeçar
        pg = nav.new_page(viewport={"width": 390, "height": 800})
        pg.goto(DEMO)
        pg.wait_for_timeout(1200)
        pg.evaluate("""() => { const k = Object.keys(localStorage).find(c => c.startsWith('vendas-em-dia:demo'));
            const s = JSON.parse(localStorage.getItem(k)); s.t.retornos.push(null); localStorage.setItem(k, JSON.stringify(s)); }""")
        pg.reload()
        pg.wait_for_timeout(1200)
        pg.goto(DEMO + "#/clientes")
        pg.wait_for_timeout(800)
        if not pg.locator("[data-k=erro-recomecar]").count():
            erros.append("Clientes quebrada: sem Recomeçar")
        nav.close()
    print(json.dumps({"erros": erros}, ensure_ascii=False))
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
