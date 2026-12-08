#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plano_do_dia.py: monta o plano do dia do vendedor (o "Meu dia") e traduz o resumo que a tela devolve.

Dois comandos:
  montar    junta o que os outros scripts já geraram (lista do dia, resumo do dia com os retornos, agenda,
            combinados das fichas, mensagens redigidas, "para saber hoje" e placar) e a jornada da ficha da
            empresa, e grava saidas/plano-do-dia-AAAA-MM-DD.json no formato que a tela Meu dia lê
            (formato em implantacao/meu-dia.md). As regras de encaixe e de prioridade ficam aqui, em Python.
            A tela só reencaixa quando a pessoa reorganiza.
  traduzir  lê o resumo que a tela copia ("Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2.") e devolve,
            para cada número de ação, o cliente (no modo protegido, só o código), o motivo do registro e o que
            preparar. Não grava nada.

Regras de encaixe (horários em passos de 5 minutos):
  - ocupam horário: o almoço e todo compromisso da agenda (fixo, nunca se move);
  - "preparar" termina até 15 min antes do compromisso; "registrar a reunião" começa no fim dela;
  - "fechar o dia" fica 30 min antes do fim da jornada;
  - os contatos entram por prioridade, cada bloco no primeiro horário livre em que cabe inteiro, a partir da hora
    em que o plano é gerado: retornos atrasados, combinados nossos, retornos de hoje, propostas, clientes parados
    (em blocos de até 5; o primeiro é "hoje", os outros "se der tempo");
  - o que não cabe até o fim da jornada entra mesmo assim, no fim, e a tela mostra em "Não coube hoje".

No modo protegido o plano usa só o código do cliente (C0042) e o marcador {nome} nas mensagens: o nome e o telefone
entram só na hora de montar a tela (meu_dia.py), a partir da pasta privado. Este script não lê a pasta privado.
Nenhum CPF ou CNPJ entra no plano: campo de documento é descartado e número com formato de documento vira
"(dado omitido)", com aviso.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402

VERSAO = 1
PASSO = 5
JORNADA_PADRAO = ("08:00", "18:00")
ALMOCO_PADRAO = ("12:00", "13:00")
CONFIG_PAINEL = os.path.join("painel", "config.json")
OMITIDO = "(dado omitido)"
CHAVES_DE_DOCUMENTO = {"numerodocumento", "documento", "cpf", "cnpj", "cpfcnpj", "cpf_cnpj", "numero_documento"}
CHAVES_DE_TELEFONE = {"telefone", "celular", "whatsapp", "fone"}
_RE_ONZE = re.compile(r"(?<!\d)\d{11}(?!\d)")
_RE_HORA = re.compile(r"([01]?\d|2[0-3])[:h]([0-5]\d)")
_RE_CODIGO = re.compile(r"^C\d{4,}$")

# duração de cada ação, em minutos (implantacao/meu-dia.md, seção 3)
DURACAO = {"retorno_vencido": 5, "retorno_hoje": 10, "proposta_aberta": 10, "cliente_parado": 6, "contato": 10,
           "pos_reuniao": 10, "fechar_dia": 15}
PREPARAR = {"reuniao": 15, "ligacao": 10}
POR_BLOCO_DE_PARADOS = 5
CATEGORIAS_DE_CONTATO = {"retorno_vencido", "retorno_hoje", "proposta_aberta", "cliente_parado", "contato"}
MOTIVO_DO_REGISTRO = {"retorno_vencido": "retorno combinado", "retorno_hoje": "retorno combinado",
                      "proposta_aberta": "proposta em aberto", "cliente_parado": "cliente parado"}
NOMES_DO_RESULTADO = {"feito": "Feitos", "sem_resposta": "Sem resposta", "amanha": "Adiados para amanhã",
                      "pendente": "Ainda pendentes"}


# --------------------------------------------------------------------------- utilidades

def minutos(hhmm: str) -> int:
    m = _RE_HORA.fullmatch(str(hhmm or "").strip())
    if not m:
        raise ValueError(hhmm)
    return int(m.group(1)) * 60 + int(m.group(2))


def hh(m: int) -> str:
    m = max(0, int(m))
    return f"{m // 60:02d}:{m % 60:02d}"


def teto(m: int) -> int:
    return -(-int(m) // PASSO) * PASSO


def piso(m: int) -> int:
    return int(m) // PASSO * PASSO


def txt(v) -> str:
    return "" if v is None or isinstance(v, (dict, list)) else str(v).strip()


def lista_de(dados, chave):
    return [x for x in dados.get(chave, []) if isinstance(x, dict)] if isinstance(dados, dict) and isinstance(dados.get(chave), list) else []


def maiuscula(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def data_curta(valor) -> str:
    try:
        return vc.ler_data(valor).strftime("%d/%m")
    except Exception:
        return txt(valor)


def data_br(valor) -> str:
    try:
        return vc.fmt_data(vc.ler_data(valor))
    except Exception:
        return txt(valor)


def _cpf_valido(digitos: str) -> bool:
    if len(set(digitos)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(d) * (tamanho + 1 - i) for i, d in enumerate(digitos[:tamanho]))
        if (soma * 10) % 11 % 10 != int(digitos[tamanho]):
            return False
    return True


class Limpeza:
    """Tira CPF e CNPJ de tudo o que entra no plano."""

    def __init__(self):
        self.omitidos = 0

    def texto(self, valor: str, telefone: bool = False) -> str:
        novo, n = vc._RE_DOCUMENTO.subn(OMITIDO, valor)
        self.omitidos += n
        if not telefone:
            def troca(m):
                if _cpf_valido(m.group(0)):
                    self.omitidos += 1
                    return OMITIDO
                return m.group(0)
            novo = _RE_ONZE.sub(troca, novo)
        return novo

    def tudo(self, valor, chave: str = ""):
        if isinstance(valor, dict):
            limpo = {}
            for k, v in valor.items():
                if re.sub(r"[^a-z_]", "", str(k).lower()) in CHAVES_DE_DOCUMENTO:
                    if v not in (None, "", [], {}):
                        self.omitidos += 1
                    continue
                limpo[k] = self.tudo(v, str(k).lower())
            return limpo
        if isinstance(valor, list):
            return [self.tudo(v, chave) for v in valor]
        if isinstance(valor, str):
            return self.texto(valor, telefone=chave in CHAVES_DE_TELEFONE)
        return valor


def ler_entrada(caminho, nome: str, limpeza: Limpeza, avisos: list):
    """JSON limpo, ou None (com aviso) se não veio, não existe ou está quebrado."""
    if not caminho:
        return None
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            dados = json.load(f)
    except FileNotFoundError:
        avisos.append(aviso(f"Faltou o arquivo de {nome}", f"Não encontrei o arquivo de {nome}. O plano saiu sem essa parte."))
        return None
    except (OSError, ValueError):
        avisos.append(aviso(f"Arquivo de {nome} com problema", f"Não consegui ler o arquivo de {nome}. O plano saiu sem essa parte."))
        return None
    if not isinstance(dados, dict):
        avisos.append(aviso(f"Arquivo de {nome} com problema", f"O arquivo de {nome} não está no formato esperado. O plano saiu sem essa parte."))
        return None
    return limpeza.tudo(dados)


def aviso(titulo: str, detalhe: str = "") -> dict:
    return {"titulo": titulo, "detalhe": detalhe}


def ler_intervalo(texto: str, nome: str):
    horas = _RE_HORA.findall(str(texto or ""))
    if len(horas) != 2:
        raise vc.ErroVendas(f'Não entendi {nome} "{texto}". Escreva assim: 08:00-18:00.')
    ini, fim = (int(h) * 60 + int(m) for h, m in horas)
    if fim <= ini:
        raise vc.ErroVendas(f'Em {nome}, o fim ({hh(fim)}) precisa ser depois do começo ({hh(ini)}).')
    return ini, fim


def id_do_cliente(contato_id: str, cliente: str) -> str:
    """Identificador estável no dia. Nunca documento: o código do cliente ou um resumo do nome."""
    cid = re.sub(r"[^A-Za-z0-9_-]", "", txt(contato_id))
    if cid:
        return cid
    return "n" + hashlib.sha256(vc.normalizar_texto(cliente).encode("utf-8")).hexdigest()[:10]


def ler_config_painel(caminho: str) -> dict:
    """Só duas opções da aparência valem aqui: mostrar telefone e mostrar cidade."""
    cfg = {"mostrar_telefone": True, "mostrar_cidade": True}
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        for chave in cfg:
            if isinstance(dados.get(chave), bool):
                cfg[chave] = dados[chave]
    except (OSError, ValueError, AttributeError):
        pass
    return cfg


# --------------------------------------------------------------------------- encaixe

class Grade:
    """Horários ocupados do dia, para encaixar cada bloco no primeiro horário livre em que cabe inteiro."""

    def __init__(self, base: int, fim: int):
        self.base, self.fim, self.ocup = base, fim, []

    def ocupar(self, ini: int, fim: int):
        if fim > ini:
            self.ocup.append((ini, fim))

    def primeiro_livre(self, desde: int, dur: int):
        t, bate = max(desde, self.base), True
        while bate:
            bate = False
            for a, b in self.ocup:
                if t < b and t + dur > a:
                    t, bate = b, True
        return t if t + dur <= self.fim else None


def bloco_de_itens(bid, categoria, titulo, itens):
    return {"id": bid, "tipo": "sugestao", "categoria": categoria, "titulo": titulo, "inicio": None, "itens": itens}


def item(iid, titulo, motivo, prioridade, dur, selo="", detalhe=None, mensagem=None):
    it = {"id": iid, "n": 0, "titulo": titulo, "motivo": motivo, "prioridade": prioridade, "duracao_min": dur}
    if selo:
        it["selo"] = selo
    if detalhe:
        it["detalhe"] = {k: v for k, v in detalhe.items() if v}
        if not it["detalhe"]:
            del it["detalhe"]
    if mensagem:
        it["mensagem"] = {"texto": mensagem}
    return it


def acao(bid, categoria, titulo, motivo, prioridade, dur, tipo="sugestao", detalhe=None, mensagem=None):
    b = {"id": bid, "tipo": tipo, "categoria": categoria, "titulo": titulo, "inicio": None, "n": 0, "motivo": motivo,
         "prioridade": prioridade, "duracao_min": dur}
    if detalhe:
        d = {k: v for k, v in detalhe.items() if v}
        if d:
            b["detalhe"] = d
    if mensagem:
        b["mensagem"] = {"texto": mensagem}
    return b


def duracao_do_bloco(b) -> int:
    if b["tipo"] == "fixo":
        return minutos(b["fim"]) - minutos(b["inicio"])
    if "itens" in b:
        return teto(sum(i["duracao_min"] for i in b["itens"] if i.get("estado", "pendente") == "pendente"))
    return teto(b["duracao_min"]) if b.get("estado", "pendente") == "pendente" else 0


def _atraso(dias) -> str:
    return vc.plural(dias, "dia", "dias") + " de atraso" if isinstance(dias, int) and dias > 0 else ""


def montar_plano(opcoes: dict) -> dict:
    """Monta o plano. Devolve o dicionário no formato da tela, sem gravar."""
    limpeza, avisos = Limpeza(), []
    hoje = vc.ler_data(opcoes["hoje"])
    gerado = minutos(opcoes["hora"])
    entradas = {nome: ler_entrada(opcoes.get(nome), rotulo, limpeza, avisos) for nome, rotulo in (
        ("lista", "lista do dia"), ("resumo", "resumo do dia"), ("agenda", "agenda"), ("pendencias", "combinados das fichas"),
        ("mensagens", "mensagens"), ("para_saber", "para saber hoje"), ("placar", "placar"))}
    lista, resumo, agenda = entradas["lista"], entradas["resumo"], entradas["agenda"]
    cfg = ler_config_painel(opcoes.get("config") or CONFIG_PAINEL)

    # jornada e almoço, da ficha da empresa
    if opcoes.get("jornada"):
        j_ini, j_fim = ler_intervalo(opcoes["jornada"], "a jornada")
    else:
        j_ini, j_fim = minutos(JORNADA_PADRAO[0]), minutos(JORNADA_PADRAO[1])
        avisos.append(aviso("Horário de trabalho padrão", "A ficha da empresa não informou o horário de trabalho. "
                            f"O plano usou {JORNADA_PADRAO[0]} às {JORNADA_PADRAO[1]}, com almoço de "
                            f"{ALMOCO_PADRAO[0]} às {ALMOCO_PADRAO[1]}."))
    almoco = None
    if (opcoes.get("almoco") or "").strip().lower() in ("sem", "nao", "não", "nenhum"):
        almoco = None
    elif opcoes.get("almoco"):
        almoco = ler_intervalo(opcoes["almoco"], "o almoço")
    else:
        almoco = (minutos(ALMOCO_PADRAO[0]), minutos(ALMOCO_PADRAO[1]))
    base = max(j_ini, teto(gerado))
    grade = Grade(base, j_fim)
    if almoco:
        grade.ocupar(*almoco)

    # o que já foi registrado hoje, para o plano gerado de novo no meio do dia
    registrados = {}
    for c in lista_de(resumo, "contatos_do_periodo"):
        if txt(c.get("data_contato")) == hoje.isoformat():
            chave = id_do_cliente(c.get("contato_id"), c.get("cliente"))
            registrados[chave] = "feito" if vc.normalizar_texto(c.get("respondeu")) == "sim" else "sem_resposta"

    # mensagens redigidas, ligadas ao cliente pelo código
    mensagens = {}
    for m in lista_de(entradas["mensagens"], "mensagens"):
        if txt(m.get("texto")):
            mensagens.setdefault(id_do_cliente(m.get("contato_id"), m.get("cliente")), txt(m.get("texto")))

    blocos, vistos = [], set()

    def cliente_item(prefixo, reg, motivo, prioridade, categoria, selo="", combinado="", historico=""):
        chave = id_do_cliente(reg.get("contato_id"), reg.get("cliente"))
        detalhe = {"combinado": combinado, "historico": historico}
        if cfg["mostrar_telefone"]:
            detalhe["telefone"] = txt(reg.get("telefone"))
        if cfg["mostrar_cidade"]:
            detalhe["cidade"] = txt(reg.get("cidade"))
        it = item(f"{prefixo}-{chave}", txt(reg.get("cliente")) or txt(reg.get("contato_id")) or "Cliente sem nome", motivo,
                  prioridade, DURACAO[categoria], selo=selo, detalhe=detalhe, mensagem=mensagens.get(chave))
        if chave in registrados:
            it["estado"] = registrados[chave]
        return chave, it

    def historico_da_lista(reg):
        frase = txt(reg.get("frase"))
        partes = frase.split("; ", 1)
        resto = partes[1] if len(partes) == 2 else (frase if reg.get("motivo") == "cliente parado" else "")
        return maiuscula(resto) + "." if resto else ""

    por_cliente_da_lista = {id_do_cliente(r.get("contato_id"), r.get("cliente")): r for r in lista_de(lista, "lista")}

    # limite de contatos do dia: o da lista (aba Config) ou o da ficha, se for menor
    itens_da_lista = lista_de(lista, "lista")
    limite = opcoes.get("max_contatos")
    if limite is not None and limite < len(itens_da_lista):
        cortados = len(itens_da_lista) - limite
        itens_da_lista = itens_da_lista[:limite]
        avisos.append(aviso(f"{vc.plural(cortados, 'contato ficou', 'contatos ficaram')} fora pelo limite",
                            f"O limite de {limite} contatos por dia da ficha deixou {cortados} da lista de hoje fora do plano. "
                            "Eles voltam nas próximas listas."))

    # 1. retornos combinados (resumo do dia; a lista completa o que faltar)
    vencidos, de_hoje = [], []
    for r in lista_de(resumo, "retornos_vencidos"):
        reg = dict(por_cliente_da_lista.get(id_do_cliente(r.get("contato_id"), r.get("cliente")), {}), **r)
        chave, it = cliente_item("c", reg, f"Retorno combinado para {data_curta(r.get('data_proximo_contato'))}", "urgente",
                                 "retorno_vencido", selo=_atraso(r.get("dias_de_atraso")), combinado=txt(r.get("proximo_passo")),
                                 historico=historico_da_lista(reg))
        if chave not in vistos:
            vistos.add(chave)
            vencidos.append(it)
    for r in lista_de(resumo, "retornos_de_hoje"):
        reg = dict(por_cliente_da_lista.get(id_do_cliente(r.get("contato_id"), r.get("cliente")), {}), **r)
        passo = txt(r.get("proximo_passo"))
        chave, it = cliente_item("c", reg, passo if passo and len(passo.split()) <= 6 else "Retorno combinado para hoje", "hoje",
                                 "retorno_hoje", combinado=passo, historico=historico_da_lista(reg))
        if chave not in vistos:
            vistos.add(chave)
            de_hoje.append(it)
    for r in itens_da_lista:
        if r.get("motivo") != "retorno combinado":
            continue
        atraso = r.get("dias_de_atraso_do_retorno")
        venceu = isinstance(atraso, int) and atraso > 0
        chave, it = cliente_item("c", r, f"Retorno combinado para {data_curta(r.get('data_proximo_contato'))}" if venceu
                                 else "Retorno combinado para hoje", "urgente" if venceu else "hoje",
                                 "retorno_vencido" if venceu else "retorno_hoje", selo=_atraso(atraso),
                                 combinado=txt(r.get("proximo_passo")), historico=historico_da_lista(r))
        if chave not in vistos:
            vistos.add(chave)
            (vencidos if venceu else de_hoje).append(it)

    # 2. combinados nossos das fichas, vencidos ou que vencem hoje
    comb_venc, comb_hoje = [], []
    for c in lista_de(entradas["pendencias"], "itens"):
        if vc.normalizar_texto(c.get("quem_deve")) not in ("nos", "nós") or c.get("situacao") not in ("vencido", "vence hoje"):
            continue
        venceu = c.get("situacao") == "vencido"
        chave = id_do_cliente(c.get("contato_id"), c.get("cliente"))
        reg = dict(por_cliente_da_lista.get(chave, {}), **c)
        _, it = cliente_item(f"k{re.sub(r'[^A-Za-z0-9]', '', txt(c.get('codigo')))}", reg,
                             f"Combinado para {data_curta(c.get('prazo'))}" if venceu else "Combinado para hoje",
                             "urgente" if venceu else "hoje", "contato", selo=_atraso(c.get("dias_de_atraso")) if venceu else "",
                             combinado=txt(c.get("texto")), historico=historico_da_lista(reg))
        (comb_venc if venceu else comb_hoje).append(it)

    # 3. propostas e clientes parados, na ordem da lista
    propostas, parados = [], []
    for r in itens_da_lista:
        chave = id_do_cliente(r.get("contato_id"), r.get("cliente"))
        if chave in vistos:
            continue
        if r.get("motivo") == "proposta em aberto":
            dias = r.get("proposta_dias_em_aberto")
            mot = f"Proposta em aberto há {vc.plural(dias, 'dia', 'dias')}" if isinstance(dias, int) else "Proposta em aberto"
            _, it = cliente_item("c", r, mot, "hoje", "proposta_aberta", historico=maiuscula(txt(r.get("frase"))) + ".")
            propostas.append(it)
        elif r.get("motivo") == "cliente parado":
            dias = r.get("dias_sem_pedido")
            mot = f"Sem pedido há {vc.plural(dias, 'dia', 'dias')}" if isinstance(dias, int) else "Cliente parado"
            _, it = cliente_item("c", r, mot, "hoje", "cliente_parado", historico=historico_da_lista(r))
            if r.get("atingiu_limite_sem_resposta"):
                it.setdefault("detalhe", {})["combinado"] = (f"Já são {r.get('contatos_seguidos_sem_resposta')} contatos sem resposta. "
                                                              "Vale decidir se encerra.")
            parados.append(it)
        else:
            continue
        vistos.add(chave)

    # 4. agenda: compromissos fixos, preparar antes e registrar depois
    fixos, preparos, depois = [], [], []
    tem_agenda = agenda is not None and not opcoes.get("sem_agenda")
    if not tem_agenda:
        avisos.append(aviso("Sem acesso à agenda", "O plano saiu sem os compromissos do dia. Os horários de reunião "
                            "não estão reservados."))
    else:
        if txt(agenda.get("origem")):
            avisos.append(aviso("Origem da agenda", maiuscula(txt(agenda.get("origem")))))
        for a in agenda.get("avisos", []) if isinstance(agenda.get("avisos"), list) else []:
            if txt(a):
                avisos.append(aviso("Aviso da agenda", txt(a)))
        k = 0
        for ev in lista_de(agenda, "eventos"):
            titulo = txt(ev.get("titulo")) or "Compromisso sem título"
            try:
                ini = minutos(ev.get("hora_inicio"))
            except ValueError:
                if titulo:
                    avisos.append(aviso("Compromisso de dia inteiro", titulo))
                continue
            try:
                fim = minutos(ev.get("hora_fim"))
            except ValueError:
                fim = ini + 30
                avisos.append(aviso("Compromisso sem hora de fim", f"{titulo}: o plano reservou 30 min."))
            if fim <= ini:
                fim = ini + PASSO
            k += 1
            local = txt(ev.get("local"))
            baixo = vc.normalizar_texto(titulo + " " + local)
            cat = "ligacao" if re.search(r"\b(ligacao|ligar|telefonema|telefone)\b", baixo) else "reuniao"
            fx = acao(f"f-{k}", cat, titulo, local, "hoje", fim - ini, tipo="fixo", detalhe={"local": local})
            fx["inicio"], fx["fim"] = hh(ini), hh(fim)
            fixos.append(fx)
            grade.ocupar(ini, fim)
            if ev.get("com_cliente") is False:
                continue
            nome_hora = "reunião" if cat == "reuniao" else "ligação"
            if ini > base:
                preparos.append((ini, acao(f"b-prep-{k}", "preparar_reuniao", f"Preparar {nome_hora} das {hh(ini)}", titulo, "hoje",
                                           PREPARAR[cat])))
                preparos[-1][1]["ate"] = hh(ini)
            if cat == "reuniao":
                depois.append((fim, acao(f"b-pos-{k}", "pos_reuniao", "Registrar a reunião", titulo, "hoje", DURACAO["pos_reuniao"])))

    # "para saber hoje": vai para a ficha do cliente ligado a ele; sem cliente, para o primeiro compromisso
    ps = entradas["para_saber"].get("para_saber") if isinstance(entradas["para_saber"], dict) else None
    if isinstance(ps, str):
        ps = {"texto": ps}
    texto_ps = txt(ps.get("texto")) if isinstance(ps, dict) else ""
    if texto_ps and txt(ps.get("origem")):
        texto_ps += f" Origem: {txt(ps.get('origem'))}."

    # encaixe: preparar, registrar e fechar nos horários deles; depois os contatos, por prioridade
    sem_lugar = []

    def colocar(b, desde, ate=None):
        dur = duracao_do_bloco(b)
        if dur == 0:
            b["inicio"] = hh(max(desde, base))
            return True
        t = grade.primeiro_livre(desde, dur)
        if t is None or (ate is not None and t + dur > ate):
            return False
        b["inicio"] = hh(t)
        grade.ocupar(t, t + dur)
        return True

    for ini, b in sorted(preparos, key=lambda x: x[0]):
        alvo = piso(ini - 15 - b["duracao_min"])
        if colocar(b, alvo, ini) or colocar(b, base, ini):
            blocos.append(b)
    for fim, b in sorted(depois, key=lambda x: x[0]):
        if colocar(b, fim):
            blocos.append(b)
        else:
            sem_lugar.append(b)
    fechar = acao("b-fechar", "fechar_dia", "Fechar o dia", "Colar o resumo na conversa", "hoje", DURACAO["fechar_dia"])
    if not colocar(fechar, max(j_ini, j_fim - 30)) and not colocar(fechar, base):
        sem_lugar.append(fechar)
    else:
        blocos.append(fechar)

    def colocar_contatos(bid, categoria, titulo, itens):
        if not itens:
            return
        b = bloco_de_itens(bid, categoria, titulo, itens)
        if colocar(b, base):
            blocos.append(b)
        else:
            sem_lugar.append(b)

    colocar_contatos("b-atrasados", "retorno_vencido", "Retornos atrasados", vencidos)
    colocar_contatos("b-combinados-atrasados", "contato", "Combinados atrasados", comb_venc)
    colocar_contatos("b-combinados-hoje", "contato", "Combinados de hoje", comb_hoje)
    colocar_contatos("b-retorno-hoje", "retorno_hoje", "Retornos de hoje", de_hoje)
    colocar_contatos("b-propostas", "proposta_aberta", "Propostas em aberto", propostas)
    nao_couberam = 0
    if parados:
        primeiro = parados[:POR_BLOCO_DE_PARADOS]
        # dia lotado: o primeiro bloco encolhe para o que cabe; o resto vira "se der tempo"
        while primeiro:
            b = bloco_de_itens("b-parados-1", "cliente_parado", "Clientes parados", primeiro)
            if colocar(b, base):
                blocos.append(b)
                break
            primeiro = primeiro[:-1]
        resto = parados[len(primeiro):]
        for it in resto:
            it["prioridade"] = "se_der_tempo"
        rodada = 1
        for i in range(0, len(resto), POR_BLOCO_DE_PARADOS):
            rodada += 1
            fatia = resto[i:i + POR_BLOCO_DE_PARADOS]
            b = bloco_de_itens(f"b-parados-{rodada}", "cliente_parado", "Clientes parados, mais uma rodada", fatia)
            if colocar(b, base):
                blocos.append(b)
            else:
                sem_lugar.append(b)
                nao_couberam += len(fatia)
    for b in sem_lugar:
        if b["categoria"] == "cliente_parado":
            continue
        nao_couberam += len(b.get("itens", [None]))
    if nao_couberam:
        avisos.append(aviso(f"{vc.plural(nao_couberam, 'ação não coube', 'ações não couberam')} no dia",
                            "Ficaram no fim, em \"Não coube hoje\", para você decidir: passar para amanhã ou reorganizar."))
    for b in sem_lugar:   # pedem o fim da jornada: a tela mostra em "Não coube hoje"
        b["inicio"] = hh(j_fim)
        blocos.append(b)

    todos = fixos + blocos
    todos.sort(key=lambda b: (minutos(b["inicio"]), 0 if b["tipo"] == "fixo" else 1, b["id"]))
    n = 0
    for b in todos:
        for it in (b["itens"] if "itens" in b else [b]):
            n += 1
            it["n"] = n
    if texto_ps:
        lugar = None
        cid = id_do_cliente(ps.get("contato_id"), "") if txt(ps.get("contato_id")) else ""
        for b in todos:
            for it in (b["itens"] if "itens" in b else [b]):
                if cid and it["id"].endswith("-" + cid):
                    lugar = lugar or it
        lugar = lugar or (fixos[0] if fixos else None)
        if lugar is not None:
            lugar.setdefault("detalhe", {})["para_saber"] = texto_ps
    for b in todos:
        if b.get("inicio") is None:
            b["inicio"] = hh(base)

    # avisos dos scripts
    if isinstance(lista, dict):
        for a in lista.get("avisos", []) if isinstance(lista.get("avisos"), list) else []:
            if txt(a):
                avisos.append(aviso("Aviso da lista do dia", txt(a)))
        res = lista.get("resumo") if isinstance(lista.get("resumo"), dict) else {}
        fora = res.get("ficaram_de_fora_pelo_limite")
        if isinstance(fora, int) and fora > 0:
            avisos.append(aviso(f"{vc.plural(fora, 'contato ficou', 'contatos ficaram')} para os próximos dias",
                                f"O limite de contatos do dia deixou {vc.plural(fora, 'cliente', 'clientes')} de fora. "
                                "A lista inteira está com o agente."))
        rec = (res.get("nao_entraram") or {}).get("recorte") if isinstance(res.get("nao_entraram"), dict) else None
        if isinstance(rec, int) and rec > 0:
            avisos.append(aviso(f"{vc.plural(rec, 'cliente parado', 'clientes parados')} fora pelo recorte",
                                "Ficaram de fora pela regra do recorte da aba Config (poucos pedidos e não são empresa)."))
    for texto in opcoes.get("avisos") or []:
        titulo, _, detalhe = str(texto).partition("|")
        if titulo.strip():
            avisos.append(aviso(limpeza.texto(titulo.strip()), limpeza.texto(detalhe.strip())))

    plano = {"versao": VERSAO, "empresa": txt(opcoes.get("empresa")) or "Empresa", "vendedor": txt(opcoes.get("vendedor")) or "Vendedor",
             "data": hoje.isoformat(), "gerado_em": hh(gerado),
             "agora": {"modo": "fixo", "hora": opcoes["agora_fixo"]} if opcoes.get("agora_fixo") else {"modo": "relogio"},
             "jornada": {"inicio": hh(j_ini), "fim": hh(j_fim)}, "blocos": todos}
    if almoco:
        plano["jornada"]["almoco"] = {"inicio": hh(almoco[0]), "fim": hh(almoco[1])}
    numeros = numeros_do_mes(entradas["placar"], opcoes.get("numeros"), avisos)
    if numeros:
        plano["numeros_do_mes"] = numeros
    plano = limpeza.tudo(plano)
    if limpeza.omitidos:
        avisos.append(aviso("Documento omitido", "Um número com formato de CPF ou CNPJ apareceu nos dados e não entrou no plano. "
                            "Avise a Lumina para achar de onde veio."))
    if avisos:
        plano["avisos"] = avisos
    return plano


def _numero(v, unidade="") -> str:
    if v is None:
        return "não medido"
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return txt(v)
    return vc.fmt_numero(v, 1) + "%" if unidade == "%" else vc.fmt_numero(v)


def numeros_do_mes(placar, escolhidos, avisos):
    """Os números do placar como vieram, só formatados. Nenhuma conta aqui."""
    if not isinstance(placar, dict) or not isinstance(placar.get("indicadores"), dict):
        return None
    for a in placar.get("avisos", []) if isinstance(placar.get("avisos"), list) else []:
        if txt(a):
            avisos.append(aviso("Aviso do placar", txt(a)))
    ind = placar["indicadores"]
    chaves = [c.strip() for c in (escolhidos or "").split(",") if c.strip()]
    if not chaves:
        chaves = list(ind)[:3]
        avisos.append(aviso("Números do mês sem escolha", "Os três números da empresa não foram informados. "
                            "Entraram os três primeiros que o sistema mede."))
    periodo = placar.get("periodo") if isinstance(placar.get("periodo"), dict) else {}
    titulo, texto_periodo = "Números do mês", ""
    try:
        ini = vc.ler_data(periodo.get("inicio"))
        titulo = f"Números de {vc.MESES[ini.month - 1]}"
        texto_periodo = f"De {data_br(periodo.get('inicio'))} a {data_br(periodo.get('fim'))}"
    except Exception:
        pass
    ref = ""
    comps = placar.get("comparacoes")
    if isinstance(comps, dict) and isinstance(comps.get("partida"), dict):
        ref = data_br(comps["partida"].get("referencia"))
    saida = []
    for c in chaves[:3]:
        x = ind.get(c)
        if not isinstance(x, dict):
            avisos.append(aviso("Número do placar não encontrado", f'O número "{c}" foi pedido, mas não está no placar gerado.'))
            continue
        un = txt(x.get("unidade"))
        p = x.get("partida")
        if isinstance(p, dict) and p.get("diferenca") is not None:
            dif = p["diferenca"]
            sinal = "+" if isinstance(dif, (int, float)) and not isinstance(dif, bool) and dif > 0 else ""
            comp = f"Partida{' em ' + ref if ref else ''}: {_numero(p.get('antes'), un)}. Diferença: {sinal}{_numero(dif)}."
        elif isinstance(p, dict):
            comp = f"Partida: {_numero(p.get('antes'), un)}. Diferença não calculada."
        else:
            comp = "A medição de partida ainda não foi guardada."
        saida.append({"nome": txt(x.get("rotulo")) or c, "valor": _numero(x.get("valor"), un), "unidade": "" if un == "%" else un,
                      "comparacao": comp, "definicao": txt(x.get("definicao"))})
    if not saida:
        return None
    return {"titulo": titulo, "periodo": texto_periodo, "numeros": saida}


# --------------------------------------------------------------------------- traduzir o resumo da tela

_RE_CABECALHO = re.compile(r"Resumo do meu dia,\s*(\d{1,2})/(\d{1,2}),\s*plano das\s*(\d{1,2}:\d{2})", re.I)


def proximo_dia_util(d):
    d = d + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def traduzir(plano: dict, texto: str) -> dict:
    """Liga cada número do resumo colado à ação do plano. Não grava nada."""
    acoes = {}
    for b in plano.get("blocos", []):
        for it in (b.get("itens") or [b]):
            if isinstance(it.get("n"), int):
                acoes[it["n"]] = (b, it)
    hoje = vc.ler_data(plano["data"])
    resultado = {"data_do_plano": plano["data"], "plano_das": plano.get("gerado_em"), "confere": True, "observacoes": [],
                 "proximo_dia_util": proximo_dia_util(hoje).isoformat(), "acoes": [], "numeros_desconhecidos": []}
    cab = _RE_CABECALHO.search(texto or "")
    if cab:
        dia, mes, hora = int(cab.group(1)), int(cab.group(2)), cab.group(3).zfill(5)
        if (dia, mes) != (hoje.day, hoje.month) or hora != plano.get("gerado_em"):
            resultado["confere"] = False
            resultado["observacoes"].append(f"O resumo é do plano de {dia:02d}/{mes:02d} das {hora}, e o plano guardado é de "
                                            f"{hoje.strftime('%d/%m')} das {plano.get('gerado_em')}. Peça um resumo novo da tela.")
    else:
        resultado["observacoes"].append("O resumo veio sem a primeira linha (data e hora do plano). Os números foram ligados ao "
                                        f"plano guardado de {hoje.strftime('%d/%m')} das {plano.get('gerado_em')}.")
    achados = {}
    for estado, rotulo in (("feito", r"Feitos?"), ("sem_resposta", r"Sem resposta"), ("amanha", r"Adiados? para amanh[ãa]"),
                           ("pendente", r"Ainda pendentes?")):
        m = re.search(rotulo + r"\s*:\s*([^.\n]*)", texto or "", re.I)
        if not m:
            continue
        for numero in re.findall(r"\d+", m.group(1)):
            achados.setdefault(int(numero), estado)
    if not achados:
        resultado["confere"] = False
        resultado["observacoes"].append('Não achei números no resumo. O formato é "Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2."')
    for n in sorted(achados):
        if n not in acoes:
            resultado["numeros_desconhecidos"].append(n)
            continue
        b, it = acoes[n]
        categoria = b.get("categoria", "")
        contato = categoria in CATEGORIAS_DE_CONTATO
        cid = it["id"].split("-", 1)[1] if contato and "-" in it["id"] else ""
        estado = achados[n]
        linha = {"n": n, "resultado": estado, "titulo_no_plano": it.get("titulo", ""), "categoria": categoria,
                 "tipo": "contato" if contato else "acao"}
        if contato:
            linha["contato_id"] = "" if cid.startswith("n") and len(cid) == 11 else cid
            linha["motivo_do_registro"] = MOTIVO_DO_REGISTRO.get(categoria, "a confirmar com o vendedor")
            linha["respondeu"] = {"feito": "a confirmar: respondeu ou só mandou?", "sem_resposta": "não"}.get(estado, "")
            if estado == "amanha":
                linha["o_que_fazer"] = ("Não houve contato: não há registro de contato a fazer. O cliente volta na lista "
                                        f"dos próximos dias. Próximo dia útil: {data_br(resultado['proximo_dia_util'])}.")
            elif estado == "pendente":
                linha["o_que_fazer"] = "Ainda pendente: nada a registrar. Entra em PASSA PARA AMANHÃ."
            else:
                linha["o_que_fazer"] = "Preparar o registro e pedir o sim."
        else:
            linha["o_que_fazer"] = {"reuniao": "Se a reunião aconteceu e não foi registrada, oferecer a pós-reunião.",
                                    "pos_reuniao": "Conferir se a reunião foi registrada."}.get(categoria, "Nada a registrar.")
        resultado["acoes"].append(linha)
    if resultado["numeros_desconhecidos"]:
        resultado["confere"] = False
        resultado["observacoes"].append("Números que não existem no plano guardado: "
                                        + ", ".join(map(str, resultado["numeros_desconhecidos"])) + ". Peça um resumo novo da tela.")
    return resultado


# --------------------------------------------------------------------------- linha de comando

def _texto_do_plano(plano: dict, caminho: str) -> str:
    acoes = [(b, it) for b in plano["blocos"] for it in (b.get("itens") or [b])]
    pend = [(b, it) for b, it in acoes if it.get("estado", "pendente") == "pendente"]
    por = {p: sum(1 for _, it in pend if it.get("prioridade") == p) for p in ("urgente", "hoje", "se_der_tempo")}
    linhas = [f"Plano do dia gravado em: {caminho}",
              f"{vc.plural(len(acoes), 'ação', 'ações')} em {vc.plural(len(plano['blocos']), 'bloco', 'blocos')}, "
              f"plano das {plano['gerado_em']}, jornada de {plano['jornada']['inicio']} a {plano['jornada']['fim']}.",
              f"Pendentes: {por['urgente']} urgentes, {por['hoje']} para hoje, {por['se_der_tempo']} se der tempo."]
    gerado = minutos(plano["gerado_em"])
    seguintes, blocos_vistos = [], set()
    for b, it in sorted(pend, key=lambda x: (minutos(x[0]["inicio"]), x[1]["n"])):
        em_curso_ou_depois = minutos(b["fim"]) > gerado if b["tipo"] == "fixo" else minutos(b["inicio"]) < minutos(plano["jornada"]["fim"])
        if em_curso_ou_depois and b["id"] not in blocos_vistos:   # uma ação por bloco: a primeira pendente
            blocos_vistos.add(b["id"])
            seguintes.append((b, it))
    for rotulo, (b, it) in zip(("Agora", "Depois"), seguintes[:2]):
        linhas.append(f"{rotulo}: ação {it['n']}, {it['titulo']} ({b['titulo'] if 'itens' in b else it.get('motivo') or b['titulo']}), "
                      f"às {b['inicio']}.")
    fora = [b for b in plano["blocos"] if b["tipo"] != "fixo" and b["inicio"] == plano["jornada"]["fim"]]
    if fora:
        linhas.append(f"Não couberam hoje: {vc.plural(len(fora), 'bloco', 'blocos')}.")
    for a in plano.get("avisos", []):
        linhas.append(f"Aviso: {a['titulo']}.")
    return "\n".join(linhas)


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Monta o plano do dia (a tela Meu dia) a partir do que os outros scripts já geraram, e traduz o\n"
                     "resumo que a tela copia de volta em clientes. Não lê a base, não lê a pasta privado e não grava registro."),
        epilog=("Exemplos:\n"
                '  python3 scripts/plano_do_dia.py montar --empresa "Nome" --vendedor "Bia" --hoje 2026-12-03 --hora 08:40 \\\n'
                '      --jornada 08:00-18:00 --almoco 12:00-13:00 --lista saidas/lista-do-dia-2026-12-03.json \\\n'
                "      --resumo saidas/resumo-2026-12-03.json --agenda saidas/agenda-2026-12-03.json\n"
                '  python3 scripts/plano_do_dia.py traduzir --plano saidas/plano-do-dia-2026-12-03.json \\\n'
                '      --texto "Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2."'),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")
    m = sub.add_parser("montar", help="monta e grava o plano do dia", formatter_class=argparse.RawDescriptionHelpFormatter,
                       epilog=("A jornada e o almoço vêm da ficha da empresa (seção 2, horário de trabalho). Sem --jornada,\n"
                               "vale 08:00-18:00 com almoço 12:00-13:00, e o plano avisa. --almoco sem tira o almoço.\n"
                               "Toda entrada é opcional: o que faltar sai do plano, com aviso."))
    m.add_argument("--empresa", metavar="NOME", default="", help="nome da empresa, como está na ficha")
    m.add_argument("--vendedor", metavar="NOME", default="", help="nome de quem vende, como está na ficha")
    m.add_argument("--hoje", metavar="DATA", required=True, help="data de hoje (AAAA-MM-DD)")
    m.add_argument("--hora", metavar="HH:MM", required=True, help="hora em que o plano é gerado")
    m.add_argument("--jornada", metavar="HH:MM-HH:MM", help="horário de trabalho do dia, da ficha da empresa")
    m.add_argument("--almoco", metavar="HH:MM-HH:MM", help='horário do almoço, ou "sem"')
    m.add_argument("--max-contatos", metavar="N", type=int, dest="max_contatos", help="limite de contatos do dia, se a ficha pedir menos que a lista")
    m.add_argument("--lista", metavar="ARQUIVO.json", help="lista do dia, saída do lista_diaria.py")
    m.add_argument("--resumo", metavar="ARQUIVO.json", help="resumo do dia, saída do resumo_periodo.py --dia")
    m.add_argument("--agenda", metavar="ARQUIVO.json", help="agenda do dia, no formato do agenda_ics.py")
    m.add_argument("--sem-agenda", action="store_true", dest="sem_agenda", help="módulo de agenda desligado ou sem acesso")
    m.add_argument("--pendencias", metavar="ARQUIVO.json", help="combinados das fichas, saída do conhecimento.py pendencias --json")
    m.add_argument("--mensagens", metavar="ARQUIVO.json", help="mensagens redigidas (no modo protegido, com {nome})")
    m.add_argument("--para-saber", metavar="ARQUIVO.json", dest="para_saber", help='o "para saber hoje" do bom-dia')
    m.add_argument("--placar", metavar="ARQUIVO.json", help="placar do mês, saída do placar.py")
    m.add_argument("--numeros", metavar="LISTA", help="os três números do placar, separados por vírgula")
    m.add_argument("--aviso", metavar='"TÍTULO|DETALHE"', action="append", dest="avisos", help="aviso a mais para a tela (pode repetir)")
    m.add_argument("--config", metavar="ARQUIVO.json", default=CONFIG_PAINEL, help="aparência do painel (mostrar telefone e cidade)")
    m.add_argument("--agora-fixo", metavar="HH:MM", dest="agora_fixo", help="só para teste: a tela usa esta hora no lugar do relógio")
    m.add_argument("--saida", metavar="ARQUIVO.json", help="onde gravar (padrão: saidas/plano-do-dia-AAAA-MM-DD.json)")
    m.add_argument("--json", action="store_true", help="mostra o plano inteiro no terminal")
    t = sub.add_parser("traduzir", help="liga os números do resumo da tela aos clientes do plano")
    t.add_argument("--plano", metavar="ARQUIVO.json", required=True, help="o plano do dia guardado")
    t.add_argument("--texto", metavar="RESUMO", required=True, help="o resumo copiado da tela, como a pessoa colou")
    args = p.parse_args(argv)

    if args.comando == "traduzir":
        try:
            with open(args.plano, encoding="utf-8") as f:
                plano = json.load(f)
        except FileNotFoundError:
            raise vc.ErroVendas("Não encontrei o plano do dia guardado. Monte o Meu dia de novo e peça o resumo da tela.") from None
        except (OSError, ValueError):
            raise vc.ErroVendas("O plano do dia guardado está com problema. Monte o Meu dia de novo.") from None
        print(json.dumps(traduzir(plano, args.texto), ensure_ascii=False, indent=2))
        return 0

    try:
        vc.ler_data(args.hoje)
        minutos(args.hora)
        if args.agora_fixo:
            minutos(args.agora_fixo)
    except (ValueError, vc.ErroVendas):
        raise vc.ErroVendas("Data ou hora em formato errado. Use --hoje AAAA-MM-DD e --hora HH:MM.") from None
    opcoes = vars(args)
    plano = montar_plano(opcoes)
    saida = args.saida or os.path.join("saidas", f"plano-do-dia-{plano['data']}.json")
    vc.gravar_json(saida, plano)
    print(json.dumps(plano, ensure_ascii=False, indent=2) if args.json else _texto_do_plano(plano, saida))
    return 0


if __name__ == "__main__":
    vc.executar(principal)
