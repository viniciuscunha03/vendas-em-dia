"""Caixa: resposta com uma frase pessoal (tarefa 19, usuária de teste em 22/12).

O e-mail sai inteiro e a cópia guardada perde a parte pessoal. O aviso dizia "...ficou sem a parte pessoal: Caio Rezende",
e o nome no fim parecia ser o que saiu; agora o nome vem logo depois do "E-mail enviado". No computador o aviso sumia em
7 segundos, curto para um texto longo: aviso longo fica mais (uns 70 ms por letra, até 15 segundos).

Na demonstração, em 1280x800: responde ao Caio com uma frase pessoal e uma de negócio, confere o texto do aviso, que ele
ainda está na tela aos 8 segundos, e que a conversa mostra a marca no lugar da frase pessoal. Sem erro na página.

Uso: python3 testes/navegador_aviso_email_pessoal.py"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
TEXTO = "Oi, Caio. Desejo melhoras na cirurgia. Dá sim para começar com metade da quantidade."


def main():
    falhas, erros = [], []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 1280, "height": 800})
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(DEMO + "#/caixa/1")
        pg.wait_for_selector("[data-k=enviar]")
        pg.fill("#resposta", TEXTO)
        pg.click("[data-k=enviar]")
        pg.wait_for_selector("#torrada:not([hidden])")
        aviso = pg.inner_text("#torrada span")
        if not aviso.startswith("E-mail enviado (simulação): Caio Rezende. O e-mail saiu inteiro"):
            falhas.append("aviso fora da ordem: " + aviso)
        pg.wait_for_timeout(8000)
        if not pg.locator("#torrada").is_visible():
            falhas.append("o aviso longo sumiu antes de 8 segundos")
        corpos = pg.locator(".msg.minha .corpo").all_inner_texts()
        if not corpos or "cirurgia" in corpos[-1] or "[trecho pessoal descartado]" not in corpos[-1]:
            falhas.append("a conversa não mostra a cópia sem a parte pessoal: %r" % corpos[-1:])
        nav.close()
    falhas += ["erro na página: " + e for e in erros]
    for f in falhas:
        print("  FALHOU:", f)
    print("aviso do e-mail com parte pessoal:", "OK" if not falhas else "%d falha(s)" % len(falhas))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
