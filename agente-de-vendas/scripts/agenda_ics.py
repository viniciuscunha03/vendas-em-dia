#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
agenda_ics.py: lê um arquivo de agenda (.ics) e lista os eventos de um dia ou de uma semana.

É o plano B para quando a empresa não tem a agenda conectada ao agente: o vendedor
exporta a agenda (Google Agenda, Outlook ou outra) como arquivo .ics, salva na
pasta do projeto e o agente lê por aqui.

Este script só lê. Ele não cria, não muda e não apaga evento nenhum.

O que ele trata:
  - horários no fuso America/Sao_Paulo (padrão), mesmo que o arquivo venha em outro fuso ou em UTC;
  - eventos de dia inteiro;
  - eventos recorrentes simples: todo dia, toda semana (com dias da semana), todo mês
    e todo ano, com intervalo, data final, número de repetições e datas de exceção.
Repetições mais complicadas (por exemplo "toda segunda terça-feira do mês") geram um
aviso para conferir direto na agenda.

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python muito antigo
    ZoneInfo = None

FUSO_PADRAO = "America/Sao_Paulo"
DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
               "sexta-feira", "sábado", "domingo"]
_BYDAY = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
MAX_DESCRICAO = 300
MAX_PASSOS = 20000


class ErroAgenda(Exception):
    """Erro com mensagem pronta para uma pessoa leiga ler."""


def obter_fuso(nome: str):
    """Devolve o fuso pedido. Sem a base de fusos, usa UTC-3 fixo para São Paulo."""
    if ZoneInfo is not None:
        try:
            return ZoneInfo(nome)
        except Exception:
            pass
    if nome in (FUSO_PADRAO, "Brazil/East", "E. South America Standard Time"):
        return timezone(timedelta(hours=-3), "America/Sao_Paulo")
    if nome.upper() in ("UTC", "GMT", "Z"):
        return timezone.utc
    return None


def ler_data(texto: str) -> date:
    s = str(texto).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        partes = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if not m:
            raise ErroAgenda(f'Data inválida: "{s}". Use AAAA-MM-DD (2026-12-03) ou DD/MM/AAAA (03/12/2026).')
        partes = (int(m.group(3)), int(m.group(2)), int(m.group(1)))
    try:
        return date(*partes)
    except ValueError:
        raise ErroAgenda(f'Data inválida: "{s}". Esse dia não existe no calendário.') from None


# --------------------------------------------------------------------------- #
# Leitura do .ics
# --------------------------------------------------------------------------- #

def ler_arquivo(caminho: str) -> str:
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except FileNotFoundError:
        raise ErroAgenda(
            f'Arquivo de agenda não encontrado: "{caminho}". '
            "Exporte a agenda como arquivo .ics e salve na pasta do projeto."
        ) from None
    except OSError as e:
        raise ErroAgenda(f'Não consegui abrir "{caminho}": {e.strerror}.') from None
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1", errors="replace")


def desdobrar(texto: str) -> list:
    """No .ics, uma linha que começa com espaço continua a linha de cima."""
    linhas = []
    for bruta in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if bruta[:1] in (" ", "\t") and linhas:
            linhas[-1] += bruta[1:]
        elif bruta.strip():
            linhas.append(bruta)
    return linhas


def separar_linha(linha: str):
    """'DTSTART;TZID=America/Sao_Paulo:20261203T090000' -> (nome, parâmetros, valor)."""
    dentro_aspas = False
    corte = -1
    for i, c in enumerate(linha):
        if c == '"':
            dentro_aspas = not dentro_aspas
        elif c == ":" and not dentro_aspas:
            corte = i
            break
    if corte < 0:
        return linha.upper(), {}, ""
    cabeca, valor = linha[:corte], linha[corte + 1:]
    partes = re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)', cabeca)
    nome = partes[0].upper()
    params = {}
    for p in partes[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.upper()] = v.strip('"')
    return nome, params, valor


def texto_livre(valor: str) -> str:
    """Desfaz os escapes do .ics: \\n vira quebra de linha, \\, vira vírgula, \\; vira ponto e vírgula."""
    def troca(m):
        c = m.group(1)
        return "\n" if c in ("n", "N") else c
    return re.sub(r"\\(.)", troca, valor).strip()


def ler_momento(valor: str, params: dict, fuso_saida, avisos: list, onde: str):
    """Devolve (datetime no fuso de saída ou date, é_dia_inteiro)."""
    v = valor.strip()
    if params.get("VALUE", "").upper() == "DATE" or re.fullmatch(r"\d{8}", v):
        try:
            return date(int(v[0:4]), int(v[4:6]), int(v[6:8])), True
        except ValueError:
            raise ErroAgenda(f'Data inválida no arquivo de agenda ({onde}): "{v}".') from None
    m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?(Z)?", v)
    if not m:
        raise ErroAgenda(f'Horário inválido no arquivo de agenda ({onde}): "{v}".')
    try:
        dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                      int(m.group(4)), int(m.group(5)), int(m.group(6) or 0))
    except ValueError:
        raise ErroAgenda(f'Horário inválido no arquivo de agenda ({onde}): "{v}".') from None
    if m.group(7):
        return dt.replace(tzinfo=timezone.utc).astimezone(fuso_saida), False
    tzid = params.get("TZID")
    if tzid:
        fuso = obter_fuso(tzid)
        if fuso is None:
            aviso = (f'Fuso "{tzid}" não reconhecido. Os horários desse fuso foram lidos como horário de Brasília. '
                     "Confira na agenda.")
            if aviso not in avisos:
                avisos.append(aviso)
            fuso = fuso_saida
        return dt.replace(tzinfo=fuso).astimezone(fuso_saida), False
    # horário "flutuante": vale o horário local
    return dt.replace(tzinfo=fuso_saida), False


def ler_eventos(texto: str, fuso_saida, avisos: list) -> list:
    linhas = desdobrar(texto)
    if not any(l.strip().upper() == "BEGIN:VCALENDAR" for l in linhas[:5]):
        raise ErroAgenda(
            "Este arquivo não parece uma agenda no formato .ics. "
            'No Google Agenda: Configurações, Importar e exportar, Exportar. No Outlook: Salvar calendário.'
        )
    eventos = []
    atual = None
    nivel_interno = 0
    for linha in linhas:
        nome, params, valor = separar_linha(linha)
        if nome == "BEGIN" and valor.strip().upper() == "VEVENT":
            atual = {"props": {}, "exdates": [], "participantes": []}
            nivel_interno = 0
            continue
        if atual is None:
            continue
        if nome == "BEGIN":  # VALARM e outros blocos dentro do evento
            nivel_interno += 1
            continue
        if nome == "END" and valor.strip().upper() != "VEVENT":
            nivel_interno = max(0, nivel_interno - 1)
            continue
        if nome == "END":
            eventos.append(atual)
            atual = None
            continue
        if nivel_interno:
            continue
        if nome == "EXDATE":
            for parte in valor.split(","):
                if parte.strip():
                    atual["exdates"].append((parte.strip(), params))
        elif nome == "ATTENDEE":
            cn = params.get("CN") or re.sub(r"(?i)^mailto:", "", valor.strip())
            if cn and cn not in atual["participantes"]:
                atual["participantes"].append(cn)
        else:
            atual["props"].setdefault(nome, (params, valor))

    prontos = []
    for n, ev in enumerate(eventos, start=1):
        props = ev["props"]
        titulo = texto_livre(props.get("SUMMARY", ({}, ""))[1]) or "(sem título)"
        onde = f'evento "{titulo}"'
        if "DTSTART" not in props:
            avisos.append(f"Um evento sem data de início foi deixado de fora ({onde}).")
            continue
        inicio, dia_inteiro = ler_momento(props["DTSTART"][1], props["DTSTART"][0], fuso_saida, avisos, onde)
        if "DTEND" in props:
            fim, _ = ler_momento(props["DTEND"][1], props["DTEND"][0], fuso_saida, avisos, onde)
            if isinstance(fim, datetime) != isinstance(inicio, datetime):
                fim = None
        else:
            fim = None
        if fim is None:
            duracao = timedelta(days=1) if dia_inteiro else _duracao(props.get("DURATION", ({}, ""))[1])
        else:
            duracao = fim - inicio
        if duracao < timedelta(0):
            duracao = timedelta(0)
        recorrencia_id = None
        if "RECURRENCE-ID" in props:
            recorrencia_id, _ = ler_momento(props["RECURRENCE-ID"][1], props["RECURRENCE-ID"][0], fuso_saida, avisos, onde)
        exdatas = set()
        for v, par in ev["exdates"]:
            try:
                ex, _ = ler_momento(v, par, fuso_saida, avisos, onde)
                exdatas.add(ex)
            except ErroAgenda:
                continue
        prontos.append({
            "uid": props.get("UID", ({}, f"sem-uid-{n}"))[1].strip(),
            "titulo": titulo,
            "inicio": inicio, "duracao": duracao, "dia_inteiro": dia_inteiro,
            "local": texto_livre(props.get("LOCATION", ({}, ""))[1]),
            "descricao": texto_livre(props.get("DESCRIPTION", ({}, ""))[1]),
            "status": props.get("STATUS", ({}, ""))[1].strip().upper(),
            "rrule": props.get("RRULE", ({}, ""))[1].strip(),
            "exdatas": exdatas,
            "recorrencia_id": recorrencia_id,
            "participantes": ev["participantes"],
        })
    return prontos


def _duracao(valor: str) -> timedelta:
    m = re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", valor.strip().upper())
    if not m or not valor.strip():
        return timedelta(0)
    w, d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


# --------------------------------------------------------------------------- #
# Recorrência simples
# --------------------------------------------------------------------------- #

def _somar_meses(d, n: int):
    total = d.year * 12 + (d.month - 1) + n
    ano, mes = total // 12, total % 12 + 1
    try:
        return d.replace(year=ano, month=mes)
    except ValueError:
        return None  # dia 31 em mês de 30: essa repetição não existe


def ocorrencias(ev: dict, limite_fim: date, fuso_saida, avisos: list) -> list:
    """Lista os inícios do evento até limite_fim (inclusive). Sem repetição, devolve só o início."""
    inicio = ev["inicio"]
    if not ev["rrule"]:
        return [inicio]
    regra = {}
    for parte in ev["rrule"].split(";"):
        if "=" in parte:
            k, v = parte.split("=", 1)
            regra[k.upper()] = v
    freq = regra.get("FREQ", "").upper()
    nao_tratado = [k for k in regra if k not in ("FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "WKST")]
    byday = [d for d in regra.get("BYDAY", "").upper().split(",") if d]
    if freq not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY") or nao_tratado \
            or any(d not in _BYDAY for d in byday) or (byday and freq != "WEEKLY"):
        avisos.append(
            f'O evento "{ev["titulo"]}" tem uma repetição que eu não sei calcular. '
            "Só mostrei a primeira data. Confira as outras direto na agenda."
        )
        return [inicio]
    try:
        intervalo = max(1, int(regra.get("INTERVAL", "1")))
        contagem = int(regra["COUNT"]) if "COUNT" in regra else None
    except ValueError:
        avisos.append(f'O evento "{ev["titulo"]}" tem uma repetição com número inválido. Só mostrei a primeira data.')
        return [inicio]
    ate = None
    if "UNTIL" in regra:
        try:
            ate, _ = ler_momento(regra["UNTIL"], {}, fuso_saida, avisos, f'evento "{ev["titulo"]}"')
        except ErroAgenda:
            ate = None

    def dia_de(x):
        return x.date() if isinstance(x, datetime) else x

    def passou(x) -> bool:
        if dia_de(x) > limite_fim:
            return True
        if ate is None:
            return False
        if isinstance(ate, datetime) and isinstance(x, datetime):
            return x > ate
        return dia_de(x) > dia_de(ate)

    saida = []
    feitas = 0
    passos = 0

    def registrar(x) -> bool:
        """Devolve False quando é hora de parar."""
        nonlocal feitas
        if passou(x):
            return False
        if contagem is not None and feitas >= contagem:
            return False
        feitas += 1
        saida.append(x)
        return True

    if freq == "WEEKLY":
        dias = sorted({_BYDAY[d] for d in byday}) or [dia_de(inicio).weekday()]
        segunda = inicio - timedelta(days=dia_de(inicio).weekday())
        semana = 0
        while passos < MAX_PASSOS:
            parou = False
            for wd in dias:
                passos += 1
                x = segunda + timedelta(weeks=semana * intervalo, days=wd)
                if x < inicio:
                    continue
                if not registrar(x):
                    parou = True
                    break
            if parou:
                break
            semana += 1
    else:
        k = 0
        while passos < MAX_PASSOS:
            passos += 1
            if freq == "DAILY":
                x = inicio + timedelta(days=k * intervalo)
            elif freq == "MONTHLY":
                x = _somar_meses(inicio, k * intervalo)
            else:
                x = _somar_meses(inicio, 12 * k * intervalo)
            k += 1
            if x is None:
                if dia_de(_somar_meses(inicio.replace(day=1), (k - 1) * intervalo * (12 if freq == "YEARLY" else 1))) > limite_fim:
                    break
                continue
            if not registrar(x):
                break
    return saida


# --------------------------------------------------------------------------- #
# Listagem
# --------------------------------------------------------------------------- #

def listar(caminho: str, inicio: date, fim: date, fuso_nome: str = FUSO_PADRAO) -> dict:
    """Lista os eventos entre inicio e fim (inclusive), em ordem de horário."""
    fuso = obter_fuso(fuso_nome)
    if fuso is None:
        raise ErroAgenda(f'Fuso horário desconhecido: "{fuso_nome}". O padrão é {FUSO_PADRAO}.')
    avisos = []
    eventos = ler_eventos(ler_arquivo(caminho), fuso, avisos)

    # Ocorrências alteradas à mão (RECURRENCE-ID) substituem a data original da série.
    alteradas = {}
    for ev in eventos:
        if ev["recorrencia_id"] is not None:
            alteradas.setdefault(ev["uid"], set()).add(ev["recorrencia_id"])

    def toca_periodo(ini, dur, dia_inteiro) -> bool:
        if dia_inteiro:
            ultimo = ini + max(dur, timedelta(days=1)) - timedelta(days=1)
            return ini <= fim and ultimo >= inicio
        fim_ev = ini + dur
        d_ini, d_fim = ini.date(), fim_ev.date()
        if dur > timedelta(0) and fim_ev.time() == time(0, 0):
            d_fim -= timedelta(days=1)
        return d_ini <= fim and d_fim >= inicio

    saida = []
    cancelados = 0
    for ev in eventos:
        if ev["status"] == "CANCELLED":
            if toca_periodo(ev["inicio"], ev["duracao"], ev["dia_inteiro"]):
                cancelados += 1
            continue
        if ev["recorrencia_id"] is not None:
            lista = [ev["inicio"]]
        else:
            lista = ocorrencias(ev, fim, fuso, avisos)
        for oc in lista:
            if ev["recorrencia_id"] is None:
                if oc in ev["exdatas"] or oc in alteradas.get(ev["uid"], ()):
                    continue
            if not toca_periodo(oc, ev["duracao"], ev["dia_inteiro"]):
                continue
            fim_oc = oc + ev["duracao"]
            if ev["dia_inteiro"]:
                item_inicio, item_fim = oc.isoformat(), (fim_oc - timedelta(days=1)).isoformat()
                hora_ini = hora_fim = None
                dia = oc
            else:
                item_inicio, item_fim = oc.isoformat(timespec="minutes"), fim_oc.isoformat(timespec="minutes")
                hora_ini, hora_fim = oc.strftime("%H:%M"), fim_oc.strftime("%H:%M")
                dia = oc.date()
            descricao = ev["descricao"]
            if len(descricao) > MAX_DESCRICAO:
                descricao = descricao[:MAX_DESCRICAO].rstrip() + " (...)"
            saida.append({
                "data": dia.isoformat(),
                "dia_da_semana": DIAS_SEMANA[dia.weekday()],
                "hora_inicio": hora_ini,
                "hora_fim": hora_fim,
                "dia_inteiro": ev["dia_inteiro"],
                "titulo": ev["titulo"],
                "local": ev["local"],
                "participantes": ev["participantes"],
                "descricao": descricao,
                "recorrente": bool(ev["rrule"]) or ev["recorrencia_id"] is not None,
                "situacao": "a confirmar" if ev["status"] == "TENTATIVE" else "confirmado",
                "inicio": item_inicio,
                "fim": item_fim,
                "uid": ev["uid"],
            })
    saida.sort(key=lambda e: (e["data"], 0 if e["dia_inteiro"] else 1, e["hora_inicio"] or "", e["titulo"]))
    if cancelados:
        avisos.append(f"{cancelados} evento(s) cancelado(s) no período ficaram de fora da lista.")
    return {
        "periodo": {"inicio": inicio.isoformat(), "fim": fim.isoformat()},
        "fuso": fuso_nome,
        "origem": "arquivo .ics exportado. Pode estar desatualizado: vale a data em que foi exportado.",
        "total": len(saida),
        "eventos": saida,
        "avisos": avisos,
    }


def semana_de(d: date):
    """Segunda a domingo da semana que contém o dia d."""
    segunda = d - timedelta(days=d.weekday())
    return segunda, segunda + timedelta(days=6)


def hoje_no_fuso(fuso_nome: str) -> date:
    fuso = obter_fuso(fuso_nome)
    if fuso is None:
        raise ErroAgenda(f'Fuso horário desconhecido: "{fuso_nome}". O padrão é {FUSO_PADRAO}.')
    return datetime.now(fuso).date()


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="agenda_ics.py",
        description=(
            "Lê um arquivo de agenda (.ics) e lista, em JSON, os eventos de um dia ou de uma semana "
            "(segunda a domingo), no horário de Brasília. Só lê: não muda a agenda."
        ),
        epilog=(
            "Exemplos:\n"
            "  python3 scripts/agenda_ics.py agenda/agenda.ics --hoje\n"
            "  python3 scripts/agenda_ics.py agenda/agenda.ics --dia 03/12/2026\n"
            "  python3 scripts/agenda_ics.py agenda/agenda.ics --semana 2026-12-03\n\n"
            "Como exportar: no Google Agenda, Configurações, Importar e exportar, Exportar.\n"
            "O arquivo mostra a agenda do momento em que foi exportado. Exporte de novo para atualizar."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("arquivo", help="arquivo .ics exportado da agenda")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dia", metavar="DATA", help="lista os eventos deste dia (AAAA-MM-DD ou DD/MM/AAAA)")
    g.add_argument("--semana", metavar="DATA", help="lista a semana (segunda a domingo) que contém este dia")
    g.add_argument("--hoje", action="store_true", help="lista os eventos de hoje (é o padrão)")
    g.add_argument("--esta-semana", action="store_true", help="lista a semana atual, de segunda a domingo")
    p.add_argument("--fuso", default=FUSO_PADRAO, metavar="FUSO", help=f"fuso dos horários mostrados (padrão: {FUSO_PADRAO})")
    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        if args.semana:
            ini, fim = semana_de(ler_data(args.semana))
        elif args.esta_semana:
            ini, fim = semana_de(hoje_no_fuso(args.fuso))
        elif args.dia:
            ini = fim = ler_data(args.dia)
        else:
            ini = fim = hoje_no_fuso(args.fuso)
        print(json.dumps(listar(args.arquivo, ini, fim, args.fuso), ensure_ascii=False, indent=2))
        return 0
    except ErroAgenda as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
