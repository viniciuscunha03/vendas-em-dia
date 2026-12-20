#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (sobras de 15 e 16/12).

O Feito do alto de Tarefas não conta tentativa; a linha de baixo diz as tentativas e quem ela contatou fora da lista; Fechar o
dia lista os dois e deixa marcar o próximo passo de quem ficou sem nada, voltando para o fechamento.

Uso: python3 testes/navegador_contatos_do_dia.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

REGISTROS = [(4, "respondeu"), (8, "respondeu"), (9, "sem_resposta"), (22, "sem_resposta")]


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    conferir(not pg.query_selector("[data-k=mais-contatos]"), "linha de contatos sem nenhum contato")
    for cid, res in REGISTROS:
        pg.evaluate("([c, r]) => window.BackendDemo.tratarSincrono('POST', '/api/clientes/' + c + '/registrar', {tipo: 'ligacao', resultado: r, texto: ''})", [cid, res])
    pg.reload()
    pg.wait_for_selector("[data-k=mais-contatos]")
    feito = " ".join(pg.inner_text("[data-k=conta-feito] .n").split())
    conferir(feito.startswith("1 de "), "o Feito conta a tentativa: " + feito)
    conferir(pg.inner_text("[data-k=mais-contatos]") == "Tentou contato: 2 clientes, 1 volta amanhã. Também contatou: Padaria Trigal.", "linha de contatos: " + pg.inner_text("[data-k=mais-contatos]"))
    pg.click("[data-k=conta-feito]")
    conferir("Já feitos: 1" in pg.inner_text(".filtro"), "título do filtro Feito")
    conferir("Tentou contato. " in pg.inner_text(".filtro .it.tentou"), "a tentativa não se distingue na lista dos feitos")
    pg.click("[data-k=topo-fechar]")
    pg.wait_for_selector("[data-k=fechar-sem-passo]")
    texto = pg.inner_text("#folha")
    conferir("Você resolveu 1 item, contatou mais 1 cliente e tentou contato com 2 clientes hoje." in texto, "frase do fechamento")
    conferir("Padaria Trigal: contato feito" in texto, "quem ela contatou fora da lista não aparece no fechamento")
    antes = pg.locator("[data-k^='fechar-passo:']").count()
    pg.click("[data-k='fechar-passo:4']")
    pg.wait_for_selector("[data-k=px-passo]")
    conferir("Casa Pimenta" in pg.inner_text("#folha"), "a folha do próximo passo não diz de quem é")
    pg.click("[data-k=px-salvar]")
    conferir("Escreva o que fazer." in pg.inner_text("#folha"), "salvar em branco voltou sem dizer nada")
    pg.fill("[data-k=px-passo]", "Ligar de novo")
    pg.click("[data-k=px-em-7]")
    conferir(pg.input_value("[data-k=px-data]") == "2026-12-14", "Em uma semana não preencheu a data")
    pg.click("[data-k=px-salvar]")
    pg.wait_for_selector("[data-k=fechar-sim]")
    conferir(not pg.query_selector("[data-k='fechar-passo:4']") and pg.locator("[data-k^='fechar-passo:']").count() == antes - 1,
             "salvo o passo, o cliente segue sem próximo passo no fechamento")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    print("\n".join(falhas) if falhas else "Contatos do dia: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
