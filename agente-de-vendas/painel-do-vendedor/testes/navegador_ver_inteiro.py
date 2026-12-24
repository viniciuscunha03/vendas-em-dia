"""Usuária de teste (23/12): em tela baixa a caixa da resposta fica menor e a sugestão aparecia cortada. Quando o texto não cabe,
a linha da origem mostra "Ver inteiro" (alvo de 44 px, dentro da tela), que abre o texto inteiro numa folha; quando cabe, não
aparece. Confere na demonstração em 1280x600, 1280x900, 390x667, 390x844 e 320x568, sem erro na página.

Uso: python3 testes/navegador_ver_inteiro.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TAMANHOS = ((1280, 600), (1280, 900), (390, 667), (390, 844), (320, 568))
MEDIR = """() => { const t = document.querySelector('#resposta'), v = document.querySelector('[data-k=conv-ver-inteiro]');
  if (!t) return null;
  const r = v && !v.hidden ? v.getBoundingClientRect() : null;
  return {cortado: t.scrollHeight > t.clientHeight + 2, botao: !!r, alt: r ? r.height : 0, dentro: r ? r.right <= innerWidth + 0.5 && r.left >= 0 : true}; }"""


def main():
    erros, cortadas = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in TAMANHOS:
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.on("pageerror", lambda e: erros.append("erro na página: %s" % e))
            pg.route("http*://**", lambda r: r.abort())
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_timeout(300)
            if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
                pg.click("[data-k=dica-pular]")
            ids = [c["id"] for g in pg.evaluate("() => api('GET', '/api/caixa')")["grupos"] for c in g["conversas"]]
            for cid in ids:
                pg.evaluate("id => location.hash = '#/caixa/' + id", cid)
                pg.wait_for_timeout(400)
                r = pg.evaluate(MEDIR)
                if not r:
                    continue
                onde = "%dx%d, conversa %s" % (w, h, cid)
                if r["cortado"] != r["botao"]:
                    erros.append("%s: texto %s e Ver inteiro %s" % (onde, "cortado" if r["cortado"] else "inteiro", "à vista" if r["botao"] else "escondido"))
                if r["botao"]:
                    cortadas += 1
                    if r["alt"] < 44 or not r["dentro"]:
                        erros.append("%s: Ver inteiro com %d px ou fora da tela" % (onde, r["alt"]))
                    pg.click("[data-k=conv-ver-inteiro]")
                    pg.wait_for_selector("[data-k=conv-texto-inteiro]")
                    if pg.inner_text("[data-k=conv-texto-inteiro]").strip() != pg.input_value("#resposta").strip():
                        erros.append("%s: a folha não mostra o texto da caixa" % onde)
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(200)
            pg.close()
        b.close()
    if not cortadas:
        erros.append("nenhuma conversa com o texto cortado: o teste não conferiu o Ver inteiro")
    for e in erros:
        print("FALHA:", e)
    if erros:
        sys.exit(1)
    print("OK: Ver inteiro aparece só com o texto cortado e mostra o texto todo (%d casos), em 5 tamanhos de tela." % cortadas)


if __name__ == "__main__":
    main()
