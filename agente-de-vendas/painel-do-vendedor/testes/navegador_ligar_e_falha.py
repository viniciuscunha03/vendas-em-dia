#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (sobras do revisor de 21/12, tarefa 12).

1. Ela toca em Ligar na ficha e volta para Tarefas: o Respondeu do cartão Agora grava Ligação, não Anotação.
2. O envio do Respondeu falha: o aviso diz a falha, e o cliente continua no cartão Agora para ela tentar de novo.
3. Depois do Respondeu, o aviso oferece Anotar a conversa, que grava o texto no mesmo registro da ficha.

Uso: python3 testes/navegador_ligar_e_falha.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

SO_PIMENTA = """async () => { const h = await api('GET', '/api/hoje'), e = {};
    h.blocos.forEach(b => b.itens.forEach(i => { if (i.id !== 'c-4') e[i.id] = 'amanha'; }));
    await api('POST', '/api/hoje', {estados: e, rotulo: 'Para amanhã'}); }"""
REGISTRO = """async () => { const f = await api('GET', '/api/clientes/4');
    return (f.linha || []).filter(a => (a.corpo || '').startsWith('Marcado em Tarefas')).map(a => [a.tipo, a.titulo]); }"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def para_tarefas():
        pg.evaluate("h => { location.hash = h; }", "#/hoje")
        pg.wait_for_selector("[data-k=ag-respondeu]")
        if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
            pg.click("[data-k=dica-pular]")
        pg.wait_for_timeout(300)

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate(SO_PIMENTA)
    # 2. falha no envio: o cartão não some antes da resposta
    para_tarefas()
    pg.evaluate("""() => { const t = window.BackendDemo.tratar; window.BackendDemo.tratar = function (m, c, b) {
        if (m === 'POST' && c === '/api/hoje') { window.BackendDemo.tratar = t; return Promise.resolve({status: 500, dados: {ok: false, erro: 'O painel não respondeu.'}}); }
        return t.apply(this, arguments); }; }""")
    pg.click("[data-k=ag-respondeu]")
    pg.wait_for_timeout(900)
    aviso = pg.inner_text("#torrada") if pg.locator("#torrada").is_visible() else ""
    conferir("O painel não respondeu" in aviso, "a falha do envio não apareceu no aviso: %r" % aviso)
    conferir(pg.locator("[data-k=ag-respondeu]").count() == 1 and "Casa Pimenta" in pg.inner_text("main"), "depois da falha, a Casa Pimenta sumiu do cartão Agora")
    conferir(pg.evaluate(REGISTRO) == [], "a falha gravou mesmo assim: %s" % pg.evaluate(REGISTRO))
    # 1. Ligar na ficha, depois Respondeu em Tarefas
    pg.evaluate("h => { location.hash = h; }", "#/clientes/4")
    pg.wait_for_selector("[data-k=f-ligar]")
    pg.evaluate("() => { const a = document.querySelector('[data-k=f-ligar]'); a.addEventListener('click', e => e.preventDefault()); a.click(); }")
    para_tarefas()
    pg.click("[data-k=ag-respondeu]")
    pg.wait_for_timeout(900)
    conferir(pg.evaluate(REGISTRO) == [["ligacao", "Respondeu"]], "Ligar na ficha e Respondeu em Tarefas gravou %s" % pg.evaluate(REGISTRO))
    # 3. usuária de teste (21/12): o aviso do Respondeu oferece anotar o que conversaram
    an = pg.locator("#torrada [data-k=aviso-anotar]")
    conferir(an.count() == 1 and an.is_visible(), "o aviso do Respondeu não oferece Anotar a conversa")
    if an.count():
        caixa = an.bounding_box()
        conferir(caixa and caixa["height"] >= 43.5 and caixa["x"] + caixa["width"] <= pg.viewport_size["width"], "Anotar a conversa pequeno ou fora da tela: %s" % caixa)
        an.click()
        pg.fill("[data-k=an-texto]", "Vai fechar o pedido de janeiro na sexta.")
        pg.click("[data-k=an-salvar]")
        pg.wait_for_timeout(700)
        corpos = pg.evaluate("async () => (await api('GET', '/api/clientes/4')).linha.map(a => a.corpo || '')")
        conferir(any(c.startswith("Vai fechar o pedido") for c in corpos), "a conversa não foi para a ficha")
        # usuária de teste (22/12): a data anotada ("na sexta") vira a oferta de marcar o retorno, num toque; a Casa Pimenta já tem
        # próximo passo, e o botão diz que troca (revisor, 23/12)
        mc = pg.locator("#torrada [data-k=aviso-marcar]")
        # revisor (23/12): o rótulo certo para o estado da ficha agora (com passo, Trocar; sem, Marcar)
        tem = pg.evaluate("async () => (await api('GET', '/api/clientes/4')).proximo_passo")
        certo = "Trocar o retorno: sexta, " if tem else "Marcar retorno: sexta, "
        conferir(mc.count() == 1 and mc.is_visible() and mc.inner_text().startswith(certo), "o aviso não oferece %r: %r" % (certo, mc.inner_text() if mc.count() else ""))
        # revisor (23/12): ao trocar, o aviso diz qual retorno sai
        if tem:
            conferir(("Retorno de agora: " + tem.rstrip(". ") + ".") in pg.inner_text("#torrada span"), "o aviso não diz o retorno que sai: %r" % pg.inner_text("#torrada span"))
            conferir(".." not in pg.inner_text("#torrada span"), "dois pontos seguidos no aviso")
        if mc.count():
            caixa = mc.bounding_box()
            conferir(caixa and caixa["height"] >= 43.5 and caixa["x"] + caixa["width"] <= pg.viewport_size["width"], "Marcar retorno pequeno ou fora da tela: %s" % caixa)
            mc.click()
            pg.wait_for_timeout(700)
            f = pg.evaluate("async () => { const f = await api('GET', '/api/clientes/4'); return [f.proximo_passo, f.proximo_data]; }")
            conferir(f[0] == "Vai fechar o pedido de janeiro na sexta." and f[1], "Marcar retorno não gravou o próximo passo: %s" % f)
            conferir("Próximo passo salvo" in pg.inner_text("#torrada"), "o aviso do Marcar retorno: %r" % pg.inner_text("#torrada"))
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Ligar na ficha vira Ligação no Respondeu de Tarefas, e a falha do envio deixa o cliente no cartão, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
