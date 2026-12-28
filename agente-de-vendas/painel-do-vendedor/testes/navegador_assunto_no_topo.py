#!/usr/bin/env python3
"""Teste no Chromium, na demonstração (usuária de teste, idade 3 e 28/12): no celular, ao abrir a conversa a página sobe até
a mensagem e o assunto sumia atrás do topo. O assunto fica no topo fixo, à vista, uma vez só na tela; a mensagem começa abaixo
do topo; o Enviar continua à vista. As abas da lista (Responder, Aguardando, Outros) cabem. Em 320x844, 320x667, 390x667 e 390x844, em todas as conversas da Caixa.

Uso: python3 testes/navegador_assunto_no_topo.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

MEDIR = """() => {
  const t = document.querySelector('.topo').getBoundingClientRect(), a = document.querySelector('[data-k=conv-assunto-topo]');
  const h2 = document.querySelector('.leitor-conv .conv-assunto'), env = document.querySelector('[data-k=enviar]');
  const ms = [...document.querySelectorAll('.leitor-conv .msg:not(.minha)')], m = ms.length ? ms[ms.length - 1].getBoundingClientRect() : null;
  const ra = a ? a.getBoundingClientRect() : null;
  return {assunto: a ? a.textContent : null, h2: h2 ? h2.textContent : null, h2Visivel: !!h2 && h2.getBoundingClientRect().height > 2,
          noTopo: !!ra && ra.top >= 0 && ra.bottom <= t.bottom + 1, msgTop: m ? m.top : null, topo: t.bottom,
          envBot: env ? env.getBoundingClientRect().bottom : null, alto: innerHeight,
          /* revisor (28/12): o "Espera há..." à vista: dentro do topo, ou abaixo dele */
          espera: [...document.querySelectorAll('.selo.espera')].filter(e => e.getBoundingClientRect().height > 2).map(e => {
            const r = e.getBoundingClientRect(); return {txt: e.textContent, dentro: !!e.closest('.topo'), top: r.top}; }),
          /* revisor (28/12, sessão das 10h): dois selos no topo ficavam colados */
          colados: (() => { const s = [...document.querySelectorAll('.topo .chips .selo')].map(e => e.getBoundingClientRect());
            return s.slice(1).some((r, i) => Math.abs(r.top - s[i].top) < 2 && r.left - s[i].right < 2); })()};
}"""


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in ((320, 844), (320, 667), (390, 667), (390, 844)):
            c = contexto(b, False)
            pg = c.new_page()
            pg.set_viewport_size({"width": w, "height": h})
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO + "#/caixa")
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_selector(".segs")
            # usuária de teste (28/12): em 320 px a aba Outros da lista da Caixa cortava
            larg = pg.evaluate("() => { const s = document.querySelector('.segs'); return [s.scrollWidth, s.clientWidth]; }")
            if larg[0] > larg[1] + 1:
                falhas.append("%dx%d: as abas da Caixa não cabem (%s)" % (w, h, larg))
            # revisor (28/12): com o espaço menor, nenhuma aba de faixa fica abaixo de 44 px (Caixa, Agenda, Funil, Números)
            for tela in ("#/caixa", "#/agenda", "#/funil", "#/numeros"):
                pg.evaluate("h => { location.hash = h; }", tela)
                pg.wait_for_timeout(500)
                peq = pg.evaluate("""() => [...document.querySelectorAll('.segs .seg')].filter(e => e.offsetParent).filter(e => {
                    const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).map(e => e.textContent)""")
                if peq:
                    falhas.append("%dx%d, %s: aba menor que 44 px: %s" % (w, h, tela, peq))
            pg.evaluate("location.hash = '#/caixa'")
            pg.wait_for_selector(".segs")
            ids = pg.evaluate("async () => (await api('GET', '/api/caixa')).grupos[0].conversas.map(c => c.id)")
            for cid in ids:
                pg.evaluate("i => { location.hash = '#/caixa/' + i; }", cid)
                pg.wait_for_selector("[data-k=enviar]")
                pg.wait_for_timeout(500)
                m = pg.evaluate(MEDIR)
                nome = "%dx%d, conversa %s" % (w, h, cid)
                if not m["assunto"] or m["assunto"] != m["h2"] or not m["noTopo"]:
                    falhas.append("%s: o assunto não está no topo: %r" % (nome, m))
                if m["h2Visivel"]:
                    falhas.append("%s: o assunto aparece duas vezes" % nome)
                if m["msgTop"] is not None and m["msgTop"] < m["topo"] - 1:
                    falhas.append("%s: o começo da mensagem fica atrás do topo" % nome)
                visiveis = [x for x in m["espera"] if x["dentro"] or x["top"] >= m["topo"]]
                if len(m["espera"]) > 1 or (m["espera"] and not visiveis):
                    falhas.append("%s: o Espera há fica atrás do topo ou aparece duas vezes: %r" % (nome, m["espera"]))
                if m["colados"]:
                    falhas.append("%s: selos do topo colados um no outro" % nome)
                if m["envBot"] is None or m["envBot"] > m["alto"]:
                    falhas.append("%s: o Enviar fora da tela" % nome)
            for e in erros:
                falhas.append("%dx%d: console: %s" % (w, h, e))
            for u in fora:
                falhas.append("%dx%d: rede para fora: %s" % (w, h, u))
            c.close()
        b.close()
    if falhas:
        print("Assunto no topo: %d problema(s)" % len(falhas))
        for f in falhas:
            print(" - " + f)
        sys.exit(1)
    print("Assunto no topo: tudo certo")


if __name__ == "__main__":
    main()
