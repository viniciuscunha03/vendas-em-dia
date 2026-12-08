#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REGRAS FIXAS da tela Meu dia. Valem para o scripts/meu_dia.py e para o modelo scripts/meu_dia_modelo.html, nos dois modos.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE, EM HIPÓTESE ALGUMA. Só a Lumina altera.

Mesmo espírito das regras do painel (test_painel_regras.py), com uma diferença combinada com o dono do produto: a tela
guarda o estado do dia no navegador. Isso é permitido SÓ no localStorage, SÓ com chaves que começam com
vendas-em-dia:meu-dia: e SÓ com referências (número da ação, id do item, código do cliente): nenhum nome, telefone,
cidade ou texto de cliente fica guardado. Todo o resto continua proibido: rede, recurso externo, formulário, campo,
link de envio, dado fora do objeto do plano, HTML montado com texto de dado, CPF e CNPJ.

As regras rodam sobre a tela do modo simples e sobre a do modo protegido DEPOIS de decifrada (as mesmas classes, com
MODO trocado). A parte "no navegador" abre a tela por file:// no Chromium sem interface, como a pessoa abriria, e só
roda se o playwright estiver instalado.

A primeira linha do comentário de cada teste é a regra em linguagem simples.
Para testar outra versão: variáveis VENDAS_MEU_DIA_SOB_TESTE (script) e VENDAS_MEU_DIA_MODELO_SOB_TESTE (modelo).
Todos os dados são fictícios.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
for _p in (SCRIPTS, AQUI):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import painel_senha  # noqa: E402
import privado  # noqa: E402
from test_painel_regras import Leitor, trocar_textos, acrescentar_chave  # noqa: E402

ALVO_SCRIPT = os.environ.get("VENDAS_MEU_DIA_SOB_TESTE") or os.path.join(SCRIPTS, "meu_dia.py")
ALVO_MODELO = os.environ.get("VENDAS_MEU_DIA_MODELO_SOB_TESTE") or os.path.join(SCRIPTS, "meu_dia_modelo.html")

FAIXA = "Protótipo em teste, acompanhado pela Lumina"
PREFIXO = "vendas-em-dia:meu-dia:"
SENHA = "senha das regras do meu dia"
INJECAO = 'x <x-inj onmouseover="x">&"\'</script></style><!-- <x-inj>   */ /*FIM-PLANO*/'
CPF_FALSO, CNPJ_FALSO = "000.000.000-00", "11.222.333/0001-44"
CPF_SEM_PONTO, CNPJ_SEM_PONTO = "52998224725", "11222333000144"
SVG = "http://www.w3.org/2000/svg"   # nome técnico do desenho dos ícones: a única ocorrência de endereço, nunca acessada

# clientes de mentira: no modo protegido o plano tem só o código, e o nome vem da pasta privado
CLIENTES = {
    "C7101": ("Zebulom Canarinho Quatrocentos", "(00) 97531-0864", "Canaropolis do Norte"),
    "C7102": ('Loja <b>"Aspas"</b> & Cia', "(00) 96420-8642", "Periquitania"),
    "C7103": ("Xandoca Periquito Vinteenove", "(00) 95319-7531", "Sabiazal de Cima"),
    "C7104": ("Wiltrudes Sabiá Cinquentona", "(00) 94208-6420", "Bem-te-vi do Sul"),
    "C7105": ("Quitanda Uirapuru Setentona", "(00) 93197-5319", "Tico-tico da Serra"),
    "C7106": ("Emporio Tangara Oitentona", "(00) 92086-4208", "Sanhaçu Velho"),
    "C7107": ("Mercearia Araponga Noventona", "(00) 91975-3197", "Juriti Nova"),
    "C7108": ("Padaria Jacutinga Cem", "(00) 90864-2086", "Inhambu de Baixo"),
    "C7109": ("Cantina Saracura Cento", "(00) 99753-1975", "Seriema Alta"),
}
MENSAGEM = "Oi, {nome}, tudo bem? Faz um tempo que não conversamos."
JS_PROIBIDO = ("fetch(", "fetch (", "xmlhttprequest", "websocket", "eventsource", "sendbeacon", "import(", "import (", "importscripts",
               "new image", ".src", "createelement('script", 'createelement("script', "document.write", "eval(", "new function",
               "function(\"", "sessionstorage", "indexeddb", "document.cookie", "serviceworker", "postmessage", "window.open",
               "location.href", "location.assign", "location.replace", "location =", "location=", "wa.me", "whatsapp", "mailto:",
               "tel:", "sms:", "https:", "http:", "atob(", "fromcharcode", "unescape(", "globalthis", "window[", "self[", "document[",
               "navigator.share", "submit(", "showsavefilepicker", "createobjecturl", "innerhtml", "outerhtml", "insertadjacenthtml",
               "domparser", "createcontextualfragment", "srcdoc", ".href", "caches.", "opendatabase", "navigator.storage",
               "broadcastchannel", "worker(", "storage.prototype", "localstorage[", "contenteditable", ".key(")
TAGS_DE_FORA = ("link", "img", "iframe", "frame", "object", "embed", "video", "audio", "source", "track", "base", "picture", "image",
                "use", "portal", "applet", "a")
TAGS_DE_CAMPO = ("form", "input", "textarea", "select", "option", "datalist", "output", "keygen", "a", "script", "iframe", "img", "link",
                 "object", "embed")


def plano_bom(modo: str = "simples") -> dict:
    """Plano de mentira com 13 ações, encaixe já conferido (nada se cruza), dois avisos e os números do mês."""
    def cli(cod, n, motivo, prioridade, dur, **extra):
        nome, tel, cidade = CLIENTES[cod]
        it = {"id": "c-" + cod, "n": n, "titulo": cod if modo == "protegido" else nome, "motivo": motivo, "prioridade": prioridade,
              "duracao_min": dur, "detalhe": {"historico": f"Sem pedido há {80 + n} dias, último pedido em 03/09/2026 de R$ 917,06."}}
        if modo != "protegido":
            it["detalhe"].update({"telefone": tel, "cidade": cidade})
        it.update(extra)
        return it
    blocos = [
        {"id": "b-atrasados", "tipo": "sugestao", "categoria": "retorno_vencido", "titulo": "Retornos atrasados", "inicio": "08:40", "itens": [
            cli("C7101", 1, "Retorno combinado para 01/12", "urgente", 5, selo="2 dias de atraso",
                mensagem={"texto": MENSAGEM if modo == "protegido" else MENSAGEM.replace("{nome}", CLIENTES["C7101"][0])}),
            cli("C7102", 2, "Retorno combinado para 02/12", "urgente", 5, selo="1 dia de atraso")]},
        {"id": "b-prep-1", "tipo": "sugestao", "categoria": "preparar_reuniao", "titulo": "Preparar reunião das 10:00", "inicio": "09:30",
         "n": 3, "motivo": "Reunião Loja Teste", "prioridade": "hoje", "duracao_min": 15, "ate": "10:00"},
        {"id": "f-1", "tipo": "fixo", "categoria": "reuniao", "titulo": "Reunião Loja Teste", "inicio": "10:00", "fim": "11:00", "n": 4,
         "motivo": "Videochamada", "prioridade": "hoje", "duracao_min": 60, "detalhe": {"local": "Videochamada"}},
        {"id": "b-pos-1", "tipo": "sugestao", "categoria": "pos_reuniao", "titulo": "Registrar a reunião", "inicio": "11:00", "n": 5,
         "motivo": "Reunião Loja Teste", "prioridade": "hoje", "duracao_min": 10},
        {"id": "b-parados-1", "tipo": "sugestao", "categoria": "cliente_parado", "titulo": "Clientes parados", "inicio": "13:00", "itens": [
            cli(c, n, f"Sem pedido há {80 + n} dias", "hoje", 6) for c, n in (("C7103", 6), ("C7104", 7), ("C7105", 8), ("C7106", 9), ("C7107", 10))]},
        {"id": "b-parados-2", "tipo": "sugestao", "categoria": "cliente_parado", "titulo": "Clientes parados, mais uma rodada", "inicio": "14:00",
         "itens": [cli(c, n, f"Sem pedido há {80 + n} dias", "se_der_tempo", 6) for c, n in (("C7108", 11), ("C7109", 12))]},
        {"id": "b-fechar", "tipo": "sugestao", "categoria": "fechar_dia", "titulo": "Fechar o dia", "inicio": "17:30", "n": 13,
         "motivo": "Colar o resumo na conversa", "prioridade": "hoje", "duracao_min": 15},
    ]
    return {
        "versao": 1, "empresa": "Serra Clara", "vendedor": "Bia", "data": "2026-12-03", "gerado_em": "08:40",
        "agora": {"modo": "fixo", "hora": "08:40"},
        "jornada": {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}},
        "blocos": blocos,
        "avisos": [{"titulo": "AVISO-UM: pedidos fora", "detalhe": "AVISO-UM-DETALHE: 24 pedidos em situação fora da configuração."},
                   {"titulo": "AVISO-DOIS: agenda antiga", "detalhe": "AVISO-DOIS-DETALHE: a agenda foi exportada ontem."}],
        "numeros_do_mes": {"titulo": "Números de novembro", "periodo": "De 01/11/2026 a 30/11/2026", "numeros": [
            {"nome": "Clientes ativos", "valor": "137", "unidade": "clientes", "comparacao": "Partida em 30/09/2026: 118. Diferença: +19.",
             "definicao": "Clientes com pedido válido nos últimos 60 dias."},
            {"nome": "Compraram no mês", "valor": "58", "unidade": "clientes", "comparacao": "Partida em 30/09/2026: 41. Diferença: +17.",
             "definicao": "Clientes com pedido válido no mês."},
            {"nome": "Pedidos por cliente", "valor": "4,37", "unidade": "pedidos", "comparacao": "Partida em 30/09/2026: 3,92. Diferença: +0,45.",
             "definicao": "Pedidos válidos em 12 meses por cliente ativo."}]},
    }


def canarios() -> list:
    """O que identifica cliente e não pode ficar em texto claro fora da tela decifrada."""
    saida = []
    for nome, tel, cidade in CLIENTES.values():
        saida += [nome, nome.split()[1] if " " in nome else nome, tel, re.sub(r"\D", "", tel), cidade]
    return saida + ["Oi, Zebulom"]


# ---------------------------------------------------------------------------
# Como a tela é gerada nos testes
# ---------------------------------------------------------------------------

class Resultado:
    def __init__(self):
        self.codigo, self.pagina, self.arquivo, self.tela, self.erro, self.criados, self.pasta = None, "", "", "", "", set(), ""
        self.url, self.plano = "", None


def _carregar_script(caminho: str):
    spec = importlib.util.spec_from_file_location(f"meu_dia_sob_teste_{abs(hash(caminho))}_{time.time_ns()}", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _arvore(pasta: str) -> set:
    return {os.path.relpath(os.path.join(r, n), pasta).replace(os.sep, "/") for r, _, ns in os.walk(pasta) for n in ns}


def preparar_pasta(modo: str, plano: dict) -> tuple:
    pasta = os.path.realpath(tempfile.mkdtemp(prefix="regras-meu-dia-"))
    os.makedirs(os.path.join(pasta, "saidas"))
    if modo == "protegido":
        dados = privado.pessoas_vazias()
        for cod, (nome, tel, cidade) in CLIENTES.items():
            dados["pessoas"][cod] = {"nome": nome, "telefone": tel, "cidade": cidade, "email": cod.lower() + "@exemplo.invalid"}
        privado.gravar_pessoas(dados, pasta)
        painel_senha.gravar_chave(pasta, painel_senha.nova_chave(SENHA, iteracoes=1000))
    caminho = os.path.join(pasta, "saidas", "plano-do-dia-2026-12-03.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(plano, f, ensure_ascii=False)
    return pasta, caminho


def rodar(plano=None, modo="simples", manter=False) -> Resultado:
    """Gera a tela com o script e o modelo sob teste, numa pasta nova. No modo protegido, decifra com a senha de teste."""
    plano = plano_bom(modo) if plano is None else plano
    r = Resultado()
    r.plano = plano
    r.pasta, caminho = preparar_pasta(modo, plano)
    antes = _arvore(r.pasta)
    saida = os.path.join(r.pasta, "saidas", "meu-dia.html")
    tela, erro = io.StringIO(), io.StringIO()
    try:
        modulo = _carregar_script(ALVO_SCRIPT)
        modulo.MODELO = ALVO_MODELO
        with contextlib.redirect_stdout(tela), contextlib.redirect_stderr(erro):
            modulo.principal(["--plano", caminho, "--saida", saida, "--modo", modo, "--projeto", r.pasta,
                              "--config", os.path.join(r.pasta, "sem-config.json")])
        r.codigo = 0
    except SystemExit as e:
        r.codigo = e.code
    except BaseException:
        r.codigo = "o programa quebrou"
        erro.write(traceback.format_exc())
    r.tela, r.erro = tela.getvalue(), erro.getvalue()
    r.criados = _arvore(r.pasta) - antes
    if os.path.isfile(saida):
        with open(saida, encoding="utf-8") as f:
            r.arquivo = f.read()
        r.url = "file://" + saida
        if modo == "protegido":
            m = re.search(r'<script type="application/json" id="dados-cifrados">(.*?)</script>', r.arquivo, re.S)
            try:
                r.pagina = painel_senha.decifrar(json.loads(m.group(1)), SENHA) if m else ""
            except Exception:
                r.pagina = ""
        else:
            r.pagina = r.arquivo
    if not manter:
        shutil.rmtree(r.pasta, ignore_errors=True)
    return r


def plano_embutido(pagina: str):
    """O objeto de dados que está na página, lido de volta. None se não estiver entre as duas marcas."""
    m = re.search(r"/\*PLANO\*/(.*?)/\*FIM-PLANO\*/", pagina, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def fora_do_plano(pagina: str) -> str:
    """A página sem o objeto de dados: é o código da tela, que não pode depender do dado."""
    return re.sub(r"/\*PLANO\*/.*?/\*FIM-PLANO\*/", "/*PLANO*//*FIM-PLANO*/", pagina, count=1, flags=re.S)


def numeros(obj, caminho=()):
    """Todo número e todo texto com algarismo do objeto, com o caminho de cada um."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from numeros(v, caminho + (k,))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from numeros(v, caminho + (i,))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield caminho, obj
    elif isinstance(obj, str) and re.search(r"\d", obj):
        yield caminho, obj


def folhas(valor):
    """Todos os textos guardados, abrindo o JSON que estiver dentro de JSON (o histórico do desfazer guarda estados inteiros)."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield from folhas(k)
            yield from folhas(v)
    elif isinstance(valor, list):
        for v in valor:
            yield from folhas(v)
    elif isinstance(valor, str):
        try:
            dentro = json.loads(valor)
        except ValueError:
            dentro = None
        if isinstance(dentro, (dict, list, str)) and dentro != valor:
            yield from folhas(dentro)
        else:
            yield valor


def _sem_comentarios(js: str) -> str:
    return re.sub(r"/\*.*?\*/", " ", js, flags=re.S)


def _css_da_tela(estilos) -> str:
    """O estilo de tela: sem os blocos @media print (a folha impressa é outra coisa)."""
    css = re.sub(r"/\*.*?\*/", "", "\n".join(estilos), flags=re.S)
    saida, i = [], 0
    for m in re.finditer(r"@media\s+print\s*\{", css):
        saida.append(css[i:m.start()])
        prof, j = 1, m.end()
        while j < len(css) and prof:
            prof += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        i = j
    saida.append(css[i:])
    return "".join(saida)


ESCONDE = {"display": r"none", "visibility": r"hidden|collapse", "opacity": r"0(\.0*)?(?!\.?\d)", "font-size": r"0(?![.\d])",
           "height": r"0(?![.\d])", "width": r"0(?![.\d])", "max-height": r"0(?![.\d])", "clip": r".", "clip-path": r".",
           "text-indent": r"-", "left": r"-", "top": r"-", "transform": r"scale\(0", "content-visibility": r"hidden",
           "color": r"transparent"}


def escondidos(estilos, *nomes) -> list:
    """Regras de estilo de tela que escondem a classe ou o id com um destes nomes, ou a página inteira."""
    alvo = re.compile(r"(?<![\w-])[#.](?:" + "|".join(map(re.escape, nomes)) + r")(?![\w-])")
    geral = re.compile(r"^(?:\*|html|body|main|header|div|span|button|section)$")
    achados = []
    for seletores, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", _css_da_tela(estilos)):
        declaracoes = [d.split(":", 1) for d in corpo.lower().split(";") if ":" in d]
        for seletor in seletores.lower().split(","):
            seletor = seletor.strip()
            if alvo.search(seletor) or geral.match(seletor):
                for prop, valor in declaracoes:
                    prop, valor = prop.strip(), valor.replace("!important", "").strip()
                    if prop in ESCONDE and re.match(ESCONDE[prop], valor):
                        achados.append(f"{seletor}: {prop}:{valor}")
    return achados


# ---------------------------------------------------------------------------
# 1. Regras sobre o arquivo gerado (sem navegador)
# ---------------------------------------------------------------------------

class RegrasDaTela(unittest.TestCase):
    MODO = "simples"

    @classmethod
    def setUpClass(cls):
        cls.r = rodar(modo=cls.MODO)
        cls.leitor = Leitor(cls.r.pagina)

    def exigir_pagina(self, r=None):
        r = r or self.r
        self.assertEqual(r.codigo, 0, "a tela não foi gerada: " + r.erro[-400:])
        self.assertNotIn("Traceback", r.erro + r.tela)
        self.assertTrue(r.pagina.startswith("<!DOCTYPE html>"), "a tela não saiu (ou não abriu com a senha)")
        self.assertEqual(r.pagina.lower().count("<html"), 1)

    def test_um_arquivo_so_e_nenhuma_copia_em_texto_claro(self):
        """A tela gera um arquivo só, saidas/meu-dia.html; no modo protegido, sem nenhum dado de cliente em texto claro no disco"""
        self.exigir_pagina()
        self.assertEqual(self.r.criados, {"saidas/meu-dia.html"})
        if self.MODO == "protegido":
            r = rodar(modo="protegido", manter=True)
            try:
                for raiz, _, nomes in os.walk(r.pasta):
                    if os.path.join(r.pasta, "privado") in raiz:
                        continue
                    for n in nomes:
                        with open(os.path.join(raiz, n), encoding="utf-8", errors="replace") as f:
                            conteudo = f.read()
                        achados = [c for c in canarios() if c in conteudo]
                        self.assertEqual(achados, [], f"dado de cliente em texto claro em {n}")
                self.assertNotIn("<x-", r.arquivo)
                self.assertIn("dados-cifrados", r.arquivo, "no modo protegido o arquivo sai cifrado")
                for c in canarios():
                    self.assertNotIn(c, r.tela + r.erro, "dado de cliente na saída do terminal")
            finally:
                shutil.rmtree(r.pasta, ignore_errors=True)

    def test_sem_recurso_externo(self):
        """A tela não busca nada fora dela: nem imagem, nem fonte, nem folha de estilo, nem endereço de internet"""
        self.exigir_pagina()
        self.assertNotIn("https://", self.r.pagina)
        self.assertEqual(self.r.pagina.replace(SVG, "").count("http://"), 0, "endereço de internet na tela")
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn(tag, TAGS_DE_FORA, f"marca não permitida: <{tag}>")
            for nome, valor in attrs.items():
                if nome in ("src", "href", "action", "data", "poster", "srcset", "formaction", "ping", "background", "xlink:href",
                            "manifest", "cite", "codebase", "longdesc"):
                    self.fail(f'<{tag} {nome}="{valor[:40]}"> aponta para fora da tela')
        for estilo in self.leitor.estilos + [a.get("style", "") for _, a in self.leitor.marcas]:
            baixo = estilo.lower()
            for proibido in ("@import", "url(", "image-set(", "expression("):
                self.assertNotIn(proibido, baixo)

    def test_politica_de_seguranca_sem_rede(self):
        """A tela traz a política de segurança que proíbe qualquer conexão (default-src 'none')"""
        self.exigir_pagina()
        metas = [a for t, a in self.leitor.marcas if t == "meta" and a.get("http-equiv", "").lower() == "content-security-policy"]
        self.assertEqual(len(metas), 1, "falta a política de segurança de conteúdo")
        politica = metas[0].get("content", "")
        self.assertIn("default-src 'none'", politica)
        for proibido in ("connect-src", "http", "*", "frame-src", "worker-src", "'unsafe-eval'"):
            self.assertNotIn(proibido, politica.replace("default-src 'none'", ""), proibido)
        for t, a in self.leitor.marcas:
            if t == "meta" and "http-equiv" in a:
                self.assertEqual(a["http-equiv"].lower(), "content-security-policy", "a tela não pode se recarregar nem redirecionar")

    def test_sem_formulario_nem_campo(self):
        """A tela não tem formulário, campo para digitar nem texto editável: só botões que mudam a própria tela"""
        self.exigir_pagina()
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn(tag, TAGS_DE_CAMPO[:9], f"marca não permitida: <{tag}>")
            self.assertNotIn("contenteditable", attrs)
            self.assertNotIn("download", attrs)
            for nome in attrs:
                self.assertFalse(nome.startswith("on"), f"ação escondida em atributo: {nome}")
                self.assertFalse(nome.startswith("form"), f"atributo de formulário: {nome}")
        for script in self.leitor.scripts:
            js = _sem_comentarios(script)
            for tag in TAGS_DE_CAMPO:
                self.assertIsNone(re.search(r"(?:\bel|createElement(?:NS)?)\(\s*(?:[^,()]*,\s*)?[\"']" + tag + r"[\"']", js, re.I),
                                  f"o JavaScript cria <{tag}>")
            self.assertNotIn('type: "submit"', js)
            self.assertNotIn("type='submit'", js)

    def test_sem_link_de_envio(self):
        """A tela não tem link de envio: nem WhatsApp, nem e-mail, nem telefone, nem SMS"""
        self.exigir_pagina()
        codigo = fora_do_plano(self.r.pagina).lower()
        for esquema in ("wa.me", "whatsapp", "mailto:", "tel:", "sms:", "intent:", "javascript:"):
            self.assertNotIn(esquema, codigo, f'"{esquema}" na tela')
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn("href", attrs, f"<{tag}> com link")

    def test_javascript_sem_rede_e_armazenamento_so_do_dia(self):
        """O JavaScript não chama a rede e só guarda no navegador o estado do dia, com o prefixo vendas-em-dia:meu-dia:"""
        self.exigir_pagina()
        scripts = [a for t, a in self.leitor.marcas if t == "script"]
        self.assertEqual(scripts, [{}], "a tela tem um script só, sem atributo (src, type ou outro)")
        js = _sem_comentarios(self.leitor.scripts[0])
        codigo = re.sub(r"\s+", " ", fora_do_plano(js).replace(SVG, "")).lower()
        for proibido in JS_PROIBIDO:
            self.assertNotIn(proibido, codigo, f'JavaScript com "{proibido.strip()}"')
        # o localStorage aparece uma vez só, no ponto que abre o armazenamento
        self.assertEqual(codigo.count("localstorage"), 1, "o localStorage só pode ser aberto em um lugar")
        self.assertEqual(codigo.count("window.localstorage"), 1)
        # toda chave usada começa com o prefixo
        literais = re.findall(r'"((?:[^"\\]|\\.)*)"', fora_do_plano(js))
        for lit in literais:
            if "vendas-em-dia" in lit:
                self.assertTrue(lit.startswith(PREFIXO), f'chave fora do prefixo: "{lit}"')
        chaves = dict(re.findall(r"\bvar\s+(CHAVE|PREF_CHAVE)\s*=\s*\"([^\"]*)\"", js))
        self.assertTrue(chaves.get("CHAVE", "").startswith(PREFIXO), "a chave do dia precisa começar com o prefixo")
        self.assertTrue(chaves.get("PREF_CHAVE", "").startswith(PREFIXO), "a chave das preferências precisa começar com o prefixo")
        permitidas = {"t", "CHAVE", 'CHAVE + ":desfazer"', "PREF_CHAVE"}
        usos = re.findall(r"\.(setItem|getItem|removeItem)\(\s*([^,)]+?)\s*[,)]", js)
        self.assertTrue(usos, "a tela guarda o estado do dia")
        for metodo, chave in usos:
            self.assertIn(chave, permitidas, f"{metodo} com chave não permitida: {chave}")
        t = re.search(r"\bvar\s+a\s*=\s*window\.localStorage;\s*var\s+t\s*=\s*\"([^\"]*)\"", js)
        self.assertTrue(t and t.group(1).startswith(PREFIXO), "a chave de teste do armazenamento precisa do prefixo")

    def test_dado_entra_so_no_objeto_do_plano(self):
        """Nenhum dado entra no código da tela nem no estilo: só no objeto do plano, que é lido como dado"""
        self.exigir_pagina()
        plano = trocar_textos(plano_bom(self.MODO), lambda v, chave: v + " ZZDADOZZ" if chave not in ("inicio", "fim", "ate", "data",
                                                                                                         "gerado_em", "hora") else v)
        r = rodar(plano, modo=self.MODO)
        self.exigir_pagina(r)
        self.assertEqual(fora_do_plano(r.pagina), fora_do_plano(self.r.pagina), "o código da tela mudou com o dado")
        self.assertNotIn("ZZDADOZZ", fora_do_plano(r.pagina))
        self.assertIsNotNone(plano_embutido(r.pagina), "o objeto do plano não está entre as marcas")

    def test_escape_em_todos_os_campos(self):
        """Todo texto do plano fica dentro do objeto de dados: nunca fecha o script, nunca abre comentário nem marca"""
        self.exigir_pagina()
        limpa = self.leitor
        plano = trocar_textos(plano_bom(self.MODO), lambda v, chave: v + " " + INJECAO if chave not in (
            "inicio", "fim", "ate", "data", "gerado_em", "hora", "id", "modo", "tipo", "categoria", "prioridade", "estado") else v)
        plano = acrescentar_chave(plano, "k " + INJECAO, "x")
        for p in (plano, dict(plano, empresa=INJECAO, vendedor=INJECAO)):
            r = rodar(p, modo=self.MODO)
            self.exigir_pagina(r)
            leitor = Leitor(r.pagina)
            self.assertNotIn("x-inj", leitor.nomes(), "um texto do plano virou marca na tela")
            self.assertEqual(leitor.nomes().count("script"), limpa.nomes().count("script"))
            self.assertEqual(leitor.nomes().count("style"), limpa.nomes().count("style"))
            self.assertEqual(leitor.comentarios, limpa.comentarios)
            dentro = re.search(r"/\*PLANO\*/(.*?)/\*FIM-PLANO\*/", r.pagina, re.S)
            self.assertIsNotNone(dentro, "o texto do plano fechou o objeto de dados antes da hora")
            self.assertNotIn("x-inj", fora_do_plano(r.pagina), "texto do plano fora do objeto de dados")
            for cru in ("<", ">", " ", " "):
                self.assertNotIn(cru, dentro.group(1), f"caractere {cru!r} sem escape no objeto do plano")
            self.assertEqual(json.dumps(plano_embutido(r.pagina)["blocos"][0]["itens"][0]["motivo"]),
                             json.dumps(p["blocos"][0]["itens"][0]["motivo"]), "o texto precisa chegar à tela igual, como texto")

    def test_nenhum_cpf_ou_cnpj(self):
        """Nenhum CPF ou CNPJ entra na tela, venha de onde vier no plano"""
        def com_documento(v, chave):
            if chave in ("inicio", "fim", "ate", "data", "gerado_em", "hora", "id", "modo", "tipo", "categoria", "prioridade", "estado"):
                return v
            extra = f" doc {CPF_FALSO} e {CNPJ_FALSO} e {CNPJ_SEM_PONTO}"
            return v + extra + ("" if chave == "telefone" else f" e {CPF_SEM_PONTO}")
        plano = trocar_textos(plano_bom(self.MODO), com_documento)
        for chave, valor in (("numeroDocumento", CNPJ_FALSO), ("cpf", CPF_SEM_PONTO), ("CNPJ", CNPJ_SEM_PONTO), ("documento", CPF_FALSO)):
            plano = acrescentar_chave(plano, chave, valor)
        r = rodar(plano, modo=self.MODO)
        self.exigir_pagina(r)
        for doc in (CPF_FALSO, CNPJ_FALSO, CPF_SEM_PONTO, CNPJ_SEM_PONTO, "numeroDocumento"):
            self.assertNotIn(doc, r.pagina, "documento na tela")
            self.assertNotIn(doc, r.arquivo)

    def test_faixa_de_prototipo(self):
        """A faixa que diz que o sistema é um protótipo está na tela e nenhum estilo de tela a esconde"""
        self.exigir_pagina()
        self.assertTrue(any(FAIXA in s for s in self.leitor.scripts), "a frase da faixa sumiu da tela")
        self.assertIn(("div", {"class": "faixa", "id": "faixa"}), self.leitor.marcas, "o lugar da faixa sumiu do topo")
        self.assertEqual(escondidos(self.leitor.estilos, "faixa"), [])

    def test_hora_do_plano(self):
        """A tela leva o dia e a hora em que o plano foi gerado, como vieram"""
        self.exigir_pagina()
        embutido = plano_embutido(self.r.pagina)
        self.assertIsNotNone(embutido)
        self.assertEqual((embutido["data"], embutido["gerado_em"]), (self.r.plano["data"], self.r.plano["gerado_em"]))
        self.assertTrue(any("gerado_em" in s for s in self.leitor.scripts), "a tela não usa a hora do plano")

    def test_avisos_entram_todos_e_nao_sao_escondidos(self):
        """Os avisos do plano entram todos na tela, e nenhum estilo de tela esconde a linha de avisos"""
        self.exigir_pagina()
        self.assertEqual(plano_embutido(self.r.pagina).get("avisos"), self.r.plano["avisos"])
        self.assertEqual(escondidos(self.leitor.estilos, "avisos-linha", "avisos"), [])

    def test_numeros_iguais_aos_do_plano(self):
        """Todo número do plano chega à tela exatamente como veio: a tela não muda número de negócio"""
        self.exigir_pagina()
        embutido = plano_embutido(self.r.pagina)
        self.assertIsNotNone(embutido)
        if self.MODO == "simples":
            self.assertEqual(embutido, self.r.plano)
        recebidos = dict(numeros(self.r.plano))
        na_tela = dict(numeros(embutido))
        for caminho, valor in recebidos.items():
            if caminho[-1] in ("titulo", "telefone", "texto"):
                continue   # no modo protegido o nome entra no título e na mensagem
            self.assertEqual(na_tela.get(caminho), valor, f"número diferente em {'/'.join(map(str, caminho))}")


class RegrasDaTelaNoModoProtegido(RegrasDaTela):
    """As mesmas regras, sobre a tela do modo protegido depois de decifrada com a senha."""
    MODO = "protegido"


# ---------------------------------------------------------------------------
# 2. Regras no navegador (Chromium sem interface, por file://)
# ---------------------------------------------------------------------------

def _chromium():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


TEM_CHROMIUM = _chromium()

LER_ARMAZENAMENTO = """() => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); o[k] = localStorage.getItem(k); }
  return {local: o, sessao: sessionStorage.length, cookie: document.cookie}; }"""


def esperar(pg, expressao, tempo=30):
    """Espera a expressão ficar verdadeira. A página proíbe eval (política de segurança), então a espera é por consulta."""
    fim = time.time() + tempo
    while time.time() < fim:
        try:
            if pg.evaluate(expressao):
                return
        except Exception:
            pass
        time.sleep(0.1)
    raise AssertionError("a tela não chegou ao estado esperado: " + expressao)


def abrir(pg, r, modo):
    pg.goto(r.url)
    if modo == "protegido":
        pg.fill("#senha", "senha errada de propósito")
        pg.click("button[type=submit]")
        esperar(pg, "(document.getElementById('retorno') || {}).textContent === 'Senha errada. O painel não abriu.'")
        if pg.evaluate("!!window.__meuDia") or "Zebulom" in pg.content():
            raise AssertionError("a senha errada abriu a tela")
        pg.fill("#senha", SENHA)
        pg.click("button[type=submit]")
    esperar(pg, "!!window.__meuDia")
    if pg.locator("#dica").is_visible():
        pg.click('[data-k="dica-pular"]')


@unittest.skipUnless(TEM_CHROMIUM, "playwright com Chromium não está instalado: as regras no navegador não rodaram")
class RegrasNoNavegador(unittest.TestCase):
    MODO = "simples"

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.r = rodar(modo=cls.MODO, manter=True)
        cls.inj = rodar(trocar_textos(plano_bom(cls.MODO), lambda v, chave: v + " " + INJECAO if chave in ("titulo", "motivo", "detalhe",
                        "historico", "combinado", "texto", "nome", "valor", "comparacao", "definicao", "local") else v),
                        modo=cls.MODO, manter=True)
        cls.v = {}
        with sync_playwright() as p:
            nav = p.chromium.launch()
            try:
                cls._roteiro(nav)
            finally:
                nav.close()

    @classmethod
    def tearDownClass(cls):
        for r in (cls.r, cls.inj):
            shutil.rmtree(r.pasta, ignore_errors=True)

    @classmethod
    def _roteiro(cls, nav):
        v = cls.v
        ctx = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        pg = ctx.new_page()
        v["erros"], v["pedidos"] = [], []
        pg.on("console", lambda m: v["erros"].append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: v["erros"].append(str(e)))
        pg.on("request", lambda q: v["pedidos"].append(q.url))
        try:
            abrir(pg, cls.r, cls.MODO)
        except Exception as e:   # a tela não abriu: as regras reprovam com o motivo
            v["nao_abriu"] = str(e)[:300]
            return
        v["texto"] = pg.inner_text("body")
        v["faixa"] = pg.inner_text("#faixa") if pg.locator("#faixa").count() else ""
        v["faixa_visivel"] = pg.locator("#faixa").count() == 1 and pg.locator("#faixa").is_visible() and \
            pg.evaluate("(()=>{const r=document.getElementById('faixa').getBoundingClientRect();return r.height>8&&r.top<120})()")
        v["estado"] = pg.evaluate("JSON.parse(JSON.stringify(window.__meuDia))")
        v["avisos_linha"] = pg.locator(".avisos-linha").count() == 1 and pg.locator(".avisos-linha").is_visible()
        v["avisos_q"] = pg.inner_text(".avisos-linha .q") if pg.locator(".avisos-linha .q").count() else ""
        if v["avisos_linha"]:
            pg.click(".avisos-linha")
            pg.wait_for_selector("dialog[open]")
            v["avisos_folha"] = pg.inner_text("dialog")
            pg.keyboard.press("Escape")
        v["campos"] = pg.evaluate("document.querySelectorAll('form,input,textarea,select,[contenteditable],a[href],iframe,img,link,object,embed').length")
        v["botoes_sem_tipo"] = pg.evaluate("[...document.querySelectorAll('button')].filter(b=>b.type!=='button').length")
        # números do mês, como a tela mostra
        pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
        v["numeros_tela"] = pg.locator(".numeros .v").all_inner_texts()
        # mexer no dia: resultado, depois (vira bloco próprio), mensagem, desfazer, recarregar
        pg.click('[data-k="ag-feito"]')
        pg.click('[data-k="ag-depois"]')
        pg.wait_for_selector("dialog[open]")
        pg.click('dialog [data-k="dp-30"]')
        if pg.locator('[data-k="ag-sem"]').count():
            pg.click('[data-k="ag-sem"]')
        pg.click('[data-k="b-fechar"]')
        pg.wait_for_selector("dialog[open]")
        v["resumo"] = pg.inner_text("dialog pre")
        pg.keyboard.press("Escape")
        v["armazenamento"] = pg.evaluate(LER_ARMAZENAMENTO)
        v["bancos"] = pg.evaluate("indexedDB.databases ? indexedDB.databases().then(d=>d.length) : 0")
        v["erros_depois"] = list(v["erros"])
        v["pedidos_depois"] = list(v["pedidos"])
        ctx.close()
        # dado com marcas e aspas: entra como texto
        ctx = nav.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        try:
            abrir(pg, cls.inj, cls.MODO)
            v["inj_marcas"] = pg.evaluate("document.querySelectorAll('x-inj').length")
            v["inj_texto"] = pg.inner_text("body")
            v["inj_erros"] = erros
        except Exception as e:
            v["inj_nao_abriu"] = str(e)[:300]
        ctx.close()

    def exigir_aberta(self):
        self.assertNotIn("nao_abriu", self.v, "a tela não abriu no navegador: " + self.v.get("nao_abriu", ""))

    def test_abre_sem_erro_e_sem_rede(self):
        """A tela abre no navegador sem erro e sem nenhuma requisição além do próprio arquivo"""
        self.exigir_aberta()
        self.assertEqual(self.v["erros_depois"], [], "erro no console")
        self.assertEqual(set(self.v["pedidos_depois"]), {self.r.url}, "requisição de rede")

    def test_faixa_e_hora_do_plano_visiveis(self):
        """A faixa de protótipo e a hora do plano aparecem no topo da tela"""
        self.exigir_aberta()
        self.assertTrue(self.v["faixa_visivel"], "faixa escondida")
        self.assertIn(FAIXA, self.v["faixa"])
        self.assertIn("Plano", self.v["faixa"])
        self.assertIn(self.r.plano["gerado_em"], self.v["faixa"], "a hora do plano não aparece na faixa")
        self.assertIn("3 dez", self.v["texto"], "o dia do plano não aparece")

    def test_avisos_visiveis(self):
        """Os avisos aparecem: a linha de avisos está visível, com o número certo, e abre com o texto inteiro de cada um"""
        self.exigir_aberta()
        self.assertTrue(self.v["avisos_linha"], "a linha de avisos não aparece")
        self.assertEqual(self.v["avisos_q"], str(len(self.r.plano["avisos"])))
        for a in self.r.plano["avisos"]:
            self.assertIn(a["titulo"], self.v["avisos_folha"])
            self.assertIn(a["detalhe"], self.v["avisos_folha"])

    def test_numeros_na_tela_iguais_ao_plano(self):
        """Os números do mês e as ações do dia na tela são os do plano: nada é recalculado"""
        self.exigir_aberta()
        self.assertEqual(self.v["numeros_tela"], [n["valor"] for n in self.r.plano["numeros_do_mes"]["numeros"]])
        total = sum(len(b.get("itens") or [b]) for b in self.r.plano["blocos"])
        self.assertEqual(self.v["estado"]["contas"]["total"], total)
        nums = sorted(int(x) for x in re.findall(r"\d+", " ".join(l.split(":", 1)[1] for l in self.v["resumo"].splitlines()[1:])))
        self.assertEqual(nums, list(range(1, total + 1)), "o resumo do dia não traz os números de ação do plano")

    def test_nenhum_encaixe_sobre_fixo(self):
        """Na abertura, nenhuma sugestão cruza compromisso fixo, almoço ou outra sugestão, e os horários são os do plano"""
        self.exigir_aberta()
        self.assertEqual(self.v["estado"]["erros"], [])
        linhas = {l["id"]: l for l in self.v["estado"]["linhas"] if l["tipo"] == "bloco"}
        for b in self.r.plano["blocos"]:
            ini = int(b["inicio"][:2]) * 60 + int(b["inicio"][3:])
            self.assertEqual(linhas[b["id"]]["ini"], ini, f"{b['id']} saiu do horário do plano")

    def test_sem_campo_nem_link_na_tela(self):
        """Depois de montada, a tela não tem formulário, campo, link nem imagem, e todo botão é só botão"""
        self.exigir_aberta()
        self.assertEqual(self.v["campos"], 0)
        self.assertEqual(self.v["botoes_sem_tipo"], 0)

    def test_armazenamento_so_com_prefixo_e_sem_dado_de_cliente(self):
        """O navegador guarda só o estado do dia, com o prefixo vendas-em-dia:meu-dia:, e nenhum dado de cliente em texto"""
        self.exigir_aberta()
        arm = self.v["armazenamento"]
        self.assertTrue(arm["local"], "a tela não guardou o estado do dia")
        for chave in arm["local"]:
            self.assertTrue(chave.startswith(PREFIXO), f"chave fora do prefixo: {chave}")
        self.assertEqual(arm["sessao"], 0)
        self.assertEqual(arm["cookie"], "")
        self.assertEqual(self.v["bancos"], 0)
        textos = list(folhas(arm["local"]))
        ids = {it["id"] for b in self.r.plano["blocos"] for it in (b.get("itens") or [])}
        for c in canarios():
            achados = [t for t in textos if c in t]
            self.assertEqual(achados, [], "dado de cliente guardado no navegador")
        for b in self.r.plano["blocos"]:
            for it in (b.get("itens") or []):
                achados = [t for t in textos if it["titulo"] in t and t not in ids]
                self.assertEqual(achados, [], "título de cliente guardado no navegador")

    def test_dado_entra_como_texto(self):
        """Texto com marcas e aspas aparece como texto na tela: nunca vira marca, atributo nem comando"""
        self.assertNotIn("inj_nao_abriu", self.v, self.v.get("inj_nao_abriu", ""))
        self.assertEqual(self.v["inj_marcas"], 0)
        self.assertIn("<x-inj", self.v["inj_texto"])
        self.assertEqual(self.v["inj_erros"], [])


class RegrasNoNavegadorNoModoProtegido(RegrasNoNavegador):
    """As mesmas regras no navegador, com a tela protegida aberta pela senha (senha errada não abre)."""
    MODO = "protegido"


if __name__ == "__main__":
    unittest.main()
