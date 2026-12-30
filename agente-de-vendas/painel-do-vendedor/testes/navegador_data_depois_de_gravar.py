#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (tarefa 14, sobra da usuária de teste de 30/12).

Na revisão da reunião, ela muda a data de um combinado e toca em Confirmar todos. Antes, o campo gravado dizia só
"5 combinados" e a data nova sumia da tela: ela não sabia se a mudança tinha entrado.
Agora o campo gravado mostra cada combinado com o prazo, e a data nova aparece.

Uso: python3 testes/navegador_data_depois_de_gravar.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import contexto, vigiar  # noqa: E402
from testes.navegador_confirmar_e_ficha import abrir_revisao  # noqa: E402

DATA_NOVA = "2027-02-17"
ROTULO_NOVO = "até 17/2"


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, _ = vigiar(pg, "file://")
    abrir_revisao(pg, largo)
    if not pg.evaluate("document.querySelector('li.rev[data-campo=combinados]').classList.contains('aberto')"):
        pg.locator("button.rev-ver[data-k=ver-combinados]").click()
        pg.wait_for_timeout(300)
    # o primeiro combinado com campo de data recebe a data nova
    i = pg.evaluate("[...document.querySelectorAll('#pos-combinados input[type=date][id^=comb-d-]')].map(x => +x.id.slice(7))[0]")
    if i is None:
        falhas.append("%s: nenhum combinado com data para mudar" % nome)
        c.close()
        return
    texto = pg.locator("#comb-t-%d" % i).input_value()
    pg.locator("#comb-d-%d" % i).fill(DATA_NOVA)
    pg.locator("#comb-d-%d" % i).dispatch_event("change")
    pg.locator("[data-k=conf-combinados]").click()
    pg.wait_for_selector("li.rev.gravado[data-campo=combinados]", timeout=8000)
    pg.wait_for_timeout(300)
    gravado = pg.locator("li.rev.gravado[data-campo=combinados]").inner_text()
    if texto not in gravado or ROTULO_NOVO not in gravado:
        falhas.append("%s: depois de gravar, o campo não mostra o combinado com a data nova: %r" % (nome, gravado[:300]))
    # o que já foi gravado não se edita nem leva à conversa: a lista é só para ler
    if pg.locator("li.rev.gravado[data-campo=combinados] a, li.rev.gravado[data-campo=combinados] button").count():
        falhas.append("%s: o campo gravado ainda tem link ou botão" % nome)
    larga = pg.evaluate("document.documentElement.scrollWidth > innerWidth")
    if larga:
        falhas.append("%s: a página ficou mais larga que a tela" % nome)
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    pg.locator("li.rev.gravado[data-campo=combinados]").scroll_into_view_if_needed()
    pg.screenshot(path="/tmp/data-depois-de-gravar-%s.png" % nome)
    print("%s: %s" % (nome, " | ".join(gravado.split("\n")[:4])))
    c.close()


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("FALHOU:\n- " + "\n- ".join(falhas))
        sys.exit(1)
    print("OK: a data nova do combinado aparece depois de gravar")


if __name__ == "__main__":
    main()
