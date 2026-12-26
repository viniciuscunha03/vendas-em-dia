#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 px (usuária de teste, 26/12).

No computador, Clientes abre sozinha a ficha do primeiro da lista. Depois de registrar um contato nela, a lista muda de
ordem; a ficha tem de continuar a mesma, e não pular para o novo primeiro. Entrar de novo em Clientes pelo menu volta a abrir
o primeiro da lista.

Uso: python3 testes/navegador_ficha_fica.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_passo_da_reuniao import pedir  # noqa: E402


def main():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        c = contexto(b, True)
        pg = c.new_page()
        erros, fora = vigiar(pg, "file://")
        pg.goto(DEMO + "#/clientes")
        pg.wait_for_selector("[data-k=f-registrar]")
        pg.wait_for_timeout(400)
        antes = pg.inner_text("#titulo-tela")
        primeiro = pedir(pg, "GET", "/api/clientes")["dados"]["clientes"][0]
        pedir(pg, "POST", "/api/clientes/%d/registrar" % primeiro["id"], {"tipo": "ligacao", "resultado": "respondeu"})
        novo = pedir(pg, "GET", "/api/clientes")["dados"]["clientes"][0]
        if novo["id"] == primeiro["id"]:
            falhas.append("o registro não mudou a ordem da lista; o teste não prova nada")
        pg.evaluate("atualizar()")
        pg.wait_for_timeout(600)
        depois = pg.inner_text("#titulo-tela")
        if depois != antes:
            falhas.append("depois de registrar, a ficha pulou de %s para %s" % (antes, depois))
        pg.click("[data-k=lat-inicio]")
        pg.wait_for_selector(".w-dia")
        pg.click("[data-k=lat-clientes]")
        pg.wait_for_selector("[data-k=f-registrar]")
        pg.wait_for_timeout(400)
        if pg.inner_text("#titulo-tela") != novo["nome"]:
            falhas.append("entrando de novo em Clientes, a ficha não é a do primeiro da lista: %s" % pg.inner_text("#titulo-tela"))
        if erros or fora:
            falhas.append("erros na página: %s %s" % (erros, fora))
        c.close()
        b.close()
    print("\n".join(falhas) if falhas else "Ficha fica: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
