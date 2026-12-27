"""Caixa: resposta com uma frase pessoal (tarefa 19, usuária de teste em 22/12).

O e-mail sai inteiro e a cópia guardada perde a parte pessoal. O aviso dizia "...ficou sem a parte pessoal: Caio Rezende",
e o nome no fim parecia ser o que saiu; agora o nome vem logo depois do "E-mail enviado". No computador o aviso sumia em
7 segundos, curto para um texto longo: aviso longo fica mais (uns 70 ms por letra, até 15 segundos). Desde 27/12 o aviso
fica na tela da conversa; o texto não some e o Desfazer fica esse mesmo tempo.

Na demonstração, em 1280x800: responde ao Caio com uma frase pessoal e uma de negócio, confere o texto do aviso, que o Desfazer
ainda está na tela aos 8 segundos, e que a conversa mostra a marca no lugar da frase pessoal. Sem erro na página.

E-mail que chega com parte pessoal (usuária de teste, 23/12): em 390 de largura e 844, 740 e 667 de altura, no e-mail da Camila, a linha embaixo usa as mesmas
palavras da marca ("trecho pessoal descartado"), para não parecer outra coisa, e tem letra de texto (16 px), não miúda.
Ela começa por "Aviso do painel", vem antes do texto da cliente, com um traço embaixo e em cor suave, para não parecer
escrita por ela; cabe na largura do celular e a caixa da resposta não a cobre ao abrir a conversa.

Uso: python3 testes/navegador_aviso_email_pessoal.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TEXTO = "Oi, Caio. Desejo melhoras na cirurgia. Dá sim para começar com metade da quantidade."


def celular(nav, erros, altura):
    """O e-mail da Camila aberto no celular, nesta altura de tela: o aviso do painel e o pedido dela à vista."""
    falhas = []
    cel = nav.new_page(viewport={"width": 390, "height": altura})
    cel.on("pageerror", lambda e: erros.append(str(e)))
    cel.goto(DEMO + "#/caixa")
    cel.get_by_text("Kit presente de Natal").first.click()
    linha = cel.locator("[data-k=msg-pessoal]")
    linha.wait_for()
    cel.wait_for_timeout(300)  # a subida da mensagem acontece no quadro seguinte ao desenho
    texto = linha.inner_text()
    if "trecho pessoal descartado" not in texto or "Gmail" not in texto:
        falhas.append("a linha do e-mail que chega não usa as palavras da marca: %r" % texto)
    if not texto.startswith("Aviso do painel"):
        falhas.append("a linha não diz que é do painel: %r" % texto)
    if linha.evaluate("e => getComputedStyle(e).borderBottomStyle") != "solid":
        falhas.append("a linha não tem o traço que a separa do texto da cliente")
    if not linha.evaluate("e => !!(e.nextElementSibling && e.nextElementSibling.classList.contains('corpo'))"):
        falhas.append("a linha não vem antes do texto da cliente")
    if linha.evaluate("e => getComputedStyle(e).color") != cel.evaluate(
            "() => { const p = document.createElement('p'); p.style.color = 'var(--suave)'; document.body.append(p);"
            " const c = getComputedStyle(p).color; p.remove(); return c; }"):
        falhas.append("a linha não está na cor suave do design system")
    # revisor (23/12): em cima, no meio e embaixo da linha e do texto da cliente, em telas mais baixas também
    for alvo, nome in ((linha, "a linha"), (cel.locator(".msg:not(.minha) .corpo").last, "o pedido da cliente")):
        coberta = alvo.evaluate("e => { const r = e.getBoundingClientRect(), x = r.left + r.width / 2;"
                                " return [r.top + 2, r.top + r.height / 2, r.bottom - 2].some(y => { const a = document.elementFromPoint(x, y);"
                                " return !(a && e.contains(a)); }); }")
        if coberta:
            falhas.append("em 390x%d, a caixa da resposta cobre %s ao abrir a conversa" % (altura, nome))
    if linha.evaluate("e => e.scrollWidth > e.clientWidth || e.getBoundingClientRect().right > innerWidth"):
        falhas.append("a linha estoura a largura do celular")
    tamanho = linha.evaluate("e => getComputedStyle(e).fontSize")
    if tamanho != "16px":
        falhas.append("a linha do e-mail que chega está com letra de %s" % tamanho)
    # usuária de teste (23/12): na conversa da Rita, a página subia demais e o começo do pedido ficava sob o topo fixo
    cel.goto(DEMO + "#/caixa")
    cel.wait_for_timeout(300)
    cel.mouse.wheel(0, 2000)  # como ela fez: rolou a lista até a Rita antes de abrir
    cel.wait_for_timeout(300)
    cel.get_by_text("Tabela nova?").first.click()
    cel.locator(".msg:not(.minha) .corpo").last.wait_for()
    cel.wait_for_timeout(300)
    # revisor (23/12): o começo e também o fim do pedido dela, acima da caixa da resposta
    escondidos = cel.locator(".msg:not(.minha) .corpo").last.evaluate(
        "e => { const r = e.getBoundingClientRect(), x = r.left + r.width / 2;"
        " return [['começo', r.top + 2], ['fim', r.bottom - 2]].filter(([n, y]) => { const a = document.elementFromPoint(x, y);"
        " return !(a && e.contains(a)); }).map(([n]) => n); }")
    for parte in escondidos:
        falhas.append("em 390x%d, o %s do pedido da Rita fica escondido ao abrir a conversa" % (altura, parte))
    cel.close()
    return falhas


def main():
    falhas, erros = [], []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 1280, "height": 800})
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(DEMO + "#/caixa/1")
        pg.wait_for_selector("[data-k=enviar]")
        pg.fill("#resposta", TEXTO)
        pg.click("[data-k=enviar]")
        # desde 27/12 o aviso do Enviar fica na tela da conversa também no computador (não cobre o Abrir a próxima)
        pg.wait_for_selector("[data-k=conv-aviso]")
        aviso = pg.inner_text("[data-k=conv-aviso] span")
        if not aviso.startswith("E-mail enviado (simulação): Caio Rezende. O e-mail saiu inteiro"):
            falhas.append("aviso fora da ordem: " + aviso)
        pg.wait_for_timeout(8000)
        if not pg.locator("[data-k=conv-aviso-desfazer]").is_visible():
            falhas.append("o Desfazer do aviso longo sumiu antes de 8 segundos")
        corpos = pg.locator(".msg.minha .corpo").all_inner_texts()
        if not corpos or "cirurgia" in corpos[-1] or "[trecho pessoal descartado]" not in corpos[-1]:
            falhas.append("a conversa não mostra a cópia sem a parte pessoal: %r" % corpos[-1:])
        for altura in (844, 740, 667):
            falhas += celular(nav, erros, altura)
        nav.close()
    falhas += ["erro na página: " + e for e in erros]
    for f in falhas:
        print("  FALHOU:", f)
    print("aviso do e-mail com parte pessoal:", "OK" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
