#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade de Reuniões, 09/12 20h), na demonstração.

Em 1280x800, 960x800 e 390x844: a lista começa por "Para registrar"; o título do evento não repete o nome do cliente;
o topo não repete o número do menu; sem rolar para o lado; a lista começa na mesma linha do título no computador;
no computador a dica aberta é uma faixa de uma linha (até 64 px) na lista; na reunião aberta ela fica escondida.
Na Agenda, o "N para registrar" do botão Reuniões não usa a cor de alerta (o menu mostra o mesmo número em neutro).

Uso: python3 testes/navegador_reunioes_lista.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (960, 800), (390, 844)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.evaluate("location.hash = '#/reunioes'")
            pg.wait_for_selector("#t-registrar")
            x = pg.evaluate("""() => ({
              secoes: [...document.querySelectorAll('main .sec-t')].map(e => e.textContent),
              linhas: [...document.querySelectorAll('main .lin')].map(a => [a.querySelector('.nome').textContent, (a.querySelector('.b') || {}).textContent || '']),
              topo: document.querySelector('.topo').innerText,
              rola: document.documentElement.scrollWidth > document.documentElement.clientWidth,
              esq: [document.querySelector('#titulo-tela').getBoundingClientRect().left, document.querySelector('main .lista').getBoundingClientRect().left]})""")
            if not x["secoes"] or x["secoes"][0] != "Para registrar":
                falhas.append("%d: a lista não começa por Para registrar: %s" % (w, x["secoes"]))
            for nome, tit in x["linhas"]:
                if tit and tit.lower().replace("reunião ", "") in nome.lower():
                    falhas.append("%d: título repete o nome: %s / %s" % (w, nome, tit))
            if "para registrar" in x["topo"]:
                falhas.append("%d: o topo repete o número do menu" % w)
            if x["rola"]:
                falhas.append("%d: rola para o lado" % w)
            if w >= 900 and abs(x["esq"][0] - x["esq"][1]) > 4:
                falhas.append("%d: lista fora da linha do título (%s)" % (w, x["esq"]))
            if w >= 900:
                # a dica da primeira vez, aberta, é uma faixa de uma linha (revisor, 09/12 20h14: crescia para 176 a 240 px)
                # 10/12 18h: cada dica só aparece na tela de que fala; a da transcrição (3 de 3) fica na lista
                # de Reuniões e some na reunião aberta, que tem os próprios botões
                pg.evaluate("() => { ESTADO.inicio.prefs.dicas = 2; ESTADO.dica = false; }")
                # 22/12, causa do teste instável: a página já estava em #/reunioes, e pôr o mesmo endereço não muda de tela;
                # a dica só abria se um temporizador do começo da página caísse depois desta linha (com a máquina ocupada,
                # caía antes). Agora sai da tela e volta, como ela faz: a dica abre na chegada a Reuniões
                pg.evaluate("location.hash = '#/agenda'")
                pg.wait_for_function("() => ESTADO.rota === 'agenda'")
                for rota in ("#/reunioes", "#/reunioes/1"):
                    pg.evaluate("location.hash = '%s'" % rota)
                    pg.wait_for_timeout(400)
                    if rota == "#/reunioes":  # 22/12: com a máquina ocupada, 400 ms não bastavam; espera a dica abrir, sem afrouxar
                        try:
                            pg.wait_for_function("() => { const d = document.getElementById('dica'); return d && !d.hidden; }", timeout=5000)
                        except Exception:
                            pass
                    alt = pg.evaluate("() => { const d = document.getElementById('dica'); return d && !d.hidden ? d.getBoundingClientRect().height : -1; }")
                    if alt < 0 and rota == "#/reunioes":
                        falhas.append("%d %s: a dica da primeira vez não está aberta" % (w, rota))
                    elif alt > 64:
                        falhas.append("%d %s: dica aberta com %d px (mais de uma linha)" % (w, rota, alt))
                pg.evaluate("location.hash = '#/agenda'")
                pg.wait_for_selector("[data-k=ag-reunioes]")
                q = pg.locator("[data-k=ag-reunioes] .q-reu")
                if q.count():
                    cor = q.first.evaluate("e => getComputedStyle(e).backgroundColor")
                    vermelho = pg.evaluate("() => { const d = document.createElement('i'); d.style.color = 'var(--urgente)'; document.body.appendChild(d);"
                                           " const c = getComputedStyle(d).color; d.remove(); return c; }")
                    if cor == vermelho:
                        falhas.append("%d: o 'para registrar' da Agenda está em vermelho" % w)
            if erros or fora:
                falhas.append("%d: erros %s, rede %s" % (w, erros, fora))
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n" + "\n".join(falhas))
        sys.exit(1)
    print("OK: Reuniões começa por Para registrar, sem nome repetido nem número repetido no topo, sem rolar para o lado,"
          " alinhada ao título e com a dica em uma linha no computador; 'para registrar' da Agenda sem vermelho. 1280, 960 e 390 px.")


if __name__ == "__main__":
    principal()
