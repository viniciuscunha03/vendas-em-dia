#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: a pergunta única na ficha com problema aberto (sobra de 19/12).

A Bia manda WhatsApp para a Aurora, que tem problema aberto. Antes, a ficha fazia até três perguntas sobre o mesmo assunto
(passo, combinado, problema) e o Resolvido sumia com a pergunta do passo. Agora pergunta uma vez só, no alto, com o que
fecha junto: "Resolvi tudo" fecha o problema e o passo num toque, com Desfazer; "Só o problema" deixa a pergunta do passo.
Toques de 44 px, nada rolando de lado.

Uso: python3 testes/navegador_resolve_ou_resolvido.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def mandar_whatsapp(pg):
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-problema-aberto]")
    pg.click("[data-k=f-whats]")
    pg.wait_for_selector("[data-k=wa-abrir]")
    pg.click("[data-k=wa-abrir]")
    pg.wait_for_selector("[data-k=wa-mandei]")
    pg.click("[data-k=wa-mandei]")
    pg.wait_for_selector("[data-k=f-junto]")


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    mandar_whatsapp(pg)
    t = pg.inner_text("[data-k=f-junto]")
    conferir("Problema:" in t and "Próximo passo:" in t and "Combinado:" in t, "a pergunta não diz o que fecha junto: " + t)
    conferir(pg.locator("[data-k=f-passo-feito]").count() == 0 and pg.locator("[data-k=f-cumprir]").count() == 0
             and pg.locator("[data-k=f-resolvido]").count() == 0, "ainda há outra pergunta ou outro Resolvido na ficha")
    for sel in ("[data-k=f-junto-sim]", "[data-k=f-junto-problema]", "[data-k=f-junto-nao]"):
        conferir(pg.locator(sel).bounding_box()["height"] >= 44, "toque menor que 44 px: " + sel)
    vis = pg.evaluate("""() => { var r = document.querySelector('[data-k=f-junto-sim]').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }""")
    conferir(vis, "o Resolvi tudo não fica à vista depois do Mandei")
    # revisor (20/12): no celular a pergunta nascia sob o topo fixo; o ponto do meio da frase tem de ser a própria frase
    frase = pg.evaluate("""() => { var p = document.querySelector('[data-k=f-junto] > p'), r = p.getBoundingClientRect(),
        t = document.elementFromPoint(r.left + 20, r.top + r.height / 2); return !!t && p.contains(t); }""")
    conferir(frase, "a pergunta fica escondida (sob o topo ou fora da tela) depois do Mandei")
    conferir(pg.locator("[data-k=f-problema-aberto] .tx-prob").count() == 0, "o texto do problema aparece duas vezes")
    # sobra da usuária de teste (20/12): ao lado da pergunta, o Desfazer do aviso não dizia o que desfaz
    conferir(pg.inner_text("#torrada [data-k=desfazer]") == "Desfazer o Mandei", "o Desfazer do aviso não diz que desfaz o Mandei")
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "a ficha rola de lado")
    # usuária de teste (20/12): logo depois do Mandei, o mais provável é Ainda não; o destaque é dele, não do Resolvi tudo
    conferir("contorno" in (pg.get_attribute("[data-k=f-junto-nao]", "class") or "")
             and "contorno" not in (pg.get_attribute("[data-k=f-junto-sim]", "class") or ""), "depois do Mandei, o destaque não está no Ainda não")
    conferir(pg.evaluate("document.querySelector('[data-k=f-junto] .cumprir-bts').firstElementChild.dataset.k") == "f-junto-nao",
             "depois do Mandei, o Ainda não em destaque não vem primeiro")
    pg.screenshot(path="/tmp/junto-%s.png" % nome)
    pg.click("[data-k=f-junto-sim]")
    pg.wait_for_function("!document.querySelector('[data-k=f-junto]')")
    conferir(pg.locator("[data-k=f-problema-aberto]").count() == 0, "Resolvi tudo não fechou o problema")
    conferir(pg.locator("[data-k=f-passo-feito]").count() == 0, "Resolvi tudo deixou a pergunta do passo")
    conferir("Resolvido: o problema, o próximo passo e o combinado" in pg.inner_text("body"), "o aviso não diz o que foi resolvido")
    pg.click("text=Desfazer")
    pg.wait_for_selector("[data-k=f-problema-aberto]")
    c.close()

    c = contexto(b, largo)
    pg = c.new_page()
    mandar_whatsapp(pg)
    pg.click("[data-k=f-junto-problema]")
    pg.wait_for_function("!document.querySelector('[data-k=f-junto]')")
    conferir(pg.locator("[data-k=f-problema-aberto]").count() == 0, "Só o problema não fechou o problema")
    # usuária de teste (20/12): depois do Só o problema, nenhuma pergunta a mais; o aviso lembra o combinado aberto
    conferir(pg.locator("[data-k=f-passo-feito]").count() == 0 and pg.locator("[data-k=f-cumprir]").count() == 0, "Só o problema ainda faz outra pergunta")
    conferir("Ainda aberto: Verificar a entrega atrasada" in pg.inner_text("body"), "o aviso não lembra o combinado aberto")
    c.close()

    # revisor (21/12): o caminho contrário; depois de Registrar contato (a conversa aconteceu), o destaque é do Resolvi tudo
    c = contexto(b, largo)
    pg = c.new_page()
    pg.goto(DEMO + "#/clientes/1")
    pg.wait_for_selector("[data-k=f-problema-aberto]")
    pg.click("[data-k=f-registrar]")
    pg.locator("input[name=reg-res][value=respondeu]").check()
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("[data-k=f-junto]")
    conferir("contorno" in (pg.get_attribute("[data-k=f-junto-sim]", "class") or "")
             and pg.evaluate("document.querySelector('[data-k=f-junto] .cumprir-bts').firstElementChild.dataset.k") == "f-junto-sim",
             "depois de Registrar contato, o destaque não está no Resolvi tudo, primeiro")
    # usuária de teste (21/12): no celular, o aviso cobria o Marcar para do passo sugerido que vem em seguida
    pg.click("[data-k=f-junto-sim]")
    pg.wait_for_selector("[data-k=f-seguinte-marcar]")
    pg.wait_for_timeout(300)
    conferir(pg.evaluate("""() => { const b = document.querySelector('[data-k=f-seguinte-marcar]').getBoundingClientRect();
        const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return !!e && !!e.closest('[data-k=f-seguinte-marcar]'); }"""),
             "o aviso tapa o Marcar para do passo sugerido")
    c.close()
    # revisor (20/12): com o topo mais alto que de costume, a pergunta ainda nasce inteira abaixo dele
    c = contexto(b, largo)
    pg = c.new_page()
    pg.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); "
                       "s.textContent = '.topo{padding-bottom:160px}'; document.head.appendChild(s); })")
    mandar_whatsapp(pg)
    pg.wait_for_timeout(300)
    conferir(pg.evaluate("""() => { var p = document.querySelector('[data-k=f-junto] > p'), r = p.getBoundingClientRect(),
        t = document.elementFromPoint(r.left + 20, r.top + r.height / 2); return !!t && p.contains(t); }"""),
             "com o topo mais alto, a pergunta fica sob ele depois do Mandei")
    c.close()
    conferir(not erros, "erros no console: %s" % erros)
    conferir(not fora, "pedidos para fora: %s" % fora)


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
    print("Pergunta única com problema aberto: tudo certo")


if __name__ == "__main__":
    main()
