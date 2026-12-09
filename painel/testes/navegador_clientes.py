"""Módulo Clientes (tarefa 14) na demonstração e no aplicativo, sem rede para fora.

(a) a lista começa pelo grupo "Retorno atrasado", do mais atrasado ao menos;
(b) em 1280 px, ao abrir Clientes, a ficha do mais atrasado já aparece;
(c) na ficha estão Registrar contato, WhatsApp, Tarefa e Antes de ligar;
(d) em 390 px a lista ocupa a tela e 1 toque abre a ficha.
Uso: python3 testes/navegador_clientes.py"""
import os
import sys
import tempfile
import threading

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
ACOES = (("[data-k=f-registrar]", "Registrar contato"), ("[data-k=f-whats]", "WhatsApp"),
         ("[data-k=f-tarefa]", "Tarefa"), ("[data-k=f-antes]", "Antes de ligar"))


def iniciar_app():
    from servidor.http_local import Servidor
    from servidor.montar import montar
    from servidor.seguranca import Guarda
    db = tempfile.mktemp(suffix=".db")
    p = montar(caminho_db=db)
    s = Servidor(p, Guarda(p.reg, iteracoes=1000), porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, db


def ids_da_lista(pg):
    return [int(k.split(":")[1]) for k in pg.eval_on_selector_all("main a.cli", "xs => xs.map(x => x.dataset.k)")]


def conferir(pg, base, nome, largo):
    f = []
    tam = "1280" if largo else "390"
    pg.goto(base)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    r = pg.evaluate("() => api('GET', '/api/clientes')")["clientes"]
    atr = [x for x in r if x["atrasado"] and not x["encerrado"]]
    if not atr:
        return ["%s %s: nenhum cliente com retorno atrasado nos dados" % (nome, tam)]
    datas = [x["proximo_data"] or "9999" for x in atr]
    if datas != sorted(datas):
        f.append("%s %s: atrasados fora de ordem: %s" % (nome, tam, datas))
    pg.goto(base + "#/clientes")
    pg.wait_for_selector("main a.cli")
    pg.wait_for_timeout(200)
    # (a) primeiro grupo é o de atraso, com os atrasados na ordem, do mais atrasado ao menos
    g1 = pg.locator(".cl-grupo").first
    if "Retorno atrasado" not in g1.text_content():  # texto, não a caixa alta do CSS
        f.append("%s %s: primeiro grupo não é Retorno atrasado: %r" % (nome, tam, g1.text_content()))
    lista = ids_da_lista(pg)
    if lista[:len(atr)] != [x["id"] for x in atr]:
        f.append("%s %s: lista não começa pelos atrasados em ordem: %s" % (nome, tam, lista))
    if largo:
        # (b) a ficha do mais atrasado já vem aberta
        if pg.locator(".cl-ferramenta .cl-ficha").count() != 1:
            f.append("%s %s: ficha não abriu sozinha" % (nome, tam))
        elif atr[0]["nome"] not in pg.locator(".cl-ficha").first.get_attribute("aria-label"):
            f.append("%s %s: ficha aberta não é a do mais atrasado (%s)" % (nome, tam, atr[0]["nome"]))
        if pg.locator(".lin.cli.ativa[data-k='cli:%d']" % atr[0]["id"]).count() != 1:
            f.append("%s %s: mais atrasado não aparece marcado na lista" % (nome, tam))
    else:
        # (d) a lista ocupa a tela (sem ficha ao lado) e 1 toque abre a ficha
        if pg.locator(".cl-ficha").count() or pg.locator(".cl-ferramenta").count():
            f.append("%s %s: lista dividida com a ficha no celular" % (nome, tam))
        larg = pg.locator("main a.cli").first.bounding_box()
        if not larg or larg["width"] < 390 * 0.8 or larg["height"] < 44 - 0.5:
            f.append("%s %s: linha da lista estreita ou baixa: %s" % (nome, tam, larg))
        pg.click("main a.cli >> nth=0")  # 1 toque
        pg.wait_for_selector("[data-k=f-registrar]", timeout=5000)
        if pg.locator("#titulo-tela").inner_text().strip() != atr[0]["nome"]:
            f.append("%s %s: o toque não abriu a ficha de %s" % (nome, tam, atr[0]["nome"]))
    # (c) as ações da ficha
    for sel, rot in ACOES:
        loc = pg.locator(sel)
        if not loc.count() or not loc.first.is_visible():
            f.append("%s %s: ficha sem %s" % (nome, tam, rot))
    return f


def contexto(b, largo):
    return b.new_context(viewport={"width": 1280 if largo else 390, "height": 800 if largo else 844},
                         has_touch=not largo, is_mobile=not largo, locale="pt-BR", timezone_id="America/Sao_Paulo")


def vigiar(pg, origem, erros, fora):
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("request", lambda q: fora.append(q.url) if not (q.url.startswith(origem) or q.url.startswith("data:")) else None)
    pg.route("http*://**", lambda r: r.continue_() if r.request.url.startswith(origem) else r.abort())


def main():
    falhas = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for largo in (True, False):
            erros, fora = [], []
            c = contexto(nav, largo)
            pg = c.new_page()
            vigiar(pg, "file://", erros, fora)
            falhas += conferir(pg, DEMO, "demo", largo)
            c.close()
            falhas += ["demo: erro na página: %s" % e for e in erros] + ["demo: rede para fora: %s" % u for u in fora]
            s, db = iniciar_app()
            erros, fora = [], []
            c = contexto(nav, largo)
            pg = c.new_page()
            vigiar(pg, s.origem, erros, fora)
            pg.goto(s.origem + "/")
            pg.wait_for_selector("[data-k=senha]")
            pg.fill("[data-k=senha]", "senha-de-teste")
            pg.fill("[data-k=senha2]", "senha-de-teste")
            pg.click("[data-k=entrar]")
            pg.wait_for_selector("#titulo-tela")
            falhas += conferir(pg, s.origem + "/", "app", largo)
            c.close()
            s.shutdown()
            s.server_close()
            os.unlink(db)
            falhas += ["app: erro na página: %s" % e for e in erros] + ["app: rede para fora: %s" % u for u in fora]
        nav.close()
    if falhas:
        print("FALHOU no módulo Clientes:")
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Clientes começa pelo retorno mais atrasado; em 1280 px a ficha dele já abre; ficha com Registrar contato, "
          "WhatsApp, Tarefa e Antes de ligar; em 390 px lista em tela cheia e 1 toque abre a ficha. Demonstração e aplicativo.")


if __name__ == "__main__":
    main()
