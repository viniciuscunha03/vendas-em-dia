"""Sobra da tarefa 11 (usuária de teste, 13/12): registrar a reclamação pela ficha. Na demonstração, em 390 e 1280 px:
na ficha do Mercado Sol, "Registrar reclamação" (alvo de 44 px) abre a folha; sem texto, o erro aparece na folha; com
texto, salva, o aviso diz o prazo e a ficha passa a mostrar o problema aberto. Sem erro e sem rede para fora.

Uso: python3 testes/navegador_reclamacao.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from testes.navegador import DEMO, contexto, vigiar  # noqa: E402


def rodar(b, largo, falhas):
    nome = "1280" if largo else "390"
    c = contexto(b, largo)
    pg = c.new_page()
    erros, fora = vigiar(pg, "file://")
    pg.goto(DEMO + "#/clientes/5")
    pg.wait_for_selector("[data-k=f-problema]")
    if pg.locator("[data-k=dica-pular]").count() and pg.locator("[data-k=dica-pular]").first.is_visible():
        pg.click("[data-k=dica-pular]")
    caixa = pg.locator("[data-k=f-problema]").bounding_box()
    if not caixa or caixa["height"] < 44 - 0.5:
        falhas.append("%s: Registrar reclamação com menos de 44 px: %s" % (nome, caixa))
    pg.click("[data-k=f-problema]")
    pg.wait_for_selector("[data-k=problema-texto]")
    pg.click("[data-k=problema-salvar]")
    pg.wait_for_timeout(200)
    if "Escreva o que aconteceu" not in pg.locator("dialog").inner_text():
        falhas.append("%s: sem texto, a folha não diz o que falta" % nome)
    pg.fill("[data-k=problema-texto]", "A caixa chegou amassada.")
    pg.click("[data-k=problema-salvar]")
    pg.wait_for_timeout(500)
    aviso = pg.locator("#torrada").inner_text() if pg.locator("#torrada").count() else ""
    if "Problema registrado: resolver até" not in aviso:
        falhas.append("%s: o aviso não diz o prazo: %r" % (nome, aviso))
    if "A caixa chegou amassada." not in pg.locator("main").inner_text():
        falhas.append("%s: a ficha não mostra o problema aberto" % nome)
    # usuária de teste (15/12: "dar baixa três vezes na mesma coisa"): resolvido o problema da Aurora, a ficha pergunta pelo
    # combinado que seguiu aberto; um toque cumpre, a pergunta some e não aparece em outro cliente
    pg.evaluate("location.hash = '#/clientes/1'")
    pg.wait_for_selector("[data-k=f-resolvido]")
    if pg.locator("[data-k=f-cumprir]").count():
        falhas.append("%s: a ficha pergunta pelo combinado antes de ela fazer algo" % nome)
    pg.click("[data-k=f-resolvido]")
    pg.wait_for_selector("[data-k=f-cumprir-sim]")
    if pg.locator("#torrada").inner_text().count("Verificar a entrega"):
        falhas.append("%s: o aviso repete o combinado que a ficha já pergunta" % nome)
    pg.click("#torrada [data-k=desfazer]")  # revisor: desfeito o Resolvido, a pergunta sai
    pg.wait_for_selector("[data-k=f-resolvido]")
    pg.wait_for_timeout(300)
    if pg.locator("[data-k=f-cumprir]").count():
        falhas.append("%s: a pergunta do combinado continua depois do Desfazer" % nome)
    pg.click("[data-k=f-resolvido]")
    pg.wait_for_selector("[data-k=f-cumprir-sim]")
    cx = pg.locator("[data-k=f-cumprir-sim]").bounding_box()
    if cx["height"] < 44 - 0.5 or cx["y"] + cx["height"] > pg.viewport_size["height"]:
        falhas.append("%s: o Cumpri pequeno ou fora da tela: %s" % (nome, cx))
    pg.click("[data-k=f-cumprir-sim]")
    pg.wait_for_selector("[data-k=f-cumprir]", state="detached")
    if "Verificar a entrega atrasada" in pg.locator(".porque-f").inner_text() or pg.evaluate(
            "async () => (await api('GET', '/api/clientes/1')).combinados.nos.abertos.length"):
        falhas.append("%s: o Cumpri não cumpriu o combinado" % nome)
    # usuária de teste (15/12: "esqueço a venda"): feito o próximo passo, a ficha lembra o seguinte, e um toque marca
    pg.click("[data-k=f-registrar]")
    pg.locator("input[name=reg-res][value=respondeu]").check()
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("[data-k=f-seguinte-marcar]")
    if pg.evaluate("document.documentElement.scrollWidth > innerWidth") or pg.locator("[data-k=f-seguinte-marcar]").bounding_box()["height"] < 44 - 0.5:
        falhas.append("%s: o passo seguinte sai da tela ou tem botão pequeno" % nome)
    # usuária de teste (20/12): "Lembrar em 11/12" parecia alarme; o botão diz que marca o passo
    if not pg.locator("[data-k=f-seguinte-marcar]").inner_text().startswith("Marcar para "):
        falhas.append("%s: o botão do passo seguinte não diz Marcar para: %r" % (nome, pg.locator("[data-k=f-seguinte-marcar]").inner_text()))
    # e a linha do tempo diz quando o problema foi resolvido, não só a data do problema
    if not pg.locator("text=/Problema resolvido, aberto em \\d\\d\\/\\d\\d/").count():
        falhas.append("%s: a linha do tempo não diz quando o problema foi resolvido" % nome)
    pg.click("[data-k=f-seguinte-marcar]")
    pg.wait_for_selector("[data-k=f-seguinte]", state="detached")
    if "Responder a cotação de 1000 caixas" not in pg.locator(".porque-f .proximo").last.inner_text():
        falhas.append("%s: o Marcar não pôs a cotação como próximo passo" % nome)
    # o mesmo com um combinado atrasado, que a ficha já mostra no alto: aparece uma vez só, na pergunta
    pg.evaluate("""async () => { await api('POST', '/api/agenda', { titulo: 'Conversa', data: '2026-12-04', inicio: '09:00', fim: '09:30', contato_id: 6 })
      .then(e => api('POST', '/api/pos/' + e.id + '/confirmar', { campos: { combinados: [{ quem: 'Nós', tipo: 'tarefa', texto: 'Mandar foto da caixa', data: '2026-12-05' }] }, quais: ['combinados'] }));
      location.hash = '#/clientes/6'; }""")
    pg.wait_for_selector("[data-k=f-vencendo]")
    pg.click("[data-k=f-registrar]")
    pg.locator("input[name=reg-res][value=respondeu]").check()
    pg.click("[data-k=reg-salvar]")
    pg.wait_for_selector("[data-k=f-cumprir-sim]")
    if pg.locator(".porque-f").inner_text().count("Mandar foto da caixa") != 1:
        falhas.append("%s: o combinado atrasado repete no alto da ficha: %s" % (nome, pg.locator(".porque-f").inner_text()))
    if erros or fora:
        falhas.append("%s: erros %s, rede %s" % (nome, erros, fora))
    c.close()


def principal():
    falhas = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largo in (False, True):
            rodar(b, largo, falhas)
        b.close()
    if falhas:
        print("FALHOU:\n" + "\n".join(falhas))
        sys.exit(1)
    print("OK: a reclamação registrada na ficha vira problema aberto, com prazo no aviso, 390 e 1280 px.")


if __name__ == "__main__":
    principal()
