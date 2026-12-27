"""Caixa no computador: depois do Enviar, o aviso não cobre o Abrir a próxima nem a pergunta do passo.

Sobra da usuária de teste (idade 3, 27/12): no computador de tela baixa o aviso flutuante "E-mail enviado" cobria parte
do Abrir a próxima. Agora o aviso entra na tela, como no celular, e a página sobe o que falta para o Abrir a próxima
aparecer. Em 1280 px de largura e alturas de 600, 667, 720 e 800, para as três primeiras conversas que esperam
resposta: abre, toca no Enviar com o mouse e exige que o aviso flutuante não cubra nada da conversa enviada, que o
aviso na tela diga de quem é e traga o Desfazer, e que o Abrir a próxima (e a pergunta do passo, se houver) estejam
inteiros dentro da tela, e que o foco fique no bloco da conversa enviada (revisor, 27/12: caía no começo da página).
Sem rede para fora.

Uso: python3 testes/navegador_enviada_computador.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
ALTURAS = (600, 667, 720, 800)

MEDIR = """() => {
  const R = s => { const e = document.querySelector(s); if (!e || e.hidden || !e.offsetParent && getComputedStyle(e).position !== 'fixed') return null;
    const r = e.getBoundingClientRect(); return {t: r.top, b: r.bottom, l: r.left, r: r.right}; };
  const av = document.querySelector('[data-k=conv-aviso]');
  return {flutuante: R('#torrada'), prox: R('[data-k=conv-proxima]'), passo: R('[data-k=conv-passo]'), h: innerHeight,
          aviso: av ? av.textContent : null, desfazer: !!document.querySelector('[data-k=conv-aviso-desfazer]'),
          foco: !!document.activeElement.closest('[data-k=conv-enviada]'),
          nome_bloco: (document.querySelector('[data-k=conv-enviada]') || {getAttribute: () => null}).getAttribute('aria-label')};
}"""


def cobre(a, b):
    return a and b and a["l"] < b["r"] and b["l"] < a["r"] and a["t"] < b["b"] and b["t"] < a["b"]


def dentro(a, h):
    return a and a["t"] >= -0.5 and a["b"] <= h + 0.5


def main():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for altura in ALTURAS:
            pg = b.new_page(viewport={"width": 1280, "height": altura})
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.goto(DEMO + "#/caixa")
            pg.wait_for_selector("#titulo-tela")
            pg.wait_for_timeout(400)
            if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
                pg.click("[data-k=dica-pular]")
            conversas = pg.evaluate("() => api('GET', '/api/caixa').then(r => r.grupos[0].conversas.map(c => "
                                    "[c.id, (c.cliente && c.cliente.pessoa) || c.de]))")
            assert len(conversas) >= 3, "poucas conversas esperando resposta"
            for cid, nome in conversas[:3]:
                pg.goto(DEMO + "#/caixa/%d" % cid)
                pg.wait_for_selector("[data-k=enviar]")
                pg.wait_for_timeout(500)
                x, y = pg.evaluate("() => { const q = document.querySelector('[data-k=enviar]').getBoundingClientRect(); "
                                   "return [q.left + q.width / 2, q.top + q.height / 2]; }")
                pg.mouse.click(x, y)
                pg.wait_for_selector("[data-k=conv-proxima]", state="attached", timeout=5000)
                pg.wait_for_timeout(500)
                m = pg.evaluate(MEDIR)
                onde = "1280x%d, conversa %d" % (altura, cid)
                for chave, rotulo in (("prox", "Abrir a próxima"), ("passo", "pergunta do passo")):
                    if m[chave] and cobre(m["flutuante"], m[chave]):
                        falhas.append("%s: o aviso flutuante cobre o %s" % (onde, rotulo))
                    if m[chave] and not dentro(m[chave], m["h"]):
                        falhas.append("%s: %s fora da tela (%d a %d px, tela de %d)" % (onde, rotulo, m[chave]["t"], m[chave]["b"], m["h"]))
                if not m["prox"]:
                    falhas.append("%s: sem Abrir a próxima" % onde)
                if not m["aviso"] or nome not in m["aviso"] or not m["desfazer"]:
                    falhas.append("%s: o aviso na tela não diz de quem é ou não traz o Desfazer (%r)" % (onde, m["aviso"]))
                if not m["foco"]:
                    falhas.append("%s: depois do Enviar o foco não ficou na conversa enviada" % onde)
                if m["nome_bloco"] != "Resposta enviada para " + nome:  # revisor (27/12): o leitor de tela diz o que é o bloco
                    falhas.append("%s: o bloco da conversa enviada não tem nome para o leitor de tela (%r)" % (onde, m["nome_bloco"]))
                if m["passo"]:  # "Ainda não" tira a pergunta da tela: o foco também fica no bloco
                    x, y = pg.evaluate("() => { const q = document.querySelector('[data-k=conv-passo-nao]').getBoundingClientRect(); "
                                       "return [q.left + q.width / 2, q.top + q.height / 2]; }")
                    pg.wait_for_timeout(600)  # passa o descanso de toque depois do Enviar
                    pg.mouse.click(x, y)
                    pg.wait_for_timeout(400)
                    if not pg.evaluate(MEDIR)["foco"]:
                        falhas.append("%s: depois do Ainda não o foco não ficou na conversa enviada" % onde)
            if erros:
                falhas.append("1280x%d: erro na página: %s" % (altura, erros[0]))
            pg.close()
        b.close()
    for f in falhas:
        print("FALHA:", f)
    if falhas:
        sys.exit(1)
    print("OK: depois do Enviar, no computador, o aviso fica na tela e o Abrir a próxima aparece inteiro (600 a 800 px)")


if __name__ == "__main__":
    main()
