"""Leitura de transcrições de reunião: .vtt, .srt, .txt, .md e .docx. Mesma lógica de scripts/transcricao.py
(projeto vendas-em-dia), adaptada para receber os bytes do arquivo e devolver as falas com identificador.

Só lê e organiza o texto. Não resume, não interpreta e não envia nada para fora do computador.
O .docx é lido sem biblioteca externa (é um zip com XML). A mesma lógica existe em JavaScript em
web/demo/backend-demo.js, para a demonstração.
"""
import io
import re
import zipfile
from xml.etree import ElementTree

from .util import Erro, _DOC

EXTENSOES = ("vtt", "srt", "txt", "md", "docx")
LIMITE_BYTES = 1024 * 1024
LIMITE_FALAS = 4000

_RE_TEMPO_LEGENDA = re.compile(
    r"^\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)\s*-->\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)")
_RE_TAG = re.compile(r"<[^>]+>")
_RE_VOZ = re.compile(r"<v(?:\.[^\s>]+)*\s+([^>]+)>")
_NOME = r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 .'()\-_/&]{0,39}?"
_RE_FALANTE = re.compile(r"^(%s)\s*:\s+(\S.*)$" % _NOME)
_RE_FALANTE_SO = re.compile(r"^(%s)\s*:\s*$" % _NOME)
_HORA = r"(?:\d{1,2}:)?\d{1,2}:\d{2}"
_RE_HORA_FALANTE = re.compile(r"^[\[(]?(%s)[\])]?\s*[-]?\s*(%s)\s*:\s*(.*)$" % (_HORA, _NOME))
_RE_FALANTE_HORA = re.compile(r"^(%s)\s+[\[(]?(%s)[\])]?\s*$" % (_NOME, _HORA))
_RE_HORA_TEXTO = re.compile(r"^[\[(](%s)[\])]\s*(\S.*)$" % _HORA)
_NAO_E_FALANTE = {"http", "https", "obs", "nota", "atencao", "atenção", "ps", "assunto", "data", "local", "transcrição", "transcricao"}


def decodificar(dados):
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16", errors="replace")
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1", errors="replace")


def ler_docx(dados):
    """Parágrafos de um .docx, lidos direto do XML (sem biblioteca)."""
    try:
        with zipfile.ZipFile(io.BytesIO(dados)) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > 8 * LIMITE_BYTES:
                raise Erro("O arquivo do Word é grande demais.")
            xml = z.read(info)
        raiz = ElementTree.fromstring(xml)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, OSError, RuntimeError):
        raise Erro("Não deu para ler este arquivo do Word. Abra no Word, salve como texto (.txt) e tente de novo.")
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    linhas = []
    for par in raiz.iter(ns + "p"):
        partes = []
        for no in par.iter():
            if no.tag == ns + "t" and no.text:
                partes.append(no.text)
            elif no.tag in (ns + "br", ns + "cr"):
                partes.append("\n")
            elif no.tag == ns + "tab":
                partes.append(" ")
        linhas.append("".join(partes))
    return "\n".join(linhas)


def segundos(texto):
    limpo = re.split(r"[.,]", texto.strip())[0]
    partes = [int(p) for p in limpo.split(":")]
    while len(partes) < 3:
        partes.insert(0, 0)
    h, m, s = partes[-3:]
    return h * 3600 + m * 60 + s


def fmt_tempo(seg):
    if seg is None:
        return ""
    seg = int(seg)
    return "%02d:%02d:%02d" % (seg // 3600, (seg % 3600) // 60, seg % 60)


def _parece_falante(nome):
    n = nome.strip()
    if not n or len(n.split()) > 5:
        return False
    if n.lower() in _NAO_E_FALANTE:
        return False
    return n[-1] not in ".!?,;"


def _limpar(texto):
    texto = _RE_TAG.sub("", texto)
    texto = texto.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", texto).strip()


def _separar_falante(texto):
    m = _RE_FALANTE.match(texto)
    if m and _parece_falante(m.group(1)):
        return m.group(1).strip(), m.group(2).strip()
    return None, texto


def _juntar(trechos):
    saida = []
    for t in trechos:
        if not t["texto"]:
            continue
        if saida and saida[-1]["falante"] == t["falante"]:
            if t["falante"] is not None or len(saida[-1]["texto"].split()) < 60:
                saida[-1]["texto"] = (saida[-1]["texto"] + " " + t["texto"]).strip()
                continue
        saida.append(dict(t))
    return saida


def converter_legenda(texto):
    linhas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    trechos, i, total, ultimo = [], 0, len(linhas), None
    while i < total:
        m = _RE_TEMPO_LEGENDA.match(linhas[i])
        if not m:
            i += 1
            continue
        inicio = segundos(m.group(1))
        i += 1
        corpo = []
        while i < total and linhas[i].strip() and not _RE_TEMPO_LEGENDA.match(linhas[i]):
            corpo.append(linhas[i])
            i += 1
        if corpo and i < total and _RE_TEMPO_LEGENDA.match(linhas[i]) and corpo[-1].strip().isdigit():
            corpo.pop()
        bruto = " ".join(c.strip() for c in corpo)
        falante = None
        voz = _RE_VOZ.search(bruto)
        if voz:
            falante = voz.group(1).strip()
        limpo = _limpar(bruto)
        if limpo.startswith(">>"):
            limpo = limpo.lstrip("> ").strip()
            ultimo = None
        if falante is None:
            falante, limpo = _separar_falante(limpo)
        if limpo.startswith("- "):
            limpo = limpo[2:].strip()
        if falante is None:
            falante = ultimo
        else:
            ultimo = falante
        if limpo:
            trechos.append({"inicio": inicio, "falante": falante, "texto": limpo})
    sem_rep = []
    for t in trechos:
        if sem_rep and sem_rep[-1]["texto"] == t["texto"] and sem_rep[-1]["falante"] == t["falante"]:
            continue
        sem_rep.append(t)
    return _juntar(sem_rep)


def _tirar_markdown(linha):
    linha = re.sub(r"^\s{0,3}#{1,6}\s+", "", linha)
    linha = re.sub(r"^\s{0,3}>\s?", "", linha)
    linha = re.sub(r"^\s{0,3}[-*+]\s+", "", linha)
    linha = re.sub(r"(\*\*|__)(.+?)\1", r"\2", linha)
    linha = re.sub(r"(?<!\w)[*_](.+?)[*_](?!\w)", r"\1", linha)
    return linha.replace("`", "")


def converter_texto(texto, markdown=False):
    linhas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    trechos = []
    atual = None

    def fechar():
        nonlocal atual
        if atual and atual["texto"]:
            trechos.append(atual)
        atual = None

    for bruta in linhas:
        linha = _tirar_markdown(bruta) if markdown else bruta
        linha = _limpar(linha)
        if not linha:
            if atual and atual["falante"] is None and atual["inicio"] is None:
                fechar()
            continue
        if markdown and re.fullmatch(r"[-=*_]{3,}", linha):
            continue
        m = _RE_HORA_FALANTE.match(linha)
        if m and _parece_falante(m.group(2)):
            fechar()
            atual = {"inicio": segundos(m.group(1)), "falante": m.group(2).strip(), "texto": m.group(3).strip()}
            continue
        m = _RE_FALANTE_HORA.match(linha)
        if m and _parece_falante(m.group(1)):
            fechar()
            atual = {"inicio": segundos(m.group(2)), "falante": m.group(1).strip(), "texto": ""}
            continue
        m = _RE_HORA_TEXTO.match(linha)
        if m:
            fechar()
            falante, resto = _separar_falante(m.group(2).strip())
            atual = {"inicio": segundos(m.group(1)), "falante": falante, "texto": resto}
            continue
        m = _RE_FALANTE.match(linha)
        if m and _parece_falante(m.group(1)):
            fechar()
            atual = {"inicio": None, "falante": m.group(1).strip(), "texto": m.group(2).strip()}
            continue
        m = _RE_FALANTE_SO.match(linha)
        if m and _parece_falante(m.group(1)):
            fechar()
            atual = {"inicio": None, "falante": m.group(1).strip(), "texto": ""}
            continue
        if atual is None:
            atual = {"inicio": None, "falante": None, "texto": linha}
        else:
            atual["texto"] = (atual["texto"] + " " + linha).strip()
    fechar()
    saida = []
    for t in trechos:
        if saida and t["falante"] and saida[-1]["falante"] == t["falante"]:
            saida[-1]["texto"] += " " + t["texto"]
        else:
            saida.append(t)
    return saida


def formato_de(nome):
    ext = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    if ext not in EXTENSOES:
        dica = ""
        if ext in ("mp3", "mp4", "m4a", "wav", "ogg", "webm", "mov"):
            dica = " Este arquivo é áudio ou vídeo: o painel lê só o texto da transcrição."
        elif ext == "pdf":
            dica = " Para PDF, copie o texto e use Colar o texto."
        raise Erro("Este tipo de arquivo não dá para ler. Use vtt, srt, txt, md ou docx." + dica)
    return ext


def converter_texto_bruto(texto, formato):
    """Texto já decodificado -> lista de falas {id, inicio, falante, texto}."""
    if not texto.strip():
        raise Erro("A transcrição está vazia.")
    texto = _DOC.sub("[documento omitido]", texto)  # o painel não guarda CPF nem CNPJ, nem dito em reunião
    primeira = texto.lstrip("﻿ \t\r\n")[:10].upper()
    tem_blocos = any(_RE_TEMPO_LEGENDA.match(l) for l in texto.splitlines()[:400])
    if formato in ("vtt", "srt") or primeira.startswith("WEBVTT") or (formato == "txt" and tem_blocos):
        trechos = converter_legenda(texto)
    else:
        trechos = converter_texto(texto, markdown=(formato == "md"))
    if not trechos:
        raise Erro("Não achei nenhuma fala na transcrição.")
    if len(trechos) > LIMITE_FALAS:
        raise Erro("A transcrição é longa demais para o painel.")
    return [{"id": "f%d" % (i + 1), "inicio": fmt_tempo(t["inicio"]) if t["inicio"] is not None else "",
             "falante": t["falante"] or "", "texto": t["texto"]} for i, t in enumerate(trechos)]


def converter_arquivo(nome, dados):
    """Bytes de um arquivo -> (formato, falas)."""
    if len(dados) > LIMITE_BYTES:
        raise Erro("O arquivo passou de 1 MB.")
    formato = formato_de(nome)
    texto = ler_docx(dados) if formato == "docx" else decodificar(dados)
    return formato, converter_texto_bruto(texto, formato)


def duracao(falas):
    ts = [segundos(f["inicio"]) for f in falas if f["inicio"]]
    return max(ts) if ts else 0


def falantes(falas):
    saida = []
    for f in falas:
        if f["falante"] and f["falante"] not in saida:
            saida.append(f["falante"])
    return saida


def resolver_trecho(falas, trecho):
    """Ids das falas de um trecho de origem: {"fala": "f12"}, {"falas": [...]} ou {"inicio": "00:03:10", "fim": "00:03:42"}."""
    if not isinstance(trecho, dict):
        return []
    ids = {f["id"] for f in falas}
    if isinstance(trecho.get("fala"), str):
        return [trecho["fala"]] if trecho["fala"] in ids else []
    if isinstance(trecho.get("falas"), list):
        return [x for x in trecho["falas"] if isinstance(x, str) and x in ids][:20]
    try:
        a, b = segundos(str(trecho.get("inicio", ""))), segundos(str(trecho.get("fim") or trecho.get("inicio", "")))
    except ValueError:
        return []
    saida = []
    com_hora = [f for f in falas if f["inicio"]]
    for i, f in enumerate(com_hora):
        ini = segundos(f["inicio"])
        prox = segundos(com_hora[i + 1]["inicio"]) if i + 1 < len(com_hora) else ini + 3600
        if ini <= b and prox > a:
            saida.append(f["id"])
    return saida[:20]
