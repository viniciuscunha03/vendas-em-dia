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


DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def _hora(hhmm):
    h, m = int(hhmm[:2]), hhmm[3:5]
    return "%dh" % h if m == "00" else "%dh%s" % (h, m)


def rotulo(minutos, desde=None, agora=None):
    """De um dia anterior: "esperando desde sexta, 17h45" (mais de 6 dias: "desde 27/11"). De hoje: minutos de expediente,
    "esperando há N min" ou "há N h"; com menos de 1 min, "chegou agora". A tela põe a primeira letra em maiúscula."""
    if desde and agora and desde[:10] < agora[:10]:
        d = datetime.strptime(desde[:10], "%Y-%m-%d")
        if (datetime.strptime(agora[:10], "%Y-%m-%d") - d).days > 6:
            return "esperando desde %s/%s" % (desde[8:10], desde[5:7])
        return "esperando desde %s, %s" % (DIAS[d.weekday()], _hora(desde[11:16]))
    if minutos < 1:
        return "chegou agora"
    if minutos < 60:
        return "esperando há %d min" % minutos
    return "esperando há %d h" % (minutos // 60)


def espera(desde, agora, jornada):
    m = minutos_expediente(desde, agora, jornada)
    return {"desde": desde, "minutos": m, "rotulo": rotulo(m, desde, agora)}


def da_conversa(mensagens):
    """Recebe as mensagens em ordem (cada uma com "quando" e "minha"). Devolve (desde, seguidas): a primeira mensagem
    do cliente depois da minha última resposta (ou a primeira de todas, se nunca respondi) e quantas vieram seguidas."""
    ultima_minha = max((i for i, m in enumerate(mensagens) if m["minha"]), default=-1)
    dele = [m for m in mensagens[ultima_minha + 1:] if not m["minha"]]
    return (dele[0]["quando"] if dele else None), len(dele)
