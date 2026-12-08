"""Tarefa 9 no navegador (demonstração, 390 px): "Cliente escreveu" em 1 toque e "Respondeu?" em 1 toque.
Uso: python3 testes/navegador_cliente_escreveu.py [pasta-das-capturas]"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")


def main(pasta=None):
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 390, "height": 844})
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.route("http*://**", lambda r: r.abort())
        pg.goto(DEMO + "#/clientes/10")
        pg.wait_for_selector("[data-k=f-escreveu]")
        caixa = pg.locator("[data-k=f-escreveu]").bounding_box()
        assert caixa["height"] >= 44, caixa
        pg.click("[data-k=f-escreveu]")  # 1 toque
        pg.wait_for_selector(".espera-f")
        texto = pg.locator(".espera-f").inner_text()
        assert "Espera marcada por você" in texto, texto
        assert "leu" not in texto.lower(), texto
        if pasta:
            pg.screenshot(path=os.path.join(pasta, "t9-espera-390.png"), full_page=False)
        # envia pelo WhatsApp (fluxo de sempre) e a pergunta aparece na ficha
        pg.click("[data-k=f-whats]")
        pg.click("[data-k=wa-abrir]")
        pg.click("[data-k=wa-mandei]")
        pg.wait_for_selector("[data-k=f-resp-sim]")
        for k in ("sim", "nao", "depois"):
            assert pg.locator("[data-k=f-resp-%s]" % k).bounding_box()["height"] >= 44
        if pasta:
            pg.screenshot(path=os.path.join(pasta, "t9-respondeu-390.png"), full_page=False)
        pg.click("[data-k=f-resp-sim]")  # 1 toque
        pg.wait_for_selector("[data-k=f-escreveu]")
        assert not erros, erros
        nav.close()
    print("OK: Cliente escreveu em 1 toque e Respondeu? em 1 toque, 390 px, demonstração.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
