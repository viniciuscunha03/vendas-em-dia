#!/usr/bin/env python3
"""Teste no Chromium (usuária de teste, 21/12: "pareceu dar baixa três vezes"), na demonstração, em 320, 390 e 1280 px.

Na ficha da Marta (Empório Aurora): Resolvido no problema, e a pergunta seguinte traz o combinado e o próximo passo juntos.
Cumpri os dois fecha os dois: 2 toques no total, onde eram 3. Sem nada cortado e com alvos de 44 px.

Uso: python3 testes/navegador_cumpri_os_dois.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largura, falhas):
    nome = "%d px" % largura
    c = contexto(b, largura >= 1000)
    pg = c.new_page()
    pg.set_viewport_size({"width": largura, "height": 800 if largura >= 1000 else 844})
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-resolvido]")
    toques = 0
    pg.click("[data-k=f-resolvido]")
    toques += 1
    pg.wait_for_selector("[data-k=f-cumprir-tudo]")
    texto = pg.locator("[data-k=f-cumprir]").inner_text()
    if "Combinado:" not in texto or "Próximo passo:" not in texto:
        falhas.append("%s: a pergunta não traz o combinado e o passo juntos: %r" % (nome, texto))
    # usuária de teste (21/12): a tarefa de conferir o prazo, da mesma entrega, vem junto, e o botão diz os três
    if "Tarefa: Conferir prazo de entrega com o dono" not in texto or pg.inner_text("[data-k=f-cumprir-tudo]") != "Cumpri os três":
        falhas.append("%s: a pergunta não traz a tarefa da mesma entrega: %r" % (nome, texto))
    for k in ("f-cumprir-tudo", "f-cumprir-dois", "f-cumprir-sim", "f-cumprir-nao"):
        cx = pg.locator("[data-k=%s]" % k).bounding_box()
        if not cx or cx["height"] < 43.5 or cx["x"] + cx["width"] > largura:
            falhas.append("%s: botão %s pequeno ou fora da tela: %s" % (nome, k, cx))
    # o aviso com Desfazer não tapa nenhum botão da pergunta
    tapados = pg.evaluate("""() => ['f-cumprir-tudo', 'f-cumprir-dois', 'f-cumprir-sim', 'f-cumprir-nao'].filter(k => {
        const b = document.querySelector('[data-k=' + k + ']').getBoundingClientRect();
        const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        return !e || !e.closest('[data-k=' + k + ']'); })""")
    if tapados:
        falhas.append("%s: botões tapados ou fora da tela: %s" % (nome, tapados))
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth"):
        falhas.append("%s: a ficha passa da largura da tela" % nome)
    pg.click("[data-k=f-cumprir-tudo]")
    toques += 1
    pg.wait_for_selector("[data-k=f-cumprir]", state="detached")
    pg.wait_for_timeout(300)
    aviso = pg.locator("#torrada").inner_text()
    if "Feito: o próximo passo, o combinado e a tarefa" not in aviso:
        falhas.append("%s: o aviso não diz o que fechou: %r" % (nome, aviso))
    abertos = pg.evaluate("async () => (await api('GET', '/api/clientes/1')).combinados.nos.abertos.length")
    if abertos:
        falhas.append("%s: o combinado continuou aberto" % nome)
    if pg.evaluate("async () => (await api('GET', '/api/clientes/1')).tarefas.some(t => t.id === 12)"):
        falhas.append("%s: a tarefa da mesma entrega continuou aberta" % nome)
    if pg.locator("[data-k=f-passo-feito]").count():
        falhas.append("%s: depois de Cumpri os dois, a ficha ainda pergunta do passo" % nome)
    if toques != 2:
        falhas.append("%s: %d toques" % (nome, toques))
    # usuária de teste (21/12): no celular o aviso cobria o Marcar para 11/12 que aparece em seguida
    if pg.locator("[data-k=f-seguinte-marcar]").count():
        livre = pg.evaluate("""() => { const b = document.querySelector('[data-k=f-seguinte-marcar]').getBoundingClientRect();
            const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return !!e && !!e.closest('[data-k=f-seguinte-marcar]'); }""")
        if not livre:
            falhas.append("%s: o aviso tapa o Marcar para do passo sugerido" % nome)
    else:
        falhas.append("%s: depois de Cumpri os dois, a ficha não sugere o passo seguinte" % nome)

    # Só o combinado: fecha só ele, e a pergunta do passo não volta (revisor, 21/12)
    pg.evaluate("() => { localStorage.clear(); }")
    pg.goto(DEMO + "#/clientes/1")
    pg.reload()
    pg.wait_for_selector("[data-k=f-resolvido]")
    pg.click("[data-k=f-resolvido]")
    pg.click("[data-k=f-cumprir-sim]")
    pg.wait_for_selector("[data-k=f-cumprir]", state="detached")
    pg.wait_for_timeout(300)
    if pg.locator("[data-k=f-passo-feito], [data-k=f-cumprir], [data-k=f-junto]").count():
        falhas.append("%s: depois de Só o combinado, a ficha perguntou de novo" % nome)
    f = pg.evaluate("async () => { const f = await api('GET', '/api/clientes/1'); return [f.combinados.nos.abertos.length, f.proximo_passo]; }")
    if f[0] or not f[1].startswith("Dar retorno"):
        falhas.append("%s: Só o combinado não fechou só o combinado: %s" % (nome, f))
    # revisor (22/12): com a tarefa junto, fechar só o combinado e o passo segue com um toque (Cumpri sem a tarefa); a tarefa fica aberta
    pg.evaluate("() => { localStorage.clear(); }")
    pg.goto(DEMO + "#/clientes/1")
    pg.reload()
    pg.wait_for_selector("[data-k=f-resolvido]")
    pg.click("[data-k=f-resolvido]")
    pg.click("[data-k=f-cumprir-dois]")
    pg.wait_for_selector("[data-k=f-cumprir]", state="detached")
    pg.wait_for_timeout(300)
    f = pg.evaluate("""async () => { const f = await api('GET', '/api/clientes/1');
        return [f.combinados.nos.abertos.length, f.proximo_passo.startsWith('Dar retorno'), f.tarefas.some(t => t.id === 12)]; }""")
    if f != [0, False, True]:
        falhas.append("%s: Cumpri sem a tarefa não fechou combinado e passo deixando a tarefa: %s" % (nome, f))
    if "Feito: o próximo passo e o combinado" not in pg.locator("#torrada").inner_text():
        falhas.append("%s: aviso do Cumpri sem a tarefa: %r" % (nome, pg.locator("#torrada").inner_text()))
    # usuária de teste (22/12): o Desfazer diz o botão que ela tocou e a pergunta volta
    pg.click("#torrada [data-k=desfazer]")
    pg.wait_for_selector("[data-k=f-cumprir-dois]")
    if "Desfeito: Cumpri sem a tarefa" not in pg.locator("#torrada").inner_text():
        falhas.append("%s: aviso do Desfazer: %r" % (nome, pg.locator("#torrada").inner_text()))
    # usuária de teste (22/12): o problema segue resolvido depois do Desfazer do Cumpri, e a tela não dizia
    if "O problema segue resolvido" not in pg.locator("#torrada").inner_text():
        falhas.append("%s: o Desfazer do Cumpri não diz que o problema segue resolvido: %r" % (nome, pg.locator("#torrada").inner_text()))
    # revisor (23/12): a tela afirma; confere que o problema segue mesmo resolvido
    if pg.evaluate("async () => !!(await api('GET', '/api/clientes/1')).problema_aberto"):
        falhas.append("%s: depois do Desfazer do Cumpri, o problema voltou a ficar aberto" % nome)
    # revisor (22/12): o Cumpri recusado (o passo mudou noutra aba) não deixa guardada a volta da pergunta
    pg.evaluate("() => { localStorage.clear(); }")
    pg.goto(DEMO + "#/clientes/1")
    pg.reload()
    pg.wait_for_selector("[data-k=f-resolvido]")
    pg.click("[data-k=f-resolvido]")
    pg.wait_for_selector("[data-k=f-cumprir-tudo]")
    pg.evaluate("async () => { await api('POST', '/api/clientes/1/proximo', { proximo_passo: 'Ligar na sexta', proximo_data: '2026-12-11' }); }")
    pg.click("[data-k=f-cumprir-tudo]")
    pg.wait_for_timeout(500)
    if "O próximo passo mudou" not in pg.locator("#torrada").inner_text():
        falhas.append("%s: o Cumpri recusado não avisou: %r" % (nome, pg.locator("#torrada").inner_text()))
    if pg.evaluate("CUMPRIR_VOLTA !== null"):
        falhas.append("%s: o Cumpri recusado deixou a volta da pergunta guardada" % nome)
    erros[:] = [x for x in erros if "409" not in x]  # a recusa do servidor é esperada aqui
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largura in (320, 390, 1280):
            rodar(b, largura, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Resolvido e Cumpri os dois fecham problema, combinado e passo em 2 toques, 320, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
