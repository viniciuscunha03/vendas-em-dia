"""Tarefa 9: promessa vaga ("te retorno", "vou verificar", "estamos verificando") vira combinado com prazo.

Recebe o texto que a vendedora mandou e o dia de hoje (AAAA-MM-DD). Se achar promessa, devolve a frase, o prazo e se o
prazo foi dito ("vago": False) ou posto pelo painel ("vago": True, dia útil seguinte, a confirmar com o Vini).
Igual na demonstração (web/demo/backend-demo.js, PROMESSAS). Só dados fictícios nos testes."""
import re
from datetime import date, timedelta

from . import util as u

RE_PROMESSA = re.compile(
    r"(?<![a-z])(te retorno|lhe retorno|retorno pra voce|retorno para voce|ja te retorno|vou verificar|vou ver com|vou ver isso|"
    r"vou ver e|vou checar|vou confirmar|estamos verificando|estou verificando|to verificando|vou conferir|te aviso|te dou retorno)(?![a-z])")
DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
RE_DIA = re.compile(r"(?<![a-z])(ate|na|no|para|pra)\s+(?:a\s+|o\s+)?(segunda|terca|quarta|quinta|sexta|sabado|domingo)(?![a-z])")
RE_DATA = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?!\d)")
RE_SEPARA = re.compile(r"(?<=[.!?])\s+|\n+")


def dia_util_seguinte(hoje):
    d = date.fromisoformat(hoje) + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d.isoformat()


def prazo_dito(frase, hoje):
    """Prazo dito na frase: hoje, amanhã, dia da semana (o próximo, nunca o de hoje) ou dd/mm. Vazio se não disse."""
    m = RE_DATA.search(frase)
    if m:
        dia, mes = int(m.group(1)), int(m.group(2))
        ano = int(m.group(3)) if m.group(3) else int(hoje[:4])
        try:
            d = date(ano, mes, dia).isoformat()
        except ValueError:
            d = ""
        if d and not m.group(3) and d < hoje:
            d = date(ano + 1, mes, dia).isoformat()
        if d:
            return d
    m = RE_DIA.search(frase)
    if m:
        alvo = DIAS.index(m.group(2))
        n = (alvo - date.fromisoformat(hoje).weekday()) % 7 or 7
        return u.mais_dias(hoje, n)
    if re.search(r"(?<![a-z])amanha(?![a-z])", frase):
        return u.mais_dias(hoje, 1)
    if re.search(r"(?<![a-z])(hoje|ainda hoje)(?![a-z])", frase):
        return hoje
    return ""


def achar(texto, hoje):
    """Primeira promessa do texto: {"frase", "prazo", "vago"} ou None."""
    for frase in RE_SEPARA.split(str(texto or "")):
        n = u.sem_acento(frase).lower()
        if RE_PROMESSA.search(n):
            prazo = prazo_dito(n, hoje)
            return {"frase": frase.strip(), "prazo": prazo or dia_util_seguinte(hoje), "vago": not prazo}
    return None
