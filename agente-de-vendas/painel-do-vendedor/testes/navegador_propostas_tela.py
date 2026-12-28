#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: tarefa 18, etapa 4 (decisão do Vini, 18/12 às 14h29).

1. A tela Propostas tem entrada no menu (no computador, na lateral; no celular, no Mais).
2. Ela mostra o que espera o cliente e, depois de guardar um rascunho, o que falta terminar.
3. Nova proposta pede o cliente pelo nome e abre a tela de montar, que volta para Propostas.
4. No Funil, o negócio Em conversa tem Enviar proposta (o de Proposta enviada não), e a montagem volta para o Funil.
5. Na Caixa, o e-mail que pede orçamento tem Montar proposta ao lado do Enviar; sem cliente ligado, pede o cliente antes.
6. Nada cortado, toques de 44 px, nenhum erro no console.

Uso: python3 testes/navegador_propostas_tela.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

FOTOS = os.environ.get("FOTOS")


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def ir(h):
        pg.evaluate("h => { location.hash = h; }", h)
        pg.wait_for_timeout(400)

    def cortes(sel):
        return pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)", sel)

    def pequenos(sel):
        return pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().height < 44 && e.offsetParent).map(e => e.dataset.k || e.textContent)", sel)

    def linhas_quebradas():  # revisor (27/12): no celular, "às 10:30" ia sozinho para a linha de baixo
        return pg.evaluate("""() => [...document.querySelectorAll('[data-k=pr-respondeu] .pr-lin .b')].filter(e =>
          e.getBoundingClientRect().height > parseFloat(getComputedStyle(e).lineHeight) * 1.5).map(e => e.textContent)""")

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    # 1. entrada no menu
    if largo:
        conferir(pg.locator("[data-k=lat-propostas]").count() == 1, "a lateral não tem Propostas")
        pg.wait_for_selector(".w-dia")
        conferir(not pg.locator("[data-k=w-propostas]").is_visible(), "o atalho de Propostas do Início aparece no computador")
        pg.click("[data-k=lat-propostas]")
    else:
        conferir(pg.locator("[data-k=aba-propostas]").count() == 0, "a barra de baixo ganhou uma oitava aba")
        conferir(pg.locator("#abas .aba").count() == 7, "a barra de baixo não tem 7 abas")
        # 24/12 (usuária de teste, 23/12): achável sem abrir o menu, num toque no Início
        pg.wait_for_selector("[data-k=w-propostas]")
        conferir(pg.locator("[data-k=w-propostas]").is_visible(), "o Início do celular não mostra o atalho de Propostas")
        pg.click("[data-k=w-propostas]")
    pg.wait_for_selector("[data-k=pr-nova]")
    conferir(pg.inner_text("#titulo-tela") == "Propostas", "o menu não abriu a tela Propostas")
    # 2. o que espera o cliente
    conferir(pg.inner_text("[data-k=pr-resumo]") == "2 propostas com resposta do cliente", "o resumo do topo: " + pg.inner_text("[data-k=pr-resumo]"))
    esp = pg.inner_text("[data-k=pr-respondeu]")
    # usuária de teste (24/12): diz quando respondeu; a hora desempata quem respondeu antes (usuária de teste, 27/12)
    conferir("Bistrô do Vale" in esp and "Enviada em 24/11. Respondeu\u00a0ontem,\u00a019:02" in esp, "o Bistrô não aparece em respondeu: " + esp)
    conferir(not linhas_quebradas(), "a situação de quem respondeu quebra linha: %s" % linhas_quebradas())
    conferir(pg.locator("[data-k=pr-esperando]").count() == 0, "quem respondeu aparece esperando o cliente")
    t, l = pg.locator("#titulo-tela").bounding_box(), pg.locator("[data-k=pr-nova]").bounding_box()
    conferir(abs(t["x"] - l["x"]) < 4, "o botão Nova proposta não começa na linha do título")
    conferir(pg.locator("[data-k=pr-terminar]").count() == 0, "aparece o que terminar sem rascunho nenhum")
    if FOTOS:
        pg.screenshot(path="%s/propostas-%s.png" % (FOTOS, nome))
    # usuária de teste (27/12): do Bistrô, um toque abre o que ele respondeu, na Caixa
    lin = pg.locator("[data-k=pr-respondeu] .pr-lin").first.bounding_box()
    pg.mouse.click(lin["x"] + lin["width"] / 2, lin["y"] + lin["height"] / 2)
    pg.wait_for_selector("[data-k=pr-resposta]")
    conferir(not pequenos("[data-k=pr-resposta]"), "Ver a resposta menor que 44 px")
    # usuária de teste (27/12): "e-mail dele" na Camila; a frase não diz o gênero
    conferir(pg.inner_text("[data-k=pr-resposta]").find(" dele ") < 0, "Ver a resposta diz dele: " + pg.inner_text("[data-k=pr-resposta]"))
    # usuária de teste (27/12): no celular "Ver a resposta" quebrava em duas linhas e a janelinha passava da borda
    if not largo:
        for w in (390, 360, 320):
            pg.set_viewport_size({"width": w, "height": 844})
            pg.wait_for_timeout(100)
            medida = pg.evaluate("""() => ({
              fora: [...document.querySelectorAll('dialog .opcao, dialog .opcao span')].filter(e => {
                const r = e.getBoundingClientRect(); return r.right > innerWidth + 0.5 || r.left < -0.5; }).map(e => e.textContent),
              quebra: [...document.querySelectorAll('dialog .opcao > span:first-child')].filter(e =>
                e.getClientRects().length > 1 || e.getBoundingClientRect().height > parseFloat(getComputedStyle(e).lineHeight) * 1.5).map(e => e.textContent)})""")
            conferir(not medida["fora"], "em %d px a janelinha passa da borda: %s" % (w, medida["fora"][:3]))
            conferir(not medida["quebra"], "em %d px o nome da opção quebra linha: %s" % (w, medida["quebra"]))
            conferir(not pequenos("dialog .opcao"), "em %d px opção menor que 44 px" % w)
        pg.set_viewport_size({"width": 390, "height": 844})
        pg.wait_for_timeout(100)
    vr = pg.locator("[data-k=pr-resposta]").bounding_box()
    pg.mouse.click(vr["x"] + vr["width"] / 2, vr["y"] + vr["height"] / 2)
    pg.wait_for_timeout(400)
    conferir(pg.evaluate("() => location.hash") == "#/caixa/1" and "Dúvida sobre a proposta" in pg.inner_text("main"),
             "Ver a resposta não abriu o e-mail do Bistrô: %s" % pg.evaluate("() => location.hash"))
    ir("#/propostas")
    pg.wait_for_selector("[data-k=pr-nova]")
    # 3. Nova proposta: escolhe pelo nome, sem acento, e abre a tela de montar
    pg.click("[data-k=pr-nova]")
    pg.wait_for_selector("[data-k=np-q]")
    pg.fill("[data-k=np-q]", "rogerio")
    pg.wait_for_timeout(200)
    conferir("Nenhum cliente" in pg.inner_text("[data-k=np-lista]"), "quem pediu para não ser chamado aparece na Nova proposta")
    pg.fill("[data-k=np-q]", "ninho")
    pg.wait_for_timeout(200)
    alvo = pg.locator("[data-k=np-lista] a")
    conferir(alvo.count() == 1 and "Loja Ninho" in alvo.first.inner_text(), "a busca por ninho não achou só a Loja Ninho")
    conferir(not pequenos("[data-k=np-lista] a, [data-k=np-q]"), "toque pequeno na Nova proposta")
    alvo.first.click()
    pg.wait_for_selector("[data-k=pt-guardar]")
    conferir(pg.inner_text("[data-k=voltar]").strip() == "Propostas", "a montagem não volta para Propostas")
    pg.click("[data-k=pt-guardar]")
    pg.wait_for_timeout(400)
    conferir(pg.inner_text("[data-k=voltar]").strip() == "Propostas", "depois de guardar, a montagem esqueceu de onde veio")
    pg.click("[data-k=voltar]")
    pg.wait_for_selector("[data-k=pr-terminar]")
    ter = pg.inner_text("[data-k=pr-terminar]")
    conferir("Loja Ninho" in ter and "Rascunho guardado às" in ter, "o rascunho não aparece para terminar: " + ter)
    conferir(pg.inner_text("[data-k=pr-resumo]") == "3 propostas: 1 para terminar, 2 com resposta do cliente", "o resumo depois do rascunho: " + pg.inner_text("[data-k=pr-resumo]"))
    # revisor (26/12): os casos que a base fictícia não mostra (vazio, singular, esperando na frase)
    for args, esperado in (([0, 0, 0], "Nenhuma proposta em aberto"), ([0, 0, 1], "1 proposta esperando o cliente"),
                           ([1, 0, 0], "1 proposta para terminar"),
                           ([1, 1, 2], "4 propostas: 1 para terminar, 1 com resposta do cliente, 2 esperando o cliente")):
        dito = pg.evaluate("a => resumoPropostas(a[0], a[1], a[2])", args)
        conferir(dito == esperado, "resumo do topo com %s: %s" % (args, dito))
    conferir("Sem itens" in ter and "R$ 0,00" not in ter, "o rascunho vazio da Ninho diz zero reais: " + ter)
    conferir(not cortes(".pr-lin .nome, .pr-lin .q, .pr-lin .b"), "cortado na tela Propostas: %s" % cortes(".pr-lin .nome, .pr-lin .q, .pr-lin .b"))
    conferir(not pequenos("[data-k=pr-nova], .pr-lin"), "toque pequeno na tela Propostas: %s" % pequenos("[data-k=pr-nova], .pr-lin"))
    # 4. Funil: Enviar proposta só no negócio Em conversa
    ir("#/funil")
    pg.wait_for_selector("[data-negocio='1']")
    conferir(pg.locator("[data-k='neg-prop:1']").count() == 1, "o negócio Em conversa da Aurora não tem Enviar proposta")
    conferir(pg.locator("[data-k='neg-prop:3']").count() == 0, "o negócio com proposta enviada tem Enviar proposta")
    conferir(pg.locator("[data-k='neg-prop:7']").count() == 1, "o negócio Novo contato da Loja Ninho não tem Enviar proposta")
    conferir(not pequenos("[data-k^='neg-prop']"), "Enviar proposta do Funil menor que 44 px")
    pg.locator("[data-k='neg-prop:1']").scroll_into_view_if_needed()
    pg.click("[data-k='neg-prop:1']")
    pg.wait_for_selector("[data-k=pt-guardar]")
    conferir("Empório Aurora" in pg.inner_text(".sub-topo") and pg.inner_text("[data-k=voltar]").strip() == "Funil", "do Funil, a montagem não é da Aurora ou não volta ao Funil")
    # 5. Caixa: o pedido de orçamento
    ir("#/caixa/3")
    pg.wait_for_selector("[data-k=enviar]")
    conferir(pg.locator("[data-k=conv-proposta]").count() == 0, "o e-mail da data da entrega oferece proposta")
    ir("#/caixa/2")
    pg.wait_for_selector("[data-k=conv-proposta]")
    conferir(pg.get_attribute("[data-k=conv-proposta]", "href") == "#/proposta/7", "a tabela nova da Rita não leva à proposta dela")
    pg.click("[data-k=conv-proposta]")
    pg.wait_for_selector("[data-k=pt-guardar]")
    conferir(pg.inner_text("[data-k=voltar]").strip() == "Caixa", "da Caixa, a montagem não volta para a Caixa")
    # usuária de teste (19/12): o aviso das datas aparece na hora, junto delas; frete em branco é a definir
    conferir(pg.inner_text(".pt-soma").find("A definir") >= 0, "frete em branco não diz A definir")
    pg.fill("[data-k=pt-chegada]", "2026-12-20")
    pg.keyboard.press("Tab")
    pg.fill("[data-k=pt-validade]", "2026-12-15")
    pg.keyboard.press("Tab")
    pg.wait_for_selector(".pt-cond [data-k=pt-datas]")
    conferir("antes da chegada" in pg.inner_text("[data-k=pt-datas]"), "o aviso das datas não aparece junto delas")
    pg.wait_for_timeout(300)
    av, pe = pg.locator("[data-k=pt-datas]").bounding_box(), pg.locator(".pe-fixo").bounding_box()
    conferir(av and pe and av["y"] + av["height"] <= pe["y"] and av["y"] >= 0, "o aviso das datas fica escondido atrás do Total")
    pg.click("[data-k=voltar]")
    pg.wait_for_selector("[data-k=conv-proposta]")
    conferir(pg.evaluate("() => location.hash") == "#/caixa/2", "voltar não abriu o e-mail da Rita")
    ir("#/caixa/6")
    pg.wait_for_selector("[data-k=conv-proposta]")
    b_env, b_pro = pg.locator("[data-k=enviar]").bounding_box(), pg.locator("[data-k=conv-proposta]").bounding_box()
    conferir(b_env and b_pro and abs(b_env["y"] - b_pro["y"]) < 4, "Montar proposta não fica ao lado do Enviar")
    conferir(b_pro and b_pro["height"] >= 44 and b_pro["y"] + b_pro["height"] <= pg.viewport_size["height"], "Montar proposta pequeno ou fora da tela")
    pg.click("[data-k=conv-proposta]")
    pg.wait_for_selector("#ligar-q")
    conferir("de qual cliente" in pg.inner_text("dialog"), "sem cliente ligado, não pergunta de qual cliente é")
    pg.fill("#ligar-q", "loja flor")
    pg.wait_for_selector("[data-k=ligar-vazio]")
    conferir("entra pelo Bling" in pg.inner_text("[data-k=ligar-vazio]"), "a busca vazia não diz o que fazer com quem não é cliente")
    caixa = pg.evaluate("() => { return parseFloat(getComputedStyle(document.querySelector('[data-k=ligar-vazio]')).paddingLeft); }")
    conferir(caixa >= 12, "o aviso da busca vazia fica colado na borda: %s px" % caixa)
    pg.keyboard.press("Escape")
    # revisor (27/12): uma semana depois, a resposta diz o dia; e a resposta de hoje diz a hora, sem quebrar a linha
    pg.evaluate("() => api('POST', '/api/relogio', {dias: 7})")
    ir("#/inicio")
    ir("#/propostas")
    pg.wait_for_selector("[data-k=pr-respondeu]")
    esp = pg.inner_text("[data-k=pr-respondeu]")
    conferir("Enviada em 24/11. Respondeu\u00a0em\u00a006/12" in esp, "uma semana depois, a resposta não diz o dia: " + esp)
    conferir(not linhas_quebradas(), "uma semana depois, a situação quebra linha: %s" % linhas_quebradas())
    # com o nome do negócio na frente (duas propostas do mesmo cliente) pode ir a duas linhas, mas "Respondeu hoje, 10:30" fica junto
    # com qualquer tamanho de nome do negócio na frente, "Respondeu hoje, 10:30" nunca se parte
    partidos = pg.evaluate("""() => { const b = document.querySelector('[data-k=pr-respondeu] .pr-lin .b'), t = b.firstChild;
      const resto = t.textContent.slice(t.textContent.indexOf('Respondeu')).replace(/em\\u00a0[0-9\\/]+/, 'hoje,\\u00a010:30'), ruins = [];
      for (let n = 0; n < 60; n++) {
        t.textContent = 'Proposta ' + 'de Natal '.repeat(n).slice(0, n) + '. Enviada em 24/11. ' + resto;
        const r = document.createRange(); r.setStart(t, t.textContent.indexOf('Respondeu')); r.setEnd(t, t.textContent.length);
        if (new Set([...r.getClientRects()].map(x => Math.round(x.top))).size > 1) ruins.push(t.textContent);
      }
      return ruins; }""")
    conferir(not partidos, "a resposta de hoje se parte em duas linhas: %s" % partidos[:1])
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Tela Propostas: tudo certo")


if __name__ == "__main__":
    main()
