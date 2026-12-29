#!/usr/bin/env python3
"""Teste no Chromium sem interface: percorre o dia inteiro da vendedora na demonstração e no aplicativo.

Para cada um: abrir, dar baixa no Agora, responder um e-mail, abrir a ficha de um cliente, mover um negócio no funil,
registrar a reunião passada confirmando a sugestão, remarcar um evento, abrir o WhatsApp com mensagem pronta e marcar
Mandei, ver os números e ver as conexões. Confere o resultado de cada tarefa no backend, conta os toques, exige zero erro
no console e nenhuma requisição para fora de 127.0.0.1 ou do próprio arquivo.

Uso: python3 testes/navegador.py [--capturas] [--chrome /usr/bin/google-chrome]
"""
import argparse
import json
import os
import sys
import tempfile
import threading

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))

from playwright.sync_api import sync_playwright  # noqa: E402

DEMO = "file://" + os.path.join(RAIZ, "demo", "painel-demo.html")
CAPTURAS = os.path.join(RAIZ, "capturas")


class Roteiro:
    def __init__(self, pg, nome, largo):
        self.pg, self.nome, self.largo = pg, nome, largo
        self.toques, self.tarefa, self.campos = {}, None, {}

    def comeca(self, t):
        self.tarefa = t
        self.toques[t] = 0
        self.campos[t] = 0

    def toque(self, sel, tarefa=None, **k):
        """Toca num alvo visível de 44 px ou mais e conta o toque na tarefa atual (ou na indicada)."""
        loc = self.pg.locator(sel).first
        loc.wait_for(state="visible", timeout=5000)
        caixa = loc.bounding_box()
        assert caixa and caixa["height"] >= 44 - 0.5 and caixa["width"] >= 44 - 0.5, "alvo pequeno: %s %s" % (sel, caixa)
        loc.click(**k)
        t = tarefa or self.tarefa
        self.toques[t] = self.toques.get(t, 0) + 1
        self.pg.wait_for_timeout(120)

    def preenche(self, sel, valor, tarefa=None):
        self.pg.locator(sel).first.fill(valor)
        t = tarefa or self.tarefa
        self.campos[t] = self.campos.get(t, 0) + 1

    def api(self, caminho):
        return self.pg.evaluate("c => api('GET', c)", caminho)

    def nav(self, destino):
        """Ir para uma tela pela navegação: no celular, abas ou Mais; no computador, a lateral."""
        if self.largo:
            self.toque("[data-k=lat-%s]" % destino)
        elif destino in ("numeros", "conexoes"):
            self.toque("[data-k=topo-mais]")
            self.toque("[data-k=mais-%s]" % destino)
        else:
            self.toque("[data-k=aba-%s]" % destino)
        self.pg.wait_for_selector("#titulo-tela")


def percorrer(pg, nome, largo):
    r = Roteiro(pg, nome, largo)
    pg.wait_for_selector("#titulo-tela")
    pg.wait_for_timeout(400)

    r.comeca("primeira vez: dispensar a dica")
    assert pg.locator("#dica").is_visible()
    r.toque("[data-k=dica-pular]")

    r.comeca("dar baixa no Agora")
    antes = r.api("/api/hoje")
    # 17/12: resolvido o problema do Empório Aurora, o retorno dele para hoje entra na lista; a baixa se conta pelos feitos
    feitos = lambda h: sum(1 for b in h["blocos"] for i in b["itens"] if i["estado"] == "feito")  # noqa: E731
    r.toque("[data-k=ag-principal], [data-k=ag-respondeu]")
    pg.wait_for_timeout(200)
    assert feitos(r.api("/api/hoje")) == feitos(antes) + 1, "baixa não gravou"
    assert pg.locator("#torrada").is_visible() and "Desfazer" in pg.locator("#torrada").inner_text()

    r.comeca("responder um e-mail")
    r.nav("caixa")
    r.toque("[data-k='conv:1']")
    # 21/12: o campo da resposta pode chegar antes do texto sugerido (falha às vezes no aplicativo); espera o texto, até 5 s
    pg.wait_for_function("() => { const c = document.querySelector('[data-k=resposta]'); return !!c && c.value.startsWith('Oi, Caio'); }", timeout=5000)
    r.toque("[data-k=enviar]")
    pg.wait_for_timeout(200)
    assert r.api("/api/caixa/1")["estado"] == "aguardando"

    r.comeca("responder a próxima conversa da fila")
    fila = r.api("/api/caixa")["grupos"][0]["conversas"]
    prox = fila[0]["id"]
    r.nav("caixa")
    if largo:  # no computador a primeira conversa já vem aberta, com a resposta sugerida pronta
        assert pg.locator(".lin.ativa[data-k='conv:%d']" % prox).count() == 1, "primeira conversa não veio aberta"
    else:
        r.toque("[data-k='conv:%d']" % prox)
    assert pg.locator("[data-k=resposta]").input_value().strip(), "resposta sugerida vazia"
    r.toque("[data-k=enviar]")
    pg.wait_for_timeout(250)
    assert r.api("/api/caixa/%d" % prox)["estado"] == "aguardando"
    # 14/12: depois do Enviar fica a conversa enviada, sem Enviar, com o botão que só abre a próxima (dois toques
    # seguidos no Enviar não mandam mais o e-mail errado)
    assert pg.locator("[data-k=conv-enviada]").is_visible() and not pg.locator("[data-k=enviar]").count()
    r.toque("[data-k=conv-proxima]")
    pg.wait_for_selector(".lin.ativa[data-k='conv:%d'], [data-k=resposta]" % fila[1]["id"])
    assert pg.evaluate("() => location.hash") == "#/caixa/%d" % fila[1]["id"]
    assert r.api("/api/caixa/%d" % fila[1]["id"])["estado"] == "precisa"

    r.comeca("abrir a ficha de um cliente")
    r.nav("clientes")
    r.toque("[data-k='cli:4']")
    assert pg.locator("#titulo-tela").inner_text() == "Casa Pimenta"
    assert pg.get_by_text("Atrasado 6 dias").first.is_visible()  # 01/12 na base e na tela (11/12 4h)

    r.comeca("mover um negócio no funil")
    r.nav("funil")
    if largo:  # arrastando pela alça
        alca = pg.locator("[data-k='alca:2']")
        alvo = pg.locator(".coluna[data-etapa='Proposta enviada']")
        a, b = alca.bounding_box(), alvo.bounding_box()
        pg.mouse.move(a["x"] + 20, a["y"] + 20)
        pg.mouse.down()
        pg.mouse.move(a["x"] + 60, a["y"] + 40, steps=4)
        pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + 80, steps=8)
        assert "Vai para Proposta enviada" in pg.locator(".fantasma").inner_text()
        pg.mouse.up()
        r.toques[r.tarefa] += 1
        pg.wait_for_timeout(250)
    else:
        r.toque("[data-k='alca:2']")
        r.toque("[data-k='etapa-Proposta enviada']")
    assert r.api("/api/funil")["etapas"][2]["quantidade"] == 2, "negócio não mudou de etapa"

    r.comeca("remarcar um evento")
    r.nav("agenda")
    r.toque("[data-k=ag-semana]")
    r.toque("[data-k='ev:3']")
    r.preenche("[data-k=ev-ini]", "11:00")
    r.preenche("[data-k=ev-fim]", "11:45")
    r.toque("[data-k=ev-salvar]")
    pg.wait_for_timeout(200)
    ev = [e for d in r.api("/api/agenda?inicio=2026-12-08&dias=1")["dias"] for e in d["eventos"] if e["id"] == 3][0]
    assert ev["inicio"] == "11:00", ev

    r.comeca("WhatsApp com mensagem pronta e Mandei")
    r.nav("clientes")
    r.toque("[data-k='cli:10']")
    n_antes = len(r.api("/api/clientes/10")["linha"])
    r.toque("[data-k=f-whats]")
    r.toque("[data-k=wa-abrir]")
    assert "Simulação: nada foi aberto." in pg.locator(".simulacao").inner_text()
    assert "wa.me" in pg.locator(".simulacao code").first.inner_text()
    r.toque("[data-k=wa-mandei]")
    pg.wait_for_timeout(200)
    f = r.api("/api/clientes/10")
    assert len(f["linha"]) == n_antes + 1 and f["linha"][0]["tipo"] == "whatsapp"

    r.comeca("achar a Bem-estar")
    if largo:  # no computador ela está na lateral; o atalho do Início fica só no celular
        r.toque("[data-k=lat-inicio]")
        pg.wait_for_selector(".w-dia")
        assert not pg.locator("[data-k=w-bem]").is_visible(), "atalho Bem-estar aparece no computador"
        r.toques[r.tarefa] -= 1
        r.toque("[data-k=lat-bem-estar]")
    else:  # no celular: um toque no atalho de "Seu dia", no Início (a barra de baixo segue com 7 abas)
        r.toque("[data-k=aba-inicio]")
        pg.wait_for_selector(".w-dia")
        r.toques[r.tarefa] -= 1
        assert pg.locator("#abas .aba").count() == 7
        t = pg.locator("[data-k=w-bem]").inner_text()
        assert "Seu dia termina às" in t or "resolveu" in t or "terminou" in t or "fechado" in t, t
        r.toque("[data-k=w-bem]")
    # 21/12: o título da tela anterior já existe; esperar só o seletor lia o título velho às vezes (falha intermitente)
    pg.wait_for_function("() => /Bem-estar/.test((document.getElementById('titulo-tela') || {}).textContent || '')", timeout=5000)
    assert r.toques[r.tarefa] == 1, "Bem-estar deveria abrir com um toque"

    r.comeca("ver o Fechar o dia em Tarefas sem rolar")
    r.nav("hoje")
    r.toques[r.tarefa] -= 1
    bt = pg.locator("[data-k=topo-fechar]")
    if bt.count():  # some depois que o dia é fechado
        caixa = bt.first.bounding_box()
        assert caixa and caixa["y"] >= 0 and caixa["y"] + caixa["height"] <= pg.viewport_size["height"], "Fechar o dia exige rolar: %s" % caixa
        assert pg.evaluate("window.scrollY") == 0
        r.toque("[data-k=topo-fechar]")
        assert "Nenhum item marcado" not in pg.locator("dialog").first.inner_text()
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)

    r.comeca("ver os números")
    if largo:
        r.nav("numeros")
    else:
        # 10/12 15h: no celular, atalho no Início (sem abrir o menu); 2 toques no máximo, contando ir ao Início
        r.toque("[data-k=aba-inicio]")
        pg.wait_for_selector("[data-k=w-numeros]", timeout=5000)  # 15/12: conferia antes de o Início abrir; falhava com a máquina ocupada
        r.toque("[data-k=w-numeros]")
        pg.wait_for_selector("#titulo-tela")
    assert "Números de dezembro" in pg.locator("#titulo-tela").inner_text()
    assert pg.locator(".num").count() == 6   # 10/12 14h: "Vendido no mês" entrou primeiro; 13/12 10h: "Tempo de resposta" e "Retornos em dia" no fim
    assert pg.locator(".num .nm").last.inner_text() == "Retornos em dia"
    assert pg.locator(".num .nm").first.inner_text() == "Vendido no mês"

    r.comeca("ver as conexões")
    r.nav("conexoes")
    assert pg.locator(".cnx").count() == 6
    # 10/12 15h: sem selo "Simulado"; a linha diz "Funcionando (dados de teste)" e o topo diz se está tudo certo
    assert pg.locator(".cnx-funciona", has_text="Funcionando (dados de teste)").count() >= 5
    assert pg.locator(".cnx-geral").inner_text().startswith("Tudo funcionando hoje")

    r.comeca("desfazer o último")
    r.nav("clientes")
    r.toque("[data-k='cli:10']")
    r.toque("[data-k=f-registrar]")
    r.preenche("[data-k=reg-texto]", "Teste de desfazer")
    r.toque("[data-k=reg-salvar]")
    r.toque("#torrada [data-k=desfazer]")
    pg.wait_for_timeout(200)
    assert r.api("/api/clientes/10")["linha"][0]["corpo"] != "Teste de desfazer"

    r.comeca("dado hostil aparece como texto")
    hostil = '<img src=x onerror="window.__xss=1">'
    r.toque("[data-k=f-registrar]")
    r.preenche("[data-k=reg-texto]", hostil)
    r.toque("[data-k=reg-salvar]")
    pg.wait_for_timeout(200)
    assert pg.get_by_text(hostil).count() >= 1
    assert pg.evaluate("window.__xss") is None and pg.locator("main img").count() == 0

    reunioes(r, pg, largo)
    return r


def ir_reunioes(r, largo):
    if largo:
        r.toque("[data-k=lat-reunioes]")
    else:
        r.toque("[data-k=aba-reunioes]")  # um toque pela barra de baixo (tarefa 2)
    r.pg.wait_for_selector("#titulo-tela")


def relogio(r, largo, opcao):
    if largo:
        r.toque("[data-k=lat-relogio]")
    else:
        r.toque("[data-k=topo-mais]")
        r.toque("[data-k=mais-relogio]")
    r.toque("[data-k=%s]" % opcao)
    r.pg.wait_for_timeout(300)
    r.pg.wait_for_selector("#titulo-tela")


def reunioes(r, pg, largo):
    """Da reunião passada até tudo criado na agenda e no Hoje, com transcrição, leitura, análise e combinados."""
    with open(os.path.join(RAIZ, "dados", "ficticios.json"), encoding="utf-8") as f:
        fic = json.load(f)
    arquivos = {a["nome"]: a["conteudo"] for a in fic["reunioes_entrada"]}
    vtt = os.path.join(tempfile.mkdtemp(), "aurora-2026-12-07.vtt")
    with open(vtt, "w", encoding="utf-8") as f:
        f.write(arquivos["aurora-2026-12-07.vtt"])

    principal = "da reunião passada até tudo criado"
    r.comeca(principal)
    r.nav("agenda")
    r.toque("[data-k='registrar:1']")
    assert pg.locator(".est-sem").count() == 1, "a reunião passada deve começar sem transcrição"
    r.toque("[data-k=tx-adicionar]")
    with pg.expect_file_chooser() as fc:
        r.toque("[data-k=tx-de-arquivo]")
    fc.value.set_files(vtt)
    pg.wait_for_selector(".arq-escolhido")  # o tx-ok de colar já está na folha: esperar por ele tocava na caixa que ia sumir
    assert pg.locator("[data-k=tx-guardar]").is_disabled(), "sem consentimento, não guarda"
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar]")
    pg.wait_for_selector("[data-k=analisar]")
    assert "lido pelo assistente de IA" in pg.locator(".privacidade").inner_text()
    r.toque("[data-k=analisar]")
    pg.wait_for_selector(".est-analisando")
    assert "Apelido, endereço e outros nomes da conversa passam" in pg.locator(".privacidade").inner_text()
    pg.wait_for_selector("[data-k=revisar]", timeout=12000)
    r.toque("[data-k=revisar]")
    pg.wait_for_selector("[data-k=pos-tudo]")
    assert pg.locator(".ver-trecho, .rev-it.ligado").count() >= 6, "cada item deve mostrar Ver na conversa"

    # ler, saltar de um item para o trecho e voltar (contado à parte)
    lt = "ler, buscar, saltar e voltar"
    r.toque("[data-k=ver-comb-0]", tarefa=lt)
    pg.wait_for_selector(".fala.alvo")
    assert "Até quarta, dia 9" in pg.locator(".fala.alvo").inner_text()
    assert pg.locator(".fala.marcada").count() >= 6
    r.preenche("[data-k=busca-tx]", "estoque", tarefa=lt)
    pg.wait_for_timeout(400)
    assert " de " in pg.locator(".conta-busca").inner_text() and pg.locator("mark").count() >= 3
    r.toque("[data-k=busca-prox]", tarefa=lt)
    assert pg.locator("mark.atual").count() == 1
    if largo:  # no computador, a sugestão fica ao lado e o trecho leva ao item
        r.toque("[data-k='ver:i3']", tarefa=lt)
        assert "lista até quarta" in pg.locator(".fala.alvo").inner_text()
        r.toque(".fala.alvo [data-k^=gerou]", tarefa=lt)
        assert pg.evaluate("document.activeElement.id") == "item-i3"
    else:
        r.toque("[data-k=marcados]", tarefa=lt)
        r.toque("[data-k='salto:i3']", tarefa=lt)
        pg.wait_for_timeout(200)
        assert "lista até quarta" in pg.locator(".fala.alvo").inner_text()
    r.toque("[data-k=voltar]", tarefa=lt)
    pg.wait_for_selector("[data-k=pos-tudo]")
    assert pg.locator("#titulo-tela").inner_text() == "Registrar reunião"

    # ajustar a data de um combinado (contado à parte)
    aj = "ajustar a data de um combinado"
    # revisor (29/12): mudança feita por botão (Nós ou Cliente) também marca "Mudado"; aberto, o selo some; voltar ao de antes tira o selo
    mud = ".rev[data-campo=combinados] .rev-mudou"
    pg.click("[data-k=ver-combinados]"); pg.click("[data-k=comb-quem-1-Cliente]"); pg.click("[data-k=pronto-combinados]")
    assert pg.locator(mud).is_visible(), "Nós ou Cliente mudado por botão não marca o selo"
    pg.click("[data-k=ver-combinados]")
    assert not pg.locator(mud).is_visible(), "selo de mudado aparece com o campo aberto"
    pg.click("[data-k=comb-quem-1-Nós]"); pg.click("[data-k=pronto-combinados]")
    assert not pg.locator(mud).is_visible(), "voltou ao que era e ainda diz mudado"
    r.toque("[data-k=ver-combinados]", tarefa=aj)
    r.preenche("[data-k=comb-d-1]", "2026-12-10", tarefa=aj)
    # usuária de teste (25/12): "Pronto" ao lado de "Confirmar só este" parecia confirmar; (26/12) "Fechar sem gravar" soava como jogar fora
    assert pg.inner_text("[data-k=pronto-combinados]").strip() == "Confirmar depois", pg.inner_text("[data-k=pronto-combinados]")
    assert "cheio" in pg.get_attribute("[data-k=conf-combinados]", "class"), "Confirmar só este devia ser o botão forte"
    r.toque("[data-k=pronto-combinados]", tarefa=aj)
    assert "até 10/12" in pg.locator(".rev[data-campo=combinados] .rev-lista").inner_text()
    # fechado depois de mudar, o campo diz que a mudança ficou e falta confirmar; campo aberto e fechado sem mudança, não
    assert pg.locator(".rev[data-campo=combinados] .rev-mudou").is_visible(), "campo mudado não diz que falta confirmar"
    assert pg.locator(".rev[data-campo=combinados] .rev-mudou").inner_text().strip() == "Mudado, falta confirmar"
    pg.click("[data-k=ver-objecoes]"); pg.click("[data-k=pronto-objecoes]")
    assert not pg.locator(".rev[data-campo=objecoes] .rev-mudou").is_visible(), "campo sem mudança diz que mudou"
    assert r.api("/api/reunioes/1")["estado"] == "sugestao", "ajustar não pode gravar"
    corr = "corrigir um campo da sugestão"
    r.toque("[data-k=ver-quer]", tarefa=corr)
    r.preenche("[data-k=pos-quer]", "Tabela nova até quarta.", tarefa=corr)
    r.toque("[data-k=pronto-quer]", tarefa=corr)
    assert pg.locator(".rev[data-campo=quer] .rev-val").inner_text() == "Tabela nova até quarta."
    assert r.api("/api/reunioes/1")["estado"] == "sugestao", "editar não pode gravar"

    assert pg.locator(".rev[data-campo=quer] .rev-mudou").is_visible()
    r.toque("[data-k=pos-tudo]")
    pg.wait_for_selector(".feito-tela")
    assert pg.locator(".rev-mudou:visible").count() == 0, "depois de confirmar, ainda diz que falta confirmar"
    assert "3 tarefas, 2 eventos na agenda, 1 cobrança em 10/12" in pg.locator(".feito-tela").inner_text()
    fotos = [c for c in r.api("/api/clientes/1")["combinados"]["nos"]["abertos"] if c["texto"].startswith("Mandar fotos")][0]
    assert fotos["data"] == "2026-12-10", fotos
    assert [x for x in r.api("/api/clientes/1")["linha"] if "Tabela nova até quarta." in (x.get("corpo") or "")], "a correção não foi gravada na ficha"

    r.comeca("enviar o convite da próxima reunião")
    r.toque("[data-k=pos-convite]")
    pg.wait_for_timeout(200)
    assert r.api("/api/agenda?inicio=2026-12-14&dias=1")["dias"][0]["eventos"][0]["convite"] == "enviado"

    r.comeca("ver o bloco na Agenda e no Hoje")
    r.nav("agenda")
    assert pg.get_by_text("Reservado: Montar a tabela nova com a sugestão de itens").first.is_visible()
    r.nav("hoje")
    assert pg.get_by_text("Reservado: Montar a tabela nova com a sugestão de itens").first.is_visible()

    r.comeca("ver Combinados na ficha e marcar um como cumprido")
    r.nav("clientes")
    r.toque("[data-k='cli:1']")
    sec = pg.locator("section.combinados")
    assert sec.is_visible() and "Mandar a lista do estoque atual" in sec.inner_text() and "Cliente" in sec.inner_text()
    r.toque("[data-k='comb:%d']" % fotos["id"])
    pg.wait_for_timeout(200)
    assert [c for c in r.api("/api/clientes/1")["combinados"]["nos"]["cumpridos"] if c["id"] == fotos["id"]], "não ficou cumprido"
    assert pg.locator("[data-k='comb:%d'][aria-checked=true]" % fotos["id"]).count() == 1

    r.comeca("adicionar transcrição colando o texto")
    ir_reunioes(r, largo)
    r.toque("[data-k='reu:6']")
    r.toque("[data-k=tx-adicionar]")  # o campo de colar já vem aberto (tarefa 7)
    hostil = "[00:12:40] Sérgio Alves: &lt;img src=x onerror=\"window.__xss=1\"&gt; fim"
    r.preenche("[data-k=tx-texto]", arquivos["mercado-sol-2026-12-04.txt"] + hostil + "\n")
    r.toque("label.consente")
    r.toque("[data-k=tx-guardar]")
    pg.wait_for_selector("[data-k=analisar]")
    r.toque("[data-k=ler]")
    pg.wait_for_selector(".fala")
    assert pg.get_by_text('<img src=x onerror="window.__xss=1"> fim').count() == 1
    assert pg.evaluate("window.__xss") is None and pg.locator("main img").count() == 0

    r.comeca("ver as tarefas e a cobrança no dia seguinte ao prazo")
    relogio(r, largo, "relogio-tres")
    r.nav("hoje")
    assert "Qui, 10 dez" in pg.locator("#titulo-tela").inner_text()
    cob = pg.locator("[data-k='bloco:b-cobrar']")
    r.toque("[data-k='bloco:b-cobrar']")
    assert pg.get_by_text("Cobrar Empório Aurora: mandar a lista do estoque atual").first.is_visible()
    r.toque("[data-k='bloco:b-tarefas']")
    assert pg.get_by_text("Montar a tabela nova com a sugestão de itens").first.is_visible()
    assert pg.get_by_text("Reunião Empório Aurora, 7/12").first.is_visible()
    r.toque("[data-k^='abre:k-']")
    pg.wait_for_selector("[data-k=cob-texto], [data-k=cob-corpo]")
    assert "lista do estoque atual até 9/12" in pg.locator("[data-k=cob-texto]").input_value()
    r.toque("[data-k=cob-abrir]")
    r.toque("[data-k=cob-mandei]")
    pg.wait_for_timeout(250)
    k = [i for b in r.api("/api/hoje")["blocos"] if b["id"] == "b-cobrar" for i in b["itens"]][0]
    assert k["estado"] == "feito", k
    relogio(r, largo, "relogio-zero")


def iniciar_app():
    from servidor.http_local import Servidor
    from servidor.montar import montar
    from servidor.seguranca import Guarda
    db = tempfile.mktemp(suffix=".db")
    p = montar(caminho_db=db)
    s = Servidor(p, Guarda(p.reg, iteracoes=1000), porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, db


def contexto(b, largo, tema="light"):
    return b.new_context(viewport={"width": 1280 if largo else 390, "height": 800 if largo else 844}, color_scheme=tema,
                         has_touch=not largo, is_mobile=not largo, device_scale_factor=1 if largo else 2,
                         locale="pt-BR", timezone_id="America/Sao_Paulo")


def vigiar(pg, origem):
    erros, fora = [], []
    pg.on("console", lambda m: erros.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: erros.append("pageerror: " + str(e)))
    pg.on("request", lambda q: fora.append(q.url) if not (q.url.startswith(origem) or q.url.startswith("data:")) else None)
    return erros, fora


def principal():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome", default="/usr/bin/google-chrome")
    a = ap.parse_args()
    import gerar_demo
    gerar_demo.gerar()
    relatorio, falhas = {}, []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=a.chrome if os.path.exists(a.chrome) else None)
        for largo in (False, True):
            tam = "1280" if largo else "390"
            # demonstração (arquivo, sem servidor)
            c = contexto(b, largo)
            pg = c.new_page()
            erros, fora = vigiar(pg, "file://")
            pg.goto(DEMO)
            r = percorrer(pg, "demo", largo)
            relatorio["demo-" + tam] = {"toques": r.toques, "campos": r.campos, "erros": erros, "fora": fora}
            c.close()
            # aplicativo (servidor local)
            s, db = iniciar_app()
            c = contexto(b, largo)
            pg = c.new_page()
            erros, fora = vigiar(pg, s.origem)
            pg.goto(s.origem + "/")
            pg.wait_for_selector("[data-k=senha]")
            pg.fill("[data-k=senha]", "senha-de-teste")
            pg.fill("[data-k=senha2]", "senha-de-teste")
            pg.click("[data-k=entrar]")
            r = percorrer(pg, "app", largo)
            # sair e entrar de novo
            pg.evaluate("sair()")
            pg.wait_for_selector("[data-k=senha]")
            pg.fill("[data-k=senha]", "errada-errada")
            pg.click("[data-k=entrar]")
            pg.wait_for_selector(".erro-campo:has-text('Senha não confere')")
            pg.fill("[data-k=senha]", "senha-de-teste")
            pg.click("[data-k=entrar]")
            pg.wait_for_selector("#titulo-tela")
            erros = [e for e in erros if "401" not in e]  # a senha errada de propósito gera um 401 no console
            relatorio["app-" + tam] = {"toques": r.toques, "campos": r.campos, "erros": erros, "fora": fora}
            c.close()
            s.shutdown()
            s.server_close()
            os.unlink(db)
        # rodada das 10h de 11/12 (revisor): o comando padrão também testa a tarefa 16 (Levar para a ficha)
        from testes.navegador_levar_ficha_pe import checar
        falhas.extend(checar(b))
        # rodada das 11h de 11/12 (vendedora, 10h21): a Agenda com um número só
        from testes.navegador_agenda_numero import checar as checar_agenda
        falhas.extend(checar_agenda(b))
        # rodada das 11h de 11/12: pé baixo no celular e o que falta para Confirmar tudo junto do botão
        from testes.navegador_pe_baixo import checar as checar_pe
        falhas.extend(checar_pe(b))
        # sessão das 13h30 de 11/12 (vendedora, 11h21): e-mail em branco não trava Confirmar tudo
        from testes.navegador_email_em_branco import checar as checar_email
        falhas.extend(checar_email(b))
        # sessão das 13h30 de 11/12 (gabarito da Boa Mesa): combinado sem data vira pergunta, sem data inventada
        from testes.navegador_combinado_sem_data import checar as checar_sem_data
        falhas.extend(checar_sem_data(b))
        # sessão das 13h30 de 11/12 (tarefa 12, etapas 5 e 7): Para lembrar na conversa na ficha
        from testes.navegador_para_lembrar import checar as checar_lembrar
        falhas.extend(checar_lembrar(b))
        # sessão das 04h de 12/12 (sobra da tarefa 16): depois de Confirmar tudo, a etapa sugerida ainda vai para a ficha
        from testes.navegador_confirmar_e_ficha import checar as checar_confirmar_ficha
        falhas.extend(checar_confirmar_ficha(b))
        # sessão das 04h de 13/12 (sobra do revisor, tarefa 16): analisada de novo, as marcas antigas não voltam
        from testes.navegador_marca_limpa import checar as checar_marca_limpa
        falhas.extend(checar_marca_limpa(b))
        # sessão das 04h de 12/12 (tarefa 10, etapa 5): horário de trabalho em Bem-estar
        from testes.navegador_horario import checar as checar_horario
        falhas.extend(checar_horario(b))
        # sessão das 04h de 12/12 (tarefa 11, etapa 2): nota do cliente na ficha
        from testes.navegador_nota import checar as checar_nota
        falhas.extend(checar_nota(b))
        # sessão das 10h de 12/12 (tarefa 11, etapas 3 e 4): pedir a nota pelo WhatsApp, com trava
        from testes.navegador_pesquisa import checar as checar_pesquisa
        falhas.extend(checar_pesquisa(b))
        b.close()
    for k, v in relatorio.items():
        if v["erros"]:
            falhas.append("%s: erros no console: %s" % (k, v["erros"]))
        if v["fora"]:
            falhas.append("%s: requisições para fora: %s" % (k, v["fora"]))
    with open(os.path.join(RAIZ, "testes", "relatorio-navegador.json"), "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=1)
    for k, v in relatorio.items():
        print(k, json.dumps(v["toques"], ensure_ascii=False))
    if falhas:
        print("\n".join(falhas))
        sys.exit(1)
    print("OK: dia inteiro percorrido na demonstração e no aplicativo, 390 e 1280 px, sem erro e sem rede para fora.")


if __name__ == "__main__":
    principal()
