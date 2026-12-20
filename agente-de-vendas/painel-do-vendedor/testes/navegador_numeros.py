#!/usr/bin/env python3
"""Teste no Chromium (tarefa 14, passada de usabilidade de Números do mês, 10/12 10h), na demonstração.

10/12 15h: palavra sempre ao lado do número e da comparação; Clientes ativos no mesmo dia do mês anterior.
Em 1280x800, 960x800, 390x844 e 360x740: sem rolar para o lado; a dica de uso não aparece em Números do mês
(ela falava do cartão Agora, que não existe aqui) e volta na tela seguinte; etapa sem negócio não tem barra
nem "R$ 0,00, 0 negócios" (as vazias ficam numa linha "Sem negócios: ..."); cada etapa com barra diz
"N negócio(s), R$ ..."; no computador todas as barras de um funil têm o mesmo comprimento; o número grande
não repete a palavra do nome ("9 clientes" e "Clientes ativos"); os dois funis um embaixo do outro;
o valor em reais nunca parte entre linhas (revisor, 10/12 10h); o primeiro número é "Vendido no mês" em reais,
comparado com o mesmo período do mês anterior, sem partir (10/12 14h).

Uso: python3 testes/navegador_numeros.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402


def w_largo(pg):
    return pg.evaluate("window.matchMedia('(min-width:900px)').matches")


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in ((1280, 800), (960, 800), (390, 844), (360, 740), (320, 568)):
            c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900,
                              locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_timeout(400)
            antes = pg.evaluate("() => { const d = document.getElementById('dica'); return !!d && !d.hidden; }")
            pg.evaluate("location.hash = '#/numeros'")
            pg.wait_for_selector(".nums")
            pg.wait_for_timeout(300)
            inicio = pg.evaluate("""() => { const t = document.getElementById('titulo-tela'), f = document.querySelector('[data-k=faltam]').getBoundingClientRect(),
              n = document.querySelector('nav.abas'), pe = n && getComputedStyle(n).display !== 'none' ? n.getBoundingClientRect().top : innerHeight;
              return { titulo: t.scrollWidth <= t.clientWidth + 1 && t.scrollHeight <= t.clientHeight + 2, faltam: f.bottom <= pe,
              partido: [...document.querySelectorAll('.num-resposta, .num .cmp')].filter(e => { const s = e.firstChild;
                return [...s.textContent.matchAll(/R\\$.[\\d.]+,\\d\\d/g)].some(m => { const r = document.createRange(); r.setStart(s, m.index); r.setEnd(s, m.index + m[0].length); return r.getClientRects().length > 1; }); }).map(e => e.textContent),
              telas: document.documentElement.scrollHeight / innerHeight }; }""")
            for k in ("num-tabela", "num-funis"):  # no celular, a um toque
                if pg.locator("[data-k=%s]" % k).count():
                    pg.click("[data-k=%s]" % k)
            pg.wait_for_timeout(150)
            x = pg.evaluate("""() => {
              const d = document.getElementById('dica');
              const blocos = [...document.querySelectorAll('.funis-v .bloco-f')].map(b => ({
                trilhos: [...b.querySelectorAll('.barras .trilho')].map(t => Math.round(t.getBoundingClientRect().width)),
                bv: [...b.querySelectorAll('.barras .bv')].map(e => e.textContent),
                larg: Math.round(b.querySelector('.barras') ? b.querySelector('.barras').getBoundingClientRect().width : 0),
                parte: [...b.querySelectorAll('.barras .bv, h2 .dir')].filter(e => {
                  const r = document.createRange(); const t = e.firstChild; if (!t) return false;
                  const i = t.textContent.indexOf('R$'); if (i < 0) return false;
                  r.setStart(t, i); r.setEnd(t, t.textContent.length); return r.getClientRects().length > 1; }).map(e => e.textContent),
                sem: (b.querySelector('.sem-neg') || {}).textContent || '' }));
              const nums = [...document.querySelectorAll('.num')].map(n => ({ v: n.querySelector('.v').textContent,
                nm: n.querySelector('.nm').textContent, cmp: n.querySelector('.cmp').textContent,
                linhas: (() => { const r = document.createRange(); r.selectNodeContents(n.querySelector('.v'));
                  return new Set([...r.getClientRects()].map(q => Math.round(q.top))).size; })() }));
              return { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                dica: !!d && !d.hidden, blocos: blocos, nums: nums, texto: document.querySelector('main').innerText }; }""")
            nome = str(w)
            # tarefa 6, etapa 2 (13/12): a positivação aparece no cartão Compraram no mês
            if "2 de 9 clientes ativos (22%)" not in x["texto"] or "ositivação" in x["texto"]:
                falhas.append("%s: falta a parte dos clientes ativos em Compraram no mês, ou voltou a palavra Positivação" % nome)
            # usuária de teste (15/12): a primeira linha responde se o mês está melhor ou pior e quantos faltam comprar; o
            # título aparece inteiro; no celular, quem falta comprar está na primeira tela e a página cabe em 3 telas
            if not x["texto"].replace("\u00a0", " ").startswith("Você vendeu R$ ") or "7 clientes ativos ainda não compraram neste mês" not in x["texto"][:160]:
                falhas.append("%s: Números não começa com a resposta: %r" % (nome, x["texto"][:160]))
            if not inicio["titulo"]:
                falhas.append("%s: o título de Números está cortado" % nome)
            if inicio["partido"]:  # revisor (15/12): em 320 px o "R$" ficava numa linha e o número na outra
                falhas.append("%s: valor em reais partido: %s" % (nome, inicio["partido"]))
            if 360 <= w < 900 and (not inicio["faltam"] or inicio["telas"] > 3.2):
                falhas.append("%s: no celular, quem falta comprar fora da primeira tela ou página comprida: %s" % (nome, inicio))
            # tarefa 6, etapa 5 (14/12): evolução por quinzena (4 períodos) e, num toque, por mês (3)
            n_q = pg.locator("[data-k=evolucao] tbody tr").count()
            pg.click("[data-k=evo-meses]")
            pg.wait_for_timeout(250)
            n_m = pg.locator("[data-k=evolucao] tbody tr").count()
            if pg.evaluate("() => document.activeElement && document.activeElement.dataset.k") != "evo-meses":
                falhas.append("%s: o foco não ficou no botão Por mês depois do toque" % nome)
            if (n_q, n_m) != (4, 3) or "Dezembro, até dia 7" not in pg.locator("[data-k=evolucao]").inner_text():
                falhas.append("%s: a evolução devia ter 4 quinzenas e 3 meses: %d e %d" % (nome, n_q, n_m))
            ordem = pg.evaluate("""() => { const q = document.querySelector('[data-k=evolucao]'); const ks = [...q.querySelectorAll('[data-k=evo-resumo], [data-k=evo-nota], table')]
              .map(e => e.dataset.k || 'tabela'); return ks.join(','); }""")
            if ordem != "evo-resumo,evo-nota,tabela":
                falhas.append("%s: a frase e a explicação deviam vir antes da tabela: %s" % (nome, ordem))
            pg.click("[data-k=evo-quinzenas]")
            pg.wait_for_timeout(250)
            if x["sw"] > x["cw"] or pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"):
                falhas.append("%s: rola para o lado (%d/%d)" % (nome, x["sw"], x["cw"]))
            if x["dica"]:
                falhas.append("%s: dica de uso aberta em Números do mês" % nome)
            if "R$ 0,00, 0 neg" in x["texto"] or "0 negócios, R$ 0,00" in x["texto"]:
                falhas.append("%s: etapa vazia com barra e R$ 0,00" % nome)
            if len(x["blocos"]) != 2:
                falhas.append("%s: esperava 2 funis, achou %d" % (nome, len(x["blocos"])))
            for i, bl in enumerate(x["blocos"]):
                for v in bl["bv"]:
                    if "negócio" not in v or "R$" not in v:
                        falhas.append("%s funil %d: número da etapa não diz o que é: %r" % (nome, i, v))
                if bl["parte"]:
                    falhas.append("%s funil %d: valor em reais parte no meio da linha: %s" % (nome, i, bl["parte"]))
                if w >= 900 and len(set(bl["trilhos"])) > 1:
                    falhas.append("%s funil %d: barras de comprimentos diferentes %s" % (nome, i, bl["trilhos"]))
            if len(x["blocos"]) == 2 and x["blocos"][0]["larg"] and x["blocos"][0]["larg"] != x["blocos"][1]["larg"]:
                falhas.append("%s: funis lado a lado (barras curtas); devem ficar um embaixo do outro" % nome)
            if not any(bl["sem"].startswith("Sem negócios:") for bl in x["blocos"]):
                falhas.append("%s: etapas vazias não aparecem juntas em 'Sem negócios: ...'" % nome)
            # 10/12 14h: o valor vendido em reais vem primeiro, contra o mesmo período do mês anterior, sem partir
            if not x["nums"] or x["nums"][0]["nm"] != "Vendido no mês" or not x["nums"][0]["v"].startswith("R$ "):
                falhas.append("%s: o primeiro número não é o valor vendido em reais: %r" % (nome, x["nums"][:1]))
            elif not x["nums"][0]["cmp"].startswith("1 a ") or "R$ " not in x["nums"][0]["cmp"].replace("\u00a0", " "):
                falhas.append("%s: valor vendido sem comparação com o mesmo período: %r" % (nome, x["nums"][0]["cmp"]))
            elif x["nums"][0]["linhas"] > 1:
                falhas.append("%s: valor vendido parte em duas linhas" % nome)
            # 10/12 15h (sobra da vendedora): a palavra fica ao lado do número e da comparação ("9 clientes", "2 contatos");
            # sem ela, a Bia hesitou no 9 e no 2. Isto substitui a regra das 10h de não repetir a palavra do nome.
            for n in x["nums"][1:]:
                if not any(c.isalpha() for c in n["v"]):
                    falhas.append("%s: número sem a palavra ao lado: %r (%s)" % (nome, n["v"], n["nm"]))
                if n["cmp"].strip().rstrip(".")[-1:].isdigit():
                    falhas.append("%s: comparação termina num número sem palavra: %r" % (nome, n["cmp"]))
            ativos = [n for n in x["nums"] if n["nm"] == "Clientes ativos"]
            if ativos and not ativos[0]["cmp"].startswith("Em 7 de novembro: "):
                falhas.append("%s: Clientes ativos não compara com o mesmo dia do mês anterior: %r" % (nome, ativos[0]["cmp"]))
            # sobra da usuária de teste (13/12): ver quais retornos entraram na conta
            pg.click("[data-k=ret-quais]")
            pg.wait_for_timeout(150)
            if pg.locator(".ret-l li").count() != 3 or "Atrasado" not in pg.locator(".ret-l").inner_text():
                falhas.append("%s: Ver quais entraram devia listar os 3 retornos atrasados" % nome)
            else:
                # usuária de teste (14/12): o retorno abre a ficha do cliente; revisor: como a lista de quem não comprou,
                # a ficha volta para Números (celular) e, ao voltar, a lista segue aberta com o foco no item
                pg.locator(".ret-l .lin").nth(1).click()
                pg.wait_for_timeout(400)
                if not pg.evaluate("() => location.hash").startswith("#/clientes/"):
                    falhas.append("%s: o retorno atrasado não abre a ficha" % nome)
                elif not w_largo(pg) and not pg.locator("header a[href='#/numeros']").count():
                    falhas.append("%s: a ficha aberta pelo retorno não volta para Números" % nome)
                pg.go_back()
                pg.wait_for_selector("[data-k=faltam]")
                pg.wait_for_timeout(300)
                if not pg.evaluate("() => document.querySelector('details.ret-quais').open"):
                    falhas.append("%s: ao voltar da ficha, Ver quais entraram fechou" % nome)
                elif pg.evaluate("() => document.activeElement && document.activeElement.dataset.k") != "ret:1":
                    falhas.append("%s: ao voltar da ficha, o foco não voltou ao retorno aberto" % nome)
                if len(set(pg.evaluate("() => [...document.querySelectorAll('[data-k]')].map(e => e.dataset.k)"))) != \
                        len(pg.evaluate("() => [...document.querySelectorAll('[data-k]')].map(e => e.dataset.k)")):
                    falhas.append("%s: chave data-k repetida em Números" % nome)
            # sobra da usuária de teste (13/12): quem ainda não comprou no mês, a um toque da ficha
            pg.click("[data-k=faltam]")
            pg.wait_for_timeout(150)
            n_f = pg.locator(".faltam-l li").count()
            if n_f != 7:
                falhas.append("%s: Ainda não compraram devia listar 7 clientes, listou %d" % (nome, n_f))
            elif pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth"):
                falhas.append("%s: a lista de quem não comprou rola para o lado" % nome)
            elif pg.locator(".faltam-l .lin").first.bounding_box()["height"] < 44:
                falhas.append("%s: linha de quem não comprou com menos de 44 px" % nome)
            else:
                # revisor (14/12): abrir a ficha e voltar deixa a lista aberta, com o foco no cliente de onde ela saiu
                alvo = pg.locator(".faltam-l .lin").nth(5)
                k = alvo.get_attribute("data-k")
                alvo.click()
                pg.wait_for_selector("[data-k=f-entrou], .ficha, #titulo-tela")
                pg.wait_for_timeout(300)
                pg.go_back()
                pg.wait_for_selector("[data-k=faltam]")
                pg.wait_for_timeout(300)
                if not pg.evaluate("() => document.querySelector('details.faltam').open"):
                    falhas.append("%s: ao voltar da ficha, a lista de quem não comprou fechou" % nome)
                elif pg.evaluate("() => document.activeElement && document.activeElement.dataset.k") != k:
                    falhas.append("%s: ao voltar da ficha, o foco não voltou ao cliente aberto" % nome)
                if not w_largo(pg):
                    # usuária de teste (14/12): no celular, a ficha aberta por Números volta para Números pelo topo
                    pg.locator(".faltam-l .lin").nth(5).click()
                    pg.wait_for_timeout(400)
                    volta = pg.locator("header a[href='#/numeros']")
                    if not volta.count():
                        falhas.append("%s: a ficha aberta por Números não volta para Números" % nome)
                    else:
                        volta.first.click()
                        pg.wait_for_selector("[data-k=faltam]")
                    # revisor (14/12): por outro caminho, o voltar e o foco da lista não valem mais
                    pg.locator(".faltam-l .lin").nth(5).click()
                    pg.wait_for_timeout(300)
                    cid = k.split(":")[1]
                    pg.evaluate("location.hash = '#/clientes'")
                    pg.wait_for_timeout(300)
                    pg.evaluate("location.hash = '#/clientes/%s'" % cid)
                    pg.wait_for_timeout(400)
                    if pg.locator("header a[href='#/numeros']").count():
                        falhas.append("%s: a ficha aberta por Clientes diz voltar para Números" % nome)
                    pg.evaluate("location.hash = '#/hoje'")
                    pg.wait_for_timeout(300)
                    pg.evaluate("location.hash = '#/numeros'")
                    pg.wait_for_timeout(400)
                    if pg.evaluate("() => (document.activeElement && document.activeElement.dataset.k || '').indexOf('falta:') === 0"):
                        falhas.append("%s: Números pelo menu pulou para o cliente aberto antes" % nome)
            if antes:
                # desde o recado do Vini de 10/12 (navegador_dica_tela.py) cada dica só aparece na tela de que fala; a
                # primeira é do Início e de Tarefas, então é no Início que ela volta (antes o teste ia para Clientes)
                pg.evaluate("location.hash = '#/inicio'")
                pg.wait_for_timeout(500)
                if not pg.evaluate("() => { const d = document.getElementById('dica'); return !!d && !d.hidden; }"):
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
    print("OK: Números do mês sem rolar para o lado, sem dica de uso (volta na tela seguinte), sem etapa vazia"
          " com barra, números com rótulo, barras do mesmo comprimento no computador, funis um embaixo do outro, valor em reais sem partir, vendido no mês em reais primeiro. 1280, 960, 390, 360 e 320 px.")


if __name__ == "__main__":
    principal()
