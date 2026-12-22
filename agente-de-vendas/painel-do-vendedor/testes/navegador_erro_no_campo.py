"""Agenda, Novo evento (tarefa 19, usuária de teste em 22/12): título com parte pessoal é recusado, e o aviso aparecia
longe do Título, perto do Salvar (no celular, meia tela abaixo). Agora o aviso vai para baixo do campo citado, que fica
marcado e com o foco; o que ela digitou continua no campo.

Na demonstração, em 390x844 e 1280x800: abre o Novo evento, escreve um título com parte pessoal, toca em Salvar e confere.
Sem erro na página.

Uso: python3 testes/navegador_erro_no_campo.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")


def main():
    falhas, erros = [], []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for nome, w, h in (("celular", 390, 844), ("computador", 1280, 800)):
            pg = nav.new_page(viewport={"width": w, "height": h})
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.goto(DEMO + "#/agenda")
            pg.wait_for_selector("#titulo-tela")
            pg.evaluate("folhaNovoEvento('2026-12-08')")
            pg.wait_for_selector("[data-k=nv-titulo]")
            pg.fill("[data-k=nv-titulo]", "Visita Joana, voltou da cirurgia")
            pg.click("[data-k=nv-salvar]")
            pg.wait_for_selector(".erro-campo:not(:empty)")
            r = pg.evaluate("""() => { var t = document.querySelector('[data-k=nv-titulo]'), e = document.querySelector('.erro-campo');
              return { foco: document.activeElement === t, marcado: t.getAttribute('aria-invalid'), valor: t.value,
                       logo_abaixo: t.parentNode.nextElementSibling === e, texto: e.textContent,
                       descrito: t.getAttribute('aria-describedby') === e.id }; }""")
            if r["texto"] != "Tire a parte pessoal do título: o painel não guarda dado sensível.":
                falhas.append("%s: aviso %r" % (nome, r["texto"]))
            if not (r["foco"] and r["marcado"] == "true" and r["logo_abaixo"] and r["descrito"]):
                falhas.append("%s: o aviso não ficou junto do Título marcado e com foco (%r)" % (nome, r))
            if r["valor"] != "Visita Joana, voltou da cirurgia":
                falhas.append("%s: o título digitado se perdeu" % nome)
            # revisor (22/12): o erro seguinte, que não fala de um campo, volta para perto do Salvar e o Título sai marcado
            pg.fill("[data-k=nv-titulo]", "Visita Joana")
            pg.fill("[data-k=nv-ini]", "11:00")
            pg.fill("[data-k=nv-fim]", "10:30")
            pg.click("[data-k=nv-salvar]")
            pg.wait_for_function("document.querySelector('.erro-campo').textContent.indexOf('fim') >= 0")
            r = pg.evaluate("""() => { var t = document.querySelector('[data-k=nv-titulo]'), e = document.querySelector('.erro-campo');
              return { marcado: t.getAttribute('aria-invalid'), descrito: t.getAttribute('aria-describedby'),
                       perto_do_salvar: e.nextElementSibling === document.querySelector('[data-k=nv-salvar]') }; }""")
            if r != {"marcado": None, "descrito": None, "perto_do_salvar": True}:
                falhas.append("%s: o erro seguinte ficou embaixo do Título (%r)" % (nome, r))
            pg.fill("[data-k=nv-fim]", "11:30")
            pg.click("[data-k=nv-salvar]")
            pg.wait_for_selector("#torrada:not([hidden])")
            if "Evento salvo" not in pg.inner_text("#torrada"):
                falhas.append("%s: depois de corrigir, o evento não salvou" % nome)
            pg.close()
        nav.close()
    falhas += ["erro na página: " + e for e in erros]
    for f in falhas:
        print("  FALHOU:", f)
    print("aviso junto do campo:", "OK" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
