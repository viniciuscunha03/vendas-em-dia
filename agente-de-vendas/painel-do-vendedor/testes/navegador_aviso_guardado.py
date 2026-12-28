#!/usr/bin/env python3
"""Teste no Chromium, na demonstração (revisor, 22/12 e 24/12): o aviso guardado de uma tela (por exemplo "Levado para a
ficha") não aparece no alto de outra tela aberta nos 7 segundos seguintes; só onde o começo combina. E, no Início do
celular, o atalho de Propostas vem antes dos de Bem-estar e Números (com a dica aberta, ficava abaixo da dobra). O topo de
Propostas conta propostas ("1 proposta esperando o cliente"), não clientes.

Uso: python3 testes/navegador_aviso_guardado.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = contexto(b, False, "light")
        pg = c.new_page()
        erros, fora = vigiar(pg, "file://")
        pg.goto(DEMO + "#/inicio")
        pg.wait_for_selector("[data-k=w-propostas]")
        ordem = pg.evaluate("() => [...document.querySelectorAll('.w-dia .w-bem')].map(e => e.dataset.k)")
        if ordem[:1] != ["w-propostas"]:
            falhas.append("o atalho de Propostas não é o primeiro: %s" % ordem)
        r = pg.evaluate("""() => {
            TORRADA_FLUXO = { texto: "Levado para a ficha: telefone", desfazer: true, ate: Date.now() + 7000 };
            const outro = avisoNoFluxo("Cliente cadastrado: ", "x");
            const mesmo = avisoNoFluxo("Levado para a ficha", "y");
            return [outro === null, !!mesmo && mesmo.textContent.indexOf("Levado para a ficha") === 0, TORRADA_FLUXO !== null];
        }""")
        if r != [True, True, True]:
            falhas.append("aviso guardado em outra tela: %s" % r)
        # usuária de teste (24/12): o topo de Propostas conta propostas, não clientes
        pg.evaluate("""async () => { const f = await api('GET', '/api/funil');
            const n = f.etapas.filter(e => e.nome === 'Em conversa')[0].negocios[0];
            await api('POST', '/api/negocios/' + n.id + '/etapa', { etapa: 'Proposta enviada' }); }""")
        pg.evaluate("location.hash = '#/propostas'")
        pg.wait_for_selector("[data-k=pr-esperando]")
        resumo = pg.inner_text("[data-k=pr-resumo]")
        # 28/12: desde 26/12 (f5b6b0c, aprovado), com vários grupos o topo diz o total e cada grupo
        if resumo != "3 propostas: 2 com resposta do cliente, 1 esperando o cliente":
            falhas.append("o topo de Propostas: %r" % resumo)
        if erros:
            falhas.append("console: %s" % erros[:2])
        if fora:
            falhas.append("rede para fora: %s" % fora[:2])
        c.close()
        b.close()
    for f in falhas:
        print("FALHOU", f)
    print("OK" if not falhas else "%d falhas" % len(falhas))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
