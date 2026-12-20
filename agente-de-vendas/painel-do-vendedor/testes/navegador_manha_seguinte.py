#!/usr/bin/env python3
"""Teste no Chromium, na demonstração, em 390 e 1280 px (dia inteiro da usuária de teste, 17/12).

Passo sem data não é salvo sem aviso, na ficha e no Registrar; a resposta da Caixa pergunta se cumpre o próximo passo; Fechar o
dia diz quais ficam; resolver o problema em Tarefas pergunta o combinado; no dia seguinte, sem cobrança do que foi feito.

Uso: python3 testes/navegador_manha_seguinte.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402

FOTOS = os.environ.get("FOTOS")


REUNIAO_AURORA = """async () => {
  await api('POST', '/api/reunioes/1/transcricao', {origem: 'pasta', nome: 'aurora-2026-12-07.vtt', consentimento: true});
  await api('POST', '/api/reunioes/1/analisar', {});
  var c = {};
  for (var i = 0; i < 40 && !c.sugestao; i++) { c = await api('GET', '/api/pos/1'); await new Promise(r => setTimeout(r, 200)); }
  await agir('POST', '/api/pos/1/confirmar', {campos: c.sugestao.conteudo, quais: ['resumo', 'email'], encerrar: true});
}"""


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")

    def conferir(certo, frase):
        if not certo:
            falhas.append("%s: %s" % (nome, frase))

    def foto(n):
        if FOTOS:
            pg.screenshot(path="%s/%s-%s.png" % (FOTOS, n, nome))

    def ir(rota, espera):
        pg.evaluate("r => { location.hash = r; }", rota)
        pg.wait_for_selector(espera)

    pg.goto(DEMO + "#/inicio")
    pg.wait_for_selector(".ini-agora .agora")
    foto("inicio")

    # Registrar contato: o passo novo sem data para no aviso; a data num toque resolve
    ir("#/clientes/4", "[data-k=f-registrar]")
    pg.click("[data-k=f-registrar]")
    pg.check("[data-k=reg-res-respondeu]", force=True)
    pg.fill("[data-k=reg-passo]", "Mandar o catálogo")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("[data-k=sem-data] [data-k=sd-em-1]")
    conferir(pg.inner_text("[data-k=reg-salvar]") == "Salvar sem data", "o botão não diz que salva sem data")
    foto("registrar-sem-data")
    pg.click("[data-k=sd-em-7]")
    conferir(pg.input_value("[data-k=reg-data]") == "2026-12-14" and pg.inner_text("[data-k=reg-salvar]") == "Salvar", "o atalho não preencheu a data")
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("#folha", state="hidden")
    conferir("Mandar o catálogo" in pg.inner_text("main") and "14/12" in pg.inner_text("main"), "a data não ficou na ficha")

    # apagar só a data no Registrar também avisa, e dois toques seguidos não gravam (revisor, 17/12)
    ir("#/clientes/8", "[data-k=f-registrar]")
    pg.click("[data-k=f-registrar]")
    pg.check("[data-k=reg-res-respondeu]", force=True)
    pg.fill("[data-k=reg-data]", "")
    cx = pg.locator("[data-k=reg-salvar]").bounding_box()
    pg.mouse.click(cx["x"] + cx["width"] / 2, cx["y"] + cx["height"] / 2)
    pg.evaluate("() => document.querySelector('[data-k=reg-salvar]').click()")  # o segundo, no mesmo botão, esteja onde estiver
    pg.wait_for_timeout(500)
    conferir(pg.query_selector("[data-k=sem-data] [data-k=sd-em-1]") is not None, "dois toques seguidos salvaram sem data")
    pg.keyboard.press("Escape")
    ir("#/clientes/4", "[data-k=f-proximo]")

    # Próximo passo: o segundo toque deixa sem data, e o cliente vai para o grupo dele
    pg.click("[data-k=f-proximo]")
    pg.fill("[data-k=px-data]", "")
    pg.click("[data-k=px-salvar]")
    conferir("Sem data, este passo não aparece em dia nenhum" in pg.inner_text("#folha"), "próximo passo sem data salvou sem avisar")
    pg.wait_for_timeout(900)  # o segundo de dois toques seguidos não vale
    pg.click("[data-k=px-salvar]")
    pg.wait_for_selector("#folha", state="hidden")
    ir("#/clientes", "#cl-g-sem")
    conferir("Sem data: Mandar o catálogo" in pg.inner_text("[data-k='cli:4']"), "a linha não diz que está sem data")

    # Caixa: a resposta pergunta do passo vencido
    ir("#/caixa/4", "[data-k=enviar]")
    pg.fill("[data-k=resposta]", "Oi, seguem as medidas das caixas.")
    pg.click("[data-k=enviar]")
    pg.wait_for_selector("[data-k=conv-passo]")
    pg.wait_for_timeout(1000)
    foto("caixa-enviada")
    ir("#/hoje", "[data-k=topo-fechar]")
    pg.click("[data-k=topo-fechar]")
    texto = pg.inner_text("#folha")
    conferir("Loja Ninho: e-mail respondido, o retorno continua" in texto, "o fechamento não diz que o retorno continua")
    conferir("Sem data: Mandar o catálogo" in texto, "quem ficou sem data não aparece no fechamento")
    pg.click("[data-k=fechar-quais]")
    conferir("O que era para hoje volta como atrasado." in texto, "o fechamento não avisa do atraso, à vista, antes de abrir a lista")
    soma = pg.evaluate("() => { var t = document.querySelector('[data-k=fechar-quais]').textContent.match(/Ver os outros (\\d+)/); return [t && +t[1] + [...document.querySelectorAll('.ficam-urg li')].reduce((s, li) => s + +li.dataset.itens, 0) + document.querySelectorAll('[data-k=fechar-emails] li').length, resolvidosDoDia(H.D).ficam.length]; }")
    conferir(soma[0] == soma[1] and "%d itens passam para amanhã" % soma[1] in texto, "a conta do Ver quais não bate: %s" % soma)
    quais = pg.inner_text(".quais-ficam")
    # revisor (18/12): o cliente dos urgentes não volta em Ver os outros, e o negrito é sempre o cliente
    urg_nomes = pg.locator(".ficam-urg li b").all_inner_texts()
    conferir("Casa Pimenta" not in pg.inner_text(".ficam-urg") and not set(urg_nomes) & set(pg.locator(".quais-ficam li b").all_inner_texts()), "o Ver quais repete os urgentes: " + quais)
    conferir("Empório Aurora" in urg_nomes and not [x for x in urg_nomes if x.startswith("Resolver") or x.startswith("Separar")], "o negrito dos urgentes não é o cliente: %s" % urg_nomes)
    conferir("Clientes parados" in quais and "Sem pedido há" not in quais and "não estava na lista de hoje. próximo passo: dar retorno sobre a entrega atrasada" in pg.inner_text(".ficam-urg").lower(), "o Ver quais não diz o motivo de cada um: " + quais)
    pg.locator(".quais-ficam").scroll_into_view_if_needed()
    foto("fechar")
    pg.keyboard.press("Escape")
    ir("#/caixa/4", ".msgs")
    conferir(pg.query_selector("[data-k=conv-passo]") is not None, "voltando à conversa, a pergunta ainda em aberto sumiu")

    # Tarefas: resolver o problema pergunta o combinado
    ir("#/hoje", "[data-k=topo-fechar]")
    pg.evaluate("() => { marcar('p-15', 'feito', 'Resolvido'); }")
    pg.wait_for_selector("[data-k=cumprir-fora]")
    conferir("Também cumpriu o combinado com Empório Aurora? Verificar a entrega atrasada e dar retorno" in " ".join(pg.inner_text("[data-k=cumprir-fora]").split()), "a pergunta em Tarefas")
    foto("tarefas-combinado")
    pg.click("[data-k=cumprir-fora-sim]")
    pg.wait_for_function("() => { var x = document.querySelector('[data-k=cumprir-fora]'); return x && x.textContent.indexOf('Isso cumpre o próximo passo de Empório Aurora?') === 0; }")
    foto("tarefas-passo")
    pg.click("[data-k=cumprir-fora-sim]")
    pg.wait_for_selector("[data-k=cumprir-fora]", state="detached")

    # a manhã seguinte não vem com o filtro da véspera
    pg.click("[data-k=conta-feito]")
    pg.wait_for_selector("[data-k=filtro-sair]")
    pg.evaluate("() => { window.BackendDemo.tratarSincrono('POST', '/api/relogio', {dias: 1}); return atualizar(); }")
    pg.wait_for_selector("[data-k=filtro-sair]", state="detached")
    conferir(not erros and not fora, "erros na página: %s %s" % (erros, fora))
    c.close()

    # o Passo feito tira o retorno
    c = contexto(b, largo)
    pg = c.new_page()
    pg.goto(DEMO + "#/caixa/4")
    pg.wait_for_selector("[data-k=enviar]")
    pg.fill("[data-k=resposta]", "Oi, seguem as medidas das caixas.")
    pg.click("[data-k=enviar]")
    pg.wait_for_selector("[data-k=conv-passo]")
    pg.wait_for_timeout(1000)
    pg.click("[data-k=conv-passo-sim]")
    pg.wait_for_selector("[data-k=conv-passo]", state="detached")
    foto("caixa-resolve")
    conferir(pg.query_selector("[data-k=conv-proxima]") is not None, "depois do Passo feito sumiu o caminho da próxima")
    pg.evaluate("() => { location.hash = '#/hoje'; }")
    pg.click("[data-k=topo-fechar]")
    conferir("o retorno continua" not in pg.inner_text("#folha"), "depois do Passo feito o retorno ainda continua")
    # o aviso do atraso vale pelo que sobra, não pela lista cheia (revisor, 17/12)
    for sobra, avisa in (("i => i.acao.tipo === 'email' && i.vence_hoje", True), ("i => i.acao.tipo === 'email' && !i.vence_hoje", False)):
        frase = pg.evaluate("() => avisoAtrasa({ficam: H.D.todos.filter(%s)})" % sobra)
        conferir(bool(frase) == avisa, "aviso do atraso errado quando sobra só %s: %r" % (sobra, frase))
    pg.keyboard.press("Escape")

    # o rascunho da reunião: o botão abre a conversa da Aurora, e a lista aberta do Fechar o dia fica à vista
    pg.evaluate("() => { location.hash = '#/pos/1'; }")
    pg.evaluate(REUNIAO_AURORA)
    pg.wait_for_selector("[data-k=pos-rascunho]")
    pg.wait_for_timeout(300)
    conferir(pg.locator("#torrada").is_hidden() and pg.query_selector("[data-k=pos-desfazer]") is not None, "o aviso flutuante cobre o Abrir rascunho")
    conferir("O e-mail ficou guardado, sem enviar." in pg.inner_text("main"), "a tela não diz que o e-mail ficou guardado")
    foto("reuniao-registrada")
    pg.click("[data-k=pos-rascunho]")
    pg.wait_for_selector("[data-k=conv-rascunho]")
    conferir("Empório Aurora" in pg.inner_text("main") or "Marta" in pg.inner_text("main"), "Abrir rascunho abriu a conversa de outro cliente")
    conferir(not pg.locator("[data-k=conv-dia]").count(), "no dia da reunião, o rascunho pede para acertar hoje e amanhã")
    foto("rascunho")
    ir("#/hoje", "[data-k=topo-fechar]")
    pg.click("[data-k=topo-fechar]")
    pg.click("[data-k=fechar-quais]")
    pg.wait_for_timeout(300)
    vista = pg.evaluate("() => { var r = document.querySelector('.quais-ficam li').getBoundingClientRect(), b = document.querySelector('[data-k=fechar-sim]').getBoundingClientRect(); return [r.top, r.bottom, b.top]; }")
    conferir(0 <= vista[0] and vista[1] <= vista[2], "a lista dos que ficam abre fora da vista: %s" % vista)
    foto("fechar-aurora")
    pg.keyboard.press("Escape")
    pg.evaluate("() => { window.BackendDemo.tratarSincrono('POST', '/api/relogio', {dias: 1}); return atualizar(); }")
    pg.click("[data-k='bloco:b-atrasados']")
    pg.wait_for_selector("#itens-b-atrasados li")
    pg.locator("#itens-b-atrasados").scroll_into_view_if_needed()
    cortadas = pg.evaluate("() => [...document.querySelectorAll('#itens-b-atrasados .m')].filter(m => m.scrollHeight > m.clientHeight + 1).map(m => m.textContent)")
    conferir(not [x for x in cortadas if "Falta você mandar" in x], "a linha do e-mail por mandar esconde o retorno atrasado: %s" % cortadas)
    sem_acao = pg.evaluate("() => [...document.querySelectorAll('#itens-b-atrasados .m')].filter(m => /Retorno combinado para/.test(m.textContent)).length")
    conferir(sem_acao == 0, "a linha do atrasado gasta espaço antes do que fazer")
    foto("manha")
    # no dia seguinte, o rascunho avisa das palavras de data, inteiro e com o Enviar à vista (revisor, 17/12)
    pg.click("#itens-b-atrasados button:has-text('Falta você mandar')")
    pg.wait_for_selector("[data-k=conv-dia]")
    dia = pg.evaluate("() => { var e = document.querySelector('[data-k=conv-dia]'), b = document.querySelector('[data-k=enviar]').getBoundingClientRect(); return [e.textContent, e.scrollWidth <= e.clientWidth + 1 && e.scrollHeight <= e.clientHeight + 1, b.bottom <= innerHeight]; }")
    # sobra de 17/12: o aviso diz quando foi a reunião
    conferir(dia == ["A reunião foi ontem, 07/12: acerte no texto \u201choje\u201d e \u201camanhã\u201d.", True, True], "o aviso do rascunho de outro dia: %s" % dia)
    foto("rascunho-dia-seguinte")
    # usuária de teste (18/12): com a reunião de ontem, "ontem" está certo e não é cobrado
    pg.fill("[data-k=resposta]", "Oi, Marta. Obrigada pela conversa de ontem; seguem as fotos até sexta.")
    conferir(pg.locator("[data-k=conv-dia]").is_hidden(), "o aviso pede para acertar ontem, que está certo")
    # usuária de teste (18/12): acertadas as palavras de data, o aviso some
    pg.fill("[data-k=resposta]", "Oi, Marta. Conforme combinamos na reunião, seguem as fotos até sexta.")
    conferir(pg.locator("[data-k=conv-dia]").is_hidden(), "o aviso das palavras de data continua depois de acertar o texto")
    pg.evaluate("() => atualizar()")
    pg.wait_for_timeout(300)
    # ligou antes de mandar: o aviso do contato não esconde o das palavras de data
    pg.evaluate("() => { window.BackendDemo.tratarSincrono('POST', '/api/clientes/1/registrar', {tipo: 'ligacao', resultado: 'respondeu', texto: 'Falamos'}); return atualizar(); }")
    pg.wait_for_selector("[data-k=conv-falou]")
    conferir("A reunião foi ontem, 07/12: acerte no texto \u201choje\u201d" in pg.inner_text("[data-k=conv-falou]"), "depois da ligação, o aviso das palavras de data some")
    conferir(pg.locator("[data-k=enviar]").bounding_box()["y"] < 844 if not largo else True, "o Enviar saiu da tela")
    # sobra de 17/12: no Fechar o dia, cada lista mostra o cliente numa linha só, com o que fica de cada item
    ir("#/hoje", "[data-k=topo-fechar]")
    pg.click("[data-k=topo-fechar]")
    pg.wait_for_timeout(300)
    conferir(pg.evaluate("() => document.getElementById('folha').scrollTop") == 0, "o Fechar o dia abre rolado para o fim")
    pg.click("[data-k=fechar-quais]")
    pg.wait_for_timeout(300)
    nomes = pg.locator("#folha .ficam-urg li b, #folha .quais-ficam li b").all_inner_texts()
    repetidos = sorted({n for n in nomes if nomes.count(n) > 1})
    conferir(not repetidos, "cliente repetido no Fechar o dia: %s" % repetidos)
    aurora = [x for x in pg.locator("#folha .ficam-urg li").all_inner_texts() if x.startswith("Empório Aurora")]
    conferir(len(aurora) == 1 and "\nConferir prazo de entrega" in aurora[0], "a linha da Aurora não junta o que fica: %s" % aurora)
    # revisor (18/12): no celular, título e linhas dos urgentes quebram a linha, sem corte nem reticências
    cortes = pg.evaluate("() => [...document.querySelectorAll('#folha .ficam-urg .ficam-tit, #folha .ficam-urg .selo, #folha .ficam-urg li .m, #folha .ficam-urg li b')].filter(e => e.scrollWidth > e.clientWidth + 1 || getComputedStyle(e).textOverflow === 'ellipsis').map(e => e.textContent)")
    conferir(not cortes, "linhas cortadas nos urgentes: %s" % cortes)
    conferir("Problema aberto: entrega atrasada em 27/11" in aurora[0] if aurora else False, "o problema da Aurora não diz o que é: %s" % aurora)
    foto("fechar-por-cliente")
    pg.keyboard.press("Escape")
    c.close()


def main():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    print("\n".join(falhas) if falhas else "Manhã seguinte: tudo certo")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
