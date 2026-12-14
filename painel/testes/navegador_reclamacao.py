"""Sobra da tarefa 11 (usuária de teste, 13/12): registrar a reclamação pela ficha. Na demonstração, em 390 e 1280 px:
na ficha do Mercado Sol, "Registrar reclamação" (alvo de 44 px) abre a folha; sem texto, o erro aparece na folha; com
texto, salva, o aviso diz o prazo e a ficha passa a mostrar o problema aberto. Sem erro e sem rede para fora.

Uso: python3 testes/navegador_reclamacao.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/clientes/5")
    pg.wait_for_selector("[data-k=f-problema]")
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    caixa = pg.locator("[data-k=f-problema]").bounding_box()
    if not caixa or caixa["height"] < 44 - 0.5:
        falhas.append("%s: Registrar reclamação com menos de 44 px: %s" % (nome, caixa))
    pg.click("[data-k=f-problema]")
    pg.wait_for_selector("[data-k=problema-texto]")
    pg.click("[data-k=problema-salvar]")
    pg.wait_for_timeout(200)
    if "Escreva o que aconteceu" not in pg.locator("dialog").inner_text():
        falhas.append("%s: sem texto, a folha não diz o que falta" % nome)
    pg.fill("[data-k=problema-texto]", "A caixa chegou amassada.")
    pg.click("[data-k=problema-salvar]")
    pg.wait_for_timeout(500)
    aviso = pg.locator("#torrada").inner_text() if pg.locator("#torrada").count() else ""
    if "Problema registrado: resolver até" not in aviso:
        falhas.append("%s: o aviso não diz o prazo: %r" % (nome, aviso))
    if "A caixa chegou amassada." not in pg.locator("main").inner_text():
        falhas.append("%s: a ficha não mostra o problema aberto" % nome)
    if erros or fora:
        falhas.append("%s: erros %s, rede %s" % (nome, erros, fora))
    c.close()


def principal():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("FALHOU:\n" + "\n".join(falhas))
        sys.exit(1)
    print("OK: a reclamação registrada na ficha vira problema aberto, com prazo no aviso, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
