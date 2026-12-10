import sys, json
sys.path.insert(0, "/home/claude/vendas-em-dia/painel")
from playwright.sync_api import sync_playwright
from testes.navegador import DEMO
OUT = "/tmp/claude-0/-home-claude-vendas-em-dia/c6f9c028-428b-59d9-b358-c833fbf5e5db/scratchpad/revisor/"
DESC = json.load(open("/home/claude/vendas-em-dia/painel/conectores/descricoes.json"))
falhas = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    casos = [(w, h, "light") for w, h in ((1280, 800), (960, 800), (900, 800), (390, 844), (360, 740))] + [(1280, 800, "dark"), (390, 844, "dark")]
    for w, h, tema in casos:
        c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900, locale="pt-BR", color_scheme=tema)
        pg = c.new_page(); pg.goto(DEMO); pg.wait_for_selector("#titulo-tela"); pg.wait_for_timeout(400)
        pg.evaluate("location.hash = '#/conexoes'"); pg.wait_for_selector(".cnx"); pg.wait_for_timeout(400)
        n = "%s-%d" % (tema, w)
        pg.screenshot(path=OUT + "conexoes-%s.png" % n, full_page=True)
        m = pg.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          cards: [...document.querySelectorAll('.cnx')].map(c => { const p = c.querySelector('.cnx-resumo'); const r = p.getBoundingClientRect(); const bt=c.querySelector('.bt').getBoundingClientRect();
            return {r: p.textContent, over: p.scrollWidth > p.clientWidth + 1, linhas: Math.round(r.height / parseFloat(getComputedStyle(p).lineHeight)), btw: Math.round(bt.width), bth: Math.round(bt.height), btin: bt.right <= c.getBoundingClientRect().right + 1 && bt.left >= c.getBoundingClientRect().left - 1, cor: getComputedStyle(p).color}; })})""")
        print(n, "sw/cw", m["sw"], m["cw"], [(k["linhas"], k["btw"], k["bth"], k["btin"], k["over"]) for k in m["cards"]], m["cards"][0]["cor"])
        for chave in ("pedidos", "email", "agenda", "mensageria", "crm_externo", "sugestoes"):
            pg.locator("[data-k='conectar-%s']" % chave).click(); pg.wait_for_selector("dialog[open]"); pg.wait_for_timeout(300)
            d = DESC[chave]
            txt = pg.locator("dialog[open]").inner_text()
            for t in d["le"] + d["grava"] + [d["ia"]] + d["passos"]:
                if t not in txt: falhas.append("%s %s falta: %s" % (n, chave, t))
            g = pg.evaluate("""() => { const dl = document.querySelector('dialog[open]'); const r = dl.getBoundingClientRect();
              const its = [...dl.querySelectorAll('button, a')].map(e => { const b = e.getBoundingClientRect(); return [e.textContent.trim().slice(0,20), Math.round(b.height), Math.round(b.width)]; });
              return {x: dl.scrollWidth > dl.clientWidth + 1, l: r.left, rr: r.right, vw: innerWidth, its}; }""")
            if g["x"] or g["l"] < 0 or g["rr"] > g["vw"] + 1: falhas.append("%s %s folha corta %s" % (n, chave, g))
            for it in g["its"]:
                if it[1] < 44: falhas.append("%s %s toque pequeno %s" % (n, chave, it))
            if chave in ("agenda", "sugestoes"):
                pg.screenshot(path=OUT + "folha-%s-%s.png" % (chave, n), full_page=False)
                pg.locator("dialog[open]").screenshot(path=OUT + "folha-inteira-%s-%s.png" % (chave, n))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        c.close()
print("\n".join(falhas) or "sem falhas na folha")
