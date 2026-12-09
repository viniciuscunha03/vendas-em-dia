"""Tarefa 10: quanto tempo o cliente está esperando, contado só em horas de expediente.

A noite, o almoço e o fim de semana não contam: quem escreveu às 21h e foi lido às 8h30 do dia seguinte esperou 30 min.
A mesma conta existe em JavaScript em web/demo/backend-demo.js (ESPERA), conferida por testes/test_espera.py.
"""
from datetime import datetime, timedelta


def _min(hhmm):
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def janelas(jornada):
    """Trechos do dia em que se trabalha, em minutos desde a meia-noite: manhã e tarde (sem o almoço)."""
    ini, fim = _min(jornada["inicio"]), _min(jornada["fim"])
    alm = jornada.get("almoco") or {}
    if alm.get("inicio") and alm.get("fim"):
        a_ini, a_fim = _min(alm["inicio"]), _min(alm["fim"])
        return [(ini, min(fim, a_ini)), (max(ini, a_fim), fim)]
    return [(ini, fim)]


def minutos_expediente(desde, ate, jornada):
    """Minutos de expediente (segunda a sexta, dentro da jornada) entre dois instantes "AAAA-MM-DDTHH:MM"."""
    a = datetime.strptime(desde[:16], "%Y-%m-%dT%H:%M")
    b = datetime.strptime(ate[:16], "%Y-%m-%dT%H:%M")
    if b <= a:
        return 0
    js = janelas(jornada)
    total = 0
    dia = a.replace(hour=0, minute=0)
    while dia <= b:
        if dia.weekday() < 5:
            de = (a - dia).total_seconds() // 60 if dia.date() == a.date() else 0
            ate_m = (b - dia).total_seconds() // 60 if dia.date() == b.date() else 24 * 60
            for j_ini, j_fim in js:
                total += max(0, min(j_fim, ate_m) - max(j_ini, de))
        dia += timedelta(days=1)
    return int(total)


def rotulo(minutos):
    if minutos < 60:
        return "esperando há %d min" % minutos
    return "esperando há %d h" % (minutos // 60)


def espera(desde, agora, jornada):
    m = minutos_expediente(desde, agora, jornada)
    return {"desde": desde, "minutos": m, "rotulo": rotulo(m)}


def minutos_reais(desde, agora):
    """Tarefa 14: o tempo de relógio desde a mensagem do cliente sem resposta (noite e fim de semana contam)."""
    a = datetime.strptime(desde[:16], "%Y-%m-%dT%H:%M")
    b = datetime.strptime(agora[:16], "%Y-%m-%dT%H:%M")
    return max(0, int((b - a).total_seconds() // 60))


def rotulo_real(minutos):
    """Texto curto que a vendedora lê na Caixa: "Espera há 40 min", "Espera há 15 h", "Espera há 2 dias"."""
    if minutos < 60:
        return "Espera há %d min" % minutos
    if minutos < 24 * 60:
        return "Espera há %d h" % (minutos // 60)
    d = minutos // (24 * 60)
    return "Espera há %d dia%s" % (d, "" if d == 1 else "s")


def espera_real(desde, agora):
    m = minutos_reais(desde, agora)
    return {"minutos": m, "rotulo": rotulo_real(m)}


def da_conversa(mensagens):
    """Recebe as mensagens em ordem (cada uma com "quando" e "minha"). Devolve (desde, seguidas): a primeira mensagem
    do cliente depois da minha última resposta (ou a primeira de todas, se nunca respondi) e quantas vieram seguidas."""
    ultima_minha = max((i for i, m in enumerate(mensagens) if m["minha"]), default=-1)
    dele = [m for m in mensagens[ultima_minha + 1:] if not m["minha"]]
    return (dele[0]["quando"] if dele else None), len(dele)
