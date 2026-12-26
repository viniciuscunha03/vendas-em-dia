"""Caixa no celular: a resposta e o Enviar aparecem inteiros na tela, sem rolar, em todas as conversas.

Confere na demonstração e no aplicativo, em 390x844 e 390x667. Para cada conversa da Caixa (todos os grupos):
abre a conversa e exige que o campo de resposta e o botão Enviar estejam inteiros dentro da tela, que nada
os cubra (a barra de abas, por exemplo) e que o Enviar tenha 44 px ou mais. Sem rede para fora.
Uma falha não para o teste: ele lista cada conversa que falha e termina com erro no fim.

Uso: python3 testes/navegador_caixa_sem_rolar.py [pasta-das-capturas] [--altura 844]
(--altura confere só uma altura; sem ela, confere 844 e 667)"""
import os
import sys
import tempfile
import threading

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
ALTURAS = (844, 667)

# Diz se o elemento está inteiro na tela e se o meio e os quatro cantos (2 px para dentro) são dele mesmo,
# isto é, nada por cima (a barra de abas fixa embaixo, por exemplo).
DENTRO = """sel => {
  const e = document.querySelector(sel);
  if (!e) return {existe: false};
  const r = e.getBoundingClientRect(), w = innerWidth, h = innerHeight;
  const inteiro = r.top >= -0.5 && r.left >= -0.5 && r.bottom <= h + 0.5 && r.right <= w + 0.5;
  const pts = [[r.left + r.width / 2, r.top + r.height / 2], [r.left + 2, r.top + 2], [r.right - 2, r.top + 2],
               [r.left + 2, r.bottom - 2], [r.right - 2, r.bottom - 2]];
  const livre = inteiro && pts.every(([x, y]) => {
    const t = document.elementFromPoint(x, y);
    return !!t && (t === e || e.contains(t) || t.contains(e));
  });
  return {existe: true, x: r.left, y: r.top, larg: r.width, alt: r.height, w: w, h: h, inteiro: inteiro, livre: livre};
}"""


def iniciar_app():
    from servidor.http_local import Servidor
    from servidor.montar import montar
    from servidor.seguranca import Guarda
    db = tempfile.mktemp(suffix=".db")
    p = montar(caminho_db=db)
    s = Servidor(p, Guarda(p.reg, iteracoes=1000), porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, db


def conferir(pg, base, nome, altura, pasta):
    """Abre cada conversa da Caixa e devolve (quantas conferidas, lista de falhas)."""
    pg.goto(base)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    # a dica da primeira vez é dispensada antes, como no navegador.py (ela ocupa o topo e empurra a conversa)
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
        pg.wait_for_selector("#dica", state="hidden")
    grupos = pg.evaluate("() => api('GET', '/api/caixa')")["grupos"]
    ids = [c["id"] for g in grupos for c in g["conversas"]]
    assert ids, "%s %s: Caixa sem conversas" % (nome, altura)
    falhas = []
    for cid in ids:
        pg.goto(base + "#/caixa")
        pg.wait_for_selector("#titulo-tela")
        pg.goto(base + "#/caixa/%d" % cid)
        if pg.evaluate("i => api('GET', '/api/caixa/' + i)", cid)["nao_chamar"]:  # 15/12: pediu para não ser chamado
            pg.wait_for_selector("[data-k=conv-sem-resposta]", timeout=5000)
            if cid != 12:  # revisor: só o Rogério, nos dados fictícios; nenhum outro pode perder a resposta
                falhas.append("%s %s px, conversa %d: sem resposta para quem não pediu isso" % (nome, altura, cid))
            if pg.locator("[data-k=enviar], [data-k=resposta]").count():
                falhas.append("%s %s px, conversa %d: oferece resposta a quem pediu para não ser chamado" % (nome, altura, cid))
            continue
        try:
            pg.wait_for_selector("[data-k=enviar]", state="attached", timeout=5000)
        except Exception:
            falhas.append("%s %s px, conversa %d: sem botão Enviar" % (nome, altura, cid))
            continue
        pg.wait_for_timeout(150)
        for sel, rotulo in (("[data-k=resposta]", "campo de resposta"), ("[data-k=enviar]", "Enviar")):
            m = pg.evaluate(DENTRO, sel)
            if not m["existe"]:
                falhas.append("%s %s px, conversa %d: sem %s" % (nome, altura, cid, rotulo))
            elif not m["inteiro"]:
                falhas.append("%s %s px, conversa %d: %s fora da tela (topo %.0f, base %.0f, tela %d)"
                              % (nome, altura, cid, rotulo, m["y"], m["y"] + m["alt"], m["h"]))
            elif not m["livre"]:
                falhas.append("%s %s px, conversa %d: %s coberto por outro elemento" % (nome, altura, cid, rotulo))
            elif rotulo == "Enviar" and m["alt"] < 44 - 0.5:
                falhas.append("%s %s px, conversa %d: Enviar com menos de 44 px (%.0f)" % (nome, altura, cid, m["alt"]))
        # usuária de teste (15/12): sem texto cortado, a caixa mostra tudo ou só linhas inteiras
        # 20/12: a conversa pode ser desenhada de novo entre uma leitura e outra (falhou 1 vez em 42 no navegador_todos);
        # espera o campo voltar e mede no mesmo instante, sem deixar de medir.
        pg.wait_for_selector("[data-k=resposta]", state="attached", timeout=5000)
        corte = pg.locator("[data-k=resposta]").evaluate("""t => { const e = getComputedStyle(t);
          return t.scrollHeight <= t.clientHeight + 1 ? 0 : (t.clientHeight - parseFloat(e.paddingTop) - parseFloat(e.paddingBottom)) % parseFloat(e.lineHeight); }""")
        # usuária de teste (24/12): em tela baixa a sugestão mostrava só duas linhas; com texto que não cabe, pelo menos 5 inteiras
        vis = pg.locator("[data-k=resposta]").evaluate("""t => { const e = getComputedStyle(t);
          return t.scrollHeight <= t.clientHeight + 1 ? 99 : (t.clientHeight - parseFloat(e.paddingTop) - parseFloat(e.paddingBottom)) / parseFloat(e.lineHeight); }""")
        if vis < 5 - 0.05:
            falhas.append("%s %s px, conversa %d: a resposta mostra só %.1f linhas" % (nome, altura, cid, vis))
        if min(corte, 23.2 - corte) > 1.5:
            falhas.append("%s %s px, conversa %d: a última linha da resposta aparece cortada (%.1f px)" % (nome, altura, cid, corte))
        if pasta:
            pg.screenshot(path=os.path.join(pasta, "caixa-%s-%d-conv%d.png" % (nome, altura, cid)), full_page=False)
    return len(ids), falhas


def conversas_com_falha(falhas):
    return sorted({int(x.split("conversa ")[1].split(":")[0]) for x in falhas if "conversa " in x})


def contexto(b, altura):
    return b.new_context(viewport={"width": 390, "height": altura}, has_touch=True, is_mobile=True,
                         device_scale_factor=2, locale="pt-BR", timezone_id="America/Sao_Paulo")


def vigiar(pg, origem, erros, fora):
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("request", lambda q: fora.append(q.url) if not (q.url.startswith(origem) or q.url.startswith("data:")) else None)
    pg.route("http*://**", lambda r: r.continue_() if r.request.url.startswith(origem) else r.abort())


def main(pasta=None, alturas=ALTURAS):
    todas, resumo = [], []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for altura in alturas:
            # demonstração (arquivo, sem servidor)
            erros, fora = [], []
            c = contexto(nav, altura)
            pg = c.new_page()
            vigiar(pg, "file://", erros, fora)
            n, f = conferir(pg, DEMO, "demo", altura, pasta)
            c.close()
            todas += f + ["demo %d px: erro na página: %s" % (altura, e) for e in erros]
            todas += ["demo %d px: requisição para fora: %s" % (altura, u) for u in fora]
            ruins = conversas_com_falha(f)
            resumo.append("demo %d px: %d conversas, %d com falha%s" % (altura, n, len(ruins),
                          " (%s)" % ", ".join(map(str, ruins)) if ruins else ""))
            # aplicativo (servidor local)
            s, db = iniciar_app()
            erros, fora = [], []
            c = contexto(nav, altura)
            pg = c.new_page()
            vigiar(pg, s.origem, erros, fora)
            pg.goto(s.origem + "/")
            pg.wait_for_selector("[data-k=senha]")
            pg.fill("[data-k=senha]", "senha-de-teste")
            pg.fill("[data-k=senha2]", "senha-de-teste")
            pg.click("[data-k=entrar]")
            pg.wait_for_selector("#titulo-tela")
            n, f = conferir(pg, s.origem + "/", "app", altura, pasta)
            c.close()
            s.shutdown()
            s.server_close()
            os.unlink(db)
            todas += f + ["app %d px: erro na página: %s" % (altura, e) for e in erros]
            todas += ["app %d px: requisição para fora: %s" % (altura, u) for u in fora]
            ruins = conversas_com_falha(f)
            resumo.append("app %d px: %d conversas, %d com falha%s" % (altura, n, len(ruins),
                          " (%s)" % ", ".join(map(str, ruins)) if ruins else ""))
        nav.close()
    print("\n".join(resumo))
    if todas:
        print("FALHOU: resposta ou Enviar exige rolar no celular:")
        print("\n".join(todas))
        sys.exit(1)
    print("OK: em todas as conversas da Caixa, resposta e Enviar inteiros na tela sem rolar, 390x%s, "
          "demonstração e aplicativo." % " e 390x".join(str(a) for a in alturas))


if __name__ == "__main__":
    args = sys.argv[1:]
    alts = ALTURAS
    if "--altura" in args:
        i = args.index("--altura")
        alts = (int(args[i + 1]),)
        del args[i:i + 2]
    main(args[0] if args else None, alts)
