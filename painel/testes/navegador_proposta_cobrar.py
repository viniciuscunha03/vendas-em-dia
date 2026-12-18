#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: tarefa 18, etapa 3 (acompanhamento com limite).

1. Proposta vencida, em Tarefas: a linha leva para rever a proposta, nunca para marcar como feita.
2. Depois de 3 cobranças sem resposta: a linha pergunta se encerra; a caixa da linha é "Esperar mais" e diz quando volta.
3. No cartão Agora, a decisão tem Encerrar, Esperar mais e Depois, sem "Sem resposta"; a vencida tem Rever proposta.
4. Nada cortado e sem erro na página.

Uso: python3 testes/navegador_proposta_cobrar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

FOTOS = os.environ.get("FOTOS")
ENVIAR = """async validade => { await api('POST', '/api/clientes/12/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: 1000}], frete: '60,00',
  chegada: '2026-12-08', pagamento: 'Boleto em 28 dias', validade: validade});
  var cv = (await api('POST', '/api/clientes/12/proposta/email', {})).conversa_id;
  await api('POST', '/api/caixa/' + cv + '/enviar', {corpo: 'Segue a proposta.'});
  return (await api('GET', '/api/clientes/12')).negocios[0].id; }"""
RELOGIO = "d => { window.BackendDemo.tratarSincrono('POST', '/api/relogio', {dias: d}); return atualizar(); }"
COBRAR = "() => window.BackendDemo.tratarSincrono('POST', '/api/hoje', {estados: {'c-12': 'sem_resposta'}})"
# o cartão Agora mostra o item escolhido pela tela; para conferir os botões, o teste o desenha com a linha da proposta
AGORA = """iid => { var it = H.D.todos.filter(i => i.id === iid)[0], b = H.D.blocoDe(it), antes = proximaAcao;
  proximaAcao = () => ({it: it, b: b});
  try { var card = cartaoAgora(H.D, null); } finally { proximaAcao = antes; }
  card.id = 'agora-teste'; document.querySelector('main').prepend(card); }"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def abrir_bloco(pg):
        pg.evaluate("() => { location.hash = '#/hoje'; }")
        pg.wait_for_selector("[data-k='bloco:b-propostas']")
        if not pg.locator("#itens-b-propostas li").first.is_visible():
            pg.click("[data-k='bloco:b-propostas']")
        pg.wait_for_selector("#itens-b-propostas li")
        pg.locator("#itens-b-propostas").scroll_into_view_if_needed()

    def cortes(pg):
        return pg.evaluate("() => [...document.querySelectorAll('#itens-b-propostas .t, #agora-teste button')]"
                           ".filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)")

    # 1. vencida
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    nid = pg.evaluate(ENVIAR, "2026-12-10")
    pg.evaluate(RELOGIO, 4)
    abrir_bloco(pg)
    iid = "v-%d" % nid
    marca = pg.locator("[data-k='marca:%s']" % iid)
    conferir(marca.get_attribute("role") is None, "a vencida ainda se marca como feita")
    conferir("Rever a proposta" in (marca.get_attribute("aria-label") or ""), "a caixa da vencida não diz Rever a proposta")
    linha = pg.inner_text("#itens-b-propostas")
    conferir("venceu em 10/12" in linha and "reveja" in linha, "a linha da vencida: " + linha)
    conferir(not cortes(pg), "cortado: %s" % cortes(pg))
    if FOTOS:
        pg.screenshot(path="%s/proposta-vencida-%s.png" % (FOTOS, nome))
    marca.click()
    pg.wait_for_function("() => location.hash === '#/proposta/12'")
    pg.evaluate("() => { location.hash = '#/hoje'; }")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(AGORA, iid)
    textos = pg.evaluate("() => [...document.querySelectorAll('#agora-teste .agora-botoes button')].map(b => b.textContent)")
    conferir(textos == ["Rever proposta", "Depois"], "botões da vencida: %s" % textos)
    conferir(not pg.locator("#agora-teste [data-k=ag-msg]").count(), "a vencida oferece mensagem pronta para cobrar")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()

    # 2. depois de 3 cobranças
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    nid = pg.evaluate(ENVIAR, "2027-01-30")
    for dia in (7, 14, 21):
        pg.evaluate(RELOGIO, dia)
        pg.evaluate(COBRAR)
    pg.evaluate(RELOGIO, 28)
    abrir_bloco(pg)
    iid = "v-%d" % nid
    linha = pg.inner_text("#itens-b-propostas")
    conferir("Encerrar a proposta? 3 cobranças sem resposta" in linha, "a linha da decisão: " + linha)
    conferir(not cortes(pg), "cortado: %s" % cortes(pg))
    if FOTOS:
        pg.screenshot(path="%s/proposta-decidir-%s.png" % (FOTOS, nome))
    pg.evaluate(AGORA, iid)
    textos = pg.evaluate("() => [...document.querySelectorAll('#agora-teste .agora-botoes button')].map(b => b.textContent)")
    conferir(textos == ["Encerrar", "Esperar mais", "Depois"], "botões da decisão: %s" % textos)
    alvos = pg.evaluate("() => [...document.querySelectorAll('#agora-teste .agora-botoes button')].map(b => b.getBoundingClientRect().height)")
    conferir(all(h >= 44 for h in alvos), "botão menor que 44 px: %s" % alvos)
    conferir(not cortes(pg), "cortado no cartão: %s" % cortes(pg))
    pg.evaluate("() => document.getElementById('agora-teste').remove()")
    marca = pg.locator("[data-k='marca:%s']" % iid)
    conferir("Esperar mais" in (marca.get_attribute("aria-label") or ""), "a caixa da decisão não diz Esperar mais")
    marca.click()
    pg.wait_for_function("() => /volta a aparecer em 7 dias/.test(document.body.textContent)")
    pg.evaluate(RELOGIO, 30)
    pg.evaluate("() => { location.hash = '#/hoje'; }")
    pg.wait_for_selector("[data-k=topo-fechar]")
    conferir(not pg.evaluate("() => H.D.todos.some(i => i.acao.tipo === 'decidir_proposta')"), "depois de Esperar mais, a decisão volta no dia seguinte")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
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
    print("Cobrança da proposta: tudo certo")


if __name__ == "__main__":
    main()
