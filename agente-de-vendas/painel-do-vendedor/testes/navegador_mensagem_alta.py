"""Caixa no celular: mensagem da cliente mais alta que o espaço entre o topo e a caixa da resposta (sobra do revisor, 23/12).

Ao abrir a conversa, a página sobe a última mensagem da cliente para ser lida antes de responder. Quando ela não cabe
inteira acima da caixa da resposta, o começo tem de ficar à vista logo abaixo do topo fixo (ela lê de cima e rola o resto),
nunca escondido embaixo dele. Antes, o teste só passava por mensagens curtas.

Na demonstração, em 390 de largura e 844, 740 e 667 de altura: a mensagem da Rita ("Tabela nova?") ganha 30 linhas de
pedido; abre a conversa direto e também depois de rolar a lista, como a usuária de teste fez, e confere que o começo da
mensagem está à vista, com o cartão dela encostado no topo (sem pular parte dela), e que o Enviar continua inteiro e envia com um toque no meio dele (cada jeito numa página nova). Sem erro na página.

Uso: python3 testes/navegador_mensagem_alta.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
CHAVE = "vendas-em-dia:demo:v2"
LINHAS = ["Linha %d do pedido: 4 caixas do kit de Natal, com a tabela nova." % i for i in range(1, 31)]

# troca o texto da última mensagem da Rita no estado guardado da demonstração (o registro e o Gmail simulado)
ALONGAR = """([chave, assunto, corpo]) => {
  const s = JSON.parse(localStorage.getItem(chave));
  const cv = s.t.conversas.find(c => (c.assunto || '').indexOf(assunto) >= 0);
  if (!cv) return null;
  const deles = s.t.mensagens.filter(m => m.conversa_id === cv.id && !m.minha).sort((a, b) => a.quando < b.quando ? -1 : a.quando > b.quando ? 1 : a.id - b.id);
  const m = deles[deles.length - 1];
  m.corpo = corpo;
  s.sim.gmail.forEach(t => t.mensagens.forEach(g => { if (g.quando === m.quando && g.de === m.de) g.corpo = corpo; }));
  localStorage.setItem(chave, JSON.stringify(s));
  return cv.id;
}"""

# onde está a mensagem em relação ao topo fixo e se o começo dela é mesmo o que aparece ali
MEDIR = """() => {
  const e = [...document.querySelectorAll('.leitor-conv .msg:not(.minha) .corpo')].pop(), msg = e.closest('.msg');
  const topo = document.querySelector('.topo'), acima = topo ? topo.getBoundingClientRect().bottom : 0;
  const r = e.getBoundingClientRect(), x = r.left + r.width / 2, a = document.elementFromPoint(x, r.top + 2);
  const caixa = document.querySelector('.compor-preso').getBoundingClientRect();
  return {acima: acima, topo: r.top, topo_msg: msg.getBoundingClientRect().top, base: r.bottom, caixa: caixa.top, comeco_livre: !!(a && e.contains(a)),
          alta: r.height > caixa.top - acima};
}"""


def abrir(pg, cid, rolar):
    pg.goto(DEMO + "#/caixa")
    pg.reload()  # a subida acontece uma vez por conversa: cada jeito de abrir começa com a página nova, na lista
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(300)
    if rolar:
        pg.mouse.wheel(0, 2000)
        pg.wait_for_timeout(300)
        pg.get_by_text("Tabela nova?").first.click()
    else:
        pg.goto(DEMO + "#/caixa/%d" % cid)
    pg.wait_for_selector("[data-k=enviar]")
    pg.wait_for_timeout(400)  # a subida da mensagem acontece no quadro seguinte ao desenho


def main():
    falhas, erros = [], []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for altura in (844, 740, 667):
            c = nav.new_context(viewport={"width": 390, "height": altura}, has_touch=True, is_mobile=True,
                                locale="pt-BR", timezone_id="America/Sao_Paulo")
            pg = c.new_page()
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.goto(DEMO + "#/caixa")
            pg.wait_for_selector("#titulo-tela")
            cid = pg.evaluate(ALONGAR, [CHAVE, "Tabela nova?", "\n".join(LINHAS)])
            if cid is None:
                falhas.append("conversa da Rita não encontrada nos dados da demonstração")
                c.close()
                break
            for rolar in (False, True):
                jeito = "depois de rolar a lista" if rolar else "direto"
                abrir(pg, cid, rolar)
                texto = pg.locator(".leitor-conv .msg:not(.minha) .corpo").last.inner_text()
                if "Linha 30 do pedido" not in texto:
                    falhas.append("390x%d: a mensagem alongada não chegou à tela" % altura)
                    continue
                m = pg.evaluate(MEDIR)
                if not m["alta"]:
                    falhas.append("390x%d: a mensagem não ficou mais alta que o espaço (o teste não mede o caso)" % altura)
                if not m["comeco_livre"] or m["topo"] < m["acima"] - 0.5:
                    falhas.append("390x%d, %s: o começo da mensagem fica escondido sob o topo (começo %.0f, topo %.0f)"
                                  % (altura, jeito, m["topo"], m["acima"]))
                elif m["topo_msg"] - m["acima"] > 24:
                    falhas.append("390x%d, %s: a mensagem não subiu até o topo (cartão em %.0f, topo %.0f)"
                                  % (altura, jeito, m["topo_msg"], m["acima"]))
                enviar = pg.locator("[data-k=enviar]").bounding_box()
                if not enviar or enviar["y"] + enviar["height"] > altura + 0.5:
                    falhas.append("390x%d, %s: o Enviar sai da tela" % (altura, jeito))
                    continue
                # revisor (sobra de 23/12): o Enviar inteiro na tela também envia com um toque no meio dele
                if not pg.locator("[data-k=resposta]").input_value().strip():
                    pg.fill("[data-k=resposta]", "Oi, Rita! Mando a tabela nova hoje.")
                enviar = pg.locator("[data-k=enviar]").bounding_box()
                pg.mouse.click(enviar["x"] + enviar["width"] / 2, enviar["y"] + enviar["height"] / 2)
                pg.wait_for_timeout(500)
                if not pg.locator("[data-k=conv-enviada]").count() or not pg.locator("[data-k=conv-enviada]").is_visible():
                    falhas.append("390x%d, %s: um toque no meio do Enviar não enviou" % (altura, jeito))
                c.close()
                c = nav.new_context(viewport={"width": 390, "height": altura}, has_touch=True, is_mobile=True,
                                    locale="pt-BR", timezone_id="America/Sao_Paulo")
                pg = c.new_page()
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.goto(DEMO + "#/caixa")
                pg.wait_for_selector("#titulo-tela")
                cid = pg.evaluate(ALONGAR, [CHAVE, "Tabela nova?", "\n".join(LINHAS)])
            c.close()
        nav.close()
    falhas += ["erro na página: " + e for e in erros]
    for f in falhas:
        print("  FALHOU:", f)
    print("mensagem alta na Caixa:", "OK" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
