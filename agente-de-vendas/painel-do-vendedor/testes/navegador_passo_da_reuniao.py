#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (descoberta de 16/12, defeito 6, e sobras da usuária de teste).

1. Confirmada a reunião da Aurora, a tela pergunta se ela resolveu o próximo passo de antes; Resolveu troca pela tarefa nova.
2. Com tudo desmarcado, a tela só confirma o que ficou; o Falta levar para a ficha aceita "Não levar".
3. A resposta pronta da Caixa avisa do contato registrado hoje, com o Enviar à vista.

Uso: python3 testes/navegador_passo_da_reuniao.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402
from testes.navegador_confirmar_e_ficha import abrir_revisao  # noqa: E402

CAPTURAS = os.environ.get("CAPTURAS", "")


def pedir(pg, metodo, caminho, corpo=None):
    return pg.evaluate("([m, c, b]) => window.BackendDemo.tratarSincrono(m, c, b || {})", [metodo, caminho, corpo])


def a_vista(pg, sel):
    """O centro do elemento está na tela e nada o cobre."""
    cx = pg.locator(sel).bounding_box()
    return bool(cx) and pg.evaluate("([x, y, s]) => { var e = document.elementFromPoint(x, y); return !!e && !!e.closest(s); }",
                                    [cx["x"] + cx["width"] / 2, cx["y"] + cx["height"] / 2, sel])


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def foto(qual):
        if CAPTURAS:
            pg.screenshot(path=os.path.join(CAPTURAS, "%s-%s.png" % (qual, nome)))

    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 0")
    pedir(pg, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
    pedir(pg, "POST", "/api/reunioes/1/analisar")
    pg.goto(DEMO + "#/pos/1")
    pg.wait_for_selector("[data-k=pos-tudo]")
    pg.wait_for_timeout(300)
    foto("revisao")
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_selector("[data-k=pos-passo]", timeout=5000)
    # usuária de teste (17/12): "Criado: 3 tarefas" e a lista mostrava 2. A próxima tarefa, que não é combinado, abre a lista
    tarefas = [x for x in pg.locator(".criados .m").all_inner_texts() if "arefa" in x and "Cobrança" not in x]
    frase = pg.inner_text(".feito-tela .nota")
    conferir(("Criado: %d tarefa" % len(tarefas)) in frase, "a lista mostra %d tarefas e a frase diz %s" % (len(tarefas), frase))
    pg.wait_for_timeout(300)
    foto("pergunta")
    conferir("50 caixas que faltaram" in pg.inner_text("[data-k=pos-passo]"), "a pergunta não diz qual é o passo")
    conferir(a_vista(pg, "[data-k=pos-passo-sim]"), "o Resolveu não está à vista sem rolar")
    # revisor (17/12): ela troca o passo na ficha e volta; a pergunta some, e um pedido atrasado não apaga o que ela escreveu
    antes = pedir(pg, "GET", "/api/clientes/1")["dados"]
    pedir(pg, "POST", "/api/clientes/1/proximo", {"proximo_passo": "Cobrar a fábrica", "proximo_data": "2026-12-08"})
    pg.evaluate("location.hash = '#/clientes/1'")
    pg.wait_for_timeout(300)
    pg.evaluate("location.hash = '#/pos/1'")
    pg.wait_for_selector(".feito-tela")
    pg.wait_for_timeout(300)
    conferir(not pg.locator("[data-k=pos-passo]").count(), "a pergunta cita um passo que já não é o da ficha")
    pedir(pg, "POST", "/api/clientes/1/proximo", {"proximo_passo": antes["proximo_passo"], "proximo_data": antes["proximo_data"]})
    pg.evaluate("location.hash = '#/clientes/1'")
    pg.wait_for_timeout(300)
    pg.evaluate("location.hash = '#/pos/1'")
    pg.wait_for_selector("[data-k=pos-passo-nao]")
    pg.click("[data-k=pos-passo-nao]")
    pg.wait_for_timeout(300)
    conferir("50 caixas" in pg.inner_text("[data-k=pos-passo]") and not pg.locator("[data-k=pos-passo-sim]").count(), "depois do Ainda não, a tela não diz qual passo ficou")
    pedir(pg, "POST", "/api/desfazer")  # desfaz só a volta do passo; recomeça a pergunta
    pedir(pg, "POST", "/api/desfazer")
    pg.evaluate("PASSO_POS.fica = false; atualizar()")
    pg.wait_for_selector("[data-k=pos-passo-sim]")
    conferir(pg.locator("[data-k=pos-ficha]").count() == 1 and a_vista(pg, "[data-k=pos-ficha]"), "o Ver ficha não está à vista sem rolar")
    pg.click("[data-k=pos-passo-sim]")
    pg.wait_for_timeout(400)
    conferir(not pg.locator("[data-k=pos-passo]").count(), "a pergunta continua depois de respondida")
    f = pedir(pg, "GET", "/api/clientes/1")["dados"]
    conferir(f["proximo_passo"] == "Enviar tabela e sugestão de pedido", "o passo novo não entrou: " + f["proximo_passo"])
    c.close()

    # revisor (17/12): confirmar só a próxima tarefa e depois o resto não perde a pergunta
    c = contexto(b, largo)
    pg = c.new_page()
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 0")
    pedir(pg, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
    pedir(pg, "POST", "/api/reunioes/1/analisar")
    pg.goto(DEMO + "#/pos/1")
    pg.wait_for_selector("[data-k=ver-tarefa]")
    pg.locator("button[data-k=ver-tarefa]").click()
    pg.click("[data-k=conf-tarefa]")
    pg.wait_for_timeout(400)
    conferir(pg.locator("#torrada").is_visible() and a_vista(pg, "[data-k=pos-tudo]") and a_vista(pg, "#torrada"), "o aviso do campo gravado cobre o Confirmar o resto")
    foto("campo-gravado")
    # sobra de 17/12: com um campo gravado, a frase acima do botão diz Confirmar o resto, como o botão
    diz = pg.inner_text("[data-k=pos-pe-diz]")
    conferir("Nada foi gravado ainda" not in pg.inner_text("main"), "com um campo gravado, a tela diz que nada foi gravado")
    conferir(diz.startswith("Confirmar o resto") and pg.inner_text("[data-k=pos-tudo]").strip() == "Confirmar o resto", "a frase do pé não acompanha o botão: " + diz)
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_selector(".feito-tela")
    pg.wait_for_timeout(300)
    # usuária de teste (17/12): a frase soma o que cada toque criou, e não só o último
    frase = pg.inner_text(".feito-tela .nota")
    tarefas = [x for x in pg.locator(".criados .m").all_inner_texts() if "arefa" in x and "Cobrança" not in x]
    conferir("Criado: 3 tarefas, 2 eventos na agenda, 1 cobrança em 10/12." in frase and len(tarefas) == 3, "a frase não soma os toques: %s, %s" % (frase, tarefas))
    conferir(pg.locator("[data-k=pos-passo-sim]").count() == 1, "confirmando campo a campo, a pergunta do próximo passo some")
    # sobra de 17/12: desfazer só o último toque e confirmar de novo não esquece o que o primeiro campo criou
    pg.evaluate("desfazer()")
    pg.wait_for_selector("[data-k=pos-tudo]")
    pg.wait_for_timeout(300)
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_selector(".feito-tela")
    pg.wait_for_timeout(300)
    frase = pg.inner_text(".feito-tela .nota")
    conferir("Criado: 3 tarefas, 2 eventos na agenda, 1 cobrança em 10/12." in frase and pg.locator("[data-k=pos-passo-sim]").count() == 1,
             "depois de desfazer o último toque e confirmar de novo, a tela esqueceu o primeiro: " + frase)
    # revisor (17/12): desfeita a reunião e marcada como feita, a tela não pode dizer que criou tarefas
    pg.evaluate("desfazer().then(desfazer)")
    pg.wait_for_selector("[data-k=pos-descartar]")
    pg.wait_for_timeout(300)
    pg.click("[data-k=pos-descartar]")
    pg.wait_for_selector("[data-k=pos-concluir]")
    pg.click("[data-k=pos-concluir]")
    pg.wait_for_selector(".feito-tela")
    conferir("Criado" not in pg.inner_text(".feito-tela"), "depois do Desfazer, a tela diz que criou: " + pg.inner_text(".feito-tela"))
    c.close()

    c = contexto(b, largo)
    pg = c.new_page()
    abrir_revisao(pg, largo)
    pg.evaluate("() => document.querySelectorAll('label.ficha-marca input:checked').forEach(e => e.click())")
    pg.click("[data-k=pos-tudo]")
    pg.wait_for_selector("[data-k=pos-falta-ficha]", timeout=5000)
    pg.wait_for_timeout(300)
    tela = pg.inner_text(".feito-tela")
    conferir("Na ficha ficou só o registro da reunião" in tela and "Ficaram de fora: a etapa sugerida" in tela and "Criado: 4 tarefas" in tela, "nada marcado, a tela não diz o que ficou: " + tela)
    conferir(not pg.locator("[data-k=pos-nao-levar]").count(), "ela já desmarcou tudo e a tela pergunta de novo")
    conferir(not pg.locator("[data-k=pos-levar-ficha]").is_visible(), "o bloco da ficha não está dobrado")
    conferir(a_vista(pg, "[data-k=pos-levar-depois]"), "Levar algo para a ficha não está à vista")
    foto("falta-levar")
    # a página aberta de novo não lembra o que ela desmarcou: aí o Falta levar aparece, com o Não levar à mão
    pg.evaluate("MARCAS_POS = {}; atualizar()")
    pg.wait_for_selector("[data-k=pos-nao-levar]")
    pg.wait_for_timeout(300)
    conferir("Falta levar para a ficha" in pg.inner_text(".feito-tela") and a_vista(pg, "[data-k=pos-nao-levar]"), "o Não levar não está à vista sem rolar")
    pg.click("[data-k=pos-nao-levar]")
    pg.wait_for_timeout(400)
    conferir(not pg.locator("[data-k=pos-falta-ficha]").count(), "o Falta levar para a ficha continua depois do Não levar")
    conferir("Na ficha fica só o registro da reunião" in pg.inner_text("body"), "não diz que nada foi levado")
    c.close()

    c = contexto(b, largo)
    pg = c.new_page()
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pedir(pg, "POST", "/api/clientes/6/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": ""})
    cv = next(x["id"] for g in pedir(pg, "GET", "/api/caixa")["dados"]["grupos"] for x in g["conversas"] if x["cliente"] and x["cliente"]["id"] == 6)
    pg.goto(DEMO + "#/caixa/%d" % cv)
    pg.wait_for_selector("[data-k=conv-falou]")
    pg.wait_for_timeout(300)
    foto("falou-hoje")
    conferir("Você já fez contato hoje (ligação, às 10:4" in pg.inner_text("[data-k=conv-falou]"), "aviso do contato de hoje")
    conferir(a_vista(pg, "[data-k=enviar]"), "com o aviso, o Enviar não está à vista")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()


def main():
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    print("\n".join(falhas) if falhas else "Passo da reunião: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
