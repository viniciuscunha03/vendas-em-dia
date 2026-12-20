#!/usr/bin/env python3
"""Teste no Chromium (tarefa 11, etapa 2, sessão das 04h de 12/12), na demonstração, em 390 e 1280 px.

Na ficha do Mercado Sol, "Registrar a nota que o cliente deu" abre a folha; sem nota, o motivo aparece na folha;
nota 4 com o motivo salva e, em Tarefas, o grupo "Problemas abertos" passa a ter 2 itens (o da Aurora e o de ligar
para o Mercado Sol). Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_nota.py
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
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/clientes/5")
    pg.wait_for_selector("[data-k=f-nota]")
    caixa = pg.locator("[data-k=f-nota]").bounding_box()
    if not caixa or caixa["height"] < 44:
        falhas.append("%s: Registrar a nota menor que 44 px" % nome)
    pg.click("[data-k=f-nota]")
    pg.wait_for_selector("[data-k=nota-salvar]")
    pg.click("[data-k=nota-salvar]")
    if "de 0 a 10" not in pg.locator("#folha .erro-campo").inner_text():
        falhas.append("%s: sem nota, a folha não diz o que falta" % nome)
    pg.select_option("[data-k=nota-n]", "4")
    pg.fill("[data-k=nota-motivo]", "A entrega veio sem aviso.")
    pg.click("[data-k=nota-salvar]")
    pg.wait_for_timeout(600)
    # usuária de teste (13/12, cenário do detrator): Por que falar hoje diz que a nota baixa espera a ligação, sem rolar
    nb = pg.locator("[data-k=f-nota-baixa]")
    if not nb.count() or "nota 4 de 10" not in nb.inner_text() or "A entrega veio sem aviso" not in nb.inner_text():
        falhas.append("%s: Por que falar hoje não diz que a nota baixa espera a ligação" % nome)
    else:
        if "Prazo: até" not in nb.inner_text() or "Ligar até" in nb.inner_text():
            falhas.append("%s: o prazo da nota baixa devia dizer Prazo: até" % nome)
        cx = nb.bounding_box()
        if cx["y"] + cx["height"] > pg.viewport_size["height"]:
            falhas.append("%s: a nota baixa em Por que falar hoje fica abaixo da dobra" % nome)
    # usuária de teste (13/12): Registrar contato já vem em Ligação e diz que tira o Ligar da nota baixa
    pg.click("[data-k=f-registrar]")
    pg.wait_for_selector("[data-k=reg-salvar]")
    if not pg.locator("[data-k=reg-ligacao]").is_checked():
        falhas.append("%s: com a nota baixa esperando, Registrar contato devia vir em Ligação" % nome)
    if pg.locator("input[name=reg-res]:checked").count():
        falhas.append("%s: com a nota baixa esperando, o Respondeu não pode vir marcado" % nome)
    if "nota 4 de 10" not in (pg.locator("[data-k=reg-nota-baixa]").inner_text() if pg.locator("[data-k=reg-nota-baixa]").count() else ""):
        falhas.append("%s: Registrar contato não diz que a ligação tira o Ligar da nota baixa" % nome)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    pg.evaluate("location.hash='#/hoje'")
    pg.wait_for_timeout(1500)
    texto = pg.locator("main").inner_text()
    if "2 pendentes" not in texto.split("Problemas abertos", 2)[-1][:60]:
        falhas.append("%s: Problemas abertos devia ter 2 pendentes depois da nota 4: %s" % (nome, texto[:300]))
    # usuária de teste (13/12, "a nota baixa não sobe para o Agora"): feito o que é urgente, ela é a próxima, antes de
    # registrar as reuniões do mesmo horário
    ordem = pg.evaluate("""async () => { var l = [];
      for (var i = 0; i < 12; i++) { var D = montarDia(await api("GET", "/api/hoje")), x = proximaAcao(D); if (!x) break;
        l.push([x.it.titulo, x.it.prioridade]); if (/nota 4/.test(x.it.titulo)) break;
        var e = {}; e[x.it.id] = "feito"; await api("POST", "/api/hoje", { estados: e, rotulo: "teste" }); }
      return l; }""")
    if "nota 4" not in ordem[-1][0] or any(p != "urgente" for _, p in ordem[:-1]):
        falhas.append("%s: no Agora, a nota baixa devia vir logo depois dos urgentes: %s" % (nome, ordem))
    # revisor (12/12, 06h35): a ficha de quem pediu para não ser chamado (Feira Fina) cabe na tela do celular
    # revisor (13/12): depois de registrar a nota, a trava do pedido diz "Ainda não dá para pedir a nota"
    pg.goto(DEMO + "#/clientes/5")
    pg.wait_for_selector("[data-k=f-pedir-trava]")
    if not pg.locator("[data-k=f-pedir-trava]").inner_text().startswith("Ainda não dá para pedir a nota: "):
        falhas.append("%s: a trava do pedido de nota não começa por Ainda não dá para pedir a nota" % nome)
    pg.goto(DEMO + "#/clientes/20")
    pg.wait_for_selector("[data-k=f-nota]")
    pg.click("[data-k=f-nota]")
    pg.wait_for_selector("[data-k=nota-aviso]")
    if "fica só no histórico" not in pg.locator("[data-k=nota-aviso]").inner_text():
        falhas.append("%s: a folha da nota não avisa antes que quem pediu para não ser chamado fica sem ligação" % nome)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    largo_max = pg.evaluate("Math.max(...[...document.querySelectorAll('.ficha-col > *')].map(e => e.getBoundingClientRect().right))")
    if largo_max > pg.viewport_size["width"] + 1:
        falhas.append("%s: a ficha de quem pediu para não ser chamado passa da tela (%d px)" % (nome, largo_max))
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def checar(b):
    """Roda as checagens com o navegador já aberto e devolve as falhas (usado também por testes/navegador.py)."""
    falhas = []
    rodar(b, False, falhas)
    rodar(b, True, falhas)
    return falhas


def principal():
    import gerar_demo
    gerar_demo.gerar()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: nota do cliente na ficha vira item em Problemas abertos, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
