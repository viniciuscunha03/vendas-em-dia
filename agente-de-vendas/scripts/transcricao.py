#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
transcricao.py: transforma a transcrição de uma reunião em texto limpo.

Aceita arquivos .vtt, .srt, .txt, .md e .docx, de qualquer ferramenta de reunião.
Devolve o texto com falante e horário (quando o arquivo traz essas informações)
e informa o tamanho, para o agente decidir se lê direto ou se passa para o
leitor de reuniões.

Este script só lê e organiza o texto. Ele não resume, não interpreta e não
envia nada para fora da pasta da empresa.

Lembrete: só grave e transcreva uma reunião com o consentimento de quem
participou, e guarde a transcrição apenas na pasta da empresa.

Só usa a biblioteca padrão do Python. Para .docx usa o python-docx se estiver
instalado; sem ele, tenta ler o arquivo direto.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import zipfile
from xml.etree import ElementTree

EXTENSOES = (".vtt", ".srt", ".txt", ".md", ".docx")

# Acima deste número de palavras a transcrição é "longa": o agente deve passar
# a leitura para o subagente leitor-de-reunioes em vez de ler na conversa.
LIMITE_CURTA = 1500
LIMITE_LONGA = 6000
PALAVRAS_POR_PAGINA = 500


class ErroTranscricao(Exception):
    """Erro com mensagem pronta para uma pessoa leiga ler."""


# --------------------------------------------------------------------------- #
# Leitura do arquivo
# --------------------------------------------------------------------------- #

def ler_texto(caminho: str) -> str:
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except OSError as e:
        raise ErroTranscricao(f'Não consegui abrir "{caminho}": {e.strerror}.') from None
    if dados[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dados.decode("utf-16", errors="replace")
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1", errors="replace")


def ler_docx(caminho: str) -> str:
    """Lê os parágrafos de um .docx. Usa python-docx se houver; senão, lê o XML."""
    try:
        import docx  # type: ignore
    except ImportError:
        docx = None
    if docx is not None:
        try:
            documento = docx.Document(caminho)
            return "\n".join(p.text for p in documento.paragraphs)
        except Exception:
            pass  # tenta o caminho sem biblioteca
    try:
        with zipfile.ZipFile(caminho) as z:
            xml = z.read("word/document.xml")
        raiz = ElementTree.fromstring(xml)
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, OSError):
        raise ErroTranscricao(
            f'Não consegui ler o arquivo do Word "{caminho}". '
            "Abra o arquivo no Word ou no Google Docs, use Salvar como, escolha "
            '"Texto sem formatação (.txt)" e me passe o arquivo .txt. '
            "Quem cuida do computador também pode instalar a biblioteca com: pip install python-docx."
        ) from None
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


# --------------------------------------------------------------------------- #
# Horários e falantes
# --------------------------------------------------------------------------- #

_RE_TEMPO_LEGENDA = re.compile(
    r"^\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)\s*-->\s*((?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?)"
)
_RE_TAG = re.compile(r"<[^>]+>")
_RE_VOZ = re.compile(r"<v(?:\.[^\s>]+)*\s+([^>]+)>")
_NOME = r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 .'()\-_/&]{0,39}?"
_RE_FALANTE = re.compile(rf"^({_NOME})\s*:\s+(\S.*)$")
_RE_FALANTE_SO = re.compile(rf"^({_NOME})\s*:\s*$")
_HORA = r"(?:\d{1,2}:)?\d{1,2}:\d{2}"
# "[00:01:23] Ana: texto", "00:01:23 - Ana: texto", "(1:23) Ana: texto"
_RE_HORA_FALANTE = re.compile(rf"^[\[(]?({_HORA})[\])]?\s*[-]?\s*({_NOME})\s*:\s*(.*)$")
# "Ana Souza 0:03" ou "Ana Souza  00:01:23" em uma linha, com a fala nas linhas de baixo
_RE_FALANTE_HORA = re.compile(rf"^({_NOME})\s+[\[(]?({_HORA})[\])]?\s*$")
# "[00:01:23] texto sem falante"
_RE_HORA_TEXTO = re.compile(rf"^[\[(]({_HORA})[\])]\s*(\S.*)$")

_NAO_E_FALANTE = {"http", "https", "obs", "nota", "atencao", "atenção", "ps", "assunto", "data", "local"}


def segundos(texto: str) -> int:
    """'00:01:23.450', '1:23' ou '01:02:03' -> segundos inteiros."""
    limpo = re.split(r"[.,]", texto.strip())[0]
    partes = [int(p) for p in limpo.split(":")]
    while len(partes) < 3:
        partes.insert(0, 0)
    h, m, s = partes[-3:]
    return h * 3600 + m * 60 + s


def fmt_tempo(seg) -> str:
    if seg is None:
        return ""
    seg = int(seg)
    return f"{seg // 3600:02d}:{(seg % 3600) // 60:02d}:{seg % 60:02d}"


def _parece_falante(nome: str) -> bool:
    n = nome.strip()
    if not n or len(n.split()) > 5:
        return False
    if n.lower() in _NAO_E_FALANTE:
        return False
    return not n[-1] in ".!?,;"


def _limpar(texto: str) -> str:
    texto = _RE_TAG.sub("", texto)
    texto = texto.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", texto).strip()


def _separar_falante(texto: str):
    """'Ana: bom dia' -> ('Ana', 'bom dia'). Sem falante -> (None, texto)."""
    m = _RE_FALANTE.match(texto)
    if m and _parece_falante(m.group(1)):
        return m.group(1).strip(), m.group(2).strip()
    return None, texto


def juntar(trechos: list) -> list:
    """Junta falas seguidas do mesmo falante em um trecho só.

    Sem falante identificado, junta em blocos de até cerca de 60 palavras,
    para o texto não virar uma linha por legenda.
    """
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


# --------------------------------------------------------------------------- #
# Conversores
# --------------------------------------------------------------------------- #

def converter_legenda(texto: str) -> list:
    """Converte .vtt e .srt. Os dois usam blocos com 'início --> fim'."""
    linhas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    trechos = []
    i = 0
    total = len(linhas)
    ultimo_falante = None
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
        # um número solto no fim do bloco é o contador do próximo bloco (.srt)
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
            ultimo_falante = None
        if falante is None:
            falante, limpo = _separar_falante(limpo)
        if limpo.startswith("- "):
            limpo = limpo[2:].strip()
        if falante is None:
            falante = ultimo_falante
        else:
            ultimo_falante = falante
        if limpo:
            trechos.append({"inicio": inicio, "falante": falante, "texto": limpo})
    # legendas repetem a mesma frase em blocos seguidos: tira a repetição exata
    sem_repeticao = []
    for t in trechos:
        if sem_repeticao and sem_repeticao[-1]["texto"] == t["texto"] and sem_repeticao[-1]["falante"] == t["falante"]:
            continue
        sem_repeticao.append(t)
    return juntar(sem_repeticao)


def _tirar_markdown(linha: str) -> str:
    linha = re.sub(r"^\s{0,3}#{1,6}\s+", "", linha)
    linha = re.sub(r"^\s{0,3}>\s?", "", linha)
    linha = re.sub(r"^\s{0,3}[-*+]\s+", "", linha)
    linha = re.sub(r"(\*\*|__)(.+?)\1", r"\2", linha)
    linha = re.sub(r"(?<!\w)[*_](.+?)[*_](?!\w)", r"\1", linha)
    linha = linha.replace("`", "")
    return linha


def converter_texto(texto: str, markdown: bool = False) -> list:
    """Converte .txt, .md e o texto tirado de um .docx."""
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
    # parágrafos sem falante ficam separados; falas seguidas do mesmo falante se juntam
    saida = []
    for t in trechos:
        if saida and t["falante"] and saida[-1]["falante"] == t["falante"]:
            saida[-1]["texto"] += " " + t["texto"]
        else:
            saida.append(t)
    return saida


def converter(caminho: str) -> dict:
    """Converte o arquivo e devolve dict com formato, trechos, texto e tamanho."""
    if not os.path.exists(caminho):
        raise ErroTranscricao(
            f'Arquivo não encontrado: "{caminho}". Confira o nome e se ele foi salvo na pasta reunioes/entrada.'
        )
    if os.path.isdir(caminho):
        raise ErroTranscricao(f'"{caminho}" é uma pasta. Informe o arquivo da transcrição.')
    ext = os.path.splitext(caminho)[1].lower()
    if ext not in EXTENSOES:
        dica = ""
        if ext in (".mp3", ".mp4", ".m4a", ".wav", ".ogg", ".webm", ".mov"):
            dica = " Este arquivo é áudio ou vídeo: eu leio só o texto da transcrição, não ouço a gravação."
        elif ext == ".pdf":
            dica = " Para PDF, abra o arquivo, copie o texto e salve como .txt."
        elif ext == ".doc":
            dica = " Para .doc antigo, abra no Word e salve como .docx ou .txt."
        raise ErroTranscricao(
            f'Não sei ler arquivos "{ext or "sem extensão"}". Aceito: {", ".join(EXTENSOES)}.{dica}'
        )
    if ext == ".docx":
        texto = ler_docx(caminho)
    else:
        texto = ler_texto(caminho)
    if not texto.strip():
        raise ErroTranscricao(f'O arquivo "{caminho}" está vazio.')

    primeira = texto.lstrip("﻿ \t\r\n")[:10].upper()
    tem_blocos = any(_RE_TEMPO_LEGENDA.match(l) for l in texto.splitlines()[:400])
    if ext in (".vtt", ".srt") or primeira.startswith("WEBVTT") or (ext == ".txt" and tem_blocos):
        trechos = converter_legenda(texto)
        if not trechos and ext in (".vtt", ".srt"):
            raise ErroTranscricao(
                f'O arquivo "{caminho}" não tem falas no formato de legenda (linhas com "00:00:01 --> 00:00:04"). '
                "Baixe a transcrição de novo na ferramenta de reunião."
            )
    else:
        trechos = converter_texto(texto, markdown=(ext == ".md"))
    if not trechos:
        raise ErroTranscricao(f'Não achei nenhuma fala no arquivo "{caminho}".')

    linhas = []
    for t in trechos:
        cab = ""
        if t["inicio"] is not None:
            cab += f"[{fmt_tempo(t['inicio'])}] "
        if t["falante"]:
            cab += f"{t['falante']}: "
        linhas.append(cab + t["texto"])
    texto_limpo = "\n".join(linhas)

    palavras = sum(len(t["texto"].split()) for t in trechos)
    falantes = []
    for t in trechos:
        if t["falante"] and t["falante"] not in falantes:
            falantes.append(t["falante"])
    tempos = [t["inicio"] for t in trechos if t["inicio"] is not None]
    if palavras <= LIMITE_CURTA:
        porte = "curta"
        orientacao = "Cabe ler direto na conversa."
    elif palavras <= LIMITE_LONGA:
        porte = "média"
        orientacao = "Cabe ler direto, mas o leitor de reuniões poupa uso do plano."
    else:
        porte = "longa"
        orientacao = "Passe para o leitor de reuniões. Não leia inteira na conversa."
    tamanho = {
        "caracteres": len(texto_limpo),
        "palavras": palavras,
        "trechos": len(trechos),
        "paginas_aproximadas": max(1, -(-palavras // PALAVRAS_POR_PAGINA)),
        "porte": porte,
        "orientacao": orientacao,
        "ultimo_horario": fmt_tempo(max(tempos)) if tempos else None,
    }
    return {
        "arquivo": os.path.basename(caminho),
        "formato": ext.lstrip("."),
        "tem_falantes": bool(falantes),
        "tem_horarios": bool(tempos),
        "falantes": falantes,
        "tamanho": tamanho,
        "trechos": [{"inicio": fmt_tempo(t["inicio"]) or None, "falante": t["falante"], "texto": t["texto"]} for t in trechos],
        "texto": texto_limpo,
    }


def resumo_tamanho(r: dict) -> str:
    t = r["tamanho"]
    partes = [
        f'Arquivo: {r["arquivo"]} (formato {r["formato"]})',
        f'Tamanho: {t["palavras"]} palavras, {t["caracteres"]} caracteres, cerca de {t["paginas_aproximadas"]} página(s). Transcrição {t["porte"]}.',
        f'Falantes: {", ".join(r["falantes"]) if r["falantes"] else "o arquivo não identifica quem fala"}',
        f'Horários: {"até " + t["ultimo_horario"] if t["ultimo_horario"] else "o arquivo não traz horários"}',
        f'Orientação: {t["orientacao"]}',
    ]
    return "\n".join(partes)


def arquivar(caminho: str, pasta_destino: str) -> str:
    """Move a transcrição já processada para a pasta de processadas, sem sobrescrever nada."""
    try:
        os.makedirs(pasta_destino, exist_ok=True)
    except OSError as e:
        raise ErroTranscricao(f'Não consegui criar a pasta "{pasta_destino}": {e.strerror}.') from None
    nome = os.path.basename(caminho)
    base, ext = os.path.splitext(nome)
    destino = os.path.join(pasta_destino, nome)
    n = 2
    while os.path.exists(destino):
        destino = os.path.join(pasta_destino, f"{base}-{n}{ext}")
        n += 1
    try:
        shutil.move(caminho, destino)
    except OSError as e:
        raise ErroTranscricao(f'Não consegui mover "{caminho}" para "{pasta_destino}": {e.strerror}.') from None
    return destino


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="transcricao.py",
        description=(
            "Transforma a transcrição de uma reunião (.vtt, .srt, .txt, .md ou .docx) em texto limpo, "
            "com falante e horário quando existirem, e informa o tamanho."
        ),
        epilog=(
            "Exemplos:\n"
            "  python3 scripts/transcricao.py reunioes/entrada/aurora.vtt --info\n"
            "  python3 scripts/transcricao.py reunioes/entrada/aurora.vtt --saida reunioes/entrada/aurora.limpo.txt\n"
            "  python3 scripts/transcricao.py reunioes/entrada/aurora.vtt --arquivar reunioes/processadas\n\n"
            "Só grave e transcreva reuniões com o consentimento dos participantes."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("arquivo", help="arquivo da transcrição")
    p.add_argument("--info", action="store_true", help="mostra só o tamanho e os falantes, sem o texto")
    p.add_argument("--json", action="store_true", help="devolve tudo em JSON (trechos com horário, falante e texto)")
    p.add_argument("--saida", metavar="ARQUIVO", help="grava o texto limpo neste arquivo em vez de mostrar na tela")
    p.add_argument("--arquivar", metavar="PASTA",
                   help="depois de ler, move a transcrição para esta pasta (use reunioes/processadas). "
                        "Só use depois que o vendedor confirmar o que foi registrado.")
    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        r = converter(args.arquivo)
        if args.saida:
            try:
                pasta = os.path.dirname(os.path.abspath(args.saida))
                os.makedirs(pasta, exist_ok=True)
                with open(args.saida, "w", encoding="utf-8") as f:
                    f.write(r["texto"] + "\n")
            except OSError as e:
                raise ErroTranscricao(f'Não consegui gravar "{args.saida}": {e.strerror}.') from None
        if args.json:
            saida = dict(r)
            if args.info:
                saida.pop("texto")
                saida.pop("trechos")
            print(json.dumps(saida, ensure_ascii=False, indent=2))
        else:
            print(resumo_tamanho(r))
            if args.saida:
                print(f"Texto limpo gravado em: {args.saida}")
            elif not args.info:
                print("-" * 40)
                print(r["texto"])
        if args.arquivar:
            destino = arquivar(args.arquivo, args.arquivar)
            print(f"Transcrição movida para: {destino}", file=sys.stderr if args.json else sys.stdout)
        return 0
    except ErroTranscricao as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
