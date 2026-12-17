"""Modo protegido do painel (tarefa 1): antes de um texto ir para o assistente de IA, o que identifica o cliente vira uma
marca, e volta ao normal, aqui no computador, quando a resposta chega. A mesma ideia do agente de vendas, que só vê o código.

Sai: o nome da loja, o nome da pessoa, telefone, e-mail e endereço de internet. O que não dá para reconhecer (o apelido, o
nome de um terceiro citado na conversa) continua passando: a tela diz isso antes de analisar.
"""
import re

from . import util as u

MARCAS = ("{cliente}", "{cliente_curto}", "{nome_completo}", "{nome}")
_EMAIL = re.compile(r"[^\s<>,;\"()]+@[^\s<>,;\"()]+\.[a-z]{2,}", re.I)
_SITE = re.compile(r"\b(?:https?://|www\.)\S+", re.I)
# com DDD, ou com a separação no meio: um número de pedido de 8 algarismos seguidos não é telefone
_TELEFONE = re.compile(r"(?<![\d.,])(?:(?:\+?55[ .-]?)?\(?\d{2}\)?[ .-]?9?\d{4}[ .-]?\d{4}|9?\d{4}[ .-]\d{4})(?!\d|,\d)")


def _letra_a_letra(t):
    """Sem acento e em minúsculas, com o mesmo tamanho, para a posição achada valer no texto original."""
    return "".join((u.sem_acento(c) or c)[:1] for c in t)


def trocas(loja, pessoa):
    """[(nome, marca)] do maior para o menor. "Empório Aurora" também some quando dizem só "Aurora"."""
    loja, pessoa = (loja or "").strip(), (pessoa or "").strip()
    curto = loja.split(" ", 1)[1] if " " in loja else ""
    l = [(loja, MARCAS[0]), (curto if len(curto) >= 4 else "", MARCAS[1]),
         (pessoa if " " in pessoa else "", MARCAS[2]), (pessoa.split()[0] if pessoa else "", MARCAS[3])]
    vistos = set()
    l = [(n, m) for n, m in l if n and not (u.sem_acento(n) in vistos or vistos.add(u.sem_acento(n)))]
    return sorted(l, key=lambda x: -len(x[0]))


def ocultar(texto, lista):
    texto = _TELEFONE.sub("[telefone]", _SITE.sub("[site]", _EMAIL.sub("[e-mail]", str(texto or ""))))
    for nome, marca in lista:
        padrao = re.compile("(?<![a-z0-9{_])" + r"\s+".join(map(re.escape, _letra_a_letra(nome).split())) + "(?![a-z0-9}_])")
        partes, fim = [], 0
        for m in padrao.finditer(_letra_a_letra(texto)):
            partes += [texto[fim:m.start()], marca]
            fim = m.end()
        texto = "".join(partes) + texto[fim:]
    return texto


def revelar(o, lista):
    """A resposta do assistente com os nomes de volta, em qualquer lugar do conteúdo. A chave dos campos não muda."""
    if isinstance(o, dict):
        return {k: revelar(v, lista) for k, v in o.items()}
    if isinstance(o, list):
        return [revelar(x, lista) for x in o]
    if isinstance(o, str):
        for nome, marca in lista:
            o = o.replace(marca, nome)
    return o
