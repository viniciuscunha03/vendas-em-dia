#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel.py: monta o painel visual do dia em UM arquivo HTML, só para leitura.

O painel junta o que os outros scripts já calcularam (lista do dia, placar, agenda,
resumo do período) e, se existirem, as mensagens redigidas e o "para saber hoje".
Ele não faz conta nova: mostra os números como vieram, com a definição que veio junto.

Garantias:
  - só leitura: o arquivo não grava, não envia e não tem formulário. O único botão é "Copiar";
  - funciona sem internet: nenhum recurso externo, CSS e JavaScript dentro do arquivo;
  - todo texto vindo de dados passa por escape de HTML;
  - CPF e CNPJ nunca aparecem: campo de documento é descartado e número com formato de
    documento dentro de um texto é trocado por "(dado omitido)", com aviso visível;
  - entrada que falta não derruba o painel: o bloco mostra o que pedir ao agente.

Aparência: o painel lê, se existir, o arquivo painel/config.json (blocos ligados, ordem, cor,
letra, títulos, impressão). Sem o arquivo, sai o painel padrão. Valor que não vale vira aviso
visível e o painel usa o padrão. Quem grava esse arquivo é só o painel_config.py.

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import resumo_periodo  # noqa: E402

SAIDA_PADRAO = os.path.join("saidas", "painel.html")
MOSTRAR_PADRAO = 8
OMITIDO = "(dado omitido)"
CHAVES_DE_DOCUMENTO = {"numerodocumento", "documento", "cpf", "cnpj", "cpfcnpj", "cpf_cnpj", "numero_documento"}
CHAVES_DE_TELEFONE = {"telefone", "celular", "whatsapp", "fone"}
_RE_ONZE = re.compile(r"(?<!\d)\d{11}(?!\d)")
_RE_HORA = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


# ---------------------------------------------------------------------------
# Configuração opcional (painel/config.json). Só aparência: nenhum dado, nenhuma conta
# ---------------------------------------------------------------------------

CONFIG_ARQUIVO = os.path.join("painel", "config.json")
FONTE_CONFIG = "Configuração do painel"
BLOCOS = ("prioridades", "agenda", "contatos", "retornos", "para_saber", "placar")
NOMES_DOS_BLOCOS = {"prioridades": "Prioridades", "agenda": "Agenda", "contatos": "Quem contatar", "retornos": "Retornos e pendências",
                    "para_saber": "Para saber hoje", "placar": "Placar"}
CLASSE_DO_BLOCO = {"prioridades": "prioridades", "agenda": "agenda", "contatos": "contatos", "retornos": "retornos",
                   "para_saber": "para-saber", "placar": "placar"}
BLOCOS_EM_COLUNA = ("agenda", "contatos", "retornos", "para_saber")
# Cores de destaque. Cada uma tem quatro tons: destaque e fundo suave no tema claro, destaque e fundo suave no tema escuro.
# O contraste de todas foi conferido (mínimo de 4,5 para 1 contra os fundos e os textos do painel) e há teste para isso.
CORES = {
    "petroleo": ("#0a5c66", "#e2eff0", "#7ed0d8", "#173238"),
    "azul": ("#1d4f91", "#e3ecf7", "#8ab8f0", "#172b45"),
    "verde": ("#1f6b3a", "#e2f1e6", "#86d19c", "#16321f"),
    "roxo": ("#5b3f98", "#ece6f6", "#baa5ec", "#2a2145"),
    "vinho": ("#8a2846", "#f6e4ea", "#f0a0b8", "#401a27"),
    "terra": ("#8a4513", "#f6eadf", "#e8b184", "#3d2713"),
    "grafite": ("#37474f", "#e6ebed", "#b4c4cc", "#253035"),
}
COR_PADRAO = "petroleo"
LETRAS = ("normal", "grande")
TITULO_MAX = 40
CARTOES_MAX = 50
CHAVE_EVOLUCAO = "evolucao_do_painel_pelo_agente"
_RE_NOME_DE_NUMERO = re.compile(r"^[a-z][a-z0-9_]{1,60}$")


def config_padrao() -> dict:
    """A configuração de fábrica. Com ela, o painel sai exatamente como sempre saiu."""
    cfg = {"bloco." + b: True for b in BLOCOS}
    cfg.update({"ordem": list(BLOCOS), "cor": COR_PADRAO, "letra": "normal", "mostrar_telefone": True, "mostrar_cidade": True,
                "cartoes_abertos": MOSTRAR_PADRAO, "numeros_do_placar": []})
    cfg.update({"imprimir." + b: True for b in BLOCOS})
    cfg["imprimir.mensagens"] = False
    cfg.update({"titulo." + b: "" for b in BLOCOS})
    cfg[CHAVE_EVOLUCAO] = True
    return cfg


def chaves_da_config() -> dict:
    """Cada chave que pode ser mudada, com a explicação em uma linha."""
    d = {}
    for b in BLOCOS:
        d["bloco." + b] = f'mostra ou esconde o bloco "{NOMES_DOS_BLOCOS[b]}": sim ou nao'
    d["ordem"] = "ordem dos blocos, de cima para baixo. Nomes: " + ", ".join(BLOCOS) + ". Quem não for citado vem depois"
    d["cor"] = "cor de destaque: " + ", ".join(CORES)
    d["letra"] = "tamanho da letra na tela: " + " ou ".join(LETRAS)
    d["mostrar_telefone"] = "mostra o telefone no cartão do cliente: sim ou nao"
    d["mostrar_cidade"] = "mostra a cidade no cartão do cliente: sim ou nao"
    d["cartoes_abertos"] = f"quantos nomes da lista ficam abertos, de 1 a {CARTOES_MAX}"
    d["numeros_do_placar"] = "até três números do placar, pelos nomes que o placar usa, separados por vírgula. Vazio: vale a ficha da empresa"
    for b in BLOCOS:
        d["imprimir." + b] = f'o bloco "{NOMES_DOS_BLOCOS[b]}" sai na folha impressa: sim ou nao'
    d["imprimir.mensagens"] = "as mensagens redigidas saem na folha impressa: sim ou nao"
    for b in BLOCOS:
        d["titulo." + b] = f'título do bloco "{NOMES_DOS_BLOCOS[b]}", com até {TITULO_MAX} letras. Vazio: título de fábrica'
    d[CHAVE_EVOLUCAO] = "o agente pode mudar o código do painel, pelo trilho: sim ou nao. Quem liga é a Lumina"
    return d


def _sim_ou_nao(valor):
    if isinstance(valor, bool):
        return valor
    s = vc.normalizar_texto(txt(valor)) if isinstance(valor, str) else ""
    if s in ("sim", "s", "ligado", "true"):
        return True
    if s in ("nao", "n", "desligado", "false"):
        return False
    raise ValueError("o valor precisa ser sim ou nao")


def _lista_de_nomes(valor) -> list:
    if isinstance(valor, str):
        valor = valor.split(",")
    if not isinstance(valor, list) or any(not isinstance(v, str) for v in valor):
        raise ValueError("o valor precisa ser uma lista de nomes separados por vírgula")
    return [v.strip().lower().replace("-", "_").replace(" ", "_") for v in valor if v.strip()]


def validar_chave(chave: str, valor):
    """Devolve o valor pronto para uso. Se a chave não existe ou o valor não vale, levanta ValueError com o motivo."""
    if chave not in chaves_da_config():
        raise ValueError("essa opção não existe no painel")
    if chave.startswith(("bloco.", "imprimir.", "mostrar_")) or chave == CHAVE_EVOLUCAO:
        return _sim_ou_nao(valor)
    if chave == "ordem":
        nomes = _lista_de_nomes(valor)
        errados = [n for n in nomes if n not in BLOCOS]
        if errados:
            raise ValueError(f'não existe bloco chamado "{errados[0]}". Os blocos são: ' + ", ".join(BLOCOS))
        if len(set(nomes)) != len(nomes):
            raise ValueError("o mesmo bloco aparece duas vezes na ordem")
        return nomes + [b for b in BLOCOS if b not in nomes]
    if chave == "cor":
        nome = vc.normalizar_texto(txt(valor)) if isinstance(valor, str) else ""
        if nome not in CORES:
            raise ValueError("as cores que existem são: " + ", ".join(CORES))
        return nome
    if chave == "letra":
        nome = vc.normalizar_texto(txt(valor)) if isinstance(valor, str) else ""
        if nome not in LETRAS:
            raise ValueError("a letra pode ser normal ou grande")
        return nome
    if chave == "cartoes_abertos":
        if isinstance(valor, str) and valor.strip().isdigit():
            valor = int(valor.strip())
        if isinstance(valor, bool) or not isinstance(valor, int) or not 1 <= valor <= CARTOES_MAX:
            raise ValueError(f"o valor precisa ser um número inteiro de 1 a {CARTOES_MAX}")
        return valor
    if chave == "numeros_do_placar":
        nomes = _lista_de_nomes(valor)
        if len(nomes) > 3:
            raise ValueError("o placar do painel mostra no máximo três números")
        for n in nomes:
            if not _RE_NOME_DE_NUMERO.match(n):
                raise ValueError(f'"{n[:30]}" não é nome de número do placar')
        if len(set(nomes)) != len(nomes):
            raise ValueError("o mesmo número aparece duas vezes")
        return nomes
    # só sobraram os títulos
    if not isinstance(valor, str):
        raise ValueError("o título precisa ser um texto")
    titulo = " ".join(valor.split())
    if len(titulo) > TITULO_MAX:
        raise ValueError(f"o título pode ter até {TITULO_MAX} letras")
    if any(ord(c) < 32 or ord(c) == 127 for c in titulo):
        raise ValueError("o título tem um sinal que não pode ser usado")
    if vc.tem_documento(titulo) or _RE_ONZE.search(titulo):
        raise ValueError("o título não pode ter número de documento")
    return titulo


def normalizar_config(dados):
    """Recebe o que veio do arquivo e devolve (configuração completa, avisos). Nunca dá erro: o que não vale volta ao padrão."""
    cfg, avisos = config_padrao(), []
    if not isinstance(dados, dict):
        return cfg, ["O arquivo de configuração do painel não está no formato esperado. O painel usou a aparência de fábrica."]
    for chave, valor in dados.items():
        try:
            cfg[str(chave)] = validar_chave(str(chave), valor)
        except ValueError as erro:
            mostra = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
            avisos.append(f'A opção "{str(chave)[:40]}" veio com o valor "{str(mostra)[:60]}", que não vale: {erro}. O painel usou o padrão.')
    return cfg, avisos


def ler_config(caminho):
    """Lê a configuração. Arquivo que não existe é o caso normal: vale o padrão, sem aviso."""
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            dados = json.load(f)
    except FileNotFoundError:
        return config_padrao(), []
    except (OSError, ValueError):
        return config_padrao(), ["Não consegui ler o arquivo de configuração do painel. O painel usou a aparência de fábrica."]
    return normalizar_config(dados)


def _grupos_de_blocos(cfg: dict) -> list:
    """Blocos ligados, na ordem pedida. Os blocos de coluna que ficam juntos formam um grupo."""
    grupos = []
    for b in cfg["ordem"]:
        if not cfg["bloco." + b]:
            continue
        coluna = b in BLOCOS_EM_COLUNA
        if coluna and grupos and grupos[-1][0] in BLOCOS_EM_COLUNA:
            grupos[-1].append(b)
        else:
            grupos.append([b])
    return grupos


def css_da_config(cfg: dict) -> str:
    """CSS a mais, só quando a configuração pede algo diferente do padrão. No padrão, devolve vazio."""
    css = ""
    if cfg["cor"] != COR_PADRAO:
        claro, suave, escuro, suave_escuro = CORES[cfg["cor"]]
        css += (f"@media screen{{:root{{--destaque:{claro};--suave:{suave}}}}}\n"
                f"@media screen and (prefers-color-scheme:dark){{:root{{--destaque:{escuro};--suave:{suave_escuro}}}}}\n")
    if cfg["letra"] == "grande":
        css += "@media screen{html{font-size:121%}}\n"
    if any(len(g) > 1 and "contatos" in g and g != list(BLOCOS_EM_COLUNA) for g in _grupos_de_blocos(cfg)):
        css += ("@media (min-width:60rem),print{\n"
                "  .colunas.livre{grid-template-areas:none}\n"
                "  .colunas.l1{grid-template-rows:1fr}.colunas.l2{grid-template-rows:auto 1fr}\n"
                "  .colunas.livre>section{grid-area:auto;grid-column:2;border-top:0}\n"
                "  .colunas.livre>.contatos{grid-column:1;grid-row:1/-1}\n"
                "  .colunas.livre>section:not(.contatos)~section:not(.contatos){border-top:1px solid var(--linha)}\n"
                "}\n")
    fora = [CLASSE_DO_BLOCO[b] for b in BLOCOS if not cfg["imprimir." + b]]
    if fora:
        css += "@media print{" + ",".join("section." + c for c in fora) + "{display:none}}\n"
    if cfg["imprimir.mensagens"]:
        css += "@media print{.mensagem{display:block;margin-top:.3rem;padding:.3rem .5rem}.mensagem .texto{margin:.1rem 0}}\n"
    return css


# ---------------------------------------------------------------------------
# Leitura e limpeza das entradas
# ---------------------------------------------------------------------------

def _onze_digitos_e_cpf(digitos: str) -> bool:
    """Confere os dígitos verificadores, para separar CPF sem pontuação de telefone."""
    if len(set(digitos)) == 1:
        return False
    for tamanho in (9, 10):
        soma = sum(int(d) * (tamanho + 1 - i) for i, d in enumerate(digitos[:tamanho]))
        if (soma * 10) % 11 % 10 != int(digitos[tamanho]):
            return False
    return True


class Limpeza:
    """Tira documentos dos dados antes de qualquer coisa ir para a tela."""

    def __init__(self):
        self.omitidos = 0

    def texto(self, valor: str, telefone: bool = False) -> str:
        novo, n = vc._RE_DOCUMENTO.subn(OMITIDO, valor)
        self.omitidos += n
        if not telefone:
            def troca(m):
                if _onze_digitos_e_cpf(m.group(0)):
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
    """Devolve o JSON limpo, ou None se o arquivo não foi informado ou não pôde ser lido."""
    if not caminho:
        return None
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            dados = json.load(f)
    except FileNotFoundError:
        avisos.append(("Painel", f"Não encontrei o arquivo de {nome}. O bloco ficou vazio."))
        return None
    except (OSError, ValueError):
        avisos.append(("Painel", f"Não consegui ler o arquivo de {nome}. O bloco ficou vazio."))
        return None
    if not isinstance(dados, (dict, list)):
        avisos.append(("Painel", f"O arquivo de {nome} não está no formato esperado. O bloco ficou vazio."))
        return None
    return limpeza.tudo(dados)


# ---------------------------------------------------------------------------
# Formatação (só apresentação: nenhuma conta)
# ---------------------------------------------------------------------------

def e(valor) -> str:
    """Escape de HTML para todo texto vindo de dados."""
    return html.escape("" if valor is None else str(valor), quote=True)


def txt(valor) -> str:
    return "" if valor is None else str(valor).strip()


def sem_quebra(s: str) -> str:
    """Mantém "R$" junto do valor na mesma linha (espaço que não quebra)."""
    return s.replace("R$ ", "R$\u00a0")


def maiuscula_inicial(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def data_br(valor) -> str:
    """'2026-12-01' -> '01/12/2026'. Se não for data, devolve o texto como veio."""
    s = txt(valor)
    if not s:
        return ""
    try:
        return vc.fmt_data(vc.ler_data(s))
    except Exception:
        return s


def data_por_extenso(d) -> str:
    return f"{resumo_periodo.DIAS_SEMANA[d.weekday()]}, {d.day} de {vc.MESES[d.month - 1]} de {d.year}"


def numero(v, unidade: str = "") -> str:
    if v is None:
        return "não medido"
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return txt(v)
    if unidade == "%":
        return vc.fmt_numero(v, 1) + "%"
    return vc.fmt_numero(v)


def com_sinal(v) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return ("+" if v > 0 else "") + vc.fmt_numero(v)
    return txt(v)


def lista_de(dados, chave: str) -> list:
    if isinstance(dados, dict) and isinstance(dados.get(chave), list):
        return dados[chave]
    return []


# ---------------------------------------------------------------------------
# Blocos
# ---------------------------------------------------------------------------

def vazio(texto: str, pedir: str) -> str:
    return (f'<p class="vazio">{e(texto)} Para preencher, peça ao agente na conversa: '
            f'<strong>{e(pedir)}</strong> e, depois, <strong>"abre o painel"</strong>.</p>')


def bloco_prioridades(dia, titulo_proprio: str = "") -> str:
    itens = [p for p in lista_de(dia, "prioridades") if isinstance(p, dict) and txt(p.get("texto"))][:3]
    if not itens:
        return ""
    partes = []
    for i, p in enumerate(itens, 1):
        porque = txt(p.get("porque"))
        fonte = txt(p.get("fonte"))
        linha = ""
        if porque:
            linha = f'<p class="porque"><span class="rotulo">Por quê:</span> {e(porque)}'
            linha += f' <span class="fonte">({e(fonte)})</span></p>' if fonte else "</p>"
        partes.append(f'<li><span class="num" aria-hidden="true">{i}</span>'
                      f'<div><p class="oque">{e(txt(p.get("texto")))}</p>{linha}</div></li>')
    titulo = e(titulo_proprio) or {1: "Hoje em uma prioridade", 2: "Hoje em duas prioridades"}.get(len(itens), "Hoje em três prioridades")
    return (f'<section class="prioridades" aria-labelledby="t-prioridades"><h2 id="t-prioridades">{titulo}</h2>'
            f'<ol class="c{len(itens)}">{"".join(partes)}</ol></section>')


def bloco_agenda(agenda, avisos: list, titulo_proprio: str = "") -> str:
    cab = f'<section class="agenda" aria-labelledby="t-agenda"><h2 id="t-agenda">{e(titulo_proprio) or "Agenda de hoje"}</h2>'
    if agenda is None:
        return cab + vazio("Ainda não há agenda neste painel.", '"bom dia"') + "</section>"
    eventos = [ev for ev in lista_de(agenda, "eventos") if isinstance(ev, dict)]
    if isinstance(agenda, dict):
        origem = txt(agenda.get("origem"))
        if origem:
            avisos.append(("Agenda", "Origem: " + origem))
        for a in lista_de(agenda, "avisos"):
            avisos.append(("Agenda", txt(a)))
    if not eventos:
        return cab + '<p class="vazio">Nenhum compromisso na agenda de hoje.</p></section>'
    partes = []
    for ev in eventos:
        ini, fim = txt(ev.get("hora_inicio")), txt(ev.get("hora_fim"))
        if ev.get("dia_inteiro") or not ini:
            hora = '<span class="hora">Dia todo</span>'
        else:
            hora = f'<span class="hora">{e(ini)}</span>'
            if fim:
                hora += f'<span class="ate">até {e(fim)}</span>'
        local = txt(ev.get("local"))
        extra = f'<p class="local">{e(local)}</p>' if local else ""
        partes.append(f'<li><div class="quando">{hora}</div>'
                      f'<div class="oque"><p class="titulo">{e(txt(ev.get("titulo")) or "Compromisso sem título")}</p>{extra}</div></li>')
    return cab + f'<ol class="linha-do-tempo">{"".join(partes)}</ol></section>'


def _chave_nome(nome) -> str:
    return vc.normalizar_texto(txt(nome))


def _separar_mensagens(mensagens):
    por_id, por_nome, todas = {}, {}, []
    for m in lista_de(mensagens, "mensagens") if isinstance(mensagens, dict) else (mensagens or []):
        if not isinstance(m, dict) or not txt(m.get("texto")):
            continue
        todas.append(m)
        cid = txt(m.get("contato_id"))
        if cid:
            por_id.setdefault(cid, []).append(m)
        elif txt(m.get("cliente")):
            por_nome.setdefault(_chave_nome(m.get("cliente")), []).append(m)
    return por_id, por_nome, todas


class Contador:
    def __init__(self):
        self.n = 0

    def proximo(self) -> str:
        self.n += 1
        return f"msg-{self.n}"


def html_mensagem(m: dict, ids: Contador) -> str:
    ident = ids.proximo()
    detalhes = []
    if txt(m.get("variacao")):
        detalhes.append("variação " + txt(m.get("variacao")))
    if txt(m.get("modelo")):
        detalhes.append("modelo " + txt(m.get("modelo")))
    rotulo = "Mensagem redigida" + (f" ({', '.join(detalhes)})" if detalhes else "")
    return (f'<div class="mensagem"><p class="rotulo">{e(rotulo)}</p>'
            f'<p class="texto" id="{ident}">{e(txt(m.get("texto")))}</p>'
            f'<div class="acao"><button type="button" class="copiar" data-copiar="{ident}">Copiar</button>'
            f'<span class="retorno" role="status" aria-live="polite"></span></div></div>')


def bloco_lista(lista, mensagens, mostrar: int, avisos: list, titulo_proprio: str = "", com_telefone: bool = True,
                com_cidade: bool = True) -> str:
    cab = f'<section class="contatos" aria-labelledby="t-contatos"><h2 id="t-contatos">{e(titulo_proprio) or "Quem contatar hoje"}</h2>'
    por_id, por_nome, todas = _separar_mensagens(mensagens)
    usadas, ids = set(), Contador()

    def mensagens_do(item):
        achadas = por_id.get(txt(item.get("contato_id")), []) + por_nome.get(_chave_nome(item.get("cliente")), [])
        for m in achadas:
            usadas.add(id(m))
        return "".join(html_mensagem(m, ids) for m in achadas)

    corpo = ""
    itens = [it for it in lista_de(lista, "lista") if isinstance(it, dict)]
    if lista is None:
        corpo += vazio("Ainda não há lista de hoje neste painel.", '"quem eu contato hoje?"')
    else:
        for a in lista_de(lista, "avisos"):
            avisos.append(("Lista do dia", txt(a)))
        resumo = lista.get("resumo") if isinstance(lista.get("resumo"), dict) else {}
        if not itens:
            corpo += '<p class="vazio">Ninguém para contatar hoje pelas regras atuais.</p>'
        else:
            por_motivo = resumo.get("na_lista_por_motivo") if isinstance(resumo.get("na_lista_por_motivo"), dict) else {}
            detalhe = ", ".join(f"{e(k)}: {e(numero(v))}" for k, v in por_motivo.items() if v)
            if resumo.get("na_lista") is not None:
                corpo += (f'<p class="resumo"><strong>{e(numero(resumo["na_lista"]))}</strong> na lista de hoje'
                          f'{" (" + detalhe + ")" if detalhe else ""}. A ordem é a que o sistema calculou.</p>')
            cartoes = []
            for it in itens:
                frase = sem_quebra(txt(it.get("frase")))
                principal, _, historico = frase.partition("; ")
                motivo = txt(it.get("motivo"))
                linhas = f'<p class="porque">{e(maiuscula_inicial(principal))}{"." if principal else ""}</p>' if principal else ""
                if historico:
                    linhas += f'<p class="historico">{e(maiuscula_inicial(historico))}.</p>'
                if it.get("atingiu_limite_sem_resposta"):
                    linhas += (f'<p class="alerta">Já são {e(numero(it.get("contatos_seguidos_sem_resposta")))} '
                               'contatos sem resposta. Vale decidir se encerra.</p>')
                meta = [x for x in (txt(it.get("telefone")) if com_telefone else "", txt(it.get("cidade")) if com_cidade else "") if x]
                if meta:
                    linhas += f'<p class="meta">{e(", ".join(meta))}</p>'
                etiqueta = f'<span class="etiqueta">{e(maiuscula_inicial(motivo))}</span>' if motivo else ""
                ordem = it.get("ordem")
                cartoes.append(
                    f'<li class="cartao" value="{e(ordem) if isinstance(ordem, int) else ""}">'
                    f'<span class="num" aria-hidden="true">{e(ordem if ordem is not None else "")}</span>'
                    f'<div class="conteudo"><div class="topo"><h3>{e(txt(it.get("cliente")) or "Cliente sem nome")}</h3>{etiqueta}</div>'
                    f'{linhas}{mensagens_do(it)}</div></li>')
            cartoes = [c.replace(' value=""', "") for c in cartoes]
            corpo += f'<ol class="cartoes">{"".join(cartoes[:mostrar])}</ol>'
            if len(cartoes) > mostrar:
                corpo += ('<details class="resto"><summary>Ver os outros nomes da lista</summary>'
                          f'<ol class="cartoes">{"".join(cartoes[mostrar:])}</ol></details>')
        rodape = []
        if resumo.get("ficaram_de_fora_pelo_limite"):
            rodape.append(f'Ficaram para os próximos dias, pelo limite de contatos do dia: {e(numero(resumo["ficaram_de_fora_pelo_limite"]))}.')
        nao = resumo.get("nao_entraram") if isinstance(resumo.get("nao_entraram"), dict) else {}
        if nao.get("recorte"):
            rodape.append(f'Clientes parados fora pelo recorte: {e(numero(nao["recorte"]))}.')
        if rodape:
            corpo += f'<p class="nota">{" ".join(rodape)}</p>'

    soltas = [m for m in todas if id(m) not in usadas]
    if soltas:
        partes = "".join(
            f'<li class="cartao solto"><div class="conteudo"><div class="topo"><h3>{e(txt(m.get("cliente")) or "Cliente não informado")}</h3></div>'
            f'{html_mensagem(m, ids)}</div></li>' for m in soltas)
        corpo += f'<h3 class="subtitulo">Mensagens para quem não está na lista</h3><ul class="cartoes">{partes}</ul>'
    elif lista is not None and itens and not todas:
        corpo += ('<p class="vazio">Nenhuma mensagem redigida neste painel. Para ter as mensagens aqui, peça ao agente: '
                  '<strong>"escreve as mensagens dos primeiros da lista"</strong> e depois <strong>"abre o painel"</strong>.</p>')
    return cab + corpo + "</section>"


def _itens_de_retorno(itens, com_atraso: bool) -> str:
    partes = []
    for r in itens:
        if not isinstance(r, dict):
            continue
        linha = f'<strong>{e(txt(r.get("cliente")) or "Cliente sem nome")}</strong>'
        passo = txt(r.get("proximo_passo"))
        if passo:
            linha += f': {e(passo)}'
        detalhe = []
        if txt(r.get("data_proximo_contato")):
            detalhe.append("combinado para " + data_br(r.get("data_proximo_contato")))
        if com_atraso and r.get("dias_de_atraso") is not None:
            detalhe.append(vc.plural(r["dias_de_atraso"], "dia", "dias") + " de atraso"
                           if isinstance(r["dias_de_atraso"], int) else txt(r["dias_de_atraso"]))
        if not passo and not detalhe and txt(r.get("data_contato")):
            detalhe.append("último contato em " + data_br(r.get("data_contato")))
        if detalhe:
            linha += f' <span class="detalhe">({e(", ".join(detalhe))})</span>'
        partes.append(f"<li>{linha}</li>")
    return "".join(partes)


def bloco_retornos(resumo, titulo_proprio: str = "") -> str:
    cab = f'<section class="retornos" aria-labelledby="t-retornos"><h2 id="t-retornos">{e(titulo_proprio) or "Retornos e pendências"}</h2>'
    if resumo is None:
        return cab + vazio("Ainda não há retornos neste painel.", '"bom dia"') + "</section>"
    nums = resumo.get("numeros") if isinstance(resumo.get("numeros"), dict) else {}
    defs = resumo.get("definicoes") if isinstance(resumo.get("definicoes"), dict) else {}
    corpo = ""
    grupos = (("retornos_vencidos", "Retornos vencidos", True, None),
              ("retornos_de_hoje", "Retornos combinados para hoje", False, None),
              ("clientes_sem_proximo_passo", "Sem próximo passo", False, 3))
    for chave, titulo, com_atraso, limite in grupos:
        itens = lista_de(resumo, chave)
        total = nums.get(chave)
        conta = f' <span class="conta">{e(numero(total))}</span>' if total is not None else ""
        corpo += f'<h3>{titulo}{conta}</h3>'
        if not itens:
            corpo += '<p class="nada">Nada.</p>'
            continue
        if limite and len(itens) > limite:
            corpo += f'<p class="nota">Os {limite} com contato mais antigo. A lista inteira está com o agente.</p>'
            itens = itens[:limite]
        corpo += f'<ul class="simples">{_itens_de_retorno(itens, com_atraso)}</ul>'
        if txt(defs.get(chave)):
            corpo += f'<p class="definicao">{e(txt(defs.get(chave)))}</p>'
    return cab + corpo + "</section>"


def bloco_para_saber(dia, titulo_proprio: str = "") -> str:
    cab = f'<section class="para-saber" aria-labelledby="t-saber"><h2 id="t-saber">{e(titulo_proprio) or "Para saber hoje"}</h2>'
    item = dia.get("para_saber") if isinstance(dia, dict) else None
    if isinstance(item, str):
        item = {"texto": item}
    if not isinstance(item, dict) or not txt(item.get("texto")):
        return cab + vazio("Ainda não há item para saber hoje neste painel.", '"bom dia"') + "</section>"
    origem = txt(item.get("origem"))
    return (cab + f'<blockquote><p>{e(txt(item.get("texto")))}</p>'
            + (f'<p class="origem">Origem: {e(origem)}</p>' if origem else "") + "</blockquote></section>")


def bloco_placar(placar, escolhidos: list, avisos: list, titulo_proprio: str = "") -> str:
    if placar is None:
        return (f'<section class="placar" aria-labelledby="t-placar"><h2 id="t-placar">{e(titulo_proprio) or "Placar do mês"}</h2>'
                + vazio("Ainda não há placar neste painel.", '"mostra o placar"') + "</section>")
    for a in lista_de(placar, "avisos"):
        avisos.append(("Placar", txt(a)))
    indicadores = placar.get("indicadores") if isinstance(placar.get("indicadores"), dict) else {}
    periodo = placar.get("periodo") if isinstance(placar.get("periodo"), dict) else {}
    titulo, sub = "Placar do mês", ""
    try:
        ini = vc.ler_data(periodo.get("inicio"))
        titulo = f"Placar de {vc.MESES[ini.month - 1]} de {ini.year}"
        sub = f'<p class="periodo">De {e(data_br(periodo.get("inicio")))} a {e(data_br(periodo.get("fim")))}.</p>'
    except Exception:
        pass
    titulo = titulo_proprio or titulo
    nota = ""
    if escolhidos:
        chaves = []
        for c in escolhidos:
            if c in indicadores:
                chaves.append(c)
            else:
                avisos.append(("Placar", f'O número "{c}" foi pedido para o painel, mas não está no placar gerado.'))
    else:
        chaves = list(indicadores)[:3]
        nota = ('<p class="nota">Os três números da empresa não foram informados ao painel. '
                'Estes são os três primeiros que o sistema mede.</p>')
    comps = placar.get("comparacoes") if isinstance(placar.get("comparacoes"), dict) else {}
    cartoes = []
    for chave in chaves[:3]:
        ind = indicadores[chave] if isinstance(indicadores[chave], dict) else {}
        unidade = txt(ind.get("unidade"))
        valor = ind.get("valor")
        bruto = "" if valor is None else json.dumps(valor)
        mostra = numero(valor, unidade)
        un = f'<span class="unidade">{e(unidade)}</span>' if unidade and unidade != "%" and valor is not None else ""
        linhas = ""
        if valor is None and txt(ind.get("motivo_nao_medido")):
            linhas += f'<p class="comparacao">Motivo: {e(txt(ind.get("motivo_nao_medido")))}.</p>'
        if txt(ind.get("definicao")):
            linhas += f'<p class="definicao"><span class="rotulo">Como se conta:</span> {e(txt(ind.get("definicao")))}</p>'
        for campo, nome in (("partida", "Medição de partida"), ("mes_anterior", "Mês anterior")):
            comp = ind.get(campo)
            if not isinstance(comp, dict):
                if campo == "partida":
                    linhas += '<p class="comparacao">A medição de partida ainda não foi guardada.</p>'
                continue
            ref = txt((comps.get(campo) or {}).get("referencia")) if isinstance(comps.get(campo), dict) else ""
            ref = f" ({data_br(ref)})" if ref else ""
            if comp.get("diferenca") is None:
                obs = txt(comp.get("observacao")) or "diferença não calculada"
                linhas += (f'<p class="comparacao">{nome}{e(ref)}: {e(numero(comp.get("antes"), unidade))}. '
                           f'Diferença não calculada: {e(obs)}.</p>')
            else:
                un_dif = txt(comp.get("unidade_da_diferenca"))
                linhas += (f'<p class="comparacao">{nome}{e(ref)}: <strong>{e(numero(comp.get("antes"), unidade))}</strong>. '
                           f'Diferença: <strong>{e(com_sinal(comp.get("diferenca")))}</strong>'
                           f'{" " + e(un_dif) if un_dif else ""}.</p>')
        cartoes.append(f'<li><p class="nome">{e(txt(ind.get("rotulo")) or chave)}</p>'
                       f'<p class="valor"><span class="n" data-indicador="{e(chave)}" data-valor="{e(bruto)}">{e(mostra)}</span>{un}</p>'
                       f'{linhas}</li>')
    corpo = f'<ul class="numeros">{"".join(cartoes)}</ul>' if cartoes else '<p class="vazio">O placar veio sem números.</p>'
    return (f'<section class="placar" aria-labelledby="t-placar"><h2 id="t-placar">{e(titulo)}</h2>{sub}{nota}{corpo}'
            '<p class="nota">O placar mostra o que foi medido. Ele não prova que a rotina causou a mudança.</p></section>')


def bloco_avisos(avisos: list) -> str:
    if not avisos:
        return ""
    vistos, partes = set(), []
    porfonte = {}
    for fonte, texto in avisos:
        if not texto:
            continue
        porfonte.setdefault(texto, []).append(fonte)
    for texto, fontes in porfonte.items():
        if texto in vistos:
            continue
        vistos.add(texto)
        nomes = " e ".join(dict.fromkeys(fontes))
        partes.append(f'<li><strong>{e(nomes)}:</strong> {e(texto)}</li>')
    return ('<section class="avisos" id="avisos" aria-labelledby="t-avisos"><h2 id="t-avisos">Atenção: avisos do sistema</h2>'
            '<p class="nota">Leia antes de confiar nos números e nas listas desta página.</p>'
            f'<ul>{"".join(partes)}</ul></section>')


# ---------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------

CSS = """
:root{
  color-scheme:light dark;
  --fundo:#f3f6f5; --folha:#ffffff; --tinta:#14201e; --tinta2:#475653; --linha:#d3dcda;
  --destaque:#0a5c66; --suave:#e2eff0; --sobre:#ffffff; --aviso:#14201e;
  --fonte:Seravek,"Gill Sans Nova",Ubuntu,Calibri,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;
}
@media (prefers-color-scheme:dark){
  :root{--fundo:#0f1615; --folha:#18211f; --tinta:#e9efed; --tinta2:#aebbb8; --linha:#31403d;
    --destaque:#7ed0d8; --suave:#173238; --sobre:#0f1615; --aviso:#e9efed;}
}
*{box-sizing:border-box}
html{font-size:106.25%;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--fundo);color:var(--tinta);font-family:var(--fonte);line-height:1.5;
  font-variant-numeric:tabular-nums}
p,h1,h2,h3,ol,ul,blockquote{margin:0;padding:0}
ol,ul{list-style:none}
.faixa{margin:0;padding:.4rem 1.25rem;background:var(--destaque);color:var(--sobre);font-size:.82rem;font-weight:600;text-align:center}
.pagina{max-width:74rem;margin:0 auto;padding:0 1.25rem 3rem}
header.topo-da-pagina{padding:2.5rem 0 2rem}
.empresa{font-size:1.05rem;font-weight:700;color:var(--destaque)}
h1{font-size:clamp(2rem,7.2vw,3.6rem);line-height:1.04;font-weight:800;letter-spacing:-.025em;margin:.2rem 0 .7rem;text-wrap:balance}
.gerado{color:var(--tinta2);font-size:.9rem}
.ha-avisos{margin-top:1rem;font-weight:600}
a{color:var(--destaque);text-underline-offset:.2em}
h2{font-size:1.45rem;line-height:1.2;font-weight:800;letter-spacing:-.01em;margin-bottom:1.1rem}
h3{font-size:1.08rem;line-height:1.3;font-weight:700}
section{padding:1.75rem 0;border-top:2px solid var(--tinta)}
.rotulo{font-weight:700}
.nota,.definicao,.vazio,.nada,.meta,.historico,.detalhe,.origem,.local,.periodo,.comparacao{color:var(--tinta2);font-size:.88rem}
.vazio{font-size:.95rem;max-width:34rem;padding:.9rem 1rem;border:1px dashed var(--tinta2);border-radius:.5rem}
.vazio strong{color:var(--tinta)}

/* prioridades */
.prioridades ol{display:grid;gap:1.25rem}
.prioridades li{display:grid;grid-template-columns:2.6rem 1fr;gap:.25rem;align-items:start}
.prioridades .num{font-size:2.6rem;line-height:.95;font-weight:800;color:var(--destaque)}
.prioridades .oque{font-size:1.15rem;line-height:1.3;font-weight:700}
.prioridades .porque{margin-top:.35rem;color:var(--tinta2);font-size:.95rem}
.prioridades .fonte{white-space:nowrap}

/* agenda */
.linha-do-tempo li{display:grid;grid-template-columns:4.6rem 1fr;gap:0 1rem}
.linha-do-tempo .quando{text-align:right;padding-bottom:1.1rem}
.linha-do-tempo .hora{display:block;font-size:1.25rem;font-weight:800;line-height:1.2}
.linha-do-tempo .ate{display:block;font-size:.82rem;color:var(--tinta2)}
.linha-do-tempo .oque{position:relative;padding:0 0 1.1rem 1.15rem;border-left:2px solid var(--linha)}
.linha-do-tempo .oque::before{content:"";position:absolute;left:calc(-.35em - 1px);top:.5em;width:.7em;height:.7em;border-radius:50%;
  background:var(--fundo);border:.17em solid var(--destaque)}
.linha-do-tempo li:last-child .quando,.linha-do-tempo li:last-child .oque{padding-bottom:0}
.linha-do-tempo .titulo{font-weight:700;line-height:1.3;padding-top:.12rem}

/* contatos */
.resumo{margin-bottom:1rem}
.cartoes{display:grid;gap:.8rem}
.cartao{display:grid;grid-template-columns:auto 1fr;gap:0 .7rem;background:var(--folha);border:1px solid var(--linha);
  border-radius:.6rem;padding:1.05rem 1.1rem 1.1rem}
.cartao .conteudo{display:contents}
.cartao .conteudo>*{grid-column:1/-1}
.cartao .num{grid-column:1;grid-row:1;min-width:1.3rem;font-size:1.9rem;line-height:1;font-weight:800;color:var(--destaque)}
.cartao .conteudo>.topo{grid-column:2;display:flex;flex-wrap:wrap;align-items:center;gap:.35rem .7rem;margin-bottom:.5rem}
.cartao.solto .conteudo>.topo{grid-column:1/-1}
.cartao h3{font-size:1.2rem;overflow-wrap:anywhere}
.etiqueta{display:inline-block;font-size:.8rem;font-weight:700;line-height:1.2;padding:.22rem .6rem;border:1.5px solid var(--destaque);
  color:var(--destaque);border-radius:999px;white-space:nowrap}
.cartao .porque{font-size:1rem;overflow-wrap:anywhere}
.cartao .historico,.cartao .meta{margin-top:.25rem;overflow-wrap:anywhere}
.alerta{margin-top:.4rem;font-weight:700;font-size:.92rem}
.mensagem{margin-top:.9rem;padding:.85rem 1rem 1rem;background:var(--suave);border-radius:.5rem}
.mensagem .rotulo{font-size:.82rem;color:var(--tinta2)}
.mensagem .texto{margin:.3rem 0 .8rem;white-space:pre-wrap;overflow-wrap:anywhere;max-width:38rem}
.acao{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem}
button.copiar{font:inherit;font-weight:700;min-height:2.9rem;min-width:7.5rem;padding:.5rem 1.4rem;border-radius:.5rem;cursor:pointer;
  background:var(--destaque);color:var(--sobre);border:2px solid var(--destaque)}
button.copiar:hover{filter:brightness(1.12)}
.retorno{font-size:.9rem;font-weight:600}
:focus-visible{outline:3px solid var(--tinta);outline-offset:3px;border-radius:.3rem}
details.resto{margin-top:.8rem}
details.resto summary{cursor:pointer;font-weight:700;color:var(--destaque);padding:.8rem 0;min-height:2.9rem}
details.resto[open] summary{margin-bottom:.4rem}
.contatos>.nota,.contatos>.vazio{margin-top:1rem}
.subtitulo{margin:1.5rem 0 .7rem}

/* retornos */
.retornos h3{margin-top:1.25rem;display:flex;align-items:baseline;gap:.5rem}
.retornos h2+h3{margin-top:0}
.conta{font-weight:800;color:var(--destaque)}
.simples{margin-top:.4rem}
.simples li{padding:.5rem 0;border-bottom:1px solid var(--linha);overflow-wrap:anywhere}
.retornos .definicao,.retornos .nota{margin-top:.45rem}
.nada{margin-top:.2rem}

/* para saber */
blockquote{border-left:4px solid var(--destaque);padding:.1rem 0 .1rem 1rem;font-size:1.05rem;max-width:36rem}
blockquote .origem{margin-top:.5rem}

/* placar */
.placar .periodo{margin:-.8rem 0 1.2rem}
.numeros{display:grid;gap:1.75rem}
.numeros .nome{font-weight:700;line-height:1.3}
.numeros .valor{display:flex;align-items:baseline;flex-wrap:wrap;gap:0 .5rem;margin:.15rem 0 .5rem}
.numeros .n{font-size:clamp(3rem,10vw,4.4rem);line-height:1;font-weight:800;letter-spacing:-.03em;color:var(--destaque)}
.numeros .unidade{color:var(--tinta2);font-size:.95rem}
.numeros .comparacao{margin-top:.4rem;color:var(--tinta);font-size:.95rem}
.numeros .definicao{max-width:30rem}
.placar>.nota{margin-top:1.5rem}

/* avisos */
.avisos{border:2px solid var(--aviso);border-radius:.6rem;padding:1.25rem 1.25rem 1.35rem;margin:1rem 0 1.75rem;background:var(--folha)}
.avisos h2{font-size:1.2rem;margin-bottom:.3rem}
.avisos ul{margin-top:.8rem;display:grid;gap:.6rem}
.avisos li{padding-left:1rem;border-left:4px solid var(--aviso);overflow-wrap:anywhere}

footer{border-top:2px solid var(--tinta);padding-top:1.25rem;color:var(--tinta2);font-size:.92rem}
footer p{max-width:44rem}
footer p+p{margin-top:.4rem}

@media (min-width:60rem){
  .pagina{padding:0 2.5rem 4rem}
  .prioridades ol.c3{grid-template-columns:repeat(3,1fr);gap:2.5rem}
  .prioridades ol.c2{grid-template-columns:repeat(2,1fr);gap:2.5rem}
  .colunas{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:0 3.5rem;
    grid-template-areas:"contatos agenda" "contatos retornos" "contatos saber";grid-template-rows:auto auto 1fr;
    border-top:2px solid var(--tinta)}
  .colunas>section{border-top:0}
  .colunas>.agenda{grid-area:agenda}
  .colunas>.contatos{grid-area:contatos}
  .colunas>.retornos{grid-area:retornos;border-top:1px solid var(--linha)}
  .colunas>.para-saber{grid-area:saber;border-top:1px solid var(--linha)}
  .numeros{grid-template-columns:repeat(3,1fr);gap:3rem}
  .numeros .nome{min-height:2.6em;display:flex;align-items:flex-end}
  .cartao{grid-template-columns:2.2rem 1fr;gap:0 .5rem;padding-left:1rem}
  .cartao .num{text-align:center}
  .cartao .conteudo>*{grid-column:2}
  .cartao.solto .conteudo>*{grid-column:1/-1}
}
@media (prefers-reduced-motion:no-preference){button.copiar{transition:filter .12s}}

@media print{
  @page{size:A4;margin:9mm}
  :root{--fundo:#fff;--folha:#fff;--tinta:#000;--tinta2:#333;--linha:#999;--destaque:#000;--suave:#fff;--sobre:#000;--aviso:#000}
  html{font-size:7.3pt}
  body{background:#fff}
  .faixa{background:#fff;color:#000;border-bottom:1px solid #000;padding:.2rem 0;text-align:left}
  .pagina{max-width:none;padding:0}
  header.topo-da-pagina{padding:.4rem 0 .5rem}
  h1{font-size:1.9rem;margin:0 0 .15rem}
  h2{font-size:1.2rem;margin-bottom:.4rem}
  section{padding:.55rem 0;border-top-width:1px}
  body{line-height:1.38}
  .ha-avisos,.mensagem,button.copiar,details.resto>ol,.contatos>.vazio,.subtitulo,.cartao.solto{display:none}
  details.resto{margin-top:.3rem}
  details.resto summary{list-style:none;color:#000;padding:0;min-height:0;font-weight:400}
  details.resto summary::-webkit-details-marker{display:none}
  details.resto summary::after{content:": estão na tela e com o agente."}
  .prioridades ol.c3{grid-template-columns:repeat(3,1fr);gap:1.2rem}
  .prioridades ol.c2{grid-template-columns:repeat(2,1fr);gap:1.2rem}
  .prioridades .num{font-size:1.8rem}
  .colunas{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:0 1.6rem;
    grid-template-areas:"contatos agenda" "contatos retornos" "contatos saber";grid-template-rows:auto auto 1fr;border-top:1px solid #000}
  .colunas>section{border-top:0}
  .colunas>.agenda{grid-area:agenda}.colunas>.contatos{grid-area:contatos}
  .colunas>.retornos{grid-area:retornos}.colunas>.para-saber{grid-area:saber}
  .cartoes{gap:.3rem}
  .cartao{padding:.3rem .5rem;border-radius:0;grid-template-columns:1.7rem 1fr;gap:0 .3rem;break-inside:avoid}
  .cartao .conteudo>*{grid-column:2}
  .cartao .num{font-size:1.3rem;text-align:center}
  .cartao .conteudo>.topo{margin-bottom:.1rem}
  .cartao .historico,.cartao .meta{margin-top:.05rem}
  .contatos>.nota{margin-top:.3rem}
  .retornos h3{margin-top:.6rem}
  .simples li{padding:.2rem 0}
  .numeros .nome{min-height:0}
  .numeros .valor{margin:.05rem 0 .2rem}
  .numeros .comparacao{margin-top:.15rem}
  .cartao h3{font-size:1.05rem}
  .etiqueta{padding:.05rem .4rem;border-width:1px}
  .linha-do-tempo .quando,.linha-do-tempo .oque{padding-bottom:.5rem}
  .numeros{grid-template-columns:repeat(3,1fr);gap:1.2rem}
  .numeros .n{font-size:2.4rem}
  .placar .periodo{margin:-.3rem 0 .5rem}
  .placar>.nota{margin-top:.5rem}
  .avisos{margin:.3rem 0 .6rem;padding:.5rem .7rem;border-width:1px;break-inside:avoid}
  .avisos ul{margin-top:.3rem;gap:.25rem}
  footer{padding-top:.5rem;max-width:none}
}
"""

JS = """
(function(){
  function avisar(botao, texto){
    var alvo = botao.parentNode.querySelector('.retorno');
    if (alvo) { alvo.textContent = texto; }
  }
  function marcar(el){
    try {
      var faixa = document.createRange();
      faixa.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(faixa);
      return true;
    } catch (erro) { return false; }
  }
  function copiarDoJeitoAntigo(el){
    if (!marcar(el)) { return false; }
    try { return document.execCommand('copy'); } catch (erro) { return false; }
  }
  function pronto(botao, deuCerto, el){
    if (deuCerto) {
      botao.textContent = 'Copiado';
      avisar(botao, 'Mensagem copiada. Cole onde você conversa com o cliente.');
      window.setTimeout(function(){ botao.textContent = 'Copiar'; }, 2500);
    } else {
      marcar(el);
      avisar(botao, 'Não consegui copiar sozinho. O texto ficou marcado: copie com Ctrl+C ou segure o dedo sobre ele.');
    }
  }
  document.addEventListener('click', function(ev){
    var botao = ev.target.closest ? ev.target.closest('button[data-copiar]') : null;
    if (!botao) { return; }
    var el = document.getElementById(botao.getAttribute('data-copiar'));
    if (!el) { return; }
    var texto = el.textContent;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(texto).then(
        function(){ pronto(botao, true, el); },
        function(){ pronto(botao, copiarDoJeitoAntigo(el), el); }
      );
    } else {
      pronto(botao, copiarDoJeitoAntigo(el), el);
    }
  });
})();
"""


def montar(empresa: str, hoje, hora: str, lista=None, placar=None, agenda=None, resumo=None, mensagens=None, dia=None,
           numeros=None, mostrar=None, avisos=None, omitidos: int = 0, config=None) -> str:
    """Devolve o HTML completo do painel. As entradas já devem ter passado pela limpeza.

    Os avisos de todos os blocos são sempre recolhidos e mostrados, mesmo os de um bloco desligado na configuração.
    """
    avisos = list(avisos or [])
    cfg = config or config_padrao()
    mostrar = mostrar or cfg["cartoes_abertos"]
    numeros = cfg["numeros_do_placar"] or numeros or []
    prontos = {
        "prioridades": bloco_prioridades(dia, cfg["titulo.prioridades"]),
        "agenda": bloco_agenda(agenda, avisos, cfg["titulo.agenda"]),
        "contatos": bloco_lista(lista, mensagens, mostrar, avisos, cfg["titulo.contatos"], cfg["mostrar_telefone"],
                                cfg["mostrar_cidade"]),
        "retornos": bloco_retornos(resumo, cfg["titulo.retornos"]),
        "para_saber": bloco_para_saber(dia, cfg["titulo.para_saber"]),
        "placar": bloco_placar(placar, numeros, avisos, cfg["titulo.placar"]),
    }
    linhas = []
    for grupo in _grupos_de_blocos(cfg):
        if len(grupo) > 1 and "contatos" in grupo:
            livre = "" if grupo == list(BLOCOS_EM_COLUNA) else f" livre l{len(grupo) - 1}"
            linhas += [f'<div class="colunas{livre}">'] + [prontos[b] for b in grupo] + ["</div>"]
        else:
            linhas += [prontos[b] for b in grupo]
    blocos_html = "\n".join(linhas)
    desligados = [NOMES_DOS_BLOCOS[b] for b in BLOCOS if not cfg["bloco." + b]]
    nota_desligados = (f'<p>Blocos desligados neste painel, a pedido: {e(", ".join(desligados))}. '
                       'Para ligar de novo, peça ao agente na conversa.</p>\n') if desligados else ""
    if isinstance(lista, dict) and txt(lista.get("data_referencia")) and txt(lista.get("data_referencia")) != hoje.isoformat():
        avisos.append(("Painel", f"A lista do dia neste painel é de {data_br(lista.get('data_referencia'))}, não de hoje."))
    if omitidos:
        avisos.append(("Painel", "Um ou mais dados com formato de CPF ou CNPJ vieram nos arquivos e foram omitidos desta página."))
    avisos_html = bloco_avisos(avisos)
    ha = ('<p class="ha-avisos"><a href="#avisos">Há avisos do sistema no fim desta página.</a> '
          'Leia antes de confiar nos números.</p>') if avisos_html else ""
    extenso = maiuscula_inicial(data_por_extenso(hoje))
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>Painel do dia, {e(empresa)}, {e(vc.fmt_data(hoje))}</title>
<style>{CSS}{css_da_config(cfg)}</style>
</head>
<body>
<p class="faixa">Protótipo em teste, acompanhado pela Lumina</p>
<div class="pagina">
<header class="topo-da-pagina">
<p class="empresa">{e(empresa)}</p>
<h1>{e(extenso)}</h1>
<p class="gerado">Painel gerado em {e(vc.fmt_data(hoje))}, às {e(hora)}. Ele mostra a situação desse momento e não se atualiza sozinho.</p>
{ha}
</header>
<main>
{blocos_html}
{avisos_html}
</main>
<footer>
{nota_desligados}<p>Este painel é só para leitura. Ele não grava nada e não envia nada.</p>
<p>Registros de contato e de resposta são feitos pela conversa com o agente. Quem envia as mensagens é você, pelo seu canal.</p>
</footer>
</div>
<script>{JS}</script>
</body>
</html>
"""


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=(
            "Monta o painel visual do dia em um único arquivo HTML, só para leitura, a partir do que os outros\n"
            "scripts já geraram. Não faz conta nova, não grava na base, não envia nada e funciona sem internet.\n"
            "Toda entrada é opcional: o bloco sem entrada mostra o que pedir ao agente."
        ),
        epilog=(
            "Exemplo:\n"
            '  python3 scripts/painel.py --empresa "Nome da empresa" --hoje 2026-12-03 --hora 08:40 \\\n'
            "      --lista saidas/lista-do-dia-2026-12-03.json --placar saidas/placar-2026-11.json \\\n"
            "      --agenda saidas/agenda-do-dia.json --resumo saidas/resumo-do-dia.json \\\n"
            "      --mensagens saidas/mensagens-do-dia.json --para-saber saidas/para-saber-hoje.json \\\n"
            "      --numeros clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m\n"
            "\n"
            "Formato de --agenda: a saída do agenda_ics.py, ou um JSON equivalente quando a agenda vem de conector:\n"
            '  {"origem": "agenda conectada", "eventos": [{"hora_inicio": "10:00", "hora_fim": "11:00",\n'
            '    "titulo": "Reunião com a loja", "local": "Videochamada", "dia_inteiro": false}], "avisos": []}\n'
            "\n"
            "Formato de --mensagens (só texto pronto para copiar; o painel não envia):\n"
            '  {"mensagens": [{"contato_id": "1501", "cliente": "Loja Exemplo", "texto": "Oi, tudo bem?",\n'
            '    "modelo": "L1", "variacao": "A"}]}\n'
            "  Obrigatório: texto, e contato_id ou cliente (para ligar a mensagem ao nome da lista).\n"
            "  Opcionais: modelo e variacao. Pode haver mais de uma mensagem por cliente.\n"
            "\n"
            "Formato de --para-saber (o que o bom-dia montou; as duas partes são opcionais):\n"
            '  {"prioridades": [{"texto": "Retorno da loja", "porque": "estava combinado para 01/12", "fonte": "base"}],\n'
            '   "para_saber": {"texto": "Objeção que apareceu: pedido mínimo alto.", "origem": "reunião de 02/12"}}\n'
            "  O painel mostra no máximo três prioridades, na ordem do arquivo.\n"
            "\n"
            "CPF e CNPJ nunca aparecem: se vierem em algum arquivo, o painel omite e avisa."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--empresa", metavar="NOME", default="", help="nome da empresa, como está na ficha da empresa")
    p.add_argument("--hoje", metavar="DATA", help="data de hoje (AAAA-MM-DD ou DD/MM/AAAA). Padrão: hoje em Brasília")
    p.add_argument("--hora", metavar="HH:MM", help='hora mostrada em "gerado em". Padrão: agora em Brasília')
    p.add_argument("--lista", metavar="ARQUIVO.json", help="lista do dia, saída do lista_diaria.py")
    p.add_argument("--placar", metavar="ARQUIVO.json", help="placar do mês, saída do placar.py")
    p.add_argument("--agenda", metavar="ARQUIVO.json", help="agenda do dia, saída do agenda_ics.py ou JSON equivalente")
    p.add_argument("--resumo", metavar="ARQUIVO.json", help="resumo do dia ou da semana, saída do resumo_periodo.py")
    p.add_argument("--mensagens", metavar="ARQUIVO.json", help="mensagens redigidas, no formato descrito abaixo")
    p.add_argument("--para-saber", metavar="ARQUIVO.json", dest="para_saber",
                   help='prioridades do dia e o "para saber hoje", no formato descrito abaixo')
    p.add_argument("--numeros", metavar="LISTA",
                   help="os três números da empresa no placar, pelos nomes do placar.py, separados por vírgula. "
                        "Sem isso, o painel mostra os três primeiros e avisa")
    p.add_argument("--mostrar", metavar="N", type=int, default=None,
                   help=f"quantos nomes da lista aparecem abertos; o resto fica em \"ver os outros\" (padrão: {MOSTRAR_PADRAO})")
    p.add_argument("--config", metavar="ARQUIVO.json", default=CONFIG_ARQUIVO,
                   help=f"configuração de aparência do painel, gravada pelo painel_config.py (padrão: {CONFIG_ARQUIVO}). "
                        "Sem o arquivo, sai o painel de fábrica")
    p.add_argument("--saida", metavar="ARQUIVO.html", default=SAIDA_PADRAO, help=f"onde gravar o painel (padrão: {SAIDA_PADRAO})")
    args = p.parse_args(argv)

    agora = resumo_periodo.agora_brasilia()
    hoje = vc.ler_data(args.hoje, "parâmetro --hoje") if args.hoje else agora.date()
    hora = args.hora or agora.strftime("%H:%M")
    if not _RE_HORA.match(hora):
        raise vc.ErroVendas(f'A hora "{hora}" não está no formato HH:MM. Exemplo: 08:40.')
    if args.mostrar is not None and args.mostrar < 1:
        raise vc.ErroVendas("A opção --mostrar precisa ser 1 ou mais.")

    limpeza, avisos = Limpeza(), []
    config, avisos_da_config = ler_config(args.config)
    avisos += [(FONTE_CONFIG, limpeza.texto(a)) for a in avisos_da_config]
    empresa = limpeza.texto(args.empresa.strip()) or "Empresa não informada"
    lista = ler_entrada(args.lista, "lista do dia", limpeza, avisos)
    placar = ler_entrada(args.placar, "placar", limpeza, avisos)
    agenda = ler_entrada(args.agenda, "agenda", limpeza, avisos)
    resumo = ler_entrada(args.resumo, "resumo do dia", limpeza, avisos)
    mensagens = ler_entrada(args.mensagens, "mensagens redigidas", limpeza, avisos)
    dia = ler_entrada(args.para_saber, "para saber hoje", limpeza, avisos)
    for nome, dados in (("lista do dia", lista), ("placar", placar), ("resumo do dia", resumo), ("para saber hoje", dia)):
        if isinstance(dados, list):
            avisos.append(("Painel", f"O arquivo de {nome} não está no formato esperado. O bloco ficou vazio."))
    lista, placar, resumo, dia = (d if isinstance(d, dict) else None for d in (lista, placar, resumo, dia))
    if isinstance(agenda, list):
        agenda = {"eventos": agenda}
    numeros = [n.strip() for n in (args.numeros or "").split(",") if n.strip()]

    pagina = montar(empresa, hoje, hora, lista=lista, placar=placar, agenda=agenda, resumo=resumo, mensagens=mensagens,
                    dia=dia, numeros=numeros, mostrar=args.mostrar, avisos=avisos, omitidos=limpeza.omitidos, config=config)
    pasta = os.path.dirname(os.path.abspath(args.saida))
    try:
        os.makedirs(pasta, exist_ok=True)
        with open(args.saida, "w", encoding="utf-8") as f:
            f.write(pagina)
    except OSError as erro:
        raise vc.ErroVendas(f'Não consegui gravar "{args.saida}": {erro.strerror}.') from None

    faltam = [nome for nome, dados in (("lista do dia", lista), ("placar", placar), ("agenda", agenda), ("resumo do dia", resumo),
                                       ("mensagens redigidas", mensagens), ("para saber hoje", dia)) if dados is None]
    print(f"Painel gravado em: {os.path.abspath(args.saida)}")
    print("Para ver, abra esse arquivo no navegador. Ele é só para leitura e funciona sem internet.")
    if faltam:
        print("Blocos sem dados: " + ", ".join(faltam) + ".")
    if limpeza.omitidos:
        print("Atenção: dados com formato de CPF ou CNPJ foram omitidos do painel.")
    if avisos_da_config:
        print("Atenção: a configuração do painel tem valor que não vale. O painel usou o padrão nesses pontos e mostra o aviso.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
