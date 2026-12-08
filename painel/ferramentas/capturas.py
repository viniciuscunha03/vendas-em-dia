#!/usr/bin/env python3
"""Tira as capturas de cada tela em 390 e 1280 px, claro e escuro, em capturas/. Usa a demonstração."""
import os
import sys

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))
from playwright.sync_api import sync_playwright  # noqa: E402
import gerar_demo  # noqa: E402

OUT = os.path.join(RAIZ, "capturas")
DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TELAS = [("hoje", "#/hoje"), ("caixa", "#/caixa"), ("conversa", "#/caixa/1"), ("agenda-dia", "#/agenda"), ("agenda-semana", "#/agenda"),
         ("clientes", "#/clientes"), ("ficha", "#/clientes/4"), ("funil", "#/funil"), ("pos-reuniao", "#/pos/1"),
         ("numeros", "#/numeros"), ("conexoes", "#/conexoes")]
NOVAS = ["reunioes", "reuniao-sem", "adicionar-transcricao", "consentimento", "reuniao-recebida", "reuniao-sugestao", "leitura",
         "leitura-busca", "reuniao-analisando", "combinados-edicao", "combinados-revisao", "reuniao-registrada", "reuniao-decidido",
         "ficha-combinados", "ficha-combinados-secao", "preparo", "hoje-com-bloco", "hoje-cobranca", "cobranca", "funil-proximo"]


def main(so=None):
    gerar_demo.gerar()
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        for w, h in ((390, 844), (1280, 800)):
            for tema, nome_t in (("light", "claro"), ("dark", "escuro")):
                c = b.new_context(viewport={"width": w, "height": h}, color_scheme=tema, has_touch=w < 900, is_mobile=w < 900,
                                  device_scale_factor=2 if w < 900 else 1, locale="pt-BR", timezone_id="America/Sao_Paulo")
                pg = c.new_page()
                erros = []
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.goto(DEMO)
                pg.wait_for_selector("#titulo-tela")
                pg.wait_for_timeout(500)
                if nome_t == "claro":
                    pg.screenshot(path=os.path.join(OUT, "primeira-vez-%d-%s.png" % (w, nome_t)))
                pg.click("[data-k=dica-pular]")
                foto = lambda nome, inteira=False: pg.screenshot(path=os.path.join(OUT, "%s-%d-%s.png" % (nome, w, nome_t)), full_page=inteira)  # noqa: E731
                ir = lambda rota: (pg.goto(DEMO + rota), pg.evaluate("irPara()"), pg.wait_for_selector("#titulo-tela"), pg.wait_for_timeout(350))  # noqa: E731
                api = lambda m, c, corpo=None: pg.evaluate("a => api(a[0], a[1], a[2])", [m, c, corpo])  # noqa: E731
                if not so or set(so) & set(NOVAS):
                    # reuniões antes de tudo: lista e a reunião sem transcrição
                    ir("#/reunioes"); foto("reunioes")
                    ir("#/reunioes/6"); foto("reuniao-sem")
                    pg.click("[data-k=tx-adicionar]"); pg.wait_for_timeout(300); foto("adicionar-transcricao")
                    pg.click("[data-k=tx-de-pasta]"); pg.wait_for_timeout(200)
                    pg.click("[data-k='pasta:mercado-sol-2026-12-04.txt']"); pg.wait_for_timeout(250); foto("consentimento")
                    pg.keyboard.press("Escape")
                    # a reunião da Aurora: transcrição da pasta e análise (o simulado responde na hora)
                    api("POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
                    ir("#/reunioes/1"); foto("reuniao-recebida")
                    pg.evaluate("window.ATRASO_ANALISE = 0")
                    api("POST", "/api/reunioes/1/analisar")
                    ir("#/reunioes/1"); foto("reuniao-sugestao")
                    ir("#/reunioes/1/leitura/f21"); pg.wait_for_timeout(500); foto("leitura")
                    pg.fill("[data-k=busca-tx]", "estoque"); pg.wait_for_timeout(500); foto("leitura-busca")
                    # analisando: a Sol, com o assistente demorando
                    api("POST", "/api/reunioes/6/transcricao", {"origem": "pasta", "nome": "mercado-sol-2026-12-04.txt", "consentimento": True})
                    pg.evaluate("window.ATRASO_ANALISE = 9999")
                    api("POST", "/api/reunioes/6/analisar")
                    ir("#/reunioes/6"); foto("reuniao-analisando")
                    pg.evaluate("window.ATRASO_ANALISE = 0")
                for nome, rota in TELAS:
                    if so and nome not in so:
                        continue
                    pg.goto(DEMO + rota)
                    pg.wait_for_selector("#titulo-tela")
                    if nome == "agenda-semana":
                        pg.click("[data-k=ag-semana]")
                    if nome == "agenda-dia":
                        pg.click("[data-k=ag-dia]")
                    pg.wait_for_timeout(350)
                    pg.screenshot(path=os.path.join(OUT, "%s-%d-%s.png" % (nome, w, nome_t)))
                    if nome in ("hoje", "ficha", "pos-reuniao", "conversa") and nome_t == "claro":
                        pg.screenshot(path=os.path.join(OUT, "%s-%d-%s-inteira.png" % (nome, w, nome_t)), full_page=True)
                if not so or set(so) & set(NOVAS):
                    # combinados: edição estruturada, registrar, e onde aparecem depois
                    ir("#/pos/1")
                    pg.click("[data-k=ver-combinados]"); pg.wait_for_timeout(300)
                    pg.locator("#pos-combinados").scroll_into_view_if_needed(); pg.wait_for_timeout(200); foto("combinados-edicao")
                    pg.click("[data-k=pronto-combinados]"); pg.wait_for_timeout(200)
                    pg.locator(".rev[data-campo=combinados]").scroll_into_view_if_needed(); pg.wait_for_timeout(200); foto("combinados-revisao")
                    pg.click("[data-k=pos-tudo]"); pg.wait_for_selector(".feito-tela"); pg.wait_for_timeout(300); foto("reuniao-registrada")
                    ir("#/reunioes/1"); foto("reuniao-decidido", True)
                    ir("#/clientes/1"); foto("ficha-combinados")
                    pg.locator("section.combinados").scroll_into_view_if_needed(); pg.wait_for_timeout(200); foto("ficha-combinados-secao")
                    prox = [x for x in api("GET", "/api/reunioes")["proximas"] if x["cliente"]["id"] == 1][0]
                    ir("#/reunioes/%d" % prox["id"]); foto("preparo")
                    ir("#/hoje"); foto("hoje-com-bloco")
                    api("POST", "/api/relogio", {"dias": 3})
                    pg.goto(DEMO + "#/hoje"); pg.reload(); pg.wait_for_selector("#titulo-tela"); pg.wait_for_timeout(400)
                    if pg.locator("[data-k='bloco:b-cobrar']").count():
                        pg.click("[data-k='bloco:b-cobrar']"); pg.wait_for_timeout(250)
                    foto("hoje-cobranca")
                    pg.click("[data-k^='abre:k-']"); pg.wait_for_timeout(350); foto("cobranca")
                    pg.keyboard.press("Escape")
                    api("POST", "/api/relogio", {"dias": 0})
                    pg.goto(DEMO + "#/funil"); pg.reload(); pg.wait_for_selector("#titulo-tela"); pg.wait_for_timeout(400); foto("funil-proximo")
                # folhas
                pg.goto(DEMO + "#/clientes/10")
                pg.wait_for_selector("[data-k=f-whats]")
                pg.click("[data-k=f-whats]")
                pg.click("[data-k=wa-abrir]")
                pg.wait_for_timeout(350)
                pg.screenshot(path=os.path.join(OUT, "whatsapp-simulado-%d-%s.png" % (w, nome_t)))
                pg.keyboard.press("Escape")
                pg.goto(DEMO + "#/hoje")
                pg.wait_for_selector("[data-k=reorganizar]")
                pg.click("[data-k=reorganizar]")
                pg.wait_for_timeout(350)
                pg.screenshot(path=os.path.join(OUT, "reorganizar-%d-%s.png" % (w, nome_t)))
                pg.keyboard.press("Escape")
                pg.click("[data-k=ag-principal], [data-k=ag-respondeu]")
                pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(OUT, "baixa-com-desfazer-%d-%s.png" % (w, nome_t)))
                print(w, nome_t, "erros:", erros)
                c.close()
        # tela de senha do aplicativo (primeiro uso)
        import tempfile
        import threading
        from servidor.http_local import Servidor
        from servidor.montar import montar
        from servidor.seguranca import Guarda
        db = tempfile.mktemp(suffix=".db")
        p = montar(caminho_db=db)
        s = Servidor(p, Guarda(p.reg, iteracoes=1000), porta=0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        for w, h in ((390, 844), (1280, 800)):
            c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 900 else 1, locale="pt-BR")
            pg = c.new_page()
            pg.goto(s.origem + "/")
            pg.wait_for_selector("[data-k=senha]")
            pg.screenshot(path=os.path.join(OUT, "senha-primeiro-uso-%d-claro.png" % w))
            c.close()
        s.shutdown()
        s.server_close()
        os.unlink(db)
        b.close()


if __name__ == "__main__":
    main(sys.argv[1:] or None)
