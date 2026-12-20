"""Módulo Agenda (tarefa 14) na demonstração e no aplicativo, sem rede para fora.

(a) os compromissos do dia aparecem em ordem de hora;
(b) o compromisso de agora (ou o próximo) tem destaque com texto ("Agora" ou "Próximo"), na lista e no cartão;
(c) as ações continuam: Dia, Semana, dia anterior, próximo dia, Novo evento, Reuniões, abrir cada evento
    (com Remarcar e Salvar), Registrar reunião quando houver;
(d) em 1280 px a visão Dia é uma linha do tempo por hora (eventos mais tarde ficam mais abaixo, réguas de hora),
    altura de cada evento pela duração e dois eventos seguidos um embaixo do outro, não lado a lado;
(e) em 375 px é uma lista em tela cheia, sem rolagem para o lado;
(f) 09/12 16h: a dica de uso não aparece na Agenda (volta na tela seguinte); reunião que passou sem registro
    aparece uma vez só, com o selo "Sem registro" na linha do título, quando acabou e com quem; o próximo aparece
    uma vez só, com Preparar a reunião; no celular a lista começa acima da barra de baixo; no computador, horas
    vazias seguidas viram uma faixa "Livre" e todo evento fica na sua hora pela régua, fora da faixa.
Uso: python3 testes/navegador_agenda.py  (com AGENDA_CAPTURAS=/pasta, salva capturas da tela)"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402
from navegador_clientes import DEMO, iniciar_app, vigiar  # noqa: E402

ACOES = (("[data-k=ag-dia]", "Dia"), ("[data-k=ag-semana]", "Semana"), ("[data-k=ag-ant]", "Dia anterior"),
         ("[data-k=ag-prox]", "Próximo dia"), ("[data-k=novo-evento]", "Novo evento"), ("[data-k=ag-reunioes]", "Reuniões"))
CAPTURAS = os.environ.get("AGENDA_CAPTURAS")


def conferir(pg, base, nome, largo):
    f = []
    tam = "1280" if largo else "375"
    pg.goto(base)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)
    # (f) a dica não toma a Agenda
    pg.goto(base + "#/agenda")
    pg.wait_for_selector("main .ev")
    pg.wait_for_timeout(500)
    if pg.locator("#dica").is_visible():
        f.append("%s %s: a dica de uso aparece na Agenda" % (nome, tam))
    pg.goto(base + "#/inicio")
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(500)
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    hoje = pg.evaluate("() => ESTADO.inicio.data")
    r = pg.evaluate("(d) => api('GET', '/api/agenda?inicio=' + d + '&dias=1')", hoje)
    evs = r["dias"][0]["eventos"]
    if len(evs) < 2:
        return ["%s %s: poucos eventos hoje nos dados (%d)" % (nome, tam, len(evs))]
    pg.goto(base + "#/agenda")
    pg.wait_for_selector("main .ev")
    pg.wait_for_timeout(300)
    if CAPTURAS and nome == "demo":
        os.makedirs(CAPTURAS, exist_ok=True)
        pg.screenshot(path=os.path.join(CAPTURAS, "agenda-%s-%s.png" % ("computador" if largo else "celular", tam)), full_page=True)
    # no celular, a lista do dia começa na primeira tela, inteira acima da barra de baixo
    if not largo:
        pri = pg.locator("main li.ev").first.bounding_box()
        barra = pg.locator("#abas").first.bounding_box()
        if pri["y"] + pri["height"] > barra["y"]:
            f.append("%s %s: o primeiro compromisso fica sob a barra de baixo" % (nome, tam))
    # (a) ordem de hora
    ks = pg.eval_on_selector_all("main li.ev", "xs => xs.map(x => x.dataset.k)")
    por_id = {"li-ev:%s" % e["id"]: e for e in evs}
    horas = [por_id[k]["inicio"] for k in ks if k in por_id]
    if len(horas) != len(evs):
        f.append("%s %s: lista com %d eventos, dados com %d" % (nome, tam, len(horas), len(evs)))
    if horas != sorted(horas):
        f.append("%s %s: eventos fora da ordem de hora: %s" % (nome, tam, horas))
    # (b) destaque do agora ou do próximo, com texto
    esperado = ([e for e in evs if e["agora"]] or [e for e in evs if not e["passado"]] or [None])[0]
    if esperado:
        rot = "Agora" if esperado["agora"] else "Próximo"
        marc = pg.eval_on_selector_all("main li.ev.prox", "xs => xs.map(x => x.dataset.k)")
        if marc != ["li-ev:%s" % esperado["id"]]:
            f.append("%s %s: destaque no evento errado: %s (esperado %s)" % (nome, tam, marc, esperado["id"]))
        elif rot not in pg.locator("main li.ev.prox").first.inner_text():
            f.append("%s %s: destaque sem o texto %s" % (nome, tam, rot))
        # o próximo aparece uma vez só na tela (sem cartão repetido)
        n = pg.locator("main").first.inner_text().count(esperado["titulo"])
        if n != 1:
            f.append("%s %s: o próximo aparece %d vezes na tela" % (nome, tam, n))
        if esperado["cliente"] and esperado["tipo"] != "bloco" and not pg.locator("main [data-k='li-ev:%s'] [data-k=ag-prox-preparar]" % esperado["id"]).first.is_visible():
            f.append("%s %s: o próximo sem Preparar a reunião" % (nome, tam))
    # (f) reunião que passou sem registro: uma vez só, selo na linha do título, quando acabou e com quem
    for e in [e for e in evs if e["registrar"]]:
        li = pg.locator("main [data-k='li-ev:%s']" % e["id"]).first
        n = pg.locator("main").first.inner_text().count(e["titulo"])
        if n != 1 or pg.locator("main [href='#/reunioes/%s']" % e["id"]).count() != 1:
            f.append("%s %s: reunião sem registro %s aparece %d vezes" % (nome, tam, e["id"], n))
        sl = li.locator(".t .selo")
        if not sl.count() or sl.first.inner_text().strip() != "Sem registro":
            f.append("%s %s: evento %s sem o selo Sem registro no título" % (nome, tam, e["id"]))
        else:
            bs, bt = sl.first.bounding_box(), li.locator(".t").first.bounding_box()
            if abs(bs["y"] - bt["y"]) > 6:
                f.append("%s %s: selo Sem registro fora da linha do título" % (nome, tam))
        if "Acabou há" not in li.inner_text():
            f.append("%s %s: evento %s sem dizer há quanto tempo acabou" % (nome, tam, e["id"]))
        if e.get("cliente") and e["cliente"]["pessoa"] not in li.inner_text():
            f.append("%s %s: evento %s sem dizer com quem foi" % (nome, tam, e["id"]))
    rr = pg.locator("[data-k=ag-reunioes] .q-reu")
    if rr.count() and "para registrar" not in rr.first.inner_text():
        f.append("%s %s: contador de Reuniões sem dizer o que conta" % (nome, tam))
    # (c) ações
    for sel, rot in ACOES:
        loc = pg.locator(sel)
        if not loc.count() or not loc.first.is_visible():
            f.append("%s %s: Agenda sem %s" % (nome, tam, rot))
            continue
        b = loc.first.bounding_box()
        if b["height"] < 44 - 0.5:
            f.append("%s %s: %s baixo demais (%.0f px)" % (nome, tam, rot, b["height"]))
    for e in evs:
        abre = pg.locator("[data-k='ev:%s']" % e["id"])
        if not abre.count() or not abre.first.is_visible():
            f.append("%s %s: evento %s sem botão de abrir" % (nome, tam, e["id"]))
        if e["registrar"] and not pg.locator("[data-k='registrar:%s']" % e["id"]).first.is_visible():
            f.append("%s %s: evento %s sem Registrar reunião" % (nome, tam, e["id"]))
    pg.click("[data-k='ev:%s']" % evs[0]["id"])
    try:
        pg.wait_for_selector("[data-k=ev-salvar]", timeout=4000)
    except Exception:
        f.append("%s %s: abrir o evento não mostrou Remarcar e Salvar" % (nome, tam))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    # (d) e (e) desenho por tamanho de tela
    largura = pg.evaluate("() => document.documentElement.scrollWidth")
    vista = pg.evaluate("() => window.innerWidth")
    if largura > vista:
        f.append("%s %s: rola para o lado (%d > %d)" % (nome, tam, largura, vista))
    topos = [pg.locator("main [data-k='%s']" % k).first.bounding_box()["y"] for k in ks]
    if largo:
        if not pg.locator(".ag-horas span").first.is_visible():
            f.append("%s %s: sem as horas da linha do tempo" % (nome, tam))
        hs = [por_id[k] for k in ks if k in por_id]
        for a, b, ya, yb in zip(hs, hs[1:], topos, topos[1:]):
            if b["inicio"] > a["inicio"] and yb <= ya:
                f.append("%s %s: %s está acima ou na altura de %s" % (nome, tam, b["inicio"], a["inicio"]))
        def mins(h):
            return int(h[:2]) * 60 + int(h[3:])
        # horas com compromisso a 1,6 px por minuto; horas vazias seguidas viram faixa "Livre" de 36 px
        livres = pg.eval_on_selector_all(".ag-regua.livre span", "xs => xs.map(x => x.textContent)")
        alt_tempo = pg.locator(".ag-tempo").first.bounding_box()["height"]
        inicio_dia = min(8 * 60, min(mins(e["inicio"]) // 60 * 60 for e in hs))
        fim_dia = max(18 * 60, max(-(-mins(e["fim"]) // 60) * 60 for e in hs))
        if livres and alt_tempo >= (fim_dia - inicio_dia) * 1.6:
            f.append("%s %s: o vazio do dia não encolheu (%.0f px)" % (nome, tam, alt_tempo))
        for t in livres:
            if not t.startswith("Livre das "):
                f.append("%s %s: faixa livre sem texto claro: %s" % (nome, tam, t))
        # posição de TODOS os eventos pela régua: topo da hora do evento + minutos x 1,6 px
        fx_livres = [fx.bounding_box() for fx in pg.locator(".ag-regua.livre").all()]
        for k, e in ((k, por_id[k]) for k in ks if k in por_id):
            ev = pg.locator("main [data-k='%s']" % k).first.bounding_box()
            hora = "%02d:00" % (mins(e["inicio"]) // 60)
            rg = pg.locator(".ag-regua[data-h='%s']" % hora)
            if not rg.count() or "livre" in (rg.first.get_attribute("class") or ""):
                f.append("%s %s: evento %s sem régua cheia da hora %s" % (nome, tam, k, hora))
                continue
            esp = rg.first.bounding_box()["y"] + (mins(e["inicio"]) % 60) * 1.6 + 1
            if abs(ev["y"] - esp) > 3:
                f.append("%s %s: evento %s fora da régua (%.0f px, esperado %.0f)" % (nome, tam, k, ev["y"], esp))
            fim_ev = ev["y"] + (mins(e["fim"]) - mins(e["inicio"])) * 1.6 - 2
            for r in fx_livres:
                if ev["y"] < r["y"] + r["height"] - 1 and r["y"] < fim_ev - 1:
                    f.append("%s %s: evento %s entra na faixa Livre" % (nome, tam, k))
        # a altura de cada evento segue a duração real; só cresce além dela se o texto não couber (até 64 px)
        for k, e in ((k, por_id[k]) for k in ks if k in por_id):
            alt = pg.locator("main [data-k='%s']" % k).first.bounding_box()["height"]
            dur = (mins(e["fim"]) - mins(e["inicio"])) * 1.6
            if alt < dur - 4 or alt > max(dur, 64) + 2:
                f.append("%s %s: evento %s-%s com %.0f px de altura, esperado %.0f" % (nome, tam, e["inicio"], e["fim"], alt, dur))
        f += seguidos(pg, base, nome, hoje)
    else:
        if pg.locator(".ag-horas").first.is_visible():
            f.append("%s %s: régua de horas aparece no celular" % (nome, tam))
        if topos != sorted(topos):
            f.append("%s %s: lista do celular fora de ordem na tela" % (nome, tam))
        for k in ks:
            bx = pg.locator("main [data-k='%s']" % k).first.bounding_box()
            if bx["x"] < 0 or bx["x"] + bx["width"] > 375 + 0.5:
                f.append("%s %s: evento %s sai da tela" % (nome, tam, k))
            if bx["width"] < 375 * 0.75:
                f.append("%s %s: evento %s estreito (%.0f px)" % (nome, tam, k, bx["width"]))
    # a Semana continua funcionando
    pg.click("[data-k=ag-semana]")
    pg.wait_for_timeout(300)
    if pg.locator(".semana .dia-ag").count() < 5:
        f.append("%s %s: Semana não mostra 5 dias" % (nome, tam))
    if CAPTURAS and nome == "demo" and largo:
        pg.screenshot(path=os.path.join(CAPTURAS, "agenda-semana-computador-1280.png"), full_page=True)
    pg.click("[data-k=ag-dia]")
    return f


def seguidos(pg, base, nome, hoje):
    """Dois eventos seguidos, sem cruzamento: um embaixo do outro, largura inteira, altura pela duração."""
    f = []
    for t, a, b in (("Teste seguido A", "12:00", "12:45"), ("Teste seguido B", "12:45", "13:45")):
        pg.evaluate("(x) => api('POST', '/api/agenda', x)", {"titulo": t, "data": hoje, "inicio": a, "fim": b, "local": "Loja"})
    evs = pg.evaluate("(d) => api('GET', '/api/agenda?inicio=' + d + '&dias=1')", hoje)["dias"][0]["eventos"]
    ids = [[e["id"] for e in evs if e["titulo"] == t][0] for t in ("Teste seguido A", "Teste seguido B")]
    # 10/12: trocar de tela rápido. A resposta de Clientes chega depois da de Agenda (atrasada de propósito);
    # a tela certa é a última pedida, a Agenda. Antes, às vezes Clientes cobria a Agenda e o teste esgotava o tempo.
    pg.evaluate("""() => { window.__api = api; window.api = function (m, c, b) {
        var r = window.__api(m, c, b);
        return c.indexOf('/api/clientes') === 0 ? r.then(x => new Promise(ok => setTimeout(() => ok(x), 600))) : r; };
      location.hash = '#/clientes'; setTimeout(() => { location.hash = '#/agenda'; }, 50); }""")
    pg.wait_for_selector("main [data-k='li-ev:%s']" % ids[1])
    pg.wait_for_timeout(900)   # a resposta atrasada de Clientes já chegou
    pg.evaluate("() => { window.api = window.__api; delete window.__api; }")
    if not pg.locator("main [data-k='li-ev:%s']" % ids[1]).count():
        f.append("%s 1280: trocar de tela rápido deixou a tela anterior por cima da Agenda" % nome)
        # volta à Agenda com calma (sem a correção, a corrida de telas também pegaria esta volta)
        pg.goto(base + "#/inicio")
        pg.wait_for_timeout(1500)
        pg.goto(base + "#/agenda")
        pg.wait_for_timeout(1500)
        return f
    a, b = [pg.locator("main [data-k='li-ev:%s']" % i).first.bounding_box() for i in ids]
    if abs(a["x"] - b["x"]) > 1 or abs(a["width"] - b["width"]) > 1:
        f.append("%s 1280: eventos seguidos lado a lado (x %.0f e %.0f)" % (nome, a["x"], b["x"]))
    if abs(a["height"] - 45 * 1.6) > 4 or abs(b["height"] - 60 * 1.6) > 4:
        f.append("%s 1280: altura dos seguidos fora da duração (%.0f e %.0f, esperado 72 e 96)" % (nome, a["height"], b["height"]))
    if b["y"] < a["y"] + a["height"] - 4:
        f.append("%s 1280: o segundo evento começa por cima do primeiro" % nome)
    return f


def contexto(b, largo):
    return b.new_context(viewport={"width": 1280 if largo else 375, "height": 800 if largo else 667},
                         has_touch=not largo, is_mobile=not largo, locale="pt-BR", timezone_id="America/Sao_Paulo")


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
        print("FALHOU no módulo Agenda:")
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Agenda em ordem de hora; agora ou próximo em destaque com texto, na lista; Dia, Semana, "
          "anterior, próximo, Novo evento, Reuniões, abrir e Registrar presentes; 1280 px em linha do tempo por hora; "
          "375 px em lista sem rolar para o lado; sem dica na Agenda; cada compromisso uma vez só; reunião sem registro com selo no título; vazio do dia encolhido e eventos na régua. Demonstração e aplicativo.")


if __name__ == "__main__":
    main()
