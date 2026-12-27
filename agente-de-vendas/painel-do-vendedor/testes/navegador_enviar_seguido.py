"""Caixa: dois toques seguidos no Enviar mandam um e-mail só (risco apontado pela usuária de teste).

Antes, no computador, depois do Enviar a próxima conversa abria sozinha com a resposta pronta e o Enviar no mesmo
lugar: o segundo toque mandava o e-mail errado. Agora a conversa enviada fica na tela com o aviso "Resposta enviada"
e o botão "Abrir a próxima", que só abre.

Na demonstração e no aplicativo, em 1280x800 e 390x844: abre a primeira conversa que espera resposta, toca duas
vezes no ponto do Enviar e confere que só ela mudou para Aguardando, que a tela mostra o aviso e nenhum Enviar, e que
Abrir a próxima abre a conversa seguinte com a resposta pronta, sem enviar nada, e um toque no Enviar dela envia. Sem erro na página e sem rede para fora.

Uso: python3 testes/navegador_enviar_seguido.py"""
import os
import sys
import tempfile
import threading

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TAMANHOS = (("computador", 1280, 800, False), ("celular", 390, 844, True))


def iniciar_app():
    from servidor.http_local import Servidor
    from servidor.montar import montar
    from servidor.seguranca import Guarda
    db = tempfile.mktemp(suffix=".db")
    p = montar(caminho_db=db)
    s = Servidor(p, Guarda(p.reg, iteracoes=1000), porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, db


def esperando(pg):
    return [c["id"] for c in pg.evaluate("() => api('GET', '/api/caixa')")["grupos"][0]["conversas"]]


def dois_toques_em_todas(pg, base, nome, ids):
    """Revisor (16/12): em parte das conversas o segundo toque abria a próxima ou a ficha. Cada envio é desfeito no fim."""
    falhas = []
    tamanho = pg.viewport_size
    for altura in (tamanho["height"], 667) if tamanho["width"] < 900 else (tamanho["height"],):
        pg.set_viewport_size({"width": tamanho["width"], "height": altura})
        for cid in ids:
            pg.goto(base + "#/caixa/%d" % cid)
            pg.wait_for_selector("[data-k=enviar]")
            pg.wait_for_timeout(250)
            caixa = pg.locator("[data-k=enviar]").bounding_box()
            x, y = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
            pg.mouse.click(x, y)
            pg.wait_for_timeout(350)
            pg.mouse.click(x, y)
            pg.wait_for_timeout(600)
            if pg.evaluate("location.hash") != "#/caixa/%d" % cid or not pg.locator("[data-k=conv-enviada]").is_visible():
                falhas.append("%s %d px: na conversa %d, o segundo toque saiu para %s" % (nome, altura, cid, pg.evaluate("location.hash")))
            pg.evaluate("desfazer()")
            pg.reload()  # sem o aviso do Desfazer, que ficaria por cima do Enviar seguinte
            pg.wait_for_selector("#titulo-tela")
    pg.set_viewport_size(tamanho)
    return falhas


def conferir(pg, base, nome):
    falhas = []
    pg.goto(base)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(300)
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    antes = esperando(pg)
    if len(antes) < 2:
        return ["%s: precisa de duas conversas esperando resposta, tem %d" % (nome, len(antes))]
    primeira, segunda = antes[0], antes[1]
    c1 = pg.evaluate("() => api('GET', '/api/caixa')")["grupos"][0]["conversas"][0]
    nome1 = (c1.get("cliente") or {}).get("pessoa") or c1["de"]
    pg.goto(base + "#/caixa/%d" % primeira)
    pg.wait_for_selector("[data-k=enviar]")
    pg.wait_for_timeout(200)
    falhas += dois_toques_em_todas(pg, base, nome, antes[1:])
    pg.goto(base + "#/caixa/%d" % primeira)
    pg.wait_for_selector("[data-k=enviar]")
    pg.wait_for_timeout(200)
    caixa = pg.locator("[data-k=enviar]").bounding_box()
    x, y = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    pg.mouse.click(x, y)
    pg.wait_for_timeout(350)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(500)
    depois = esperando(pg)
    if primeira in depois:
        falhas.append("%s: a primeira conversa não foi enviada" % nome)
    if segunda not in depois:
        falhas.append("%s: o segundo toque enviou a conversa seguinte (%d)" % (nome, segunda))
    if len(antes) - len(depois) != 1:
        falhas.append("%s: %d conversas saíram de Responder, esperado 1" % (nome, len(antes) - len(depois)))
    if nome1 not in pg.locator("#torrada").inner_text():
        falhas.append("%s: o aviso com Desfazer não diz de quem é (%s)" % (nome, nome1))
    if not pg.locator("[data-k=conv-enviada]").is_visible():
        falhas.append("%s: sem o aviso de resposta enviada" % nome)
    if pg.locator("[data-k=enviar]").count():
        falhas.append("%s: o Enviar continua na tela depois de enviar" % nome)
    prox = pg.locator("[data-k=conv-proxima]")
    if not prox.count():
        return falhas + ["%s: sem o botão Abrir a próxima" % nome]
    b = prox.bounding_box()
    if b["height"] < 44 - 0.5:
        falhas.append("%s: Abrir a próxima com menos de 44 px" % nome)
    prox.click()
    pg.wait_for_selector("[data-k=resposta]")
    pg.wait_for_timeout(300)
    if pg.evaluate("() => location.hash") != "#/caixa/%d" % segunda:
        falhas.append("%s: Abrir a próxima não abriu a conversa %d" % (nome, segunda))
    if not pg.locator("[data-k=resposta]").input_value().strip():
        falhas.append("%s: a próxima abriu sem resposta pronta" % nome)
    if segunda not in esperando(pg):
        falhas.append("%s: abrir a próxima enviou alguma coisa" % nome)
        return falhas
    # revisor (sobra de 23/12): depois do Abrir a próxima, o Enviar dela funciona com um toque, como o da primeira
    caixa = pg.locator("[data-k=enviar]").bounding_box()
    pg.mouse.click(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    pg.wait_for_timeout(500)
    if segunda in esperando(pg) or not pg.locator("[data-k=conv-enviada]").is_visible():
        falhas.append("%s: depois do Abrir a próxima, um toque no Enviar não enviou a conversa %d" % (nome, segunda))
    return falhas


def vigiar(pg, origem, erros, fora):
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.on("request", lambda q: fora.append(q.url) if not (q.url.startswith(origem) or q.url.startswith("data:")) else None)
    pg.route("http*://**", lambda r: r.continue_() if r.request.url.startswith(origem) else r.abort())


def main():
    todas = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for rot, larg, alt, cel in TAMANHOS:
            opc = dict(viewport={"width": larg, "height": alt}, has_touch=cel, is_mobile=cel,
                       locale="pt-BR", timezone_id="America/Sao_Paulo")
            erros, fora = [], []
            c = nav.new_context(**opc)
            pg = c.new_page()
            vigiar(pg, "file://", erros, fora)
            todas += conferir(pg, DEMO, "demo %s" % rot)
            c.close()
            todas += ["demo %s: erro na página: %s" % (rot, e) for e in erros] + ["demo %s: rede para fora: %s" % (rot, u) for u in fora]
            s, db = iniciar_app()
            erros, fora = [], []
            c = nav.new_context(**opc)
            pg = c.new_page()
            vigiar(pg, s.origem, erros, fora)
            pg.goto(s.origem + "/")
            pg.wait_for_selector("[data-k=senha]")
            pg.fill("[data-k=senha]", "senha-de-teste")
            pg.fill("[data-k=senha2]", "senha-de-teste")
            pg.click("[data-k=entrar]")
            pg.wait_for_selector("#titulo-tela")
            todas += conferir(pg, s.origem + "/", "app %s" % rot)
            c.close()
            s.shutdown()
            s.server_close()
            os.unlink(db)
            todas += ["app %s: erro na página: %s" % (rot, e) for e in erros] + ["app %s: rede para fora: %s" % (rot, u) for u in fora]
        nav.close()
    if todas:
        print("FALHOU:")
        print("\n".join(todas))
        sys.exit(1)
    print("OK: dois toques no Enviar mandam um e-mail só; Abrir a próxima só abre. Demonstração e aplicativo, 1280 e 390 px.")


if __name__ == "__main__":
    main()
