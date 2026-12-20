#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade de Conexões, 10/12 10h), na demonstração.

Em 1280x800, 960x800, 900x800, 390x844 e 360x740: sem rolar para o lado; a dica de uso não aparece em Conexões
(ela falava do cartão Agora, que não existe aqui) e volta na tela seguinte; cada conexão mostra o estado em
texto e um Conectar de 44 px; o link "Como vai funcionar" tem 44 px de toque;
título da conexão em uma linha (revisor, 10/12 10h); no computador, cartões da mesma linha com título e Conectar na mesma altura.
10/12 11h (8b): cada cartão com uma frase só, de até 10 palavras, e sem a lista Lê/Grava/IA; o botão diz o que faz
("Ver como conectar") e a folha mostra o que lê, grava e passa pela IA, com o aviso de simulação.
10/12 14h: cada cartão diz em palavras se funciona ("Funcionando" ou o problema); no WhatsApp, a linha de situação
não usa a palavra "leitura".
10/12 15h: no topo, uma frase diz se está tudo certo hoje; o cartão não tem mais o selo "Simulado" ao lado de
"Funcionando" (a linha diz "Funcionando (dados de teste)"), e "teste" aparece uma vez só no cartão.

Uso: python3 testes/navegador_conexoes.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402

DICA = "() => { const d = document.getElementById('dica'); return !!d && !d.hidden; }"


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (960, 800), (900, 800), (390, 844), (360, 740)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_timeout(400)
            antes = pg.evaluate(DICA)
            pg.evaluate("location.hash = '#/conexoes'")
            pg.wait_for_selector(".cnx")
            pg.wait_for_timeout(300)
            x = pg.evaluate("""() => ({ geral: ((document.querySelector('main .cnx-geral') || {}).textContent || '').trim(),
              geral_antes: (() => { const g = document.querySelector('main .cnx-geral'), l = document.querySelector('main .conexoes');
                return !!g && !!l && !!(g.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING); })(),
              sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
              link: Math.round(document.querySelector("[data-k='docs-topo']").getBoundingClientRect().height),
              cartoes: [...document.querySelectorAll('.cnx')].map(c => { const r = c.getBoundingClientRect();
                const t = c.querySelector('h2').getBoundingClientRect(); const bt = c.querySelector('.bt').getBoundingClientRect();
                const h2 = c.querySelector('h2'); const lh = parseFloat(getComputedStyle(h2).lineHeight) || 24;
                return { umalinha: h2.getBoundingClientRect().height < lh * 1.5, y: Math.round(r.top), tit: Math.round(t.top), bt: Math.round(bt.top), bth: Math.round(bt.height),
                  selo: !!c.querySelector('.estado'), texto: c.innerText,
                  resumo: ((c.querySelector('.cnx-resumo') || {}).textContent || '').trim(), dl: !!c.querySelector('dl'),
                  rotulo: c.querySelector('.bt').textContent.trim(), chave: (c.querySelector('.bt').dataset.k || '').replace('conectar-', ''),
                  funciona: ((c.querySelector('.cnx-funciona') || {}).textContent || '').trim(),
                  sit: (() => { const p = c.querySelector('.cnx-situacao'); if (!p) return null;
                    const lh = parseFloat(getComputedStyle(p).lineHeight) || 20;
                    return { txt: p.textContent.trim(), umalinha: p.getBoundingClientRect().height < lh * 1.5 }; })() }; }) })""")
            nome = str(w)
            if x["sw"] > x["cw"]:
                falhas.append("%s: rola para o lado (%d/%d)" % (nome, x["sw"], x["cw"]))
            if pg.evaluate(DICA):
                falhas.append("%s: dica de uso aberta em Conexões" % nome)
            if not (x["geral"].startswith("Tudo funcionando hoje") or "de atenção:" in x["geral"]) or not x["geral_antes"]:
                falhas.append("%s: falta a frase do topo que diz se está tudo certo hoje: %r" % (nome, x["geral"]))
            if not x["cartoes"]:
                falhas.append("%s: nenhuma conexão na tela" % nome)
            if x["link"] < 44:
                falhas.append("%s: link Como vai funcionar com %d px de toque" % (nome, x["link"]))
            for k in x["cartoes"]:
                if not k["umalinha"]:
                    falhas.append("%s: título da conexão quebra em duas linhas" % nome)
                if k["selo"] or "Simulado" in k["texto"]:
                    falhas.append("%s: cartão %s ainda com o selo Simulado ao lado de Funcionando" % (nome, k["chave"]))
                if k["texto"].lower().count("teste") > 1:
                    falhas.append("%s: cartão %s repete a ideia de teste: %r" % (nome, k["chave"], k["texto"]))
                palavras = len(k["resumo"].split())
                frases = len([f for f in k["resumo"].replace(";", ".").split(".") if f.strip()])
                if not k["resumo"] or palavras > 10 or k["resumo"].count(".") > 1:
                    falhas.append("%s: descrição do cartão com %d palavras (máximo 10, uma frase): %r" % (nome, palavras, k["resumo"]))
                if k["dl"]:
                    falhas.append("%s: cartão ainda com a lista Lê/Grava/IA (vai na folha)" % nome)
                if k["rotulo"] != "Ver como conectar":
                    falhas.append("%s: botão do cartão diz %r, não diz o que faz" % (nome, k["rotulo"]))
                if not k["sit"] or not k["sit"]["txt"]:
                    falhas.append("%s: cartão sem a linha de situação (funciona hoje e última leitura)" % nome)
                else:
                    if not k["sit"]["umalinha"] and w == 360:
                        falhas.append("%s: linha de situação quebra em duas linhas: %r" % (nome, k["sit"]["txt"]))
                    if k["chave"] == "mensageria" and "leitura" in k["sit"]["txt"].lower():
                        falhas.append("%s: WhatsApp fala em leitura (confunde com abrir a conversa): %r" % (nome, k["sit"]["txt"]))
                    if "Conectado" in k["sit"]["txt"]:
                        falhas.append("%s: linha de situação diz Conectado: %r" % (nome, k["sit"]["txt"]))
                # 10/12 14h: diz em palavras se funciona, ou qual é o problema
                if k["funciona"] not in ("Funcionando (dados de teste)", "Ainda não usada", "Desligada", "Ainda não respondeu"):
                    falhas.append("%s: cartão %s não diz se funciona: %r" % (nome, k["chave"], k["funciona"]))
                if k["bth"] < 44:
                    falhas.append("%s: Conectar com %d px de altura" % (nome, k["bth"]))
            linhas = {}
            for k in x["cartoes"]:
                linhas.setdefault(k["y"], []).append(k)
            for y, ks in linhas.items():
                if len(ks) > 1:
                    if len({k["tit"] for k in ks}) > 1:
                        falhas.append("%s: títulos da linha em alturas diferentes %s" % (nome, [k["tit"] for k in ks]))
                    if len({k["bt"] for k in ks}) > 1:
                        falhas.append("%s: Conectar da linha em alturas diferentes %s" % (nome, [k["bt"] for k in ks]))
            pg.locator("[data-k='conectar-agenda']").click()
            pg.wait_for_selector("dialog[open]")
            folha = pg.locator("dialog[open]").inner_text()
            for t in ("Como conectar Google Agenda", "No protótipo, nada é conectado.", "Lê", "Grava", "Passa pela IA", "Passo 1"):
                if t not in folha:
                    falhas.append("%s: a folha de conectar não mostra %r" % (nome, t))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            if antes:
                # 15/12: desde 10/12 cada dica só aparece na tela de que fala (navegador_dica_tela.py); a primeira é do Início
                pg.evaluate("location.hash = '#/inicio'")
                pg.wait_for_timeout(500)
                if not pg.evaluate(DICA):
                    falhas.append("%s: a dica de uso não voltou na tela seguinte" % nome)
            else:
                falhas.append("%s: a dica de uso não estava aberta no começo (o teste não conferiu)" % nome)
            if erros or fora:
                falhas.append("%s: erros %s, rede %s" % (nome, erros, fora))
            c.close()
        b.close()
    if falhas:
        print("FALHOU:\n" + "\n".join(falhas))
        sys.exit(1)
    print("OK: Conexões com linha de situação em cada cartão (uma linha em 360 px, sem Conectado), sem rolar para o lado, sem dica de uso (volta na tela seguinte), estado em texto, Conectar e link de 44 px, título em uma linha,"
          " títulos e Conectar alinhados por linha no computador; cartões com uma frase de até 10 palavras, botão Ver como conectar,"
          " folha com Lê, Grava, Passa pela IA e passos. 1280, 960, 900, 390 e 360 px.")


if __name__ == "__main__":
    principal()
