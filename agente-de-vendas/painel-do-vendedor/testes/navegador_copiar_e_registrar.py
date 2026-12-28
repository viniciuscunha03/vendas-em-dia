#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 1280 e 390 px: sobra da usuária de teste (21/12, sessão das 04h).

Ela ligou para a cliente e o Registrar contato veio em WhatsApp. No computador, ela não toca em Ligar: copia o número e liga
do celular. Agora Copiar o telefone também faz o Registrar contato vir em Ligação; abrir sem ter tocado em nada segue em
WhatsApp, e depois de salvar, o próximo registro volta ao normal. Em Tarefas, copiar o número no cartão Agora e tocar em
Respondeu grava Ligação, e não Anotação.

Uso: python3 testes/navegador_copiar_e_registrar.py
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
    c.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def ficha(cid):
        pg.evaluate("h => { location.hash = h; }", "#/inicio")
        pg.wait_for_timeout(200)
        pg.evaluate("h => { location.hash = h; }", "#/clientes/%d" % cid)
        pg.wait_for_selector("[data-k=f-registrar]")
        pg.wait_for_timeout(200)

    def como_foi():
        pg.click("[data-k=f-registrar]")
        pg.wait_for_selector("[data-k=reg-salvar]")
        v = pg.evaluate("() => (document.querySelector('input[name=reg-tipo]:checked') || {}).value")
        return v

    def fechar():
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)

    # usuária de teste (21/12, 10h): copiou o número no cartão Agora de Tarefas e tocou em Respondeu; ficava Anotação
    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    # o que vem antes da Casa Pimenta fica para amanhã, e ela vira o cartão Agora
    pg.evaluate("""async () => { const h = await api('GET', '/api/hoje'), e = {};
        h.blocos.forEach(b => b.itens.forEach(i => { if (i.id !== 'c-4') e[i.id] = 'amanha'; }));
        await api('POST', '/api/hoje', {estados: e, rotulo: 'Para amanhã'}); }""")
    pg.evaluate("h => { location.hash = h; }", "#/hoje")
    pg.wait_for_selector("[data-k=ag-respondeu]")
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    pg.wait_for_timeout(300)
    tel = pg.locator("[data-k=copiar-tel]")
    conferir(tel.first.inner_text() == "Copiar", "Tarefas diz %r, e a ficha diz Copiar" % tel.first.inner_text())
    vis = [i for i in range(tel.count()) if tel.nth(i).is_visible()]
    conferir(vis, "Tarefas sem Copiar número visível")
    if vis:
        tel.nth(vis[0]).click()
        # revisor (21/12): gravou, mas o redesenho quebra; esse erro não pode sumir calado (só a falha do envio vira aviso)
        pg.evaluate("""() => { const p0 = pintar; window.pintar = function () { window.pintar = p0; throw new Error('Quebrou ao redesenhar'); }; }""")
        pg.click("[data-k=ag-respondeu]")
        pg.wait_for_timeout(800)
        conferir(any("Quebrou ao redesenhar" in e for e in erros), "o erro do redesenho sumiu calado: %s" % erros)
        erros[:] = [e for e in erros if "Quebrou ao redesenhar" not in e]
        pg.evaluate("() => pintar()")
        aviso = pg.evaluate("() => [...document.querySelectorAll('[role=status], .aviso, #aviso')].map(e => e.textContent).join(' ')")
        conferir("Ligação com resposta: " in aviso, "o aviso não diz que ficou Ligação: %s" % aviso[:200])
        achou = pg.evaluate("""async () => { const cs = (await api('GET', '/api/clientes')).clientes; const r = [];
            for (const c of cs) { const f = await api('GET', '/api/clientes/' + c.id);
              (f.linha || []).forEach(a => { if ((a.corpo || '').startsWith('Marcado em Tarefas')) r.push([a.tipo, a.titulo]); }); }
            return r; }""")
        conferir(achou == [["ligacao", "Respondeu"]], "Respondeu do cartão Agora depois de copiar o número gravou %s" % achou)
    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    ficha(4)
    conferir(como_foi() == "whatsapp", "sem tocar em nada, o Registrar contato não veio em WhatsApp")
    fechar()
    ficha(4)
    # usuária de teste (21/12): "Copiar" na ficha e "Copiar número" em Tarefas pareciam coisas diferentes; o nome é um só
    conferir(pg.inner_text("[data-k=f-copiar]") == "Copiar", "a ficha diz %r" % pg.inner_text("[data-k=f-copiar]"))
    pg.click("[data-k=f-copiar]")
    v = como_foi()
    conferir(v == "ligacao", "depois de Copiar o telefone, o Registrar contato veio em %s, e não em Ligação" % v)
    pg.fill("#reg-texto", "Liguei, vai pensar")
    pg.click("[data-k=reg-res-respondeu]")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_timeout(500)
    if pg.locator("[data-k=reg-salvar]").count() and pg.locator("[data-k=reg-salvar]").first.is_visible():
        pg.click("[data-k=reg-salvar]")  # Salvar sem data, se o passo ficou sem data
        pg.wait_for_timeout(500)
    ficha(4)
    v = como_foi()
    conferir(v == "whatsapp", "depois de salvar, o registro seguinte ainda veio em %s" % v)
    fechar()
    # revisor (21/12): copiou o número na ficha e marcou a caixa do cliente na lista de Tarefas: também Ligação. Antes, o
    # cliente volta para pendente por código só porque o começo do teste mandou o dia todo para amanhã (não é passo dela)
    cid = pg.evaluate("""async () => { const h = await api('GET', '/api/hoje');
        for (const b of h.blocos) for (const i of b.itens) if (i.acao.tipo === 'contato' && i.id === 'c-' + i.acao.contato_id && i.acao.contato_id !== 4) {
          const f = await api('GET', '/api/clientes/' + i.acao.contato_id);
          if (f.telefone && !f.nao_chamar) { await api('POST', '/api/hoje', {estados: {[i.id]: 'pendente'}, rotulo: 'Volta'}); return i.acao.contato_id; } }
        return null; }""")
    conferir(cid, "nenhum cliente com telefone na lista de Tarefas")
    if cid:
        ficha(cid)
        pg.click("[data-k=f-copiar]")
        pg.evaluate("h => { location.hash = h; }", "#/hoje")
        sel = "[data-k='marca:c-%d']" % cid
        pg.wait_for_selector(sel, state="attached")
        if not pg.locator(sel).first.is_visible():  # bloco fechado: abre pelo título, como ela faria
            ul = pg.evaluate("s => (document.querySelector(s).closest('ul.itens') || {}).id || ''", sel)
            if ul:
                pg.click("[aria-controls='%s']" % ul)
                pg.wait_for_selector(sel, state="visible")
        pg.locator(sel).first.scroll_into_view_if_needed()
        # revisor (21/12): se o primeiro envio falha, a marca de que ligou fica, e o segundo toque ainda grava Ligação
        pg.evaluate("""() => { const api0 = api; window.api = function (m, c, b) {
            if (m === 'POST' && c === '/api/hoje' && b && b.estados) { window.api = api0; return Promise.reject(new Error('Sem conexão agora.')); }
            return api0(m, c, b); }; }""")
        # usuária de teste (28/12): a caixa do contato pergunta Respondeu ou Sem resposta
        pg.click(sel)
        pg.click("[data-k=ct-respondeu]")
        pg.wait_for_timeout(600)
        pg.wait_for_selector(sel, state="visible")
        pg.click(sel)
        pg.click("[data-k=ct-respondeu]")
        pg.wait_for_timeout(800)
        f = pg.evaluate("c => api('GET', '/api/clientes/' + c)", cid)
        feitos = [[a["tipo"], a["titulo"]] for a in f["linha"] if (a.get("corpo") or "").startswith("Marcado em Tarefas")]
        conferir(feitos == [["ligacao", "Respondeu"]], "a caixa da lista depois de copiar o número gravou %s" % feitos)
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
    print("Copiar o telefone e registrar a ligação: tudo certo")


if __name__ == "__main__":
    main()
