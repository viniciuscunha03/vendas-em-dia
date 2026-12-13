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


def validar_jornada(j):
    """Tarefa 10, etapa 5: o horário que a vendedora escreve em Bem-estar. Devolve o horário arrumado ou a frase do
    problema (ValueError). Começo antes do fim, pelo menos 1 hora de trabalho, almoço dentro do horário e mais curto
    que ele. Sem almoço vale. A mesma regra existe em web/demo/backend-demo.js (ESPERA.validarJornada)."""
    def hora(v, nome):
        s = str(v or "").strip()
        if len(s) != 5 or s[2] != ":" or not (s[:2] + s[3:]).isdigit() or int(s[:2]) > 23 or int(s[3:]) > 59:
            raise ValueError("Escreva %s no formato 08:30." % nome)
        return s
    if not isinstance(j, dict):
        raise ValueError("Horário inválido.")
    ini, fim = hora(j.get("inicio"), "o começo"), hora(j.get("fim"), "o fim")
    if _min(fim) - _min(ini) < 60:
        raise ValueError("O fim tem que ser pelo menos 1 hora depois do começo.")
    novo = {"inicio": ini, "fim": fim}
    a = j.get("almoco")
    if a:
        if not isinstance(a, dict):
            raise ValueError("Horário inválido.")
        a_ini, a_fim = hora(a.get("inicio"), "o começo do almoço"), hora(a.get("fim"), "o fim do almoço")
        if not (_min(ini) < _min(a_ini) < _min(a_fim) < _min(fim)):
            raise ValueError("O almoço tem que começar e acabar dentro do horário de trabalho.")
        novo["almoco"] = {"inicio": a_ini, "fim": a_fim}
    return novo


# Tarefa 10, etapa 6 (decisão da sessão das 04h de 12/12, valor de partida que o Vini pode mudar): quem espera 4 horas
# ou mais do horário de trabalho da vendedora vira urgente. Só vale depois que ela configura o horário (decisão de 08/12).
LIMITE_ATRASO_H = 4
# Tarefa 11 (item 5 da proposta de 08/12, aprovado pelo Vini): problema aberto tem 48 horas de expediente.
PRAZO_PROBLEMA_H = 48


def atrasada(desde, agora, jornada):
    """A espera passou do limite, contada só dentro do horário de trabalho? Igual em web/demo/backend-demo.js."""
    return minutos_expediente(desde, agora, jornada) >= LIMITE_ATRASO_H * 60


def rotulo_horario(minutos):
    """Tarefa 10, etapa 8 (usuária de teste, 12/12: "escolho os dois na linha"): a espera contada só no horário dela,
    junto do tempo de relógio: "Espera há 2 dias, 3 h do seu horário". Igual em web/demo/backend-demo.js."""
    return ("%d min" % minutos if minutos < 60 else "%d h" % (minutos // 60)) + " do seu horário"


def com_horario(rotulo_relogio, minutos_horario):
    """Junta os dois tempos ("Espera há 2 dias, 2 h do seu horário"); quando dizem o mesmo ("Espera há 2 h" e
    "2 h do seu horário"), fica só o primeiro (revisor, 12/12 05h36). Devolve o complemento ou "" para não repetir."""
    h = rotulo_horario(minutos_horario)
    return "" if rotulo_relogio.replace("Espera há ", "") + " do seu horário" == h else h


def prazo_expediente(desde, horas, jornada):
    """Tarefa 11: o instante em que se completam `horas` de expediente (segunda a sexta, dentro da jornada) depois de
    `desde` ("AAAA-MM-DDTHH:MM"). Problema aberto tem 48 horas de expediente. Igual em web/demo/backend-demo.js."""
    a = datetime.strptime(desde[:16], "%Y-%m-%dT%H:%M")
    falta = horas * 60
    dia = a.replace(hour=0, minute=0)
    for _ in range(400):
        if dia.weekday() < 5:
            de = (a - dia).total_seconds() // 60 if dia.date() == a.date() else 0
            for j_ini, j_fim in janelas(jornada):
                ini = max(j_ini, de)
                livre = j_fim - ini
                if livre <= 0:
                    continue
                if falta <= livre:
                    return (dia + timedelta(minutes=ini + falta)).strftime("%Y-%m-%dT%H:%M")
                falta -= livre
        dia += timedelta(days=1)
    raise ValueError("Jornada sem horário de trabalho.")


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


def espera_aproximada(desde, agora):
    """Tarefa 10, etapa 7: espera marcada à mão (o cliente escreveu no WhatsApp e a vendedora marcou depois) não tem a
    hora exata da mensagem; a linha diz "Espera há cerca de 2 h". Igual em web/demo/backend-demo.js (ESPERA)."""
    r = espera_real(desde, agora)
    if r["minutos"] < 60:
        return {"minutos": r["minutos"], "rotulo": "Espera há menos de 1 h"}
    return {"minutos": r["minutos"], "rotulo": r["rotulo"].replace("Espera há ", "Espera há cerca de ", 1)}


def da_conversa(mensagens):
    """Recebe as mensagens em ordem (cada uma com "quando" e "minha"). Devolve (desde, seguidas): a primeira mensagem
    do cliente depois da minha última resposta (ou a primeira de todas, se nunca respondi) e quantas vieram seguidas."""
    ultima_minha = max((i for i, m in enumerate(mensagens) if m["minha"]), default=-1)
    dele = [m for m in mensagens[ultima_minha + 1:] if not m["minha"]]
    return (dele[0]["quando"] if dele else None), len(dele)


def tempos_de_resposta(mensagens, ini, ate, jornada):
    """Tarefa 6, etapa 4: minutos de expediente da primeira mensagem do cliente (depois da minha última) até a minha
    resposta, para cada resposta dada entre ini e ate (datas). Recebe as mensagens de uma conversa em ordem. A espera
    marcada à mão não é mensagem: fica de fora (regra da equipe de 08/12). Igual na demonstração (ESPERA)."""
    saida, desde = [], None
    for m in mensagens:
        if not m["minha"]:
            desde = desde or m["quando"]
        elif desde:
            if ini <= m["quando"][:10] <= ate:
                saida.append(minutos_expediente(desde, m["quando"], jornada))
            desde = None
    return saida


def mediana(valores):
    """O tempo do meio: metade das respostas saiu mais rápido. Com número par, a média dos dois do meio, para baixo."""
    v = sorted(valores)
    if not v:
        return None
    meio = len(v) // 2
    return v[meio] if len(v) % 2 else (v[meio - 1] + v[meio]) // 2


def rotulo_tempo(minutos):
    """"40 min", "8 h": horas de expediente com o meio para cima."""
    return "%d min" % minutos if minutos < 60 else "%d h" % ((minutos + 30) // 60)
