#!/usr/bin/env python3
"""Teste no Chromium (sobras da usuária de teste de 20/12, tarefa 18), na demonstração, em 320, 390 e 1280 px.

1. Na segunda cobrança da proposta, a linha de Tarefas cabe inteira (antes cortava em "como prazo ou...").
2. No dia da cobrança, a ficha tem "Ver em Tarefas", que abre Tarefas com o bloco Propostas em aberto já aberto e à vista.
   Fechar o bloco depois continua valendo.
3. Tocar na linha da cobrança abre a mensagem pronta do WhatsApp, não a ficha (usuária de teste, 21/12).
4. A proposta juntada à linha de outro retorno do cliente (Aurora) segue abrindo a ficha, onde está o retorno (revisor, 21/12).

Uso: python3 testes/navegador_proposta_em_tarefas.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_proposta_cobrar import COBRAR, ENVIAR, RELOGIO  # noqa: E402

LINHA = "#itens-b-propostas .m"


def rodar(b, largura, falhas):
    nome = "%d px" % largura
    c = contexto(b, largura >= 1000)
    pg = c.new_page()
    pg.set_viewport_size({"width": largura, "height": 800 if largura >= 1000 else 844})
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(ENVIAR, "2027-01-30")
    pg.evaluate(RELOGIO, 7)
    pg.evaluate(COBRAR)
    pg.evaluate(RELOGIO, 14)

    # 2. da ficha para o bloco aberto
    pg.evaluate("() => { location.hash = '#/clientes/12'; }")
    pg.wait_for_selector("[data-k=f-ver-tarefas]")
    pg.click("[data-k=f-ver-tarefas]")
    pg.wait_for_selector(LINHA)
    pg.wait_for_timeout(300)
    if not pg.locator(LINHA).first.is_visible():
        falhas.append("%s: Ver em Tarefas não abriu o bloco Propostas em aberto" % nome)
    caixa = pg.locator("[data-k='bloco:b-propostas']").bounding_box()
    alto = pg.evaluate("window.innerHeight")
    if not caixa or caixa["y"] < 0 or caixa["y"] + caixa["height"] > alto:
        falhas.append("%s: o bloco aberto não ficou à vista: %s" % (nome, caixa))

    # 1. a linha da segunda cobrança inteira
    texto = pg.locator(LINHA).first.inner_text()
    if "Cobrança 2 de 3" not in texto:
        falhas.append("%s: a linha não diz qual cobrança é: %r" % (nome, texto))
    cortadas = pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)", LINHA)
    if cortadas:
        falhas.append("%s: linha cortada: %s" % (nome, cortadas))

    # 3. a linha abre a mensagem pronta
    pg.click("#itens-b-propostas [data-k^='abre:']")
    pg.wait_for_selector("[data-k=wa-texto]")
    if not pg.input_value("[data-k=wa-texto]").strip() or not pg.evaluate("location.hash").startswith("#/hoje"):
        falhas.append("%s: tocar na cobrança não abriu a mensagem pronta em Tarefas" % nome)
    pg.click("[data-k=fechar-folha]")

    # fechar depois continua valendo
    pg.click("[data-k='bloco:b-propostas']")
    pg.wait_for_timeout(200)
    pg.evaluate("() => atualizar()")
    pg.wait_for_timeout(300)
    if pg.locator(LINHA).first.is_visible():
        falhas.append("%s: depois de fechar, o bloco abriu de novo sozinho" % nome)
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def juntada(b, falhas):
    c = contexto(b, False)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(ENVIAR.replace("/clientes/12/", "/clientes/1/").replace("clientes/12'", "clientes/1'"), "2027-01-30")
    pg.evaluate(RELOGIO, 7)
    bid = pg.evaluate("() => { var it = H.D.todos.filter(i => i.id === 'c-1')[0]; return it && /^Proposta /.test(it.motivo) ? H.D.blocoDe(it).id : null; }")
    if not bid or bid == "b-propostas":
        falhas.append("juntada: o cenário não juntou a proposta da Aurora a outra linha (%s)" % bid)
    else:
        pg.evaluate("b => { location.hash = '#/hoje/' + b; }", bid)
        pg.wait_for_selector("[data-k='abre:c-1']")
        pg.click("[data-k='abre:c-1']")
        pg.wait_for_function("() => location.hash === '#/clientes/1'", timeout=5000)
        if pg.locator("[data-k=wa-texto]").count():
            falhas.append("juntada: a linha com o retorno da Aurora abriu a mensagem da cobrança")
    c.close()
    if erros:
        falhas.append("juntada: erros no console: %s" % erros)
    if fora:
        falhas.append("juntada: requisições para fora: %s" % fora)


def sem_telefone(b, falhas):
    """Sobra do revisor (20/12): sem telefone não há mensagem pronta; tocar na cobrança abre a ficha (seFalhar)."""
    c = contexto(b, False)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(ENVIAR, "2027-01-30")
    pg.evaluate(RELOGIO, 7)
    pg.evaluate("""() => { const k = Object.keys(localStorage).find(c => c.startsWith('vendas-em-dia:demo'));
        const s = JSON.parse(localStorage.getItem(k)); s.t.contatos.filter(c => c.id === 12)[0].telefone = '';
        localStorage.setItem(k, JSON.stringify(s)); }""")
    pg.reload()
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate("() => { location.hash = '#/hoje/b-propostas'; }")
    pg.wait_for_selector(LINHA)
    pg.click("#itens-b-propostas [data-k^='abre:']")
    try:
        pg.wait_for_function("() => location.hash === '#/clientes/12'", timeout=5000)
    except Exception:
        falhas.append("sem telefone: tocar na cobrança não abriu a ficha (%s)" % pg.evaluate("location.hash"))
    if pg.locator("[data-k=wa-texto]").count():
        falhas.append("sem telefone: abriu a mensagem pronta sem telefone")
    c.close()
    if erros:
        falhas.append("sem telefone: erros no console: %s" % erros)
    if fora:
        falhas.append("sem telefone: requisições para fora: %s" % fora)


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largura in (320, 390, 1280):
            rodar(b, largura, falhas)
        juntada(b, falhas)
        sem_telefone(b, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: cobrança inteira na linha e Ver em Tarefas abre o bloco, 320, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
