#!/usr/bin/env python3
"""Teste no Chromium (tarefa 7, reunião certa), na demonstração, no celular (390 px).

1. Conversa de outra reunião colada na reunião da Marta: a revisão abre sozinha, avisa que a análise é de exemplo,
   mostra o motivo e "Confirmar tudo" fica desligado.
2. A conversa certa colada: da lista de reuniões até a reunião registrada em no máximo 6 toques (colar conta 1).

Uso: python3 testes/navegador_reuniao_certa.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

from servidor import transcricao as tr  # noqa: E402
from testes.navegador import DEMO, Roteiro, contexto, ir_reunioes, vigiar  # noqa: E402
from testes.test_reuniao_certa import OUTRA  # noqa: E402

META_TOQUES = 6


def conversa_certa():
    """A conversa da reunião da Marta (arquivo fictício da pasta), como texto colado: "[hora] Nome: fala"."""
    with open(os.path.join(RAIZ, "testes", "conversas-de-exemplo", "aurora-2026-12-07.vtt"), "rb") as f:
        _, falas = tr.converter_arquivo("aurora-2026-12-07.vtt", f.read())
    return "".join("[%s] %s: %s\n" % (x["inicio"], x["falante"], x["texto"]) for x in falas if x["falante"])


def conversa_sem_horas():
    """A mesma conversa colada sem os horários ("Nome: fala"), como a usuária de teste colou em 28/12."""
    return "".join(l.split("] ", 1)[1] + "\n" for l in conversa_certa().splitlines())


def colar_e_analisar(r, texto):
    r.toque("[data-k='reu:1']")
    r.toque("[data-k=tx-adicionar]")
    r.preenche("[data-k=tx-texto]", texto)  # colar
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar-analisar]")
    r.pg.wait_for_selector("[data-k=pos-conferir]", timeout=15000)  # a revisão abre sozinha


CENARIO = ("Reunião de fim de ano: Marta (Empório Aurora) e Bia (Serra Clara)\n\n"
           "Cenário fictício. Terça, 08/12/2026, das 10h05 às 10h40, chamada de vídeo.\n\n"
           "Bia (10h05): Oi, Marta, obrigada por topar conversar numa terça.\n\n"
           "Marta (10h05): Pois é, ontem eu estava sem cabeça.\n\n"
           "Bia (10h06): Os sacos de pão saíram ontem.\n\nMarta (10h06): Tá, chegando amanhã eu esqueço.\n")


def principal():
    import gerar_demo
    gerar_demo.gerar()
    falhas = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        c = contexto(b, False)
        pg = c.new_page()
        erros, fora = vigiar(pg, "file://")
        pg.goto(DEMO)
        pg.wait_for_selector("#titulo-tela")
        pg.evaluate("window.ATRASO_ANALISE = 1")
        r = Roteiro(pg, "demo", False)
        pg.wait_for_timeout(400)
        if pg.locator("#dica").is_visible():
            r.toque("[data-k=dica-pular]")

        # 1. outra conversa: não bate
        ir_reunioes(r, False)
        r.comeca("outra conversa colada")
        colar_e_analisar(r, OUTRA)
        if not pg.locator("[data-k=pos-exemplo]").is_visible():
            falhas.append("não avisou que a análise é de exemplo")
        # usuária de teste (28/12): com a análise que não bate, o quadro passava da borda no celular e cortava o texto
        largos = pg.evaluate("""() => { const q = document.querySelector('[data-k=pos-conferir]').getBoundingClientRect();
            return [...document.querySelectorAll('[data-k=pos-conferir] > *')].filter(e => e.getBoundingClientRect().right > q.right + 1).map(e => e.className); }""")
        if largos:
            falhas.append("o quadro da conferência passa da borda: %s" % largos)
        if "preparada para a conversa de teste" not in pg.locator("[data-k=pos-exemplo]").inner_text():
            falhas.append("o aviso de exemplo não diz que a análise foi preparada para a conversa de teste")
        for largura in (390, 320):  # revisor (28/12): o item que faltou se lê inteiro, sem reticências
            pg.set_viewport_size({"width": largura, "height": 844})
            pg.wait_for_timeout(150)
            cortados = pg.evaluate("""() => [...document.querySelectorAll('[data-k=pos-conferir] .m')].filter(e =>
                e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)""")
            if cortados:
                falhas.append("em %d px, item da conferência cortado: %s" % (largura, cortados[:2]))
        pg.set_viewport_size({"width": 390, "height": 844})
        if not pg.locator("[data-k=pos-tudo]").is_disabled():
            falhas.append("Confirmar tudo deveria estar desligado")
        motivo = pg.locator("[data-k=pos-tudo-motivo]").inner_text()
        # 28/12: a conversa OUTRA não tem horários; o motivo diz isso, e não que nenhum item aparece
        if "A conversa colada não tem os horários" not in motivo:
            falhas.append("motivo não escrito: %r" % motivo)
        if "A conversa não diz a data" not in pg.locator("[data-k=conf-data]").inner_text():
            falhas.append("sem data na conversa, deveria dizer que a conversa não diz a data")
        if pg.locator("[data-k=conf-falam]").inner_text() != "Bia e Marta Lins":
            falhas.append("Falam deveria mostrar só os nomes: %r" % pg.locator("[data-k=conf-falam]").inner_text())
        if not pg.locator("[data-k=conf-email]").is_disabled():
            falhas.append("o rascunho de e-mail deveria estar desligado quando não bate")
        if "Rascunho de e-mail desligado" not in pg.locator("[data-k=pos-email-motivo]").inner_text():
            falhas.append("o rascunho de e-mail desligado sem motivo escrito")
        # revisor (24/12): o e-mail desligado não promete Editar
        if pg.locator("[data-k=ver-email] .rev-editar").inner_text() != "Ver" or pg.locator("[data-k=ver-resumo] .rev-editar").inner_text() != "Editar":
            falhas.append("e-mail desligado diz Editar, ou o resumo não diz")
        pg.evaluate("api('POST', '/api/reunioes/1/transcricao/apagar', {})")

        # 1b. conversa do cenário de 08/12 (hora colada ao nome, data no cabeçalho): nomes sem repetir e data que não bate
        ir_reunioes(r, False)
        colar_e_analisar(r, CENARIO)
        if pg.locator("[data-k=conf-falam]").inner_text() != "Bia e Marta":
            falhas.append("Falam com nomes repetidos ou com hora: %r" % pg.locator("[data-k=conf-falam]").inner_text())
        if "Na conversa: 08/12/2026, não bate" not in pg.locator("[data-k=conf-data]").inner_text():
            falhas.append("a data da conversa diferente da reunião não foi avisada")
        pg.evaluate("api('POST', '/api/reunioes/1/transcricao/apagar', {})")

        # 1c. usuária de teste (28/12): a conversa certa colada sem os horários dava "0 de 9, nenhum item aparece"
        ir_reunioes(r, False)
        colar_e_analisar(r, conversa_sem_horas())
        # revisor (28/12): adivinhar pelas palavras desligava a proteção; sem horário, a análise de exemplo não se confere,
        # e o painel diz o motivo verdadeiro, com cada item "sem horário" e não "não achei"
        quadro = pg.locator("[data-k=pos-conferir]").inner_text()
        if not pg.locator("[data-k=pos-tudo]").is_disabled() or "não tem os horários" not in quadro:
            falhas.append("a conversa sem horários não diz o motivo certo: %r" % quadro[:300])
        if "Não achei na conversa" in quadro or "Sem horário para apontar o trecho" in quadro:
            falhas.append("sem horário, os itens dizem que não foram achados ou repetem o motivo: %r" % quadro[:300])
        if "não bate" in quadro or " de 9 itens aparecem" in quadro or quadro.count("campo por campo") > 1:
            falhas.append("sem horário, o quadro diz que não bate, conta 0 de 9 ou repete: %r" % quadro[:400])
        pg.evaluate("api('POST', '/api/reunioes/1/transcricao/apagar', {})")

        # 2. conversa certa: no máximo 6 toques da lista até registrada
        ir_reunioes(r, False)
        r.comeca("registrar reunião colando o texto")
        colar_e_analisar(r, conversa_certa())
        if pg.locator("[data-k=pos-tudo]").is_disabled():
            falhas.append("Confirmar tudo desligado com a conversa certa")
        if pg.locator(".conf-trechos li").count() != 3:
            falhas.append("a revisão deveria mostrar 3 trechos da conversa")
        if "Marta Lins" not in pg.locator("[data-k=pos-conferir]").inner_text():
            falhas.append("os falantes não aparecem na revisão")
        r.toque("[data-k=pos-tudo]")
        pg.wait_for_selector(".feito-tela")
        t = r.toques[r.tarefa] + r.campos[r.tarefa]
        print("toques (colar conta 1):", t)
        if t > META_TOQUES:
            falhas.append("passou da meta: %d toques" % t)
        c.close()
        b.close()
    if erros:
        falhas.append("erros no console: %s" % erros)
    if fora:
        falhas.append("requisições para fora: %s" % fora)
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: reunião certa na demonstração, 390 px, aviso de exemplo, bloqueio com motivo e meta de toques.")


if __name__ == "__main__":
    principal()
