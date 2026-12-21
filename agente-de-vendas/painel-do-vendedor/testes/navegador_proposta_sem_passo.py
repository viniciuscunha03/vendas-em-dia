#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px: sobra de 19/12 (usuária de teste).

Depois de enviar a proposta a quem não tinha próximo passo, a ficha dizia "Nenhum próximo passo combinado", como se ela
tivesse esquecido, e a lista "Sem próximo passo". Agora as duas dizem que espera a proposta e o dia da cobrança em Tarefas.
Recusada, voltam ao texto de sempre.

Uso: python3 testes/navegador_proposta_sem_passo.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

MANDAR = """async () => { await api('POST', '/api/clientes/12/proposta/rascunho', {itens: [{codigo: 'SC-03', quantidade: 1000}], frete: '60,00',
    chegada: '2026-12-15', pagamento: 'Boleto em 28 dias', validade: '2026-12-30'});
    const cv = (await api('POST', '/api/clientes/12/proposta/email', {})).conversa_id;
    await api('POST', '/api/caixa/' + cv + '/enviar', {corpo: 'Segue a proposta.'});
    const f = await api('GET', '/api/clientes/12');
    if (f.proximo_passo) await api('POST', '/api/clientes/12/proximo', {feito: true}); }"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate(MANDAR)
    pg.evaluate("h => { location.hash = h; }", "#/clientes/12")
    pg.wait_for_selector("[data-k=f-passo-texto]")
    t = pg.inner_text("[data-k=f-passo-texto]")
    conferir(t == "Esperando a resposta da proposta", "a ficha não diz que espera a proposta: " + t)
    cob = pg.inner_text("[data-k=f-cobrar]") if pg.query_selector("[data-k=f-cobrar]") else ""
    conferir(cob.startswith("Se ") and cob.endswith(" não responder, a cobrança aparece em Tarefas em 14/12"), "a ficha não diz o dia da cobrança: " + cob)
    if not largo:  # revisor (20/12): no celular, a lista é outra tela
        pg.evaluate("h => { location.hash = h; }", "#/clientes")
        pg.wait_for_selector("[data-k='cli:12']")
    li = pg.inner_text("[data-k='cli:12']")
    conferir("Esperando a proposta, cobrar em 14/12" in li and "Sem próximo passo" not in li, "a lista não diz que espera: " + li)
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "a lista rola de lado")
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "a ficha rola de lado")
    # revisor (20/12): com passo marcado, a ficha ainda lembra a proposta sem resposta, embaixo do passo
    pg.evaluate("() => api('POST', '/api/clientes/12/proximo', {proximo_passo: 'Ligar para combinar a visita', proximo_data: '2026-12-10'})")
    pg.evaluate("h => { location.hash = h; }", "#/inicio")
    pg.wait_for_timeout(300)
    pg.evaluate("h => { location.hash = h; }", "#/clientes/12")
    pg.wait_for_selector("[data-k=f-cobrar-tambem]")
    tb = pg.inner_text("[data-k=f-cobrar-tambem]")
    conferir(tb == "Também: proposta sem resposta; Tarefas lembra de cobrar em 14/12", "com passo, a ficha não lembra a proposta: " + tb)
    # usuária de teste (20/12): na lista também; revisor (sobra de 20/12): no celular também, onde a lista é outra tela
    if not largo:
        pg.evaluate("h => { location.hash = h; }", "#/clientes")
        pg.wait_for_selector("[data-k='cli:12']")
    lp = pg.inner_text("[data-k='cli-proposta:12']") if pg.query_selector("[data-k='cli-proposta:12']") else ""
    conferir(lp == "Proposta sem resposta: cobrar em 14/12", "com passo, a lista não lembra a proposta: " + lp)
    li = pg.inner_text("[data-k='cli:12']")
    conferir(-1 < li.find("Ligar para combinar a visita") < li.find("Proposta sem resposta"), "na lista, falta o passo ou a proposta vem antes dele: " + li)
    conferir(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "com passo, a lista rola de lado")
    pg.evaluate("() => api('POST', '/api/clientes/12/proximo', {proximo_passo: '', proximo_data: ''})")
    nid = pg.evaluate("async () => { const r = await api('GET', '/api/propostas'); const x = r.esperando.concat(r.respondeu).find(i => i.contato_id === 12); return x && x.negocio_id; }")
    pg.evaluate("n => api('POST', '/api/negocios/' + n + '/proposta', {resultado: 'recusada', motivo: 'Preço'})", nid)
    pg.evaluate("h => { location.hash = h; }", "#/inicio")
    pg.wait_for_timeout(300)
    pg.evaluate("h => { location.hash = h; }", "#/clientes/12")
    pg.wait_for_selector("[data-k=f-passo-texto]")
    conferir(pg.inner_text("[data-k=f-passo-texto]") == "Nenhum próximo passo combinado", "recusada, ainda diz que espera a proposta")
    conferir(not pg.query_selector("[data-k=f-cobrar]"), "recusada, ainda fala da cobrança")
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
    print("Ficha depois da proposta enviada: tudo certo")


if __name__ == "__main__":
    main()
