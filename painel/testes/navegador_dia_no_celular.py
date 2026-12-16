#!/usr/bin/env python3
"""Teste no Chromium: o dia que a usuária de teste viveu em 15/12 num celular de 360 por 740, na demonstração.

1. Casa Pimenta: toca em Ligar, e Registrar contato já vem em Ligação, com o próximo passo vencido fora do campo.
2. Com Respondeu, a cliente deixa de estar atrasada e a ligação conta no dia, também com o próximo passo novo.
3. A reclamação registrada aparece no alto da ficha, com Resolvido, sem rolar.
4. Responder na Caixa: o aviso preto não tapa o Abrir a próxima.
5. Fechar o dia cabe na tela, com os nomes inteiros, na folha e no resumo em Tarefas e no Início; o feito não fica em vermelho.
6. Quem ela contatou e tem e-mail sem resposta aparece no Fechar o dia, com Responder.

Uso: python3 testes/navegador_dia_no_celular.py
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, vigiar  # noqa: E402
from testes.navegador_celular_estreito import FORA  # noqa: E402

FORA_FOLHA = FORA.replace('"header *, main *, nav *"', '"dialog[open] *"')

LIVRE = """s => { var e = document.querySelector(s), r = e.getBoundingClientRect();
  return [r.top + 3, r.bottom - 3].every(y => { var x = document.elementFromPoint(r.left + 12, y); return !!x && (x === e || e.contains(x)); }); }"""


def checar(b):
    f = []
    c = b.new_context(viewport={"width": 360, "height": 740}, has_touch=True, is_mobile=True)
    pg = c.new_page()
    erros, rede = vigiar(pg, "file://")
    pg.goto(DEMO)
    pg.wait_for_selector("#titulo-tela")
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")

    def ir(tela, espera):
        pg.evaluate("t => { location.hash = '#/' + t; }", tela)
        pg.wait_for_selector(espera)
        pg.wait_for_timeout(300)

    def feitos():
        return pg.evaluate("async () => montarDia(await api('GET', '/api/hoje')).todos.filter(i => i.estado === 'feito').map(i => i.titulo)")

    # 1 e 2
    ir("clientes/4", "[data-k=f-ligar]")
    pg.evaluate("document.querySelector('[data-k=f-ligar]').addEventListener('click', e => e.preventDefault())")
    pg.click("[data-k=f-ligar]")
    pg.click("[data-k=f-registrar]")
    pg.wait_for_selector("[data-k=reg-salvar]")
    if not pg.locator("[data-k=reg-ligacao]").is_checked():
        f.append("depois de Ligar, Registrar contato não veio em Ligação")
    if pg.input_value("[data-k=reg-passo]") or pg.input_value("[data-k=reg-data]"):
        f.append("o próximo passo vencido veio escrito de novo")
    # usuária de teste (15/12): salvar com pressa não pode dar baixa no retorno; ela escolhe o resultado
    antes = pg.evaluate("async () => (await api('GET', '/api/clientes/4')).linha.length")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_timeout(300)
    if pg.locator("input[name=reg-res]:checked").count() or pg.locator("dialog[open] .erro-campo", has_text="Escolha o resultado").count() != 1 \
            or pg.evaluate("async () => (await api('GET', '/api/clientes/4')).linha.length") != antes:
        f.append("Registrar contato com retorno vencido salva sem ela escolher o resultado")
    pg.locator("input[name=reg-res][value=respondeu]").check()
    if pg.locator("dialog[open] .erro-campo:not(:empty)").count():
        f.append("Escolha o resultado continua na folha depois de escolher")
    if "fica feito" not in pg.locator("[data-k=reg-venceu]").inner_text():
        f.append("a folha não diz o que acontece com o retorno vencido")
    pg.locator("input[name=reg-res][value=sem_resposta]").check()
    if "continua esperando" not in pg.locator("[data-k=reg-venceu]").inner_text():
        f.append("com Sem resposta, a folha ainda explica o Respondeu")
    pg.locator("input[name=reg-res][value=respondeu]").check()
    pg.fill("[data-k=reg-texto]", "Quer a tabela nova.")
    pg.fill("[data-k=reg-passo]", "Mandar o preço")
    pg.fill("[data-k=reg-data]", "2026-12-10")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_timeout(600)
    if "atrasado" in pg.locator(".porque-f").inner_text():
        f.append("a Casa Pimenta continua atrasada depois da ligação")
    if "Casa Pimenta" not in feitos():
        f.append("a ligação com passo novo sumiu do dia: %s" % feitos())
    # 3
    ir("clientes/6", "[data-k=f-problema]")
    pg.click("[data-k=f-problema]")
    pg.fill("[data-k=problema-texto]", "A caixa chegou amassada.")
    pg.click("[data-k=problema-salvar]")
    pg.wait_for_selector("[data-k=f-problema-aberto]")
    pg.evaluate("window.scrollTo(0, 0)")
    abas = pg.locator(".abas").bounding_box()["y"]
    cx = pg.locator("[data-k=f-resolvido]").bounding_box()
    if not cx or cx["y"] + cx["height"] > abas or cx["height"] < 43.5:
        f.append("o problema aberto, com Resolvido, não aparece no alto da ficha: %s" % cx)
    pg.click("[data-k=f-resolvido]")
    pg.wait_for_function("!document.querySelector('[data-k=f-problema-aberto]')")
    if not any("Quitanda" in x and "problema" in x for x in feitos()):
        f.append("a reclamação resolvida pela ficha não conta no dia: %s" % feitos())
    pg.wait_for_timeout(1100)
    ir("clientes", "#cl-q")
    if pg.locator("#torrada").is_visible():
        f.append("o aviso preto seguiu para a tela seguinte")
    grupos = pg.evaluate("() => Array.from(document.querySelectorAll('#cl-lista .cl-grupo')).map(e => e.firstChild.nodeType === 3 ? e.firstChild.textContent : e.childNodes[1].textContent)")
    if grupos != ["Retorno atrasado", "Sem próximo passo", "Próximos contatos", "Não chamar"]:
        f.append("quem está sem próximo passo devia ter grupo próprio, antes dos que têm data: %s" % grupos)
    # 4
    ir("caixa", "main a[href^='#/caixa/']")
    pg.locator("main a[href^='#/caixa/']").first.click()
    pg.wait_for_selector("[data-k=enviar]")
    if not pg.input_value("[data-k=resposta]"):
        pg.fill("[data-k=resposta]", "Oi, respondo hoje.")
    pg.click("[data-k=enviar]")
    pg.wait_for_selector("[data-k=conv-proxima]")
    pg.wait_for_function("!document.body.classList.contains('sem-toque')")  # logo depois do Enviar a tela descansa do toque
    pg.wait_for_timeout(300)
    if pg.locator("#torrada").is_visible():
        f.append("o aviso preto flutua sobre a resposta enviada")
    if not pg.locator("[data-k=conv-aviso-desfazer]").is_visible():
        f.append("o aviso dentro da tela está sem Desfazer")
    livre = pg.evaluate("""() => { var b = document.querySelector('[data-k=conv-proxima]'), r = b.getBoundingClientRect();
      var e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!e && b.contains(e); }""")
    if not livre:
        f.append("algo cobre o Abrir a próxima")
    # 4b. usuária de teste (15/12): o Salvar aparece assim que a folha abre, sem rolar
    ir("clientes/1", "[data-k=f-registrar]")
    pg.click("[data-k=f-registrar]")
    pg.wait_for_timeout(400)
    cx = pg.locator("[data-k=reg-salvar]").bounding_box()
    if not cx or cx["y"] + cx["height"] > pg.viewport_size["height"]:
        f.append("Registrar contato: o Salvar abre fora da tela: %s" % cx)
    pg.click("[data-k=fechar-folha]")
    for largura, altura in ((390, 844), (320, 568)):  # revisor (15/12): o botão preso não tapa o erro nem o campo com foco
        pg.set_viewport_size({"width": largura, "height": altura})
        pg.click("[data-k=f-registrar]")
        for k in ("reg-texto", "reg-passo", "reg-data"):
            pg.focus("[data-k=%s]" % k)
            pg.wait_for_timeout(100)
            if not pg.evaluate(LIVRE, "[data-k=%s]" % k):
                f.append("%d px: o Salvar tapa o campo %s com foco" % (largura, k))
        pg.locator("input[name=reg-res][value=respondeu]").check()
        pg.fill("[data-k=reg-data]", "2026-12-20")
        pg.evaluate("() => { document.querySelector('dialog[open]').scrollTop = 0; document.querySelector('[data-k=reg-salvar]').click(); }")
        pg.wait_for_selector("dialog[open] .erro-campo:not(:empty)", state="attached")
        pg.wait_for_timeout(100)
        if not pg.evaluate(LIVRE, "dialog[open] .erro-campo:not(:empty)"):
            f.append("%d px: o erro de Registrar contato fica escondido atrás do Salvar" % largura)
        pg.click("[data-k=fechar-folha]")
    pg.set_viewport_size({"width": 360, "height": 740})
    # 6. usuária de teste (15/12): falou com a Quitanda e o e-mail dela ficou sem resposta; Fechar o dia avisa e leva a ele
    pg.evaluate("""async () => { await api('POST', '/api/clientes/6/registrar', { tipo: 'ligacao', resultado: 'respondeu', texto: '', proximo_passo: '', proximo_data: '' }); }""")
    ir("hoje", "[data-k=topo-fechar]")
    pg.click("[data-k=topo-fechar]")
    aviso = pg.locator("[data-k=fechar-emails]")
    if aviso.count() != 1 or "Quitanda do Ipê" not in aviso.inner_text() or "Data da entrega" not in aviso.inner_text():
        f.append("Fechar o dia não avisa do e-mail da Quitanda: %s" % (aviso.inner_text() if aviso.count() else "sem aviso"))
    else:
        if pg.evaluate(FORA_FOLHA):
            f.append("com o aviso do e-mail, a folha sai da tela")
        pg.wait_for_timeout(400)
        pg.screenshot(path="/tmp/fechar-email-360.png")
        pg.click("[data-k='fechar-email:3']")
        pg.wait_for_timeout(500)
        if "#/caixa" not in pg.evaluate("location.hash") or "Quitanda" not in pg.locator("main").inner_text():
            f.append("Responder, no Fechar o dia, não abre o e-mail da Quitanda")
    # 5
    ligou = pg.evaluate("""async () => { var its = montarDia(await api('GET', '/api/hoje')).todos.filter(i => i.acao.tipo === 'contato' && i.estado === 'pendente');
      await api('POST', '/api/clientes/' + its[0].acao.contato_id + '/registrar', { tipo: 'ligacao', resultado: 'sem_resposta', texto: '', proximo_passo: '', proximo_data: '' }); return its[0].titulo; }""")
    ir("hoje", "[data-k=topo-fechar]")
    pg.click("[data-k=conta-feito]")
    pg.wait_for_timeout(300)
    linhas = pg.evaluate("""() => Array.from(document.querySelectorAll('.filtro .it')).map(e => [e.querySelector('.m').textContent, getComputedStyle(e.querySelector('.m')).color,
      getComputedStyle(e.querySelector('.t'), '::before').display, !!e.querySelector('.hora-it')])""")
    vermelho = pg.evaluate("() => { var x = document.createElement('i'); x.style.color = 'var(--urgente)'; document.body.appendChild(x); var c = getComputedStyle(x).color; x.remove(); return c; }")
    if not linhas or any(x[1] == vermelho or x[2] != "none" or x[3] or "atraso" in x[0] for x in linhas):
        f.append("Já feitos ainda mostra urgência ou hora prevista: %s" % linhas)
    pg.click("[data-k=conta-feito]")
    pg.click("[data-k=topo-fechar]")
    pg.wait_for_selector("[data-k=fechar-sim]")
    fora = pg.evaluate(FORA_FOLHA)
    if fora:
        f.append("a folha Fechar o dia sai da tela: %s" % fora)
    nomes = pg.evaluate("() => Array.from(document.querySelectorAll('.resolvidos li > span:last-child')).filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)")
    if nomes:
        f.append("Fechar o dia corta nomes: %s" % nomes)
    if "Casa Pimenta: retorno feito" not in pg.locator(".resolvidos").inner_text():
        f.append("Fechar o dia não mostra a ligação para a Casa Pimenta")
    folha = pg.locator("dialog[open]").inner_text()
    if "e tentou contato com 1 cliente hoje" not in folha or "Tentou contato" not in folha or ligou not in folha:
        f.append("Fechar o dia conta como resolvido quem ela só tentou contatar: %s" % folha[:200])
    # usuária de teste (15/12): a conta dos que ficam inclui quem ela só tentou contatar, e os nomes seguem depois de fechar
    m = re.search(r"(\d+) itens passam para amanhã", folha)
    conta = pg.evaluate("() => { var D = H.D, r = resolvidosDoDia(D); return [r.faltam.length, r.ficam.length]; }")
    if not m or conta[1] <= conta[0] or int(m.group(1)) != conta[1]:
        f.append("Fechar o dia: a conta dos que passam não bate: %s, %s" % (m and m.group(0), conta))
    urgentes = pg.locator("dialog[open] .ficam-urg").inner_text()
    pg.click("[data-k=fechar-sim]")
    pg.wait_for_timeout(600)
    resumo = pg.locator(".agora.fechado").inner_text()
    if not m or "%s itens ficaram para amanhã" % m.group(1) not in resumo or pg.locator(".agora.fechado .ficam-urg").inner_text() != urgentes:
        f.append("o resumo do dia fechado não diz quem fica para amanhã: %s" % resumo)
    for tela in ("hoje", "inicio"):
        ir(tela, "#titulo-tela")
        fora = pg.evaluate(FORA)
        if fora:
            f.append("com o dia fechado, %s sai da tela: %s" % (tela, fora))
    if erros or rede:
        f.append("erros %s, rede %s" % (erros, rede))
    c.close()
    return ["360: " + x for x in f]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        falhas = checar(b)
        b.close()
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: o dia inteiro num celular de 360 px, da ligação ao Fechar o dia, sem nada cortado nem perdido.")


if __name__ == "__main__":
    main()
