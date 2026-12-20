#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade da Bem-estar, 09/12 21h), na demonstração.

Em 1280x800, 960x800 e 390x844: a tela não rola para o lado; três cartões (Seu dia, Dica do dia, Conversa),
com Seu dia primeiro; no máximo uma ação principal (botão cheio); botões com pelo menos 44 px;
a dica de uso não fica empilhada sobre a Dica do dia e volta, sem contar como vista, ao sair da tela.
Também força, só com dados fictícios, os estados "não cabe" (às 10h40, com tarefas para amanhã) e "fechamento do dia"
(às 18h30): uma ação principal só (Passar para amanhã ou Fechar o dia) e o tempo que resta não aparece duas vezes.

Uso: python3 testes/navegador_bem_estar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402


FORCAR = """(modo) => { if (!window._apiOriginal) window._apiOriginal = api;
  api = function (m, c, corpo) { return window._apiOriginal(m, c, corpo).then(function (x) {
    if (m === 'GET' && c === '/api/hoje' && modo === 'fecha') { x = JSON.parse(JSON.stringify(x)); x.agora = '18:30'; x.estado.fechado = null; }
    if (m === 'GET' && c === '/api/bem-estar' && modo === 'naocabe') { x = JSON.parse(JSON.stringify(x));
      x.dia = { cabe: false, precisa: 560, livre: 440, adiar: [{ id: 'f1', titulo: 'Rever catálogo fictício' }, { id: 'f2', titulo: 'Planilha de amostras' }] }; }
    return x; }); };
  location.hash = '#/inicio'; }"""


def estados(pg, nome):
    falhas = []
    for modo, acao in (("naocabe", "Passar para amanhã"), ("fecha", "Fechar o dia")):
        pg.evaluate(FORCAR, modo)
        pg.wait_for_selector("#titulo-tela")
        pg.evaluate("location.hash = '#/bem-estar'")
        pg.wait_for_selector(".bem-grade")
        pg.wait_for_timeout(300)
        x = pg.evaluate("""() => ({ dia: document.querySelector('.bem-dia').innerText,
          cheios: [...document.querySelectorAll('.bem .bt.cheio')].map(b => b.textContent),
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth })""")
        n = "%s %s" % (nome, modo)
        if x["cheios"] != [acao]:
            falhas.append("%s: ação principal esperada %r, veio %r" % (n, acao, x["cheios"]))
        if modo == "naocabe" and ("Não cabe" not in x["dia"] or "Termina em" in x["dia"]):
            falhas.append("%s: tempo repetido ou aviso faltando: %r" % (n, x["dia"]))
        if modo == "naocabe" and "7\u00a0h\u00a020" not in x["dia"]:
            falhas.append("%s: o tempo pode quebrar no meio da linha (sem espaço que não quebra)" % n)
        if modo == "fecha" and ("Fechamento do dia" not in x["dia"] or "Termina em" in x["dia"]):
            falhas.append("%s: fechamento fora do esperado: %r" % (n, x["dia"]))
        if x["sw"] > x["cw"]:
            falhas.append("%s: rola para o lado" % n)
        pg.screenshot(path=os.path.join(CAPTURAS, "bem-%s-%s.png" % (modo, nome)), full_page=True) if CAPTURAS else None
    pg.evaluate("() => { api = window._apiOriginal; location.hash = '#/inicio'; }")
    return falhas


CAPTURAS = os.environ.get("CAPTURAS")


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (960, 800), (390, 844)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_selector("#dica:not([hidden])")
            pg.evaluate("location.hash = '#/bem-estar'")
            pg.wait_for_selector(".bem-grade")
            pg.wait_for_timeout(300)
            x = pg.evaluate("""() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
              dica: !document.getElementById('dica').hidden,
              cartoes: [...document.querySelectorAll('.bem')].map(s => s.getAttribute('aria-label')),
              cheios: document.querySelectorAll('.bem .bt.cheio').length,
              baixos: [...document.querySelectorAll('.bem .bt')].filter(b => b.getBoundingClientRect().height < 44).map(b => b.textContent) })""")
            nome = str(w)
            if x["sw"] > x["cw"]:
                falhas.append("%s: rola para o lado (%d/%d)" % (nome, x["sw"], x["cw"]))
            if x["cartoes"] != ["Seu dia", "Dica do dia", "Conversa"]:
                falhas.append("%s: cartões fora do esperado: %r" % (nome, x["cartoes"]))
            if x["cheios"] > 1:
                falhas.append("%s: mais de uma ação principal (%d)" % (nome, x["cheios"]))
            if x["baixos"]:
                falhas.append("%s: botões com menos de 44 px: %r" % (nome, x["baixos"]))
            if x["dica"]:
                falhas.append("%s: dica de uso empilhada sobre a Dica do dia" % nome)
            falhas += estados(pg, nome)
            pg.evaluate("location.hash = '#/inicio'")
            try:
                pg.wait_for_selector("#dica:not([hidden])", timeout=3000)
            except Exception:
                falhas.append("%s: a dica de uso não voltou ao sair da Bem-estar" % nome)
            falhas += ["%s: erro na página: %s" % (nome, e) for e in erros]
            falhas += ["%s: pedido para fora: %s" % (nome, e) for e in fora]
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n- " + "\n- ".join(falhas))
        sys.exit(1)
    print("OK: Bem-estar sem rolar de lado, três cartões com Seu dia primeiro, uma ação principal, botões de 44 px, sem dica empilhada; estados não cabe e fechamento com uma ação só e sem tempo repetido (1280, 960, 390)")


if __name__ == "__main__":
    principal()
