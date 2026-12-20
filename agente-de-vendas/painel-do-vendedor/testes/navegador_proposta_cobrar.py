#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: tarefa 18, etapa 3 (acompanhamento com limite).

1. Proposta vencida, em Tarefas: a linha leva para rever a proposta, nunca para marcar como feita.
2. A caixa da linha abre as saídas (Cobrei, sem resposta ou Respondeu; Encerrar ou Esperar mais; Rever ou Encerrar), nunca decide sozinha.
   Depois de 3 cobranças sem resposta, a linha pergunta se encerra.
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
    conferir(marca.get_attribute("aria-haspopup") == "dialog", "a caixa da vencida não abre as saídas")
    linha = pg.inner_text("#itens-b-propostas")
    conferir("venceu em 10/12" in linha and "reveja" in linha, "a linha da vencida: " + linha)
    conferir(not cortes(pg), "cortado: %s" % cortes(pg))
    if FOTOS:
        pg.screenshot(path="%s/proposta-vencida-%s.png" % (FOTOS, nome))
    pg.evaluate(AGORA, iid)
    textos = pg.evaluate("() => [...document.querySelectorAll('#agora-teste .agora-botoes button')].map(b => b.textContent)")
    conferir(textos == ["Rever proposta", "Encerrar", "Depois"], "botões da vencida: %s" % textos)
    conferir(not pg.locator("#agora-teste [data-k=ag-msg]").count(), "a vencida oferece mensagem pronta para cobrar")
    pg.evaluate("() => document.getElementById('agora-teste').remove()")
    # revisor (18/12): a caixa abre Rever ou Encerrar; Rever leva à proposta, Encerrar resolve (fica no dia como feita)
    marca.click()
    pg.wait_for_selector("[data-k=pr-encerrar]")
    conferir(pg.locator("[data-k=pr-rever]").count() == 1, "a folha da vencida sem Rever a proposta")
    pg.wait_for_timeout(500)
    if FOTOS:
        pg.screenshot(path="%s/proposta-vencida-folha-%s.png" % (FOTOS, nome))
    pg.click("[data-k=pr-rever]")
    pg.wait_for_function("() => location.hash === '#/proposta/12'")
    abrir_bloco(pg)
    pg.click("[data-k='marca:%s']" % iid)
    pg.click("[data-k=pr-encerrar]")
    # sobra fechada em 19/12 (usuária de teste): encerrada, a linha fica no dia como feita, e não some
    pg.wait_for_function("() => H.D.todos.some(i => i.acao.tipo === 'rever_proposta' && i.estado === 'feito')")
    pg.evaluate("() => { location.hash = '#/clientes/12'; }")
    pg.wait_for_selector("[data-k=f-proposta-enviada]")
    conferir("encerrada em 11/12" in pg.inner_text("[data-k=f-proposta-enviada]"), "a ficha não diz que a proposta foi encerrada: " + pg.inner_text("[data-k=f-proposta-enviada]"))
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()

    # 2. depois de 3 cobranças
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    nid = pg.evaluate(ENVIAR, "2027-01-30")
    # usuária de teste (18/12): a caixa da linha não faz "Respondeu" sozinha; Sem resposta faz lembrar de novo
    pg.evaluate(RELOGIO, 7)
    abrir_bloco(pg)
    pg.click("[data-k='marca:c-12']")
    pg.wait_for_selector("[data-k=pr-respondeu]")
    pg.wait_for_timeout(500)
    if FOTOS:
        pg.screenshot(path="%s/proposta-cobrar-folha-%s.png" % (FOTOS, nome))
    pg.click("[data-k=pr-sem]")
    pg.wait_for_function("() => H.D.todos.some(i => i.id === 'c-12' && i.estado === 'sem_resposta')")
    for dia in (14, 21):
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
    pg.click("[data-k='marca:%s']" % iid)
    pg.wait_for_selector("[data-k=pr-encerrar]")
    pg.click("[data-k=pr-esperar]")
    pg.wait_for_function("() => /volta a aparecer em 7 dias/.test(document.body.textContent)")
    pg.evaluate(RELOGIO, 30)
    pg.evaluate("() => { location.hash = '#/hoje'; }")
    pg.wait_for_selector("[data-k=topo-fechar]")
    conferir(not pg.evaluate("() => H.D.todos.some(i => i.acao.tipo === 'decidir_proposta')"), "depois de Esperar mais, a decisão volta no dia seguinte")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()


def linha_juntada(b, largo, falhas):
    """Revisor (18/12): na Aurora, a proposta vai na frente do retorno; a caixa dessa linha também abre as saídas."""
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/hoje")
    pg.wait_for_selector("[data-k=topo-fechar]")
    pg.evaluate(ENVIAR.replace("/clientes/12/", "/clientes/1/").replace("clientes/12'", "clientes/1'"), "2027-01-30")
    pg.evaluate(RELOGIO, 7)
    bid = pg.evaluate("() => { var it = H.D.todos.filter(i => i.id === 'c-1')[0]; return it && /^Proposta sem resposta/.test(it.motivo) ? H.D.blocoDe(it).id : null; }")
    if not bid:
        falhas.append("%s: a linha da Aurora não leva a proposta" % nome)
        c.close()
        return
    if not pg.locator("#itens-%s li" % bid).first.is_visible():
        pg.click("[data-k='bloco:%s']" % bid)
    pg.click("[data-k='marca:c-1']")
    pg.wait_for_selector("[data-k=pr-sem]")
    pg.click("[data-k=pr-sem]")
    pg.wait_for_function("() => H.D.todos.some(i => i.id === 'c-1' && i.estado === 'sem_resposta')")
    if erros or fora:
        falhas.append("%s: erros na página: %s %s" % (nome, erros, fora))
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
            linha_juntada(b, largo, falhas)
        b.close()
    for f in falhas:
        print(f)
    if falhas:
        sys.exit(1)
    print("Cobrança da proposta: tudo certo")


if __name__ == "__main__":
    main()
