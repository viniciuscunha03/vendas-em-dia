#!/usr/bin/env python3
"""Teste no Chromium (tarefa 16, itens 1 e 7 da vendedora), na demonstração, no celular (390 px) e no computador (1280 px).

1. Conversa que não está na agenda: Reuniões, Registrar conversa da pasta, arquivo do Ateliê Margarida, cliente sugerido,
   consentimento, Guardar e analisar. A reunião nova abre e a revisão chega. Meta: no máximo 6 toques.
7. Na reunião da Marta, escolher na pasta a conversa do Ateliê: aviso de que parece ser de outra reunião, com
   "Escolher outro arquivo" em destaque e "Usar mesmo assim".

Uso: python3 testes/navegador_fora_da_agenda.py
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402

META_TOQUES = 6
ATELIE = "atelie-margarida-2026-12-03.txt"


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    pg.evaluate("window.ATRASO_ANALISE = 1")
    r = Roteiro(pg, "demo", largo)
    pg.wait_for_timeout(400)
    if pg.locator("#dica").is_visible():
        r.toque("[data-k=dica-pular]")

    # 7. conversa de outro cliente escolhida na reunião da Marta
    pg.evaluate("location.hash = '#/reunioes/1'")
    pg.wait_for_selector("[data-k=tx-adicionar]")
    r.toque("[data-k=tx-adicionar]")
    r.toque("[data-k=tx-de-pasta]")
    r.toque("[data-k='pasta:%s']" % ATELIE)
    pg.wait_for_selector("[data-k=aviso-conversa]")
    aviso = pg.locator("[data-k=aviso-conversa]").inner_text()
    if "A conversa é de 03/12/2026 e a reunião é de 07/12/2026." not in aviso:
        falhas.append("%s: o aviso não diz a data: %r" % (nome, aviso))
    if "Marta Lins não fala na conversa" not in aviso:
        falhas.append("%s: o aviso não diz que a Marta não fala: %r" % (nome, aviso))
    if "cheio" not in (pg.locator("[data-k=aviso-outro]").get_attribute("class") or ""):
        falhas.append("%s: Escolher outro arquivo deveria estar em destaque" % nome)
    r.toque("[data-k=aviso-outro]")
    pg.wait_for_selector("[data-k='pasta:aurora-2026-12-07.vtt']")
    r.toque("[data-k='pasta:aurora-2026-12-07.vtt']")
    pg.wait_for_selector("#tx-ok")
    if pg.locator("[data-k=aviso-conversa]").count():
        falhas.append("%s: a conversa certa da reunião não deveria avisar" % nome)
    r.toque("[data-k=fechar-folha]")

    # 1. conversa fora da agenda
    ir_reunioes(r, largo)
    r.comeca("registrar conversa fora da agenda")
    r.toque("[data-k=reg-pasta]")
    r.toque("[data-k='reg-arq:%s']" % ATELIE)
    pg.wait_for_selector("[data-k=reg-sugerido]")
    if "Ateliê Margarida" not in pg.locator("[data-k=reg-sugerido]").inner_text():
        falhas.append("%s: o cliente sugerido não é o Ateliê Margarida" % nome)
    r.toque("[data-k=reg-sugerido]")
    pg.wait_for_selector("#tx-ok")
    if pg.locator("[data-k=aviso-conversa]").count():
        falhas.append("%s: o cliente certo não deveria avisar" % nome)
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)  # a revisão abre sozinha
    # 10/12 17h (vendedora): o aviso "Transcrição guardada" não fica por cima da revisão no celular
    if pg.locator("#torrada").is_visible() and "Transcrição guardada" in pg.locator("#torrada").inner_text():
        falhas.append("%s: o aviso Transcrição guardada continua por cima da revisão" % nome)
    # 10/12 17h: a demonstração traz a análise de exemplo do Ateliê, tirada da conversa (tarefa 16, etapa 5)
    if "R$ 680,00" not in pg.locator("main").inner_text():
        falhas.append("%s: a revisão do Ateliê não traz a análise de exemplo (proposta de R$ 680,00)" % nome)
    # 16h30 (vendedora): a reunião fica com a data da conversa (10/12); a revisão não acusa data diferente
    if pg.locator("[data-k=conf-data]").count() and "não bate" in pg.locator("[data-k=conf-data]").inner_text():
        falhas.append("%s: a reunião registrada não ficou com a data da conversa: %r" % (nome, pg.locator("[data-k=conf-data]").inner_text()))
    # 10/12 18h (tarefa 16, item 4): o que vai para a ficha aparece na revisão, e o aviso não fala em texto colado
    ficha = pg.locator("[data-k=pos-ficha-sugere]")
    if not ficha.count():
        falhas.append("%s: a revisão não mostra o bloco Para conferir na ficha" % nome)
    else:
        tf = ficha.inner_text()
        for esperado in ("Em conversa", "Alice", "já foi marcada para 10/12", "não é tarefa", "11/12"):
            if esperado not in tf:
                falhas.append("%s: falta %r no bloco da ficha" % (nome, esperado))
    if "texto colado" in pg.locator("[data-k=pos-exemplo]").inner_text():
        falhas.append("%s: o aviso fala em texto colado, mas a conversa veio da pasta" % nome)
    t = r.toques[r.tarefa] + r.campos[r.tarefa]
    print(nome, "toques até a revisão:", t)
    if t > META_TOQUES:
        falhas.append("%s: passou da meta: %d toques" % (nome, t))
    # 11/12 4h (vendedora, 10/12 18h26: "passar para a ficha ainda é comigo, um por um"): etapa e lembrete vêm marcados,
    # o lado pessoal vem desmarcado (decisão do orquestrador, privacidade); ela marca só o ateliê de 2021 e leva num toque
    for m in pg.locator("[data-k=ficha-pessoal] input[type=checkbox]").all():
        if m.is_checked():
            falhas.append("%s: item do lado pessoal veio marcado sem a vendedora marcar" % nome)
    for k in ("ficha-etapa", "ficha-lembretes"):
        if not pg.locator("[data-k=%s] input[type=checkbox]" % k).first.is_checked():
            falhas.append("%s: %s deveria vir marcado" % (nome, k))
    # 11/12 5h (vendedora, 04h18: "Levar para a ficha só aparece rolando"): fica no pé fixo, visível sem rolar
    pg.evaluate("window.scrollTo(0, 0)")
    pe = pg.locator("[data-k=pos-levar-pe]")
    caixa, alto = (pe.bounding_box() if pe.count() else None), pg.viewport_size["height"]
    if not caixa or caixa["y"] < 0 or caixa["y"] + caixa["height"] > alto:
        falhas.append("%s: Levar para a ficha não aparece sem rolar, junto do Confirmar tudo" % nome)
    pg.locator("label.ficha-marca", has_text="2021").click()
    pg.locator("[data-k=pos-levar-pe]").click()  # 13/12: o bloco da revisão não tem mais botão próprio
    pg.wait_for_selector("[data-k=f-entrou]", timeout=10000)
    if pg.locator("[data-k=f-entrou-ver]").count():
        pg.locator("[data-k=f-entrou-ver]").click()  # 15/12: com mais de 4 itens a lista vem dobrada
    te = pg.locator("[data-k=f-entrou]").inner_text()
    for esperado in ("Em conversa", "2021", "11/12", "Registro da reunião"):
        if esperado not in te:
            falhas.append("%s: a ficha não mostra o que entrou: falta %r" % (nome, esperado))
    if "Alice" in pg.locator("main").inner_text():
        falhas.append("%s: a Alice foi desmarcada e mesmo assim entrou na ficha" % nome)
    if "R$ 680,00" not in pg.locator("[aria-label='Linha do tempo']").inner_text():
        falhas.append("%s: o registro da reunião não aparece na linha do tempo" % nome)
    # 11/12 5h (vendedora): a visita de 17/12 já está marcada; a ficha não manda mais marcar
    # 15/12: olha onde a ficha manda fazer; desde 14/12 a linha do tempo cita a tarefa antiga, dizendo que a visita já foi marcada
    mandam = pg.locator(".porque-f, [data-k=f-antes], .combinados, [aria-label='Tarefas'].bloco-f")
    if not mandam.count() or any("marcar uma visita" in x for x in mandam.all_inner_texts()):
        falhas.append("%s: a ficha ainda manda marcar uma visita que já está marcada" % nome)
    # sessão das 13h30 de 11/12 (usuária de teste: "confirmei duas vezes"): marcar e levar já confirma; nada a confirmar de novo
    if pg.locator("[data-k^='pessoal-sim:']").count():
        falhas.append("%s: a ficha ainda pede para confirmar o lado pessoal que ela já marcou" % nome)
    tl = pg.locator("[aria-label='Linha do tempo']").inner_text()
    if "2021" not in tl or "a confirmar" in tl:
        falhas.append("%s: o lado pessoal marcado não entrou confirmado na linha do tempo" % nome)
    pg.evaluate("location.hash = '#/reunioes'")
    pg.wait_for_selector("text=Ateliê Margarida")
    if not re.search(r"(?<!\d)0?3 dez", pg.locator("[data-k^='reu:']", has_text="Ateliê Margarida").first.inner_text()):
        falhas.append("%s: na lista, a reunião do Ateliê não está em 3 dez" % nome)

    # escolher na busca um cliente que não é da conversa avisa
    r.toque("[data-k=reg-pasta]")
    r.toque("[data-k='reg-arq:boa-mesa-2026-12-03.vtt']")
    pg.wait_for_selector("[data-k=reg-busca]")
    pg.locator("[data-k=reg-busca]").fill("Aurora")
    pg.wait_for_selector("[data-k^='reg-cli:']")
    r.toque("[data-k^='reg-cli:']")
    pg.wait_for_selector("[data-k=aviso-conversa]")
    if "Marta Lins não fala na conversa" not in pg.locator("[data-k=aviso-conversa]").inner_text():
        falhas.append("%s: cliente errado escolhido na busca sem aviso" % nome)
    c.close()
    if erros:
        falhas.append("%s: erros no console: %s" % (nome, erros))
    if fora:
        falhas.append("%s: requisições para fora: %s" % (nome, fora))


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        rodar(b, False, falhas)
        rodar(b, True, falhas)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: conversa fora da agenda e aviso de conversa de outra reunião, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
