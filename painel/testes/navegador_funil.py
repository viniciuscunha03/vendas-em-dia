#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade do Funil, 09/12 20h), na demonstração.

Em 1280x800, 960x800 e 390x844, nos dois funis: todas as etapas aparecem sem rolar para o lado (nem a página nem o funil);
no computador as etapas ficam lado a lado (pelo menos 2 por linha); no celular uma lista por etapa, uma embaixo da outra;
o número de cada etapa diz o que é ("N negócio(s), R$ ..."); a cor de alerta só aparece em negócio sem movimento.

Uso: python3 testes/navegador_funil.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402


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
            for funil in ("lojistas", "consumidor"):
                pg.evaluate("location.hash = '#/funil'")
                pg.wait_for_selector(".funil")
                pg.locator("[data-k='funil-%s']" % funil).click()
                pg.wait_for_timeout(300)
                x = pg.evaluate("""() => { const f = document.querySelector('.funil');
                  const cols = [...document.querySelectorAll('.coluna')].map(c => { const r = c.getBoundingClientRect();
                    return { x: Math.round(r.left), dir: Math.round(r.right), y: Math.round(r.top), n: c.querySelectorAll('.card').length,
                      v: (c.querySelector('.col-cab .v') || {}).textContent || '' }; });
                  const urg = getComputedStyle(document.querySelector('.coluna')).getPropertyValue('--urgente');
                  return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                    fsw: f.scrollWidth, fcw: f.clientWidth, cols: cols,
                    alerta: [...document.querySelectorAll('.card .pa')].filter(e => !e.closest('.card.parado')).length }; }""")
                nome = "%d %s" % (w, funil)
                if x["sw"] > x["cw"] or x["fsw"] > x["fcw"] + 1:
                    falhas.append("%s: rola para o lado (página %d/%d, funil %d/%d)" % (nome, x["sw"], x["cw"], x["fsw"], x["fcw"]))
                if any(c["dir"] > w for c in x["cols"]):
                    falhas.append("%s: etapa passa da borda da tela" % nome)
                linha1 = [c for c in x["cols"] if c["y"] == x["cols"][0]["y"]]
                if w >= 900 and len(linha1) < 2:
                    falhas.append("%s: no computador as etapas não ficam lado a lado" % nome)
                if w < 900 and len(linha1) != 1:
                    falhas.append("%s: no celular as etapas não ficam uma embaixo da outra" % nome)
                for col in x["cols"]:
                    if col["n"] and not (("negócio" in col["v"]) and "R$" in col["v"]):
                        falhas.append("%s: o número da etapa não diz o que é: %r" % (nome, col["v"]))
                if x["alerta"]:
                    falhas.append("%s: aviso vermelho fora de negócio sem movimento" % nome)
            if erros or fora:
                falhas.append("%d: erros %s, rede %s" % (w, erros, fora))
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n" + "\n".join(falhas))
        sys.exit(1)
    print("OK: Funil sem rolar para o lado, etapas lado a lado no computador e uma embaixo da outra no celular,"
          " números com rótulo, alerta só em negócio parado. Lojistas e Consumidor em 1280, 960 e 390 px.")


if __name__ == "__main__":
    principal()
