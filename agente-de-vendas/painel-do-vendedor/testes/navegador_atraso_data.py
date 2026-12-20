"""Tarefa 15 (vendedora 11/12 às 04h18): o retorno atrasado mostra o combinado e a data em todas as telas.

(a) Clientes (lista e ficha) e o Retomar do Início mostram "Retorno combinado para DD/MM" (em Tarefas, "Era para DD/MM");
(b) em 390 px a linha do atraso não corta antes da data (a data fica inteira dentro da área visível da linha),
    em Tarefas, Clientes e Início.
Confere o aplicativo. Com --demo confere também a demonstração (depois de gerada pelo orquestrador).
Uso: python3 testes/navegador_atraso_data.py [--demo]"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "testes"))
from playwright.sync_api import sync_playwright  # noqa: E402

from navegador_clientes import DEMO, contexto, iniciar_app, vigiar  # noqa: E402

# a data aparece inteira dentro da caixa visível do elemento (sem reticências nem corte de linhas)
DATA_VISIVEL = """([sel, frase]) => {
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    if (!el.getClientRects().length) continue;  /* escondido (bloco fechado): não conta */
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let n, achou = false;
    while ((n = w.nextNode())) {
      const i = n.data.indexOf(frase);
      if (i < 0) continue;
      achou = true;
      const r = document.createRange();
      r.setStart(n, i); r.setEnd(n, i + frase.length);
      const caixa = el.getBoundingClientRect(), rs = Array.from(r.getClientRects());
      const fora = rs.some(q => q.right > caixa.right + 1 || q.bottom > caixa.bottom + 1 || q.left < caixa.left - 1);
      let corte = false;
      if (getComputedStyle(el).textOverflow === "ellipsis" && el.scrollWidth > el.clientWidth + 1) {
        corte = rs.some(q => q.right > caixa.left + el.clientWidth - 12);
      }
      out.push({texto: el.textContent, ok: rs.length > 0 && !fora && !corte});
    }
    if (!achou && el.textContent.indexOf(frase) >= 0) out.push({texto: el.textContent, ok: false});
  }
  return out;
}"""


def abrir(pg, base, rota):
    pg.goto(base + rota)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
        pg.wait_for_timeout(150)


def ddmm(iso):
    return iso[8:10] + "/" + iso[5:7]


def conferir(pg, base, nome, largo):
    f = []
    tam = "1280" if largo else "390"
    abrir(pg, base, "#/clientes")
    r = pg.evaluate("() => api('GET', '/api/clientes')")["clientes"]
    atr = [x for x in r if x["atrasado"] and not x["encerrado"]]
    if not atr:
        return ["%s %s: nenhum retorno atrasado nos dados" % (nome, tam)]
    for x in atr:
        frase = "combinado para " + ddmm(x["proximo_data"])
        if x.get("retorno_motivo") != "Retorno combinado para " + ddmm(x["proximo_data"]) + (": " + x["proximo_passo"] if x["proximo_passo"] else ""):
            f.append("%s %s: %s sem o motivo do atraso na resposta: %r" % (nome, tam, x["nome"], x.get("retorno_motivo")))
        # Clientes, lista
        abrir(pg, base, "#/clientes")
        pg.wait_for_selector("main a.cli")
        vis = pg.evaluate(DATA_VISIVEL, ["main a.cli[data-k='cli:%d'] .b.atrasado" % x["id"], frase])
        if not vis:
            f.append("%s %s: Clientes, linha de %s sem a data combinada (%s)" % (nome, tam, x["nome"], frase))
        elif not all(v["ok"] for v in vis):
            f.append("%s %s: Clientes, linha de %s corta antes da data: %r" % (nome, tam, x["nome"], vis[0]["texto"]))
        # Clientes, ficha
        abrir(pg, base, "#/clientes/%d" % x["id"])
        pg.wait_for_selector(".porque-f")
        vis = pg.evaluate(DATA_VISIVEL, [".porque-f .d.atrasado", frase])
        if not vis or not all(v["ok"] for v in vis):
            f.append("%s %s: ficha de %s sem a data combinada à vista: %r" % (nome, tam, x["nome"], vis))
    # Início, Retomar (mostra até 4, os atrasados primeiro)
    abrir(pg, base, "#/inicio")
    pg.wait_for_selector(".w-clientes")
    for x in atr[:4]:
        frase = "combinado para " + ddmm(x["proximo_data"])
        vis = pg.evaluate(DATA_VISIVEL, [".w-clientes [data-k='w-cli:%d']" % x["id"], frase])
        if not vis or not all(v["ok"] for v in vis):
            f.append("%s %s: Retomar do Início, %s sem a data combinada à vista: %r" % (nome, tam, x["nome"], vis))
    # Tarefas: a linha do retorno atrasado mostra a data sem cortar, mais curta desde 17/12 (Era para DD/MM)
    abrir(pg, base, "#/hoje")
    pg.wait_for_selector("[data-k^='abre:c-']", state="attached")
    for _ in range(10):  # abre os blocos fechados (Retornos atrasados vem fechado)
        fechado = pg.locator("button.cab[aria-expanded=false]")
        if not fechado.count():
            break
        fechado.first.click()
        pg.wait_for_timeout(150)
    vistos = 0
    for x in atr:
        frase = "Era para " + ddmm(x["proximo_data"])
        vis = pg.evaluate(DATA_VISIVEL, ["[data-k^='abre:'] .m", frase])
        vistos += len(vis)
        if vis and not all(v["ok"] for v in vis):
            f.append("%s %s: Tarefas, linha de %s corta antes da data: %r" % (nome, tam, x["nome"], vis[0]["texto"]))
    if not vistos:
        f.append("%s %s: Tarefas sem nenhuma linha de retorno atrasado à vista" % (nome, tam))
    return f


def main():
    falhas = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for largo in (True, False):
            if "--demo" in sys.argv:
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
        print("FALHOU no atraso com data:")
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Clientes (lista e ficha), Retomar do Início e Tarefas mostram o retorno combinado com a data, "
          "sem cortar antes da data em 390 e 1280 px.")


if __name__ == "__main__":
    main()
