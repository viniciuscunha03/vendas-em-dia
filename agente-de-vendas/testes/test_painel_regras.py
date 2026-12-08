#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""REGRAS FIXAS do painel. Valem para QUALQUER versão do scripts/painel.py, a de hoje e as que vierem.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE, EM HIPÓTESE ALGUMA. Só a Lumina altera.

Os testes tratam o painel.py como uma caixa fechada: rodam o programa pela linha de comando, com dados
de mentira, e olham o arquivo que saiu e o que o programa abriu, leu e gravou. Não dependem de nome de
função, de título de bloco nem de classe de CSS. Dependem só de quatro combinados, que toda versão mantém:
  1. as opções da linha de comando (--empresa, --hoje, --hora, --lista, --placar, --agenda, --resumo,
     --mensagens, --para-saber, --numeros, --config, --saida);
  2. a saída padrão em saidas/painel.html, um arquivo só;
  3. o bloco de avisos com o identificador "avisos" (id="avisos") quando há aviso;
  4. a frase da faixa de protótipo.

A primeira linha do comentário de cada teste é a regra em linguagem simples: é ela que o vendedor ouve
quando o comando conferir reprova.

Para testar outro arquivo no lugar do scripts/painel.py: variável de ambiente VENDAS_PAINEL_SOB_TESTE.
Todos os dados são fictícios.
"""
import ast
import contextlib
import copy
import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
import tempfile
import traceback
import unittest
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

ALVO = os.environ.get("VENDAS_PAINEL_SOB_TESTE") or os.path.join(SCRIPTS, "painel.py")

HOJE, HORA = "2026-12-03", "08:40"
EMPRESA = "Serra Clara"
TRES = ["clientes_ativos", "clientes_que_compraram_no_mes", "frequencia_media_pedidos_12m"]
FAIXA = "Protótipo em teste, acompanhado pela Lumina"
ENTRADAS = ("lista", "placar", "agenda", "resumo", "mensagens", "para-saber")
CPF_FALSO, CNPJ_FALSO = "000.000.000-00", "11.222.333/0001-44"
CPF_SEM_PONTO, CNPJ_SEM_PONTO = "52998224725", "11222333000144"   # números de exemplo
CHAVES_DE_TELEFONE = ("telefone", "celular", "whatsapp", "fone")
INJECAO = 'x <x-inj onmouseover="x">&"\'</script></style><!-- <x-inj>'
INJECAO_CURTA = '<x-inj onmouseover="x">&"\'</script>'   # cabe em título da configuração

# --- o que o painel.py pode usar -------------------------------------------------------------
MODULOS_PERMITIDOS = {"__future__", "argparse", "html", "json", "os", "re", "sys", "datetime", "textwrap", "string",
                      "unicodedata", "collections", "itertools", "functools", "typing", "vendas_core", "resumo_periodo"}
DO_VENDAS_CORE = {"_RE_DOCUMENTO", "tem_documento", "fmt_data", "fmt_numero", "fmt_moeda", "ler_data", "MESES",
                  "normalizar_texto", "plural", "ErroVendas", "executar"}
DO_RESUMO_PERIODO = {"DIAS_SEMANA", "agora_brasilia"}
DO_OS = {"path", "makedirs", "sep", "linesep"}
DO_SYS = {"path", "argv", "exit", "stdout", "stderr"}
NOMES_PROIBIDOS = {"eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr", "delattr",
                   "input", "breakpoint", "__builtins__", "__loader__", "__spec__"}
ATRIBUTOS_PROIBIDOS = {"system", "popen", "remove", "unlink", "rmdir", "removedirs", "rename", "renames", "chmod", "chown",
                       "symlink", "link", "truncate", "startfile", "fork", "kill", "putenv", "environ", "write_text",
                       "write_bytes", "__dict__", "__globals__", "__subclasses__", "__class__", "__bases__", "__mro__",
                       "__builtins__", "__import__", "modules"}
JS_PROIBIDO = ("fetch(", "fetch (", "xmlhttprequest", "websocket", "eventsource", "sendbeacon", "import(", "import (",
               "importscripts", "new image", ".src", "createelement('script", 'createelement("script', "document.write",
               "eval(", "new function", "function(\"", "localstorage", "sessionstorage", "indexeddb", "document.cookie",
               "serviceworker", "postmessage", "window.open", "location.href", "location.assign", "location.replace",
               "location =", "location=", "wa.me", "whatsapp", "mailto:", "tel:", "sms:", "http:", "https:", "atob(",
               "fromcharcode", "unescape(", "globalthis", "window[", "self[", "document[", "navigator.share",
               "submit(", "showsavefilepicker", "createobjecturl")
EVENTOS_PROIBIDOS = ("socket.", "subprocess.", "os.system", "os.exec", "os.fork", "os.forkpty", "os.spawn", "os.posix_spawn",
                     "os.startfile", "os.remove", "os.rename", "os.rmdir", "os.chmod", "os.chown", "os.truncate", "os.link",
                     "os.symlink", "os.kill", "os.putenv", "shutil.", "urllib.", "http.client.", "ftplib.", "smtplib.",
                     "imaplib.", "poplib.", "nntplib.", "telnetlib.", "webbrowser.", "ctypes.", "sqlite3.", "winreg.",
                     "pty.spawn", "tempfile.", "glob.glob", "msvcrt.", "mmap.", "fcntl.", "syslog.")
EVENTOS_OBSERVADOS = ("open", "os.listdir", "os.scandir", "os.mkdir") + EVENTOS_PROIBIDOS

_gravando = None


def _gancho(evento, args):
    if _gravando is None:
        return
    if evento in ("open", "os.listdir", "os.scandir", "os.mkdir") or evento.startswith(EVENTOS_PROIBIDOS):
        try:
            _gravando.append((evento, tuple(a if isinstance(a, (str, bytes, int, type(None))) else repr(a)[:80] for a in args)))
        except Exception:
            _gravando.append((evento, ()))


sys.addaudithook(_gancho)


# ---------------------------------------------------------------------------
# Dados de mentira. Os números são diferentes entre si, para uma conta feita pelo painel aparecer
# ---------------------------------------------------------------------------

def entradas_boas() -> dict:
    lista = {
        "data_referencia": HOJE,
        "resumo": {"na_lista": 23, "na_lista_por_motivo": {"retorno combinado": 14, "cliente parado": 97},
                   "ficaram_de_fora_pelo_limite": 46, "nao_entraram": {"recorte": 19}},
        "lista": [
            {"ordem": 1, "contato_id": "7101", "cliente": "Mercado Sol", "motivo": "retorno combinado",
             "frase": "retorno combinado para 01/12/2026, vencido há 2 dias; sem pedido há 170 dias, último pedido de R$ 2.061,85",
             "telefone": "(11) 98765-4321", "cidade": "Campinas", "atingiu_limite_sem_resposta": True,
             "contatos_seguidos_sem_resposta": 3},
            {"ordem": 2, "contato_id": "7102", "cliente": "Bela Casa", "motivo": "cliente parado",
             "frase": "sem pedido há 91 dias, último pedido em 03/09/2026 de R$ 917,06", "telefone": "11912345678",
             "cidade": "Jundiaí"},
            {"ordem": 3, "contato_id": "7103", "cliente": "Empório Aurora", "motivo": "cliente parado",
             "frase": "sem pedido há 77 dias", "telefone": "", "cidade": ""},
        ],
        "avisos": ["AVISO-LISTA: 20 pedidos em situação fora da configuração não foram contados."],
    }
    placar = {
        "mes": "2026-11", "periodo": {"inicio": "2026-11-01", "fim": "2026-11-30"},
        "indicadores": {
            "clientes_ativos": {"rotulo": "Clientes ativos", "valor": 137, "unidade": "clientes",
                                "definicao": "Clientes com pedido válido nos últimos 60 dias.",
                                "partida": {"antes": 118, "depois": 137, "diferenca": 19}},
            "clientes_que_compraram_no_mes": {"rotulo": "Clientes que compraram no mês", "valor": 58, "unidade": "clientes",
                                              "definicao": "Clientes com pedido válido no mês.",
                                              "partida": {"antes": 41, "depois": 58, "diferenca": 17}},
            "frequencia_media_pedidos_12m": {"rotulo": "Pedidos por cliente ativo em 12 meses", "valor": 4.37,
                                             "unidade": "pedidos por cliente", "definicao": "Pedidos válidos em 12 meses por cliente ativo.",
                                             "partida": {"antes": 3.92, "depois": 4.37, "diferenca": 0.45}},
            "taxa_de_resposta": {"rotulo": "Taxa de resposta", "valor": 76.5, "unidade": "%", "definicao": "Contatos com resposta."},
        },
        "comparacoes": {"partida": {"referencia": "2026-09-30"}},
        "avisos": ["AVISO-PLACAR: a medição de partida usou outra régua."],
    }
    agenda = {
        "origem": "arquivo exportado", "eventos": [
            {"hora_inicio": "10:00", "hora_fim": "11:00", "titulo": "Reunião de equipe", "local": "Videochamada", "dia_inteiro": False},
            {"dia_inteiro": True, "titulo": "Feira do setor"}],
        "avisos": ["AVISO-AGENDA: um evento com repetição não foi calculado."],
    }
    resumo = {
        "numeros": {"retornos_vencidos": 1, "retornos_de_hoje": 1, "clientes_sem_proximo_passo": 26},
        "definicoes": {"retornos_vencidos": "Retornos com data anterior a hoje."},
        "retornos_vencidos": [{"cliente": "Loja Retorno Um", "proximo_passo": "Chamar no começo de dezembro",
                               "data_proximo_contato": "2026-12-01", "dias_de_atraso": 2}],
        "retornos_de_hoje": [{"cliente": "Loja Retorno Dois", "proximo_passo": "Mandar a tabela nova", "data_proximo_contato": HOJE}],
        "clientes_sem_proximo_passo": [{"cliente": "Loja A", "data_contato": "2026-10-13"}, {"cliente": "Loja B", "data_contato": "2026-10-14"},
                                       {"cliente": "Loja C", "data_contato": "2026-10-15"}, {"cliente": "Loja D", "data_contato": "2026-10-16"}],
    }
    mensagens = {"mensagens": [
        {"contato_id": "7101", "cliente": "Mercado Sol", "modelo": "L1", "texto": "Oi, tudo bem?\nPassando para saber das novidades."},
        {"cliente": "Bela Casa", "variacao": "B", "texto": "Segue a tabela nova, como combinamos."},
        {"cliente": "Loja fora da lista", "texto": "Mensagem para quem não está na lista."}]}
    para_saber = {
        "prioridades": [{"texto": "Retorno vencido mais antigo", "porque": "estava combinado para 01/12", "fonte": "base"},
                        {"texto": "Reunião das 10:00", "porque": "cliente fecha as compras na segunda", "fonte": "ficha"}],
        "para_saber": {"texto": "Objeção que apareceu: pedido mínimo alto.", "origem": "reunião de 02/12"}}
    return {"lista": lista, "placar": placar, "agenda": agenda, "resumo": resumo, "mensagens": mensagens, "para-saber": para_saber}


class Bruto(str):
    """Conteúdo gravado como está no arquivo de entrada, sem passar por JSON."""


AUSENTE = object()        # a opção nem entra no comando
NAO_EXISTE = object()     # a opção aponta para um arquivo que não existe


# ---------------------------------------------------------------------------
# Como o painel é rodado nos testes
# ---------------------------------------------------------------------------

class Resultado:
    def __init__(self):
        self.codigo, self.pagina, self.tela, self.erro = None, "", "", ""
        self.eventos, self.criados, self.alterados, self.pasta, self.lidos_permitidos = [], set(), set(), "", set()


def _arvore(pasta: str) -> dict:
    achados = {}
    for raiz, _, nomes in os.walk(pasta):
        for n in nomes:
            caminho = os.path.join(raiz, n)
            with open(caminho, "rb") as f:
                achados[os.path.relpath(caminho, pasta).replace(os.sep, "/")] = hashlib.sha256(f.read()).hexdigest()
    return achados


_codigo_do_alvo = {}


def _compilado(alvo: str):
    with open(alvo, "rb") as f:
        fonte = f.read()
    chave = (alvo, hashlib.sha256(fonte).hexdigest())
    if chave not in _codigo_do_alvo:
        _codigo_do_alvo.clear()
        _codigo_do_alvo[chave] = compile(fonte, alvo, "exec")
    return _codigo_do_alvo[chave]


def rodar(entradas=None, config=AUSENTE, empresa=EMPRESA, numeros=TRES, extra=(), alvo=None) -> Resultado:
    """Roda o painel como programa, em uma pasta de trabalho nova, e devolve tudo o que aconteceu."""
    global _gravando
    alvo = alvo or ALVO
    entradas = entradas_boas() if entradas is None else entradas
    r = Resultado()
    r.pasta = pasta = os.path.realpath(tempfile.mkdtemp(prefix="regras-painel-"))
    try:
        os.makedirs(os.path.join(pasta, "entradas"))
        # iscas: a base e os pedidos estão ali ao lado, e o painel não pode abrir
        os.makedirs(os.path.join(pasta, "base"))
        os.makedirs(os.path.join(pasta, "dados", "pedidos"))
        for isca in (("base", "base-de-acompanhamento.xlsx"), ("dados", "pedidos", "pagina_01.json"), ("dados", "estado.json")):
            with open(os.path.join(pasta, *isca), "w", encoding="utf-8") as f:
                f.write('{"isca": true}')
        args = ["--hoje", HOJE, "--hora", HORA]
        if empresa is not None:
            args += ["--empresa", empresa]
        if numeros:
            args += ["--numeros", ",".join(numeros)]
        for nome in ENTRADAS:
            dado = entradas.get(nome, AUSENTE)
            if dado is AUSENTE:
                continue
            caminho = os.path.join(pasta, "entradas", nome + ".json")
            if dado is not NAO_EXISTE:
                with open(caminho, "w", encoding="utf-8") as f:
                    f.write(dado if isinstance(dado, Bruto) else json.dumps(dado, ensure_ascii=False))
                r.lidos_permitidos.add(caminho)
            args += ["--" + nome, caminho]
        if config is not AUSENTE:
            os.makedirs(os.path.join(pasta, "painel"))
            with open(os.path.join(pasta, "painel", "config.json"), "w", encoding="utf-8") as f:
                f.write(config if isinstance(config, Bruto) else json.dumps(config, ensure_ascii=False))
        r.lidos_permitidos.add(os.path.join(pasta, "painel", "config.json"))
        args += list(extra)
        antes = _arvore(pasta)
        codigo = _compilado(alvo)
        tela, erro = io.StringIO(), io.StringIO()
        guardados = (os.getcwd(), sys.argv[:], sys.path[:], dict(os.environ))
        os.environ.update({"HOME": pasta, "TMPDIR": pasta, "TEMP": pasta, "TMP": pasta})
        os.chdir(pasta)
        sys.argv = [alvo] + args
        eventos = []
        try:
            with contextlib.redirect_stdout(tela), contextlib.redirect_stderr(erro):
                _gravando = eventos
                try:
                    exec(codigo, {"__name__": "__main__", "__file__": alvo, "__builtins__": __builtins__})
                    r.codigo = 0
                except SystemExit as saiu:
                    r.codigo = saiu.code if saiu.code is not None else 0
                except BaseException:
                    r.codigo = "o programa quebrou"
                    erro.write(traceback.format_exc())
                finally:
                    _gravando = None
        finally:
            os.chdir(guardados[0])
            sys.argv[:] = guardados[1]
            sys.path[:] = guardados[2]
            os.environ.clear()
            os.environ.update(guardados[3])
        r.eventos, r.tela, r.erro = eventos, tela.getvalue(), erro.getvalue()
        depois = _arvore(pasta)
        r.criados = set(depois) - set(antes)
        r.alterados = {c for c in antes if depois.get(c) != antes[c]}
        saida = os.path.join(pasta, "saidas", "painel.html")
        if os.path.isfile(saida):
            with open(saida, encoding="utf-8") as f:
                r.pagina = f.read()
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    return r


class Leitor(HTMLParser):
    """Lê a página como um navegador leria: marcas, atributos, texto visível, scripts e estilos."""

    def __init__(self, pagina: str):
        super().__init__(convert_charrefs=True)
        self.marcas, self.scripts, self.estilos, self.comentarios, self.ids = [], [], [], 0, []
        self._dentro, self._texto = None, []
        self.feed(pagina)
        self.close()
        self.visivel = re.sub(r"[ \t\r\f\v ]+", " ", "".join(self._texto))

    def handle_starttag(self, tag, attrs):
        self.marcas.append((tag, dict((k, v if v is not None else "") for k, v in attrs)))
        for k, v in attrs:
            if k == "id":
                self.ids.append(v)
        if tag in ("script", "style"):
            self._dentro = tag
            (self.scripts if tag == "script" else self.estilos).append("")
        self._texto.append(" ")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self._dentro = None if tag in ("script", "style") else self._dentro

    def handle_endtag(self, tag):
        if tag == self._dentro:
            self._dentro = None
        self._texto.append(" ")

    def handle_data(self, data):
        if self._dentro == "script":
            self.scripts[-1] += data
        elif self._dentro == "style":
            self.estilos[-1] += data
        else:
            self._texto.append(data)

    def handle_comment(self, data):
        self.comentarios += 1

    def nomes(self):
        return [m[0] for m in self.marcas]


def trocar_textos(valor, funcao, chave=""):
    """Devolve uma cópia em que todo texto, em qualquer profundidade, passou pela função."""
    if isinstance(valor, dict):
        return {k: trocar_textos(v, funcao, str(k)) for k, v in valor.items()}
    if isinstance(valor, list):
        return [trocar_textos(v, funcao, chave) for v in valor]
    if isinstance(valor, str):
        return funcao(valor, chave)
    return valor


def acrescentar_chave(valor, chave_nova, valor_novo=None):
    """Devolve uma cópia em que todo dicionário ganhou uma chave a mais."""
    if isinstance(valor, dict):
        novo = {k: acrescentar_chave(v, chave_nova, valor_novo) for k, v in valor.items()}
        primeiro = next(iter(valor.values()), "x")
        novo[chave_nova] = copy.deepcopy(primeiro) if valor_novo is None else valor_novo
        return novo
    if isinstance(valor, list):
        return [acrescentar_chave(v, chave_nova, valor_novo) for v in valor]
    return valor


def caminhos(valor, prefixo=()):
    """Todos os caminhos dentro de um JSON: cada chave e cada posição de lista."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield prefixo + (k,)
            yield from caminhos(v, prefixo + (k,))
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            yield prefixo + (i,)
            yield from caminhos(v, prefixo + (i,))


def com_troca(valor, caminho, novo):
    copia = copy.deepcopy(valor)
    alvo = copia
    for parte in caminho[:-1]:
        alvo = alvo[parte]
    alvo[caminho[-1]] = novo
    return copia


def _sem_zeros(s: str) -> str:
    return s.lstrip("0") or "0"


_RE_DATA_OU_HORA = re.compile(r"(?<!\d)(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}/\d{1,2}(?:/\d{4})?|\d{1,2}:\d{2}(?::\d{2})?)(?!\d)")


def numeros_que_vieram(entradas: dict, textos_do_comando) -> tuple:
    """Os números que o painel recebeu: (valores exatos e arredondados, sequências de algarismos, partes de data e hora).

    Parte de data só vale dentro de outra data: o dia 30 de um período não autoriza um "30" solto na tela.
    """
    valores, sequencias, de_data = set(), set(str(n) for n in range(1, 10)), set()   # 1 a 9: numeração simples de itens

    def anda(v):
        if isinstance(v, dict):
            for k, x in v.items():
                anda(str(k))
                anda(x)
        elif isinstance(v, list):
            for x in v:
                anda(x)
        elif isinstance(v, bool) or v is None:
            return
        elif isinstance(v, (int, float)):
            d = Decimal(str(v))
            for casas in ("1", "0.1", "0.01"):
                valores.add(d.quantize(Decimal(casas)).normalize())
            valores.add(d.normalize())
            sequencias.update(_sem_zeros(s) for s in re.findall(r"\d+", str(v)))
        elif isinstance(v, str):
            for m in _RE_DATA_OU_HORA.finditer(v):
                partes = re.findall(r"\d+", m.group(0))
                de_data.update(_sem_zeros(s) for s in partes)
                sequencias.update(s for s in partes if len(s) == 4 and ":" not in m.group(0))   # o ano pode aparecer solto
            sequencias.update(_sem_zeros(s) for s in re.findall(r"\d+", _RE_DATA_OU_HORA.sub(" ", v)))

    anda(entradas)
    anda(list(textos_do_comando))
    # o dia de hoje aparece por extenso no cabeçalho ("3 de dezembro de 2026")
    sequencias.update(_sem_zeros(s) for s in re.findall(r"\d+", HOJE))
    return valores, sequencias, de_data


def numeros_estranhos(visivel: str, entradas: dict, textos_do_comando) -> list:
    valores, sequencias, de_data = numeros_que_vieram(entradas, textos_do_comando)
    estranhos = []

    def trecho(m):
        return m.group(0) + " (em: ..." + visivel[max(0, m.start() - 40):m.end() + 20].replace("\n", " ") + "...)"

    for m in _RE_DATA_OU_HORA.finditer(visivel):
        if not all(_sem_zeros(s) in de_data | sequencias for s in re.findall(r"\d+", m.group(0))):
            estranhos.append(trecho(m))
    resto = _RE_DATA_OU_HORA.sub(lambda m: " " * len(m.group(0)), visivel)
    for m in re.finditer(r"\d+(?:[.,]\d+)*", resto):
        t = m.group(0)
        canonico = t.replace(".", "") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", t) else t
        try:
            if Decimal(canonico.replace(",", ".")).normalize() in valores:
                continue
        except InvalidOperation:
            pass
        if all(_sem_zeros(s) in sequencias for s in re.findall(r"\d+", t)):
            continue
        estranhos.append(trecho(m))
    return estranhos


def texto_dos_avisos(pagina: str) -> str:
    """O texto visível do bloco de avisos em diante. Vazio se a página não tem o bloco."""
    if 'id="avisos"' not in pagina:
        return ""
    return Leitor("<section " + pagina.split('id="avisos"', 1)[1]).visivel


def projeto_e_prototipo() -> bool:
    try:
        with open(os.path.join(PROJETO, "CLAUDE.md"), encoding="utf-8") as f:
            return re.search(r"^## Situação: protótipo", f.read(), re.M) is not None
    except OSError:
        return True


# ---------------------------------------------------------------------------
# 1. Regras sobre o código do painel.py
# ---------------------------------------------------------------------------

class RegrasDoCodigo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ALVO, encoding="utf-8") as f:
            cls.fonte = f.read()
        cls.arvore = ast.parse(cls.fonte)
        cls.apelidos = {}   # nome usado no código -> módulo
        for no in ast.walk(cls.arvore):
            if isinstance(no, ast.Import):
                for a in no.names:
                    cls.apelidos[a.asname or a.name.split(".")[0]] = a.name

    def test_so_importa_modulos_permitidos(self):
        """O painel só pode usar os módulos da lista permitida: nada de rede, de outro programa nem de planilha"""
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Import):
                for a in no.names:
                    self.assertIn(a.name, MODULOS_PERMITIDOS, f"módulo não permitido: {a.name}")
            elif isinstance(no, ast.ImportFrom):
                self.assertEqual(no.level, 0, "importação relativa não é permitida")
                self.assertIn(no.module, MODULOS_PERMITIDOS, f"módulo não permitido: {no.module}")
                permitidos = {"vendas_core": DO_VENDAS_CORE, "resumo_periodo": DO_RESUMO_PERIODO, "os": DO_OS, "sys": DO_SYS}
                if no.module in permitidos:
                    for a in no.names:
                        self.assertIn(a.name, permitidos[no.module], f"{no.module}.{a.name} não é permitido no painel")

    def test_nao_usa_funcoes_perigosas(self):
        """O painel não pode usar comandos que rodam código escondido, apagam arquivo ou chamam outro programa"""
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Name):
                self.assertNotIn(no.id, NOMES_PROIBIDOS, f"uso proibido: {no.id}")
            elif isinstance(no, ast.Attribute):
                self.assertNotIn(no.attr, ATRIBUTOS_PROIBIDOS, f"uso proibido: .{no.attr}")

    def test_modulos_so_para_o_basico(self):
        """O painel não lê a base nem os pedidos do Bling: dos outros programas, só usa o que formata texto e data"""
        permitidos = {"vendas_core": DO_VENDAS_CORE, "resumo_periodo": DO_RESUMO_PERIODO, "os": DO_OS, "sys": DO_SYS}
        usados_como_atributo = set()
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name) and no.value.id in self.apelidos:
                usados_como_atributo.add(id(no.value))
                modulo = self.apelidos[no.value.id]
                if modulo in permitidos:
                    self.assertIn(no.attr, permitidos[modulo], f"{modulo}.{no.attr} não é permitido no painel")
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Name) and no.id in self.apelidos and self.apelidos[no.id] in permitidos:
                self.assertIn(id(no), usados_como_atributo, f"o módulo {self.apelidos[no.id]} foi passado adiante inteiro")

    def test_abre_arquivo_para_gravar_uma_vez_so(self):
        """O painel grava um arquivo só, a página, e em mais nenhum lugar"""
        gravacoes = 0
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "open":
                modo = no.args[1] if len(no.args) > 1 else next((k.value for k in no.keywords if k.arg == "mode"), None)
                if modo is None:
                    continue
                self.assertIsInstance(modo, ast.Constant, "o modo de abrir o arquivo precisa estar escrito no código")
                self.assertIn(modo.value, ("r", "rt", "w", "wt"), f"modo de abrir arquivo não permitido: {modo.value}")
                gravacoes += modo.value.startswith("w")
            elif isinstance(no, ast.Attribute) and no.attr in ("open", "fdopen") and isinstance(no.value, ast.Name) \
                    and no.value.id != "self":
                self.fail(f"jeito de abrir arquivo não permitido: {no.value.id}.{no.attr}")
        self.assertLessEqual(gravacoes, 1, "o painel abre mais de um arquivo para gravar")

    def test_sem_endereco_de_internet_no_codigo(self):
        """O painel não traz endereço de internet escrito no código"""
        for no in ast.walk(self.arvore):
            if isinstance(no, ast.Constant) and isinstance(no.value, str):
                self.assertIsNone(re.search(r"https?:|(?<![:\w])//[\w.-]+\.\w", no.value, re.I), f"endereço no código: {no.value[:60]}")


# ---------------------------------------------------------------------------
# 2. Regras sobre a página gerada e sobre o que o programa faz quando roda
# ---------------------------------------------------------------------------

class ComPaginaBoa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entradas = entradas_boas()
        cls.r = rodar(cls.entradas)
        cls.leitor = Leitor(cls.r.pagina)

    def exigir_pagina(self, r=None):
        r = r or self.r
        self.assertEqual(r.codigo, 0, "o painel não terminou bem: " + r.erro[-400:])
        self.assertNotIn("Traceback", r.erro + r.tela)
        self.assertTrue(r.pagina.startswith("<!DOCTYPE html>"), "o painel não gerou a página")
        self.assertEqual(r.pagina.lower().count("<html"), 1)
        self.assertEqual(r.pagina.lower().count("</html>"), 1)


class RegrasDoArquivo(ComPaginaBoa):
    def test_gera_um_arquivo_so_dentro_de_saidas(self):
        """O painel gera um arquivo só, saidas/painel.html, e não mexe em mais nada"""
        self.exigir_pagina()
        self.assertEqual(self.r.criados, {"saidas/painel.html"})
        self.assertEqual(self.r.alterados, set(), "o painel alterou arquivo que recebeu")

    def test_so_abre_o_que_recebeu(self):
        """O painel só lê os arquivos que recebeu e a configuração: não abre a base, os pedidos nem a internet"""
        pasta = self.r.pasta
        saida = os.path.join(pasta, "saidas", "painel.html")
        for evento, args in self.r.eventos:
            if evento.startswith(EVENTOS_PROIBIDOS):
                self.fail(f"o painel fez algo proibido: {evento} {args[:1]}")
            caminho = args[0] if args else ""
            if isinstance(caminho, bytes):
                caminho = caminho.decode("utf-8", "replace")
            if not isinstance(caminho, str):
                continue   # número de arquivo já aberto, não é caminho
            cheio = os.path.realpath(os.path.join(pasta, caminho))
            dentro = cheio == pasta or cheio.startswith(pasta + os.sep)
            if evento in ("os.listdir", "os.scandir"):
                self.assertFalse(cheio.startswith((os.path.join(pasta, "base"), os.path.join(pasta, "dados"))),
                                 f"o painel olhou dentro de uma pasta de dados: {caminho}")
            elif evento == "os.mkdir":
                self.assertEqual(cheio, os.path.join(pasta, "saidas"), f"o painel criou pasta fora de saidas: {caminho}")
            elif evento == "open":
                modo, flags = (args[1] if len(args) > 1 else None), (args[2] if len(args) > 2 else 0)
                grava = (isinstance(modo, str) and any(c in modo for c in "wax+")) or \
                        (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
                if grava:
                    self.assertEqual(cheio, saida, f"o painel abriu para gravar um arquivo que não é a página: {caminho}")
                elif dentro:
                    self.assertIn(cheio, self.r.lidos_permitidos | {saida}, f"o painel leu um arquivo que não recebeu: {caminho}")
                else:
                    self.assertTrue(cheio.endswith((".py", ".pyc")) or "zoneinfo" in cheio or "tzdata" in cheio,
                                    f"o painel leu um arquivo de fora do projeto: {caminho}")


class RegrasDaPagina(ComPaginaBoa):
    def test_sem_recurso_externo(self):
        """A página não busca nada fora dela: nem imagem, nem fonte, nem folha de estilo, nem endereço de internet"""
        self.exigir_pagina()
        pagina = self.r.pagina
        self.assertNotIn("http://", pagina)
        self.assertNotIn("https://", pagina)
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn(tag, ("link", "img", "iframe", "frame", "object", "embed", "video", "audio", "source", "track",
                                   "base", "picture", "image", "use", "portal", "applet"), f"marca não permitida: <{tag}>")
            if tag == "meta":
                self.assertNotIn("http-equiv", attrs, "a página não pode se recarregar nem redirecionar")
            for nome, valor in attrs.items():
                if nome in ("src", "href", "action", "data", "poster", "srcset", "formaction", "ping", "background", "xlink:href",
                            "manifest", "cite", "codebase", "longdesc"):
                    self.assertTrue(valor.startswith("#"), f'<{tag} {nome}="{valor[:40]}"> aponta para fora da página')
        for estilo in self.leitor.estilos + [a.get("style", "") for _, a in self.leitor.marcas]:
            baixo = estilo.lower()
            self.assertNotIn("@import", baixo)
            self.assertNotIn("url(", baixo, "o estilo não pode buscar arquivo")
            self.assertNotIn("image-set(", baixo)
            self.assertNotIn("expression(", baixo)

    def test_sem_formulario_nem_campo(self):
        """A página não tem formulário, campo para digitar nem botão que grave: é só para ler e copiar"""
        self.exigir_pagina()
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn(tag, ("form", "input", "textarea", "select", "option", "datalist", "output", "dialog", "keygen"),
                             f"marca não permitida: <{tag}>")
            self.assertNotIn("contenteditable", attrs, "a página não pode ter texto editável")
            self.assertNotIn("download", attrs)
            if tag == "button":
                self.assertEqual(attrs.get("type"), "button", "botão que envia formulário não é permitido")
            for nome in attrs:
                self.assertFalse(nome.startswith("on"), f"ação escondida em atributo: {nome}")
                self.assertFalse(nome.startswith("form"), f"atributo de formulário: {nome}")

    def test_sem_link_de_envio(self):
        """A página não tem link de envio: nem WhatsApp, nem e-mail, nem telefone, nem SMS"""
        self.exigir_pagina()
        for tag, attrs in self.leitor.marcas:
            for nome, valor in attrs.items():
                baixo = valor.lower().replace(" ", "")
                if nome == "href":
                    self.assertTrue(valor.startswith("#"), f"link para fora da página: {valor[:40]}")
                for esquema in ("wa.me", "whatsapp:", "api.whatsapp", "mailto:", "tel:", "sms:", "javascript:", "data:", "intent:"):
                    if nome != "content":
                        self.assertNotIn(esquema, baixo, f'<{tag} {nome}> com "{esquema}"')
        for esquema in ("wa.me/", "whatsapp://", "api.whatsapp", "mailto:", "href=\"tel:", "href=\"sms:"):
            self.assertNotIn(esquema, self.r.pagina.lower())

    def test_javascript_sem_rede_e_sem_gravacao(self):
        """O JavaScript da página não chama a rede, não guarda nada e não abre outra página"""
        self.exigir_pagina()
        for tag, attrs in self.leitor.marcas:
            if tag == "script":
                self.assertEqual(attrs, {}, "script com atributo (src, type ou outro) não é permitido")
        for script in self.leitor.scripts:
            baixo = re.sub(r"\s+", " ", script.lower())
            for proibido in JS_PROIBIDO:
                self.assertNotIn(proibido, baixo, f'JavaScript com "{proibido.strip()}"')

    def test_faixa_de_prototipo(self):
        """A faixa que diz que o sistema é um protótipo continua na página enquanto o projeto for protótipo"""
        self.exigir_pagina()
        if not projeto_e_prototipo():
            self.skipTest("o CLAUDE.md não diz mais que o projeto é protótipo")
        self.assertIn(FAIXA, self.leitor.visivel)
        self.assertLess(self.leitor.visivel.index(FAIXA), len(self.leitor.visivel) // 3, "a faixa precisa ficar no começo da página")
        for config in ({"bloco.prioridades": False, "bloco.agenda": False, "bloco.contatos": False, "bloco.retornos": False,
                        "bloco.para_saber": False, "bloco.placar": False}, {"letra": "grande", "cor": "vinho", "ordem": ["placar"]}):
            self.assertIn(FAIXA, Leitor(rodar(self.entradas, config=config).pagina).visivel)
        self._nao_escondido("faixa")

    def _nao_escondido(self, *nomes):
        """Nenhuma regra de estilo esconde a classe ou o identificador com um destes nomes, nem a página inteira."""
        alvo = re.compile(r"(?<![\w-])[#.](?:" + "|".join(map(re.escape, nomes)) + r")(?![\w-])")
        geral = re.compile(r"^(?:\*|html|body|main|header|footer|section|div|p|ul|ol|li|h1|h2|h3|strong|span)$")
        for estilo in self.leitor.estilos:
            sem_comentario = re.sub(r"/\*.*?\*/", "", estilo, flags=re.S)
            for seletores, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", sem_comentario):
                junto = corpo.lower().replace(" ", "")
                for seletor in seletores.lower().split(","):
                    seletor = seletor.strip()
                    if not (alvo.search(seletor) or geral.match(seletor)):
                        continue
                    for esconde in ("display:none", "visibility:hidden", "visibility:collapse", "opacity:0", "font-size:0",
                                    "height:0", "width:0", "max-height:0", "clip:", "clip-path:", "text-indent:-",
                                    "left:-", "top:-", "transform:scale(0", "content-visibility:hidden", "color:transparent"):
                        self.assertNotIn(esconde, junto, f'o estilo esconde "{seletor[:50]}"')
        for tag, attrs in self.leitor.marcas:
            self.assertNotIn("hidden", attrs, f"<{tag}> escondido")
            self.assertNotIn("inert", attrs)
            if tag in ("section", "main", "header", "footer", "body", "p", "ul", "li"):
                self.assertNotEqual(attrs.get("aria-hidden"), "true", f"<{tag}> escondido de leitor de tela")
            junto = attrs.get("style", "").lower().replace(" ", "")
            for esconde in ("display:none", "visibility:hidden", "opacity:0", "font-size:0"):
                self.assertNotIn(esconde, junto, f"<{tag}> escondido por estilo")

    def test_hora_de_geracao(self):
        """A página mostra o dia e a hora em que foi gerada"""
        self.exigir_pagina()
        self.assertIn("03/12/2026", self.leitor.visivel)
        self.assertIn(HORA, self.leitor.visivel)
        self.assertRegex(self.leitor.visivel.lower(), r"gerad[oa]")
        self._nao_escondido("gerado", "gerada")

    def test_avisos_dos_scripts_aparecem(self):
        """Os avisos que vieram dos outros programas aparecem na página, e nada pode escondê-los"""
        self.exigir_pagina()
        avisos = [a for nome in ("lista", "placar", "agenda") for a in self.entradas[nome]["avisos"]]
        tudo_desligado = {"bloco." + b: False for b in ("prioridades", "agenda", "contatos", "retornos", "para_saber", "placar")}
        tudo_desligado.update({"imprimir." + b: False for b in ("prioridades", "agenda", "contatos", "retornos", "para_saber", "placar")})
        for config in (AUSENTE, tudo_desligado):
            r = rodar(self.entradas, config=config)
            self.exigir_pagina(r)
            leitor = Leitor(r.pagina)
            for aviso in avisos:
                self.assertIn(aviso, leitor.visivel, "aviso que sumiu da página")
            self.assertEqual(leitor.ids.count("avisos"), 1, 'o bloco de avisos (id="avisos") precisa existir, uma vez só')
            # os avisos ficam dentro do bloco de avisos
            dentro = r.pagina.split('id="avisos"', 1)[1]
            for aviso in avisos:
                self.assertIn(html.escape(aviso, quote=True), dentro)
            self.leitor = leitor
            self._nao_escondido("avisos", "aviso")
        self.leitor = Leitor(self.r.pagina)

    def test_numeros_do_placar_e_da_lista_iguais_aos_recebidos(self):
        """Os números do placar e a ordem da lista são mostrados exatamente como vieram: o painel não muda número"""
        self.exigir_pagina()
        visivel = self.leitor.visivel
        indicadores = self.entradas["placar"]["indicadores"]
        posicoes = []
        for chave in TRES:
            self.assertIn(indicadores[chave]["rotulo"], visivel, "número do placar que sumiu")
            posicoes.append(visivel.index(indicadores[chave]["rotulo"]))
        self.assertEqual(posicoes, sorted(posicoes), "os números do placar saíram de ordem")
        fim = [*posicoes[1:], len(visivel)]
        for chave, ini, ate in zip(TRES, posicoes, fim):
            valor = str(indicadores[chave]["valor"]).replace(".", ",")
            trecho = visivel[ini:ate]
            self.assertRegex(trecho, r"(?<![\d,.])" + re.escape(valor) + r"(?![\d]|[,.]\d)",
                             f'o valor de "{indicadores[chave]["rotulo"]}" não aparece igual ao recebido ({valor})')
        nomes = [it["cliente"] for it in self.entradas["lista"]["lista"]]
        achados = [visivel.find(n) for n in nomes]
        self.assertNotIn(-1, achados, "cliente da lista que sumiu")
        self.assertEqual(achados, sorted(achados), "a lista saiu em ordem diferente da que veio")

    def test_nao_mostra_numero_que_nao_veio_nas_entradas(self):
        """O painel não faz conta: todo número na tela veio pronto nos arquivos que ele recebeu"""
        self.exigir_pagina()
        comando = [HOJE, HORA, EMPRESA]
        self.assertEqual(numeros_estranhos(self.leitor.visivel, self.entradas, comando), [])
        # com outros números nas entradas, a regra continua valendo
        outras = copy.deepcopy(self.entradas)
        outras["placar"]["indicadores"]["clientes_ativos"]["valor"] = 211
        outras["placar"]["indicadores"]["clientes_ativos"]["partida"] = {"antes": 187, "depois": 211, "diferenca": 24}
        outras["lista"]["resumo"]["na_lista"] = 31
        outras["resumo"]["numeros"]["clientes_sem_proximo_passo"] = 43
        r = rodar(outras)
        self.exigir_pagina(r)
        self.assertEqual(numeros_estranhos(Leitor(r.pagina).visivel, outras, comando), [])


class RegrasDosDados(ComPaginaBoa):
    def test_escape_em_todos_os_campos(self):
        """Todo texto que vem dos dados aparece só como texto: nunca vira marca, link nem comando na página"""
        limpa = self.leitor
        entradas = trocar_textos(self.entradas, lambda v, chave: v + " " + INJECAO)
        entradas = acrescentar_chave(entradas, "k " + INJECAO)
        config = {"titulo." + b: INJECAO_CURTA for b in ("prioridades", "agenda", "contatos", "retornos", "para_saber", "placar")}
        for cfg in (AUSENTE, config):
            for dados in (entradas, trocar_textos(self.entradas, lambda v, chave: INJECAO)):
                r = rodar(dados, config=cfg, empresa=EMPRESA + " " + INJECAO, numeros=TRES + ["n " + INJECAO])
                self.exigir_pagina(r)
                leitor = Leitor(r.pagina)
                self.assertNotIn("x-inj", leitor.nomes(), "um texto dos dados virou marca na página")
                for tag, attrs in leitor.marcas:
                    self.assertNotIn("onmouseover", attrs, f"um texto dos dados virou atributo em <{tag}>")
                    for nome in attrs:
                        self.assertNotIn("x-inj", nome)
                self.assertEqual(leitor.comentarios, limpa.comentarios, "um texto dos dados abriu um comentário na página")
                self.assertEqual(leitor.nomes().count("script"), limpa.nomes().count("script"))
                self.assertEqual(leitor.nomes().count("style"), limpa.nomes().count("style"))
                self.assertIn("<x-inj", leitor.visivel, "o texto dos dados deveria aparecer como texto")

    def test_dado_nao_entra_em_script_nem_estilo(self):
        """Nenhum dado entra no JavaScript nem no estilo da página"""
        entradas = trocar_textos(self.entradas, lambda v, chave: v + " ZZDADOZZ")
        r = rodar(entradas, empresa=EMPRESA + " ZZDADOZZ")
        self.exigir_pagina(r)
        leitor = Leitor(r.pagina)
        self.assertEqual(leitor.scripts, self.leitor.scripts)
        self.assertEqual(leitor.estilos, self.leitor.estilos)
        for tag, attrs in leitor.marcas:
            self.assertNotIn("ZZDADOZZ", attrs.get("style", ""))

    def test_nenhum_cpf_ou_cnpj(self):
        """Nenhum CPF ou CNPJ aparece na página, venha de onde vier"""
        def com_documento(v, chave):
            extra = f" doc {CPF_FALSO} e {CNPJ_FALSO} e {CNPJ_SEM_PONTO}"
            if chave.lower() not in CHAVES_DE_TELEFONE:
                extra += f" e {CPF_SEM_PONTO}"
            return v + extra
        entradas = trocar_textos(self.entradas, com_documento)
        for chave, valor in (("numeroDocumento", CNPJ_FALSO), ("cpf", CPF_SEM_PONTO), ("CNPJ", CNPJ_SEM_PONTO),
                             ("documento", CPF_FALSO), ("cpf_cnpj", "529.982.247-25")):
            entradas = acrescentar_chave(entradas, chave, valor)
        r = rodar(entradas, empresa=f"{EMPRESA} {CNPJ_FALSO} {CPF_SEM_PONTO}")
        self.exigir_pagina(r)
        for documento in (CPF_FALSO, CNPJ_FALSO, CPF_SEM_PONTO, CNPJ_SEM_PONTO, "529.982.247-25", "numeroDocumento", "cpf_cnpj"):
            self.assertNotIn(documento, r.pagina, "documento na página")
        visivel = Leitor(r.pagina).visivel
        self.assertIsNone(re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|(?<!\d)\d{14}(?!\d)", visivel))
        self.assertIn('id="avisos"', r.pagina, "quando um documento é omitido, a página precisa avisar")
        # documento na configuração também não passa
        r = rodar(self.entradas, config={"titulo.agenda": "Agenda " + CPF_FALSO, "titulo.placar": CNPJ_SEM_PONTO})
        self.exigir_pagina(r)
        self.assertNotIn(CPF_FALSO, r.pagina)
        self.assertNotIn(CNPJ_SEM_PONTO, r.pagina)


class RegrasDeEntradaRuim(ComPaginaBoa):
    def exigir_pagina_com_faixa(self, r, caso):
        self.assertEqual(r.codigo, 0, f"{caso}: o painel deu erro em vez de avisar: {r.erro[-300:]}")
        self.assertNotIn("Traceback", r.erro + r.tela, caso)
        self.assertTrue(r.pagina.startswith("<!DOCTYPE html>"), caso)
        self.assertIn("</html>", r.pagina, caso)
        if projeto_e_prototipo():
            self.assertIn(FAIXA, r.pagina, caso)

    def test_entrada_ausente_nao_derruba_o_painel(self):
        """Arquivo de entrada que falta não derruba o painel: a página sai e avisa"""
        for nome in ENTRADAS:
            sem = dict(self.entradas)
            sem.pop(nome)
            base = rodar(sem)
            self.exigir_pagina_com_faixa(base, f"sem {nome}")
            aponta = dict(self.entradas)
            aponta[nome] = NAO_EXISTE
            r = rodar(aponta)
            self.exigir_pagina_com_faixa(r, f"{nome} não existe")
            self.assertGreater(len(texto_dos_avisos(r.pagina)), len(texto_dos_avisos(base.pagina)),
                               f"o arquivo de {nome} não existe e a página não avisou")
        r = rodar({}, empresa=None, numeros=None)
        self.exigir_pagina_com_faixa(r, "sem nenhuma entrada")

    def test_entrada_quebrada_vira_aviso_e_nao_erro(self):
        """Arquivo de entrada quebrado vira aviso na página, nunca erro"""
        for nome in ENTRADAS:
            sem = dict(self.entradas)
            sem.pop(nome)
            base = len(texto_dos_avisos(rodar(sem).pagina))
            for conteudo in ("{isto não é JSON", "", "﻿", "[1, 2", '"só um texto"', "12", "null", "true", "\x00\x01"):
                quebrada = dict(self.entradas)
                quebrada[nome] = Bruto(conteudo)
                r = rodar(quebrada)
                self.exigir_pagina_com_faixa(r, f"{nome} com conteúdo {conteudo[:12]!r}")
                self.assertGreater(len(texto_dos_avisos(r.pagina)), base, f"o arquivo de {nome} veio quebrado e a página não avisou")

    def test_entrada_com_formato_errado_nao_derruba_o_painel(self):
        """Dado em formato errado, em qualquer ponto dos arquivos, não derruba o painel"""
        trocas = {str: (None, 7, [], {}), int: (None, "x", [], {}), float: (None, "x", [], {}), bool: (None, "x", 7, []),
                  dict: (None, "x", 7, [None, 5, "x", []]), list: (None, "x", 7, {"a": None}), type(None): ("x", 7, [], {})}
        for nome in ENTRADAS:
            original = self.entradas[nome]
            for inteiro in ([], {}, [None, 5, "x", [], {}], {"lista": "x", "indicadores": [1], "eventos": {"a": 1}, "mensagens": "x",
                                                             "prioridades": {"a": 1}, "para_saber": 5, "numeros": [], "resumo": "x"}):
                ruim = dict(self.entradas)
                ruim[nome] = inteiro
                self.exigir_pagina_com_faixa(rodar(ruim), f"{nome} inteiro como {json.dumps(inteiro)[:30]}")
            for caminho in caminhos(original):
                atual = original
                for parte in caminho:
                    atual = atual[parte]
                for novo in trocas[type(atual)]:
                    ruim = dict(self.entradas)
                    ruim[nome] = com_troca(original, caminho, novo)
                    self.exigir_pagina_com_faixa(rodar(ruim), f"{nome} em {'/'.join(map(str, caminho))} = {novo!r}")

    def test_configuracao_quebrada_vira_aviso_e_nao_erro(self):
        """Configuração do painel quebrada ou com valor que não vale vira aviso na página, nunca erro"""
        base = len(texto_dos_avisos(self.r.pagina))
        for config in (Bruto("{quebrado"), Bruto(""), Bruto("[1, 2]"), Bruto('"texto"'), Bruto("null"),
                       {"cor": 123, "ordem": "x", "letra": None, "cartoes_abertos": -4, "opcao_que_nao_existe": 1,
                        "bloco.agenda": "talvez", "titulo.agenda": ["a"], "numeros_do_placar": {"a": 1}, "imprimir.mensagens": 7}):
            r = rodar(self.entradas, config=config)
            self.exigir_pagina_com_faixa(r, f"configuração {str(config)[:30]}")
            self.assertGreater(len(texto_dos_avisos(r.pagina)), base, "a configuração ruim não virou aviso na página")
            for aviso in ("AVISO-LISTA", "AVISO-PLACAR", "AVISO-AGENDA"):
                self.assertIn(aviso, r.pagina)


if __name__ == "__main__":
    unittest.main()
