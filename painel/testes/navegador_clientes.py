"""Módulo Clientes (tarefa 14) na demonstração e no aplicativo, sem rede para fora.

(a) a lista começa pelo grupo "Retorno atrasado", do mais atrasado ao menos;
(b) em 1280 px, ao abrir Clientes, a ficha do mais atrasado já aparece;
(c) na ficha estão Registrar contato, WhatsApp, Tarefa e Antes de ligar;
(d) em 390 px a lista ocupa a tela e 1 toque abre a ficha;
(e) 09/12 15h, devolução do Vini: ficha numa coluna só e uma rolagem só (nenhuma coluna rola por conta própria),
    telefone no cabeçalho, à vista sem rolar; último pedido uma vez só; etapa uma vez só; botões sem quebrar linha.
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
        # 10/12 18h (vendedora, 17h24): a ficha abre do topo, mesmo tocando num cliente lá embaixo da lista
        pg.go_back()
        pg.wait_for_selector("main a.cli")
        pg.locator("main a.cli").last.scroll_into_view_if_needed()
        pg.wait_for_timeout(100)
        if pg.evaluate("window.scrollY") < 100:
            f.append("%s %s: a lista não rolou para o teste da ficha" % (nome, tam))
        pg.locator("main a.cli").last.click()
        pg.wait_for_selector("[data-k=f-registrar]", timeout=5000)
        pg.wait_for_timeout(150)
        if pg.evaluate("window.scrollY") > 0:
            f.append("%s %s: a ficha abriu rolada (%d px), não do topo" % (nome, tam, pg.evaluate("window.scrollY")))
        pg.go_back()
        pg.wait_for_selector("main a.cli")
        pg.click("main a.cli >> nth=0")
        pg.wait_for_selector("[data-k=f-registrar]", timeout=5000)
    # (e) disposição nova
    f += disposicao(pg, nome, tam)
    # (c) as ações da ficha
    for sel, rot in ACOES:
        loc = pg.locator(sel)
        if not loc.count() or not loc.first.is_visible():
            f.append("%s %s: ficha sem %s" % (nome, tam, rot))
    f += nao_chamar_e_novos(pg, base, nome, tam)
    return f


def disposicao(pg, nome, tam):
    f = []
    rola = pg.evaluate("""() => [...document.querySelectorAll('main *')].filter(e => {
        const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1
          && e.tagName !== 'TEXTAREA'; }).map(e => e.className)""")
    if rola:
        f.append("%s %s: área com rolagem própria: %s" % (nome, tam, rola))
    if pg.locator(".ficha-col").count() != 1:
        f.append("%s %s: ficha não está numa coluna só" % (nome, tam))
    tel = pg.locator(".cl-cab .cl-tel")
    if not tel.count() or not tel.first.is_visible():
        f.append("%s %s: telefone fora do cabeçalho" % (nome, tam))
    else:
        cx = tel.first.bounding_box()
        alt = pg.viewport_size["height"]
        if cx["y"] < 0 or cx["y"] + cx["height"] > alt:
            f.append("%s %s: telefone fora da primeira tela: %s" % (nome, tam, cx))
    lig = pg.locator(".cl-tel [data-k=f-ligar]")
    if not lig.count() or not (lig.first.get_attribute("href") or "").startswith("tel:"):
        f.append("%s %s: cabeçalho sem Ligar" % (nome, tam))
    if tam == "1280":
        ys = {k: pg.locator("[data-k=%s]" % k).first.bounding_box()["y"] for k in ("f-registrar", "f-whats", "f-email", "f-tarefa")}
        if len(set(round(y) for y in ys.values())) != 1:
            f.append("%s %s: botões da ficha fora de uma linha só: %s" % (nome, tam, ys))
    txt = pg.locator(".ficha-col").first.inner_text()
    if txt.count("Último pedido") + txt.count("Pedido em aberto") > 1:
        f.append("%s %s: último pedido aparece mais de uma vez" % (nome, tam))
    etapa = pg.locator(".selo-etapa").first.inner_text() if pg.locator(".selo-etapa").count() else ""
    if etapa and txt.count(etapa) > 1:
        f.append("%s %s: etapa %r aparece mais de uma vez" % (nome, tam, etapa))
    for k in ("f-registrar", "f-whats", "f-email", "f-tarefa"):
        b = pg.locator("[data-k=%s]" % k).first.bounding_box()
        if b and b["height"] > 56:
            f.append("%s %s: botão %s quebrou em duas linhas" % (nome, tam, k))
    if pg.evaluate("document.documentElement.scrollWidth") > pg.viewport_size["width"]:
        f.append("%s %s: página mais larga que a tela" % (nome, tam))
    return f


def nao_chamar_e_novos(pg, base, nome, tam):
    """10/12 16h (vendedora, 15h24): CLI-020 sem Ligar e E-mail; CLI-026 a 030 com a marca Novo na lista."""
    f = []
    r = pg.evaluate("() => api('GET', '/api/clientes')")["clientes"]
    rog = [x for x in r if x["pessoa"] == "Rogério Paiva"]
    if not rog:
        return ["%s %s: Rogério Paiva (CLI-020) não está na lista" % (nome, tam)]
    pg.goto(base + "#/clientes")
    pg.wait_for_selector("main a.cli")
    novos = sorted(pg.eval_on_selector_all("main a.cli:has([data-k^='cli-novo:']) .nome", "xs => xs.map(x => x.textContent)"))
    if len(novos) != 5:
        f.append("%s %s: esperava 5 clientes com a marca Novo, vieram %d: %s" % (nome, tam, len(novos), novos))
    pg.goto(base + "#/clientes/%d" % rog[0]["id"])
    pg.wait_for_selector("[data-k=f-email]")
    pg.wait_for_timeout(200)
    if pg.locator("[data-k=f-ligar]").count():
        f.append("%s %s: ficha de quem pediu para não ser chamado ainda tem Ligar" % (nome, tam))
    if not pg.locator("[data-k=f-email]").first.is_disabled():
        f.append("%s %s: ficha de quem pediu para não ser chamado tem E-mail ativo" % (nome, tam))
    if "Pediu para não ser chamado" not in pg.locator("main").inner_text():
        f.append("%s %s: falta a frase Pediu para não ser chamado na ficha" % (nome, tam))
    # 10/12 17h (vendedora, 16h30): uma etiqueta só, sem Antes de ligar e sem Copiar telefone
    # o topo da ficha (contato e próximo passo); a linha do tempo pode ter a anotação antiga com a mesma frase
    texto = "\n".join(pg.locator("main .cl-cab").all_inner_texts() + pg.locator("main .porque-f").all_inner_texts())
    if texto.count("Pediu para não ser chamado") != 1 or "Não chamar" in texto:
        f.append("%s %s: a ficha de quem pediu para não ser chamado deve ter uma etiqueta só (veio %d vezes a frase%s)"
                 % (nome, tam, texto.count("Pediu para não ser chamado"), ", e Não chamar" if "Não chamar" in texto else ""))
    if pg.locator("[data-k=f-copiar]").count():
        f.append("%s %s: ficha de quem pediu para não ser chamado ainda tem Copiar telefone" % (nome, tam))
    if pg.locator("[data-k=f-antes]").count():
        f.append("%s %s: ficha de quem pediu para não ser chamado ainda tem Antes de ligar" % (nome, tam))
    # 10/12 18h (vendedora, 17h24): sem ação em destaque e sem Mudar o próximo passo
    if "cheio" in (pg.locator("[data-k=f-registrar]").first.get_attribute("class") or ""):
        f.append("%s %s: ficha de quem pediu para não ser chamado tem Registrar contato em destaque" % (nome, tam))
    if pg.locator("[data-k=f-proximo]").count():
        f.append("%s %s: ficha de quem pediu para não ser chamado ainda tem Mudar" % (nome, tam))
    # 15/12 (auditor): registrar o contato que houve pode; marcar o próximo, não (o servidor também recusa)
    pg.locator("[data-k=f-registrar]").first.click()
    pg.wait_for_selector("[data-k=reg-salvar]")
    if pg.locator("[data-k=reg-passo], [data-k=reg-data]").count() or not pg.locator("[data-k=reg-sem-proximo]").count():
        f.append("%s %s: Registrar contato de quem pediu para não ser chamado ainda pede próximo passo" % (nome, tam))
    pg.locator("[data-k=reg-salvar]").click()
    pg.wait_for_selector("[data-k=reg-salvar]", state="hidden")
    if "Contato registrado" not in pg.locator("#torrada").inner_text():
        f.append("%s %s: não deu para registrar o contato de quem pediu para não ser chamado" % (nome, tam))
    pg.goto(base + "#/caixa/12")  # a propaganda dele: sem campo de resposta, com o motivo
    pg.wait_for_selector(".leitor-conv")
    if pg.locator("[data-k=enviar]").count() or not pg.locator("[data-k=conv-sem-resposta]").count():
        f.append("%s %s: a Caixa oferece Enviar para quem pediu para não ser chamado" % (nome, tam))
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
          "WhatsApp, Tarefa e Antes de ligar; ficha numa coluna só, sem rolagem própria, telefone à vista e nada repetido; em 390 px lista em tela cheia e 1 toque abre a ficha; quem pediu para não ser chamado fica sem Ligar e E-mail; 5 clientes com a marca Novo. Demonstração e aplicativo.")


if __name__ == "__main__":
    main()
