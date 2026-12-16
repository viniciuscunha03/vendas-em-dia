#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, sobra de 11/12), na demonstração, no celular (390 px) e no computador (1280 px).

Sobras da usuária de teste na ligação da Cantina da Nonna: "a etapa sugerida não muda a etapa do cliente" (11/12) e
"dois Levar para a ficha e um Confirmar tudo confundem; a busca não acha o Pietro" (12/12, 11h).
Desde 13/12, Confirmar tudo leva junto o que está marcado no bloco "Para conferir na ficha".
1. Na revisão há um botão Levar para a ficha só, e o bloco diz que vai junto no Confirmar tudo.
2. Depois de Confirmar tudo nada falta levar, e o aviso diz o que foi para a ficha.
3. A ficha mostra a etapa Em retomada, o Pietro como segundo contato e o lado pessoal marcado.
4. A busca de Clientes acha o Pietro.
5. Com não chamar, o segundo contato fica sem Ligar e sem Copiar.
Também roda dentro de testes/navegador.py (checar).

Uso: python3 testes/navegador_confirmar_e_ficha.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador_para_lembrar import marcar  # noqa: E402
from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402

CANTINA = "cantina-da-nonna-2026-12-03.txt"


def abrir_revisao(pg, largo):
    """Guarda e analisa a conversa da Cantina; para na revisão das sugestões. Devolve o roteiro."""
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 1")
    r = Roteiro(pg, "demo", largo)
    pg.wait_for_timeout(400)
    if pg.locator("#dica").is_visible():
        r.toque("[data-k=dica-pular]")
    ir_reunioes(r, largo)
    r.toque("[data-k=reg-pasta]")
    r.toque("[data-k='reg-arq:%s']" % CANTINA)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)
    pg.wait_for_timeout(300)
    return r


def rodar_sem_levar(b, largo, falhas):
    """Revisor (14/12): sem nada marcado para a ficha, o Ver ficha também fica à vista sem rolar, e aparece uma vez só."""
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    r = abrir_revisao(pg, largo)
    pg.evaluate("() => document.querySelectorAll('label.ficha-marca input:checked').forEach(e => e.click())")
    pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")  # onde ela está ao confirmar (usuária de teste, 16/12)
    r.toque("[data-k=pos-tudo]")
    pg.wait_for_selector("[data-k=pos-falta-ficha]", timeout=5000)
    pg.wait_for_timeout(300)
    ver = pg.locator("[data-k=pos-ficha]")
    if ver.count() != 1:
        falhas.append("%s: faltando levar algo, há %d Ver ficha, devia haver 1" % (nome, ver.count()))
    caixa = ver.first.bounding_box()
    if not pg.evaluate("([x, y]) => { var e = document.elementFromPoint(x, y); return !!e && !!e.closest('[data-k=pos-ficha]'); }",
                       [caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2]):
        falhas.append("%s: faltando levar algo, o Ver ficha não está à vista sem rolar: %s" % (nome, caixa))
    c.close()


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    r = abrir_revisao(pg, largo)
    # 0. usuária de teste (13/12, 11h21): duas tarefas abertas, cada uma no seu item, com o título no plural
    ta = pg.locator("[data-k=ficha-tarefa-antiga]")
    if not ta.count() or "Tarefas que já estavam abertas" not in ta.inner_text() or ta.locator("li").count() != 2:
        falhas.append("%s: o bloco das tarefas abertas devia ter o título no plural e dois itens" % nome)
    elif pg.evaluate("() => getComputedStyle(document.querySelector('[data-k=ficha-tarefa-antiga] ul')).listStyleType") != "disc":
        falhas.append("%s: os itens das tarefas abertas estão sem marcador" % nome)
    marcar(pg, largo, "assumiu a cozinha")  # usuária de teste (12/12, 11h): a marca não pode sumir no Confirmar tudo

    # 1. usuária de teste (12/12, 11h: "dois Levar para a ficha e um Confirmar tudo confundem"): na revisão há um
    # Levar para a ficha só (no pé), e o bloco diz que vai junto no Confirmar tudo
    n_levar = pg.locator("main button:has-text('Levar para a ficha')").count()
    if n_levar != 1:
        falhas.append("%s: a revisão tem %d botões Levar para a ficha, devia ter 1" % (nome, n_levar))
    if "Vai junto no Confirmar tudo" not in pg.locator("[data-k=pos-ficha-nota]").inner_text():
        falhas.append("%s: o bloco da ficha não diz que vai junto no Confirmar tudo" % nome)
    r.toque("[data-k=pos-tudo]")
    pg.wait_for_selector(".feito-tela", timeout=5000)

    # 2. Confirmar tudo já levou o marcado: nada falta levar e o aviso diz o que foi
    if pg.locator(".pos-main [data-k=pos-ficha-sugere]").count() or pg.locator("[data-k=pos-falta-ficha]").count():
        falhas.append("%s: depois de Confirmar tudo, a tela ainda pede para levar à ficha" % nome)
    aviso = pg.locator("#torrada").inner_text() if pg.locator("#torrada").count() else ""
    if "Levado para a ficha" not in aviso:
        falhas.append("%s: o aviso do Confirmar tudo não diz o que foi para a ficha: %r" % (nome, aviso))

    # 2b. revisor (12/12, 04h49): prazo vencido (relógio em 7/12) não aparece como se estivesse em dia; combinar a
    # entrega com o Pietro vai até 8/12 (gabarito: de 04/12 a 08/12)
    criados = pg.locator(".feito-criados li.rev-it")
    textos = [criados.nth(i).inner_text() for i in range(criados.count())]
    vencidos = [t for t in textos if "Prazo já passou" in t]
    if len(vencidos) != 2 or any("8/12" in v for v in vencidos):
        falhas.append("%s: as 2 tarefas até 4/12 deviam dizer Prazo já passou, e as de 8/12 não: %s" % (nome, vencidos))
    if not any("Pietro" in t and "8/12" in t for t in textos):
        falhas.append("%s: combinar a entrega com o Pietro devia ir até 8/12: %s" % (nome, textos))

    # 2c. revisor (14/12, 10h34): em 390 px o aviso flutuante cobria o Ver ficha; ele entra na tela, sem Desfazer repetido
    if pg.locator("#torrada").is_visible():
        falhas.append("%s: o aviso flutuante cobre a tela Reunião registrada" % nome)
    fluxo = pg.locator("[data-k=pos-feito-levado]")
    if not fluxo.count() or not fluxo.inner_text().startswith("Levado para a ficha") or fluxo.locator("button").count():
        falhas.append("%s: a tela Reunião registrada devia dizer o que foi para a ficha, sem outro Desfazer" % nome)
    # revisor (14/12, 10h49): o texto é fixo (não some aos 7 s, a tela não pula) e o Ver ficha fica à vista sem rolar
    caixa = pg.locator("[data-k=pos-ficha]").bounding_box()
    centro_e_ele = caixa and pg.evaluate("([x, y]) => { var e = document.elementFromPoint(x, y); return !!e && !!e.closest('[data-k=pos-ficha]'); }",
                                         [caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2])
    abas = pg.evaluate("() => { var a = document.querySelector('.abas'); if (!a) return null; var r = a.getBoundingClientRect(); return r.height && getComputedStyle(a).display !== 'none' ? r.top : null; }")
    fim_visivel = abas if abas is not None else pg.viewport_size["height"]
    if not caixa or caixa["y"] + caixa["height"] > fim_visivel or not centro_e_ele:
        falhas.append("%s: o Ver ficha não está à vista sem rolar (acima da barra de abas): %s, abas em %s" % (nome, caixa, abas))
    pg.wait_for_timeout(7500)
    depois = pg.locator("[data-k=pos-ficha]").bounding_box()
    if not pg.locator("[data-k=pos-feito-levado]").count() or not depois or abs(depois["y"] - caixa["y"]) > 1:
        falhas.append("%s: a tela Reunião registrada pulou ou perdeu o Levado para a ficha depois de 7 s" % nome)
    tela = pg.locator("main").inner_text()  # revisor (15/12): a aba se chama Tarefas
    if "no Hoje" in tela or "Cobrança em Tarefas" not in tela:
        falhas.append("%s: a tela Reunião registrada chama Tarefas de Hoje" % nome)
    cortadas = pg.evaluate("() => Array.from(document.querySelectorAll('.feito-criados .rev-it .t')).filter(e => e.scrollHeight > e.clientHeight + 1).map(e => e.textContent)")
    if cortadas:  # usuária de teste (14/12, 11h19): "(o..." escondia o "o Estoque faz; você confere"
        falhas.append("%s: tarefa criada cortada na tela Reunião registrada: %s" % (nome, cortadas))
    # usuária de teste (14/12): no celular o Desfazer ficava sozinho numa linha, com cara de botão principal
    topos = [pg.locator("[data-k=%s]" % k).bounding_box()["y"] for k in ("pos-hoje", "pos-ficha", "pos-desfazer")]
    if max(topos) - min(topos) > 1:
        falhas.append("%s: os atalhos da tela Reunião registrada não cabem numa linha só: %s" % (nome, topos))
    # 3. a ficha mostra o que entrou: etapa, Pietro como segundo contato e o lado pessoal marcado
    r.toque("[data-k=pos-ficha]")
    pg.wait_for_selector("[data-k=f-entrou]", timeout=5000)
    # usuária de teste (15/12): o que entrou (7 itens, com o lado pessoal marcado) fica dobrado, para Por que falar hoje aparecer antes
    if "Ver os 7 itens que entraram" not in pg.locator("[data-k=f-entrou]").inner_text():
        falhas.append("%s: a lista do Entrou agora, com 7 itens, devia vir dobrada" % nome)
    pg.evaluate("window.scrollTo(0, 0)")
    cx = pg.locator("[data-k=f-vencendo] .r").bounding_box()
    if not cx or cx["y"] > fim_visivel:
        falhas.append("%s: os combinados atrasados não aparecem na ficha sem rolar: %s" % (nome, cx))
    r.toque("[data-k=f-entrou-ver]")
    ficha = pg.locator("main").inner_text()
    if "Etapa: Em retomada" not in ficha:
        falhas.append("%s: Confirmar tudo não mudou a etapa da Cantina" % nome)
    # 3a. usuária de teste (14/12, 10h15): no computador o aviso flutuante tapava as tarefas antigas do Entrou agora;
    # o aviso do Confirmar tudo entra no quadro, como o do Levar para a ficha
    if pg.locator("#torrada").is_visible():
        falhas.append("%s: o aviso flutuante segue por cima da ficha depois de Confirmar tudo" % nome)
    # usuária de teste (15/12): a Reunião registrada já disse o que foi, com Desfazer; a ficha não repete o aviso
    if pg.locator("[data-k=f-entrou-aviso]").count():
        falhas.append("%s: a ficha repete o aviso da Reunião registrada" % nome)
    # usuária de teste (14/12): com dois combinados atrasados, Antes de ligar dizia só "último combinado até 8/12"
    atr = pg.locator(".porque-f [data-k=f-vencendo]")
    if not atr.count() or not atr.inner_text().startswith("2 combinados atrasados e 1 para hoje") or atr.locator("li").count() != 3:
        falhas.append("%s: Por que falar hoje devia começar pelos 2 combinados atrasados e 1 para hoje" % nome)
    if "Próximo passo: amanhã" not in pg.locator(".porque-f").inner_text():
        falhas.append("%s: o próximo passo de amanhã devia dizer que é o próximo passo" % nome)
    if "Último combinado" in ficha:
        falhas.append("%s: o último combinado repete o próximo passo, escrito logo acima" % nome)
    # revisor (14/12): aos 7 s a ficha pulava embaixo do dedo
    y0 = pg.locator("[data-k=f-antes]").bounding_box()["y"]
    pg.wait_for_timeout(7500)
    if abs(pg.locator("[data-k=f-antes]").bounding_box()["y"] - y0) > 1:
        falhas.append("%s: depois de 7 s a ficha pulou" % nome)
    antigas = [x for x in ficha.split("\n") if x.startswith("Tarefa de antes da conversa: ")]
    if len(antigas) != 2 or "Ligar e reconhecer" not in antigas[0]:
        falhas.append("%s: as tarefas de antes da conversa deviam vir as 2, na ordem da revisão: %s" % (nome, antigas))
    # usuária de teste (15/12): o pedido chegou com defeito; antes de falar de estoque, a reclamação
    if "Houve reclamação em 27/10" not in ficha or "para uma ocasião" in ficha:
        falhas.append("%s: Antes de ligar devia lembrar a reclamação do último pedido" % nome)
    if "assumiu a cozinha" not in ficha:  # revisor (12/12, 11h16): o pessoal marcado chega à ficha
        falhas.append("%s: o lado pessoal marcado antes de Confirmar tudo não chegou à ficha" % nome)
    outro = pg.locator("[data-k=f-outros]")
    if not outro.count() or "Pietro" not in outro.inner_text() or not pg.locator("[data-k='f-outro-ligar:0']").count():
        falhas.append("%s: a ficha da Cantina não mostra o Pietro como segundo contato com Ligar" % nome)
    elif pg.locator("[data-k='f-outro-ligar:0']").get_attribute("href") != "tel:00900000313":
        falhas.append("%s: o Ligar do Pietro não aponta para o telefone dele" % nome)
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
        falhas.append("%s: a ficha da Cantina passa da largura da tela" % nome)

    # 3b. revisor (15/12): o Desfazer do Confirmar tudo fica na ficha e, se ela volta, na Reunião registrada, enquanto
    # for a última gravação
    textos_l = pg.locator("[data-k=f-entrou] ul").bounding_box()["width"] / pg.locator("[data-k=f-entrou]").bounding_box()["width"]
    if textos_l < 0.85:  # revisor (15/12): aberta, a lista não pode ficar espremida pela coluna do Desfazer
        falhas.append("%s: a lista aberta do Entrou agora usa só %d%% da largura" % (nome, textos_l * 100))
    if not pg.locator("[data-k=f-entrou-desfazer]").is_visible():
        falhas.append("%s: a ficha não tem o Desfazer do Confirmar tudo" % nome)
    pg.go_back()
    pg.wait_for_selector(".feito-tela", timeout=5000)
    if not pg.locator("[data-k=pos-desfazer]").count():
        falhas.append("%s: ao voltar para a Reunião registrada, o Desfazer sumiu" % nome)
    r.toque("[data-k=pos-ficha]")
    pg.wait_for_selector("[data-k=f-vencendo]", timeout=5000)
    # 3c. revisor (15/12): adiar o próximo passo não esconde o combinado atrasado com o mesmo texto
    desconto = "Responder à Gio sobre o desconto, depois de falar com o dono"
    r.toque("[data-k=f-proximo]")
    pg.fill("#px-passo", desconto)
    pg.fill("#px-data", "2026-12-20")
    r.toque("[data-k=px-salvar]")
    pg.wait_for_function("t => document.querySelector('.porque-f .proximo').innerText.includes(t)", arg=desconto, timeout=5000)
    if desconto not in pg.locator("[data-k=f-vencendo]").inner_text():
        falhas.append("%s: adiar o próximo passo escondeu o combinado atrasado" % nome)
    pg.go_back()
    pg.wait_for_selector(".feito-tela", timeout=5000)
    if pg.locator("[data-k=pos-desfazer]").count():
        falhas.append("%s: depois de outra gravação, o Desfazer da Reunião registrada desfaria a coisa errada" % nome)

    # 4. sobra da usuária de teste (12/12, 11h): a busca de Clientes acha o Pietro
    pg.evaluate("location.hash = '#/clientes'")
    pg.wait_for_selector("#cl-q")
    pg.fill("#cl-q", "Pietro")
    pg.wait_for_timeout(500)
    achados = pg.locator("#cl-lista").inner_text()
    if "Cantina" not in achados:
        falhas.append("%s: a busca por Pietro não acha a Cantina da Nonna" % nome)
    else:
        # usuária de teste (13/12): no computador o resultado ficava abaixo da dobra; e a linha não dizia o Pietro
        lin = pg.locator("#cl-lista a", has_text="Cantina").first
        cx = lin.bounding_box()
        if not cx or cx["y"] + cx["height"] > pg.viewport_size["height"]:
            falhas.append("%s: o resultado da busca por Pietro fica fora da tela" % nome)
        if "Pietro" not in lin.inner_text():
            falhas.append("%s: o resultado da busca não diz que achou pelo Pietro" % nome)
        caixa_busca = pg.locator("#cl-q").bounding_box()
        if caixa_busca and caixa_busca["y"] > 250:
            falhas.append("%s: a caixa de busca desceu para o meio da tela (y=%d)" % (nome, caixa_busca["y"]))

    # 5. sobra do revisor (12/12): quem pediu para não ser chamado fica sem Ligar e sem Copiar também no segundo contato
    pg.evaluate("""() => { var e = 'giovana@cantinadanonna.example'; window.CRM_BASE = window.CRM_BASE || {};
        window.CRM_BASE[e] = Object.assign({}, window.CRM_BASE[e] || {}, { nao_chamar: true }); }""")
    pg.locator("#cl-lista a", has_text="Cantina").first.click()
    pg.wait_for_selector("[data-k=f-nao-chamar]", timeout=5000)
    if not pg.locator("[data-k=f-outros]").count():
        falhas.append("%s: com não chamar, o segundo contato sumiu da ficha (devia ficar, sem Ligar)" % nome)
    if pg.locator("[data-k='f-outro-ligar:0'], [data-k='f-outro-copiar:0']").count():
        falhas.append("%s: quem pediu para não ser chamado ainda tem Ligar ou Copiar no segundo contato" % nome)
    pg.evaluate("() => { window.CRM_BASE['giovana@cantinadanonna.example'].nao_chamar = false; }")

    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def checar(b):
    """Roda as checagens com o navegador já aberto e devolve as falhas (usado também por testes/navegador.py)."""
    falhas = []
    for largo in (False, True):
        rodar(b, largo, falhas)
        rodar_sem_levar(b, largo, falhas)
    return falhas


def principal():
    import gerar_demo
    gerar_demo.gerar()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: Confirmar tudo leva à ficha o que está marcado, um Levar para a ficha só, busca acha o Pietro, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
