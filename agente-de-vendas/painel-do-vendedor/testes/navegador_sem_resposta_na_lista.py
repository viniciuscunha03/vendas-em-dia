#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 e 390 px: usuária de teste (28/12, sessão das 04h, nota 2).

"Sem resposta" só existia no cartão Agora; na lista de Tarefas a caixa do cliente marcava Respondeu sem perguntar, e ela não
achava onde dizer que o cliente não respondeu. Agora a caixa da linha do contato abre as duas saídas: Respondeu e Sem
resposta. Sem resposta grava a tentativa (a linha diz "Tentou contato") e não conta como Respondeu na ficha.

Uso: python3 testes/navegador_sem_resposta_na_lista.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

ACHAR = """async () => { const h = await api('GET', '/api/hoje');
    for (const b of h.blocos) if (!b.unico && b.tipo !== 'fixo') for (const i of b.itens)
      if (i.acao.tipo === 'contato' && !i.acao.negocio_id && i.estado === 'pendente') return i.id;
    return null; }"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(300)
    iid = pg.evaluate(ACHAR)
    conferir(iid, "nenhum contato pendente dentro de um bloco de Tarefas")
    if not iid:
        c.close()
        return
    cid = int(iid.split("-")[1]) if iid.startswith("c-") else None
    sel = "[data-k='marca:%s']" % iid
    pg.wait_for_selector(sel, state="attached")
    if not pg.locator(sel).first.is_visible():  # bloco fechado: abre pelo título, como ela faria
        ul = pg.evaluate("s => (document.querySelector(s).closest('ul.itens') || {}).id || ''", sel)
        pg.click("[aria-controls='%s']" % ul)
        pg.wait_for_selector(sel, state="visible")
    pg.locator(sel).first.scroll_into_view_if_needed()
    pg.click(sel)
    pg.wait_for_timeout(300)
    conferir(pg.locator("dialog#folha[open] [data-k=ct-sem]").count() == 1, "a caixa do contato não abriu a escolha com Sem resposta")
    conferir(pg.locator("dialog#folha[open] [data-k=ct-respondeu] .sub").count() == 1, "a escolha não tem Respondeu com a explicação")
    estado = pg.evaluate("""async id => { const h = await api('GET', '/api/hoje');
        for (const b of h.blocos) for (const i of b.itens) if (i.id === id) return i.estado; }""", iid)
    conferir(estado == "pendente", "o toque na caixa já marcou o item (%s) antes de ela escolher" % estado)
    if pg.locator("[data-k=ct-sem]").count():
        pg.click("[data-k=ct-sem]")
        pg.wait_for_timeout(700)
        estado = pg.evaluate("""async id => { const h = await api('GET', '/api/hoje');
            for (const b of h.blocos) for (const i of b.itens) if (i.id === id) return i.estado; }""", iid)
        conferir(estado == "sem_resposta", "Sem resposta na lista gravou %s" % estado)
        # usuária de teste (28/12, 10h): o telefone na caixa depois do Sem resposta parecia "ligar de novo"
        desenho = pg.evaluate("s => { const e = document.querySelector(s + ' svg'); return e ? e.innerHTML : ''; }", sel)
        conferir(desenho == pg.evaluate("() => icone('relogio', 20).innerHTML"), "a caixa do Tentou contato não mostra o relógio")
        aviso = pg.locator("#torrada").inner_text() if pg.locator("#torrada").count() else ""
        conferir("Sem resposta" in aviso, "o aviso não diz Sem resposta: %r" % aviso)
        if cid:
            f = pg.evaluate("c => api('GET', '/api/clientes/' + c)", cid)
            tit = [a["titulo"] for a in f["linha"] if (a.get("corpo") or "").startswith("Marcado em Tarefas")]
            conferir(tit == ["Sem resposta"], "a ficha ficou com %s" % tit)
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (True, False):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Sem resposta pela lista de Tarefas: tudo certo")


if __name__ == "__main__":
    main()
