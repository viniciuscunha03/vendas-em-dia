#!/usr/bin/env python3
"""Estado guardado por uma versão antiga da demonstração (sem uma tabela nova) não pode quebrar as telas.

Erro visto pelo Vini em 21/12: ao abrir, o Início mostrava "Pedido inválido". O navegador dele guardava o estado de uma
versão anterior, sem a tabela de combinados. Agora a demonstração recomeça do zero nesse caso.

Uso: python3 testes/navegador_estado_antigo.py
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TELAS = ["inicio", "hoje", "caixa", "agenda", "reunioes", "clientes", "funil", "propostas", "numeros"]


def main():
    erros = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(DEMO)
        pg.wait_for_timeout(1200)
        # tira uma tabela do estado guardado, como numa versão antiga, e abre de novo
        pg.evaluate("""() => { const k = Object.keys(localStorage).find(c => c.startsWith('vendas-em-dia:demo'));
            const s = JSON.parse(localStorage.getItem(k)); delete s.t.combinados; delete s.seq.combinados;
            localStorage.setItem(k, JSON.stringify(s)); }""")
        avisos = []
        pg.on("console", lambda m: avisos.append(m.text) if "nválido" in m.text else None)
        pg.reload()
        pg.wait_for_timeout(1500)
        for t in TELAS:
            alvo = pg.locator("[data-k=lat-%s]" % t)
            if not alvo.count():
                erros.append("sem a tela " + t)
                continue
            alvo.first.click()
            pg.wait_for_timeout(500)
            if "Pedido inválido" in pg.inner_text("body"):
                erros.append(t + ": Pedido inválido")
        if avisos:
            erros.append("console: " + avisos[0][:200])
        nav.close()
    print(json.dumps({"erros": erros}, ensure_ascii=False))
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
