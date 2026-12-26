#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 px e em 1280 px (usuária de teste, sobra de 25/12).

Depois de Registrar contato na ficha, o contato novo aparece na linha do tempo sem ela precisar rolar: a tela leva até ele,
e ele fica inteiro acima do que é preso no pé (barra de baixo e aviso de feito).

Uso: python3 testes/navegador_registrar_ve_linha.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_passo_da_reuniao import pedir  # noqa: E402

TEXTO = "Conversamos sobre o pedido de janeiro"

MEDIR = """t => {
  const li = [...document.querySelectorAll('section[aria-label="Linha do tempo"] .ev-t')].find(x => x.textContent.includes(t));
  if (!li) return null;
  const r = li.getBoundingClientRect();
  /* o que fica preso no pé tapa o fim da tela: o contato tem de acabar acima disso */
  let piso = innerHeight;
  document.querySelectorAll('body *').forEach(e => { const s = getComputedStyle(e);
    if ((s.position === 'fixed' || s.position === 'sticky') && e.offsetParent !== null || s.position === 'fixed') {
      const q = e.getBoundingClientRect(); if (q.height && q.top > innerHeight / 2 && q.top < piso && q.width > innerWidth / 3) piso = q.top; } });
  return {topo: Math.round(r.top), fim: Math.round(r.bottom), piso: Math.round(piso)};
}"""


def main():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            c = contexto(b, largo)
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO + "#/clientes")
            pg.wait_for_timeout(300)
            cid = pedir(pg, "GET", "/api/clientes")["dados"]["clientes"][0]["id"]
            pg.goto(DEMO + "#/clientes/%d" % cid)
            pg.wait_for_selector("[data-k=f-registrar]")
            pg.wait_for_timeout(300)
            pg.click("[data-k=f-registrar]")
            pg.wait_for_selector("[data-k=reg-salvar]")
            pg.check("[data-k=reg-res-respondeu]")
            pg.fill("[data-k=reg-texto]", TEXTO)
            pg.fill("[data-k=reg-passo]", "")
            pg.fill("[data-k=reg-data]", "")
            pg.click("[data-k=reg-salvar]")
            pg.wait_for_timeout(900)
            m = pg.evaluate(MEDIR, TEXTO)
            onde = "%d px" % (1280 if largo else 390)
            if not m:
                falhas.append("%s: o contato novo não apareceu na linha do tempo" % onde)
            elif m["topo"] < 0 or m["fim"] > m["piso"]:
                falhas.append("%s: depois de registrar, o contato novo fica fora da tela (de %d a %d; tela útil até %d)" % (onde, m["topo"], m["fim"], m["piso"]))
            if m and not pg.evaluate("t => { const li = document.querySelector('section[aria-label=\"Linha do tempo\"] .ev-t'); return !!li && li.textContent.includes(t) && li.classList.contains('ev-novo'); }", TEXTO):
                falhas.append("%s: o contato novo não fica marcado como novo" % onde)
            # revisor (26/12): cliente com problema aberto; depois de registrar, a pergunta "resolve tudo isto?" tem de ficar à vista
            pg.goto(DEMO + "#/clientes/1")
            pg.wait_for_selector("[data-k=f-registrar]")
            pg.wait_for_timeout(300)
            pg.click("[data-k=f-registrar]")
            pg.wait_for_selector("[data-k=reg-salvar]")
            pg.check("[data-k=reg-res-respondeu]")
            pg.fill("[data-k=reg-texto]", "Falamos da entrega")
            pg.click("[data-k=reg-salvar]")
            pg.wait_for_timeout(900)
            q = pg.evaluate("() => { const e = document.querySelector('[data-k=f-junto], [data-k=f-passo-feito], [data-k=f-cumprir]'); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), innerHeight]; }")
            if not q:
                falhas.append("%s: o cliente 1 não abriu pergunta depois de registrar; o teste não prova nada" % onde)
            elif q[0] < 0 or q[1] > q[2]:
                falhas.append("%s: a pergunta depois de registrar ficou fora da tela (de %d a %d; tela de %d)" % (onde, q[0], q[1], q[2]))
            if erros or fora:
                falhas.append("%s: erros na página: %s %s" % (onde, erros, fora))
            c.close()
        b.close()
    print("\n".join(falhas) if falhas else "Registrar e ver na linha do tempo: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
