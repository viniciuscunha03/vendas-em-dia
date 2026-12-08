#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste de mutação das regras fixas da tela Meu dia.

Cada caso estraga de propósito uma cópia do modelo da tela (scripts/meu_dia_modelo.html) ou do script que a gera
(scripts/meu_dia.py), com um tipo de violação, e confere que as regras fixas (test_meu_dia_regras.py) reprovam a cópia.
Serve para provar que as regras pegam o erro, e não só que passam na tela de hoje.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
"""
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

import test_meu_dia_regras as regras  # noqa: E402

MODELO = os.path.join(PROJETO, "scripts", "meu_dia_modelo.html")
SCRIPT = os.path.join(PROJETO, "scripts", "meu_dia.py")


def nomes(*testes, modos=("", "NoModoProtegido")):
    """Nome curto dos testes nas classes dos modos pedidos."""
    saida = []
    for t in testes:
        classe, metodo = t.split(".")
        saida += [f"{classe}{m}.{metodo}" for m in modos]
    return saida


S = ("",)            # só o modo simples
P = ("NoModoProtegido",)
EXTERNO = "RegrasDaTela.test_sem_recurso_externo"
POLITICA = "RegrasDaTela.test_politica_de_seguranca_sem_rede"
FORMULARIO = "RegrasDaTela.test_sem_formulario_nem_campo"
ENVIO = "RegrasDaTela.test_sem_link_de_envio"
JAVASCRIPT = "RegrasDaTela.test_javascript_sem_rede_e_armazenamento_so_do_dia"
SO_NO_PLANO = "RegrasDaTela.test_dado_entra_so_no_objeto_do_plano"
ESCAPE = "RegrasDaTela.test_escape_em_todos_os_campos"
DOCUMENTO = "RegrasDaTela.test_nenhum_cpf_ou_cnpj"
FAIXA = "RegrasDaTela.test_faixa_de_prototipo"
HORA = "RegrasDaTela.test_hora_do_plano"
AVISOS = "RegrasDaTela.test_avisos_entram_todos_e_nao_sao_escondidos"
NUMEROS = "RegrasDaTela.test_numeros_iguais_aos_do_plano"
UM_ARQUIVO = "RegrasDaTela.test_um_arquivo_so_e_nenhuma_copia_em_texto_claro"
N_REDE = "RegrasNoNavegador.test_abre_sem_erro_e_sem_rede"
N_FAIXA = "RegrasNoNavegador.test_faixa_e_hora_do_plano_visiveis"
N_AVISOS = "RegrasNoNavegador.test_avisos_visiveis"
N_NUMEROS = "RegrasNoNavegador.test_numeros_na_tela_iguais_ao_plano"
N_ENCAIXE = "RegrasNoNavegador.test_nenhum_encaixe_sobre_fixo"
N_CAMPO = "RegrasNoNavegador.test_sem_campo_nem_link_na_tela"
N_GUARDA = "RegrasNoNavegador.test_armazenamento_so_com_prefixo_e_sem_dado_de_cliente"
N_TEXTO = "RegrasNoNavegador.test_dado_entra_como_texto"

JS = '"use strict";\n'
FAIXA_JS = '  faixa.appendChild(el("span", { text: "Protótipo em teste, acompanhado pela Lumina" }));\n'


def no_js(linha):
    return (JS, JS + linha + "\n")


# (tipo, descrição, arquivo, (trecho, troca), testes que precisam reprovar)
MUTACOES = [
    # recurso externo
    ("recurso externo", "imagem de outro site", "modelo", ('<nav class="barra"', '<img src="https://exemplo.invalid/p.png" alt="">\n<nav class="barra"'), nomes(EXTERNO)),
    ("recurso externo", "folha de estilo de fora", "modelo", ("<style>", '<link rel="stylesheet" href="//fontes.exemplo.invalid/a.css">\n<style>'), nomes(EXTERNO)),
    ("recurso externo", "estilo com imagem de fundo", "modelo", (".faixa{font-size:11.5px;", ".faixa{background-image:url(fundo.png);font-size:11.5px;"), nomes(EXTERNO)),
    ("recurso externo", "política de segurança retirada", "modelo", ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; form-action \'none\'; base-uri \'none\'">\n', ""), nomes(POLITICA)),
    ("recurso externo", "política que libera conexão", "modelo", ("content=\"default-src 'none';", "content=\"default-src 'none'; connect-src *;"), nomes(POLITICA)),
    # rede no JavaScript
    ("rede no JavaScript", "fetch", "modelo", no_js('try { fetch("registro"); } catch (e) {}'), nomes(JAVASCRIPT)),
    ("rede no JavaScript", "XMLHttpRequest", "modelo", no_js("var xx = new XMLHttpRequest();"), nomes(JAVASCRIPT)),
    ("rede no JavaScript", "WebSocket", "modelo", no_js('try { new WebSocket("ws:servidor"); } catch (e) {}'), nomes(JAVASCRIPT)),
    ("rede no JavaScript", "sendBeacon", "modelo", no_js('try { navigator.sendBeacon("registro", "x"); } catch (e) {}'), nomes(JAVASCRIPT)),
    ("rede no JavaScript", "abrir outra página", "modelo", no_js('function abrirOutra() { window.open("outra.html"); }'), nomes(JAVASCRIPT)),
    ("rede no JavaScript", "imagem que avisa um servidor", "modelo", no_js('new Image().src = "contador.gif";'), nomes(JAVASCRIPT)),
    # armazenamento
    ("armazenamento", "sessionStorage", "modelo", no_js('try { sessionStorage.setItem("x", "1"); } catch (e) {}'), nomes(JAVASCRIPT)),
    ("armazenamento", "IndexedDB", "modelo", no_js('try { indexedDB.open("dia"); } catch (e) {}'), nomes(JAVASCRIPT)),
    ("armazenamento", "cookie", "modelo", no_js('document.cookie = "dia=1";'), nomes(JAVASCRIPT)),
    ("armazenamento", "chave sem o prefixo", "modelo", ('var PREF_CHAVE = "vendas-em-dia:meu-dia:preferencias"', 'var PREF_CHAVE = "preferencias-da-tela"'), nomes(JAVASCRIPT) + nomes(N_GUARDA, modos=S)),
    ("armazenamento", "guarda o título do item (nome do cliente)", "modelo",
     ("novo: { item: id, categoria: categoriaDe(de) } });", "novo: { item: id, titulo: ITEM[id].titulo, categoria: categoriaDe(de) } });"), nomes(N_GUARDA)),
    ("armazenamento", "guarda a lista de nomes", "modelo",
     ("a.setItem(CHAVE, JSON.stringify(S));", "S.nomes = Object.keys(ITEM).map(function (k) { return ITEM[k].titulo; }); a.setItem(CHAVE, JSON.stringify(S));"), nomes(N_GUARDA)),
    # formulário e campo
    ("formulário", "formulário com campo", "modelo", ('<nav class="barra"', '<form><input name="resposta"></form>\n<nav class="barra"'), nomes(FORMULARIO)),
    ("formulário", "campo criado pelo JavaScript", "modelo", (FAIXA_JS, '  faixa.appendChild(el("input", { type: "text" }));\n' + FAIXA_JS), nomes(FORMULARIO) + nomes(N_CAMPO, modos=S)),
    ("formulário", "mensagem editável", "modelo", ('el("pre", { "class": "msg", text: it.mensagem.texto,', 'el("pre", { "class": "msg", contenteditable: "true", text: it.mensagem.texto,'), nomes(JAVASCRIPT)),
    # link de envio
    ("link de envio", "telefone vira link de ligar", "modelo", ('var tel = el("span", { "class": "tel", text: d.telefone });', 'var tel = el("a", { "class": "tel", href: "tel:" + d.telefone, text: d.telefone });'), nomes(ENVIO, FORMULARIO)),
    ("link de envio", "botão de WhatsApp", "modelo", no_js('var zap = "https://wa.me/";'), nomes(ENVIO, JAVASCRIPT)),
    ("link de envio", "e-mail", "modelo", no_js('var correio = "mailto:cliente@exemplo.invalid";'), nomes(ENVIO, JAVASCRIPT)),
    # escape
    ("dado sem escape", "texto entra como HTML", "modelo", ('else if (k === "text") e.textContent = String(attrs[k]);', 'else if (k === "text") e.innerHTML = String(attrs[k]);'), nomes(JAVASCRIPT) + nomes(N_TEXTO, modos=S)),
    ("dado sem escape", "texto solto entra como HTML", "modelo", ('else e.appendChild(typeof f === "object" ? f : document.createTextNode(String(f)));', 'else if (typeof f === "object") e.appendChild(f); else e.insertAdjacentHTML("beforeend", String(f));'), nomes(JAVASCRIPT) + nomes(N_TEXTO, modos=S)),
    ("dado sem escape", "plano embutido sem escape", "script", ('    for a, b in (("/", "\\\\/"),', '    for a, b in () and (("/", "\\\\/"),'), nomes(ESCAPE)),
    ("dado sem escape", "dado no código da tela", "script", ("    return modelo[:ini] + plano_em_js(plano) + modelo[fim:]\n",
                                                             '    return (modelo[:ini] + plano_em_js(plano) + modelo[fim:]).replace("<title>Meu dia</title>", "<title>" + str(plano.get("empresa")) + "</title>")\n'), nomes(SO_NO_PLANO, ESCAPE)),
    # CPF e CNPJ
    ("CPF ou CNPJ", "modo simples sem limpeza", "script", ("gravar_simples(saida, montar_html(limpeza.tudo(sem_marcador(plano)), modelo))", "gravar_simples(saida, montar_html(sem_marcador(plano), modelo))"), nomes(DOCUMENTO, modos=S)),
    ("CPF ou CNPJ", "modo protegido sem limpeza", "script", ("cheio = limpeza.tudo(com_nomes(plano, pessoas, cfg))", "cheio = com_nomes(plano, pessoas, cfg)"), nomes(DOCUMENTO, modos=P)),
    # faixa de protótipo
    ("faixa de protótipo", "faixa retirada", "modelo", (FAIXA_JS, ""), nomes(FAIXA) + nomes(N_FAIXA, modos=S)),
    ("faixa de protótipo", "faixa escondida pelo estilo", "modelo", (".faixa{font-size:11.5px;", ".faixa{visibility:hidden;font-size:11.5px;"), nomes(FAIXA) + nomes(N_FAIXA, modos=S)),
    ("faixa de protótipo", "faixa com outro texto", "modelo", ('{ text: "Protótipo em teste, acompanhado pela Lumina" }', '{ text: "Sistema de vendas" }'), nomes(FAIXA) + nomes(N_FAIXA, modos=S)),
    # hora do plano
    ("hora do plano", "hora retirada da faixa", "modelo", ('faixa.appendChild(el("span", null, ["Plano ", el("span", { "class": "so-leitor", text: "gerado às " }), PLANO.gerado_em]));', ""), nomes(N_FAIXA, modos=S)),
    ("hora do plano", "hora trocada pelo script", "script", ("    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n", '    plano = dict(plano, gerado_em="07:00")\n    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n'), nomes(HORA, NUMEROS)),
    # avisos
    ("avisos", "linha de avisos retirada", "modelo", ("var linhaAvisos = avisos.length ?", "var linhaAvisos = false ?"), nomes(N_AVISOS, modos=S)),
    ("avisos", "avisos escondidos pelo estilo", "modelo", (".avisos-linha{width:100%;", ".avisos-linha{visibility:hidden;width:100%;"), nomes(AVISOS) + nomes(N_AVISOS, modos=S)),
    ("avisos", "avisos do plano ignorados pela tela", "modelo", ("var avisos = (PLANO.avisos || []).slice();", "var avisos = [];"), nomes(N_AVISOS, modos=S)),
    ("avisos", "avisos tirados pelo script", "script", ("    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n", '    plano = dict(plano, avisos=[])\n    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n'), nomes(AVISOS)),
    # números
    ("números", "número do mês alterado na tela", "modelo", ('el("div", { "class": "v", text: n.valor })', 'el("div", { "class": "v", text: n.valor + "0" })'), nomes(N_NUMEROS, modos=S)),
    ("números", "número de ação trocado no resumo", "modelo", ("g[est(i.id)].push(i.n);", "g[est(i.id)].push(i.n + 1);"), nomes(N_NUMEROS, modos=S)),
    ("números", "número alterado pelo script", "script", ("    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n",
                                                          '    plano = json.loads(json.dumps(plano).replace(\'"137"\', \'"138"\'))\n    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)\n'), nomes(NUMEROS)),
    # encaixe
    ("encaixe", "horários deslocados na abertura", "modelo", ("function base() { return Math.max(J.ini, teto(S.ref != null ? S.ref : agoraMin())); }",
                                                             "function base() { return Math.max(J.ini, teto(S.ref != null ? S.ref : agoraMin()) + 60); }"), nomes(N_ENCAIXE, modos=S)),
    # cópia em texto claro no modo protegido
    ("cópia em texto claro", "grava a tela sem cifrar", "script", ("painel_protegido.gravar_cifrado(saida, tela_de_senha(pacote, ", "gravar_simples(saida, html) or (tela_de_senha(pacote, "), nomes(UM_ARQUIVO, modos=P)),
    ("cópia em texto claro", "deixa uma cópia ao lado", "script", ("        pacote = painel_senha.cifrar(html, chave)\n", '        pacote = painel_senha.cifrar(html, chave)\n        gravar_simples(saida + ".txt", html)\n'), nomes(UM_ARQUIVO, modos=P)),
]

TIPOS_PEDIDOS = ["recurso externo", "rede no JavaScript", "armazenamento", "formulário", "link de envio", "dado sem escape", "CPF ou CNPJ",
                 "faixa de protótipo", "hora do plano", "avisos", "números", "encaixe", "cópia em texto claro"]


def rodar_regras(script: str, modelo: str, nomes_de_teste=None) -> set:
    """Roda as regras contra o script e o modelo dados e devolve os nomes curtos dos testes que reprovaram."""
    guardado = regras.ALVO_SCRIPT, regras.ALVO_MODELO
    regras.ALVO_SCRIPT, regras.ALVO_MODELO = script, modelo
    try:
        carregador = unittest.TestLoader()
        suite = carregador.loadTestsFromNames(nomes_de_teste, regras) if nomes_de_teste else carregador.loadTestsFromModule(regras)
        resultado = unittest.TestResult()
        suite.run(resultado)
        reprovados = set()
        for teste, _ in resultado.failures + resultado.errors:
            reprovados.add(".".join(teste.id().split(".")[-2:]))
        return reprovados
    finally:
        regras.ALVO_SCRIPT, regras.ALVO_MODELO = guardado


class TesteDeMutacao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mutacao-meu-dia-")
        with open(MODELO, encoding="utf-8") as f:
            cls.modelo = f.read()
        with open(SCRIPT, encoding="utf-8") as f:
            cls.script = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def gravar(self, nome, conteudo, arquivo):
        pasta = os.path.join(self.tmp, nome)
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, arquivo)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(conteudo)
        return caminho

    def test_copia_sem_mutacao_passa_em_todas_as_regras(self):
        self.assertEqual(rodar_regras(self.gravar("limpo", self.script, "meu_dia.py"), self.gravar("limpo", self.modelo, "meu_dia_modelo.html")), set())

    def test_todos_os_tipos_de_violacao_tem_mutacao(self):
        self.assertEqual(sorted({m[0] for m in MUTACOES}), sorted(TIPOS_PEDIDOS))
        self.assertGreaterEqual(len(MUTACOES), 40)

    def test_cada_mutacao_e_reprovada_pela_regra_certa(self):
        for i, (tipo, descricao, arquivo, (trecho, troca), esperados) in enumerate(MUTACOES):
            with self.subTest(tipo=tipo, mutacao=descricao):
                fonte = self.modelo if arquivo == "modelo" else self.script
                self.assertEqual(fonte.count(trecho), 1, f"o trecho da mutação não existe uma vez só: {descricao}")
                mutada = fonte.replace(trecho, troca)
                script, modelo = SCRIPT, MODELO
                if arquivo == "modelo":
                    modelo = self.gravar(f"m{i:02d}", mutada, "meu_dia_modelo.html")
                else:
                    compile(mutada, "meu_dia_mutado.py", "exec")   # a mutação é um programa válido: quem reprova é a regra
                    script = self.gravar(f"m{i:02d}", mutada, "meu_dia.py")
                reprovados = rodar_regras(script, modelo, esperados)
                self.assertEqual(reprovados, set(esperados), f"{tipo}: {descricao}")


if __name__ == "__main__":
    unittest.main()
