#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conhecimento.py: guarda e consulta o que a empresa aprende sobre os clientes e sobre a venda.

Tudo fica em arquivos de texto dentro da pasta conhecimento/ do projeto:
  conhecimento/clientes/<contato_id>-<apelido>.md   uma ficha por cliente
  conhecimento/empresa/objecoes.md                  objeções ouvidas e respostas que funcionaram
  conhecimento/empresa/perguntas-frequentes.md      perguntas sobre produto e a resposta certa
  conhecimento/empresa/concorrentes.md              concorrentes citados por clientes
  conhecimento/empresa/aprendizados.md              o que o vendedor aprendeu e quer guardar
  conhecimento/para-saber-hoje.md                   registro do que já foi mostrado no "para saber hoje"

Regras que o script garante:
  - toda linha tem data, código, quem disse e origem;
  - nenhuma linha é apagada nem alterada. Para corrigir, acrescenta-se uma linha nova;
  - não existe a opção de registrar opinião do agente: só o que o cliente disse, o que o
    vendedor informou ou o que está em um sistema (Bling, base, agenda);
  - texto com cara de dado pessoal sensível (saúde, religião, política, finanças pessoais)
    é barrado, e só passa se o vendedor confirmar que não é dado pessoal de cliente.

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None

PASTA_PADRAO = "conhecimento"
ARQ_PARA_SABER = "para-saber-hoje.md"

SECOES_FICHA = [
    ("quem", "Quem é", "f"),
    ("compra", "O que compra e como decide", "h"),
    ("combinados", "Combinados e pendências", "c"),
    ("objecoes", "Objeções e dúvidas deste cliente", "o"),
    ("reunioes", "Reuniões e conversas", "r"),
    ("contato", "Como prefere ser contatado", "t"),
]
SECAO_POR_CHAVE = {c: (titulo, prefixo) for c, titulo, prefixo in SECOES_FICHA}

TIPOS_EMPRESA = {
    "objecao": ("objecoes.md", "Objeções ouvidas e respostas que funcionaram", "ob",
                "Cada linha: a objeção nas palavras do cliente e, quando houver, a resposta que funcionou."),
    "pergunta": ("perguntas-frequentes.md", "Perguntas frequentes sobre produto", "pf",
                 "Cada linha: a pergunta do cliente e a resposta certa, conferida com o perfil da empresa ou com o dono."),
    "concorrente": ("concorrentes.md", "Concorrentes citados por clientes", "cc",
                    "Cada linha: o que o cliente disse sobre um concorrente. É a fala do cliente, não um fato conferido."),
    "aprendizado": ("aprendizados.md", "Aprendizados da empresa", "ap",
                    "Cada linha: algo que o vendedor aprendeu e quis guardar."),
}

FONTES = {
    "cliente": "cliente disse",
    "vendedor": "vendedor informou",
    "bling": "está no Bling",
    "base": "está na base",
    "agenda": "está na agenda",
}
FONTE_POR_ROTULO = {v: k for k, v in FONTES.items()}

# Palavras que acendem o alerta de dado pessoal sensível. A lista é curta de propósito:
# o alerta pode ser liberado pelo vendedor quando o assunto é o negócio, não a pessoa.
TERMOS_SENSIVEIS = [
    # termos terminados em * valem como começo de palavra; os outros, como palavra inteira
    "doenca", "doente", "cancer", "depressao", "diagnostico", "cirurgia", "internado", "internada",
    "tratamento medico", "remedio controlado", "gravida", "gravidez", "deficiencia",
    "religiao", "evangelic*", "catolic*", "espirita", "umbanda", "candomble", "ateu",
    "partido politico", "vota no", "vota em", "votou", "eleitor", "petista", "bolsonarista", "lulista",
    "politica dele", "politica dela", "posicao politica", "orientacao sexual", "homossexual",
    "divida pessoal", "dividas pessoais", "endividad*", "nome sujo", "serasa", "divorcio", "pensao alimenticia",
    "salario dele", "salario dela", "cpf", "antecedentes criminais", "processo criminal",
    "sindicalizad*", "etnia",
]


class ErroConhecimento(Exception):
    """Erro com mensagem pronta para uma pessoa leiga ler."""


# --------------------------------------------------------------------------- #
# Apoio
# --------------------------------------------------------------------------- #

def sem_acento(texto) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def apelidar(nome: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", sem_acento(nome)).strip("-")
    return s[:40].strip("-") or "cliente"


def limpar_id(valor) -> str:
    s = str(valor or "").strip()
    if _RE_DOCUMENTO.search(s):
        raise ErroConhecimento(
            "O código informado parece um CPF ou CNPJ. Use o código do cliente no Bling (contato_id). Nada foi gravado."
        )
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return re.sub(r"[^A-Za-z0-9]", "", s)


def hoje() -> date:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        except Exception:
            pass
    return datetime.now(timezone(timedelta(hours=-3))).date()


def ler_data(texto, campo: str = "data") -> date:
    if isinstance(texto, date):
        return texto
    s = str(texto or "").strip()
    if not s or sem_acento(s) == "hoje":
        return hoje()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        partes = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if not m:
            raise ErroConhecimento(
                f'Não entendi a {campo}: "{s}". Use DD/MM/AAAA (03/12/2026) ou AAAA-MM-DD (2026-12-03).'
            )
        partes = (int(m.group(3)), int(m.group(2)), int(m.group(1)))
    try:
        return date(*partes)
    except ValueError:
        raise ErroConhecimento(f'A {campo} "{s}" não existe no calendário.') from None


def fmt_data(d: date) -> str:
    return d.strftime("%d/%m/%Y")


# CPF e CNPJ nunca entram no conhecimento. Mesma regra do vendas_core.py (este script não depende dele).
_RE_DOCUMENTO = re.compile(
    r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)"
    r"|(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)"
    r"|(?<!\d)\d{14}(?!\d)"
    r"|\b(?:cpf|cnpj)\b\D{0,15}\d[\d.\-/ ]{9,}\d",
    re.IGNORECASE,
)


def campo_limpo(texto, nome: str, obrigatorio: bool = True) -> str:
    s = re.sub(r"\s+", " ", str(texto or "")).strip()
    s = s.replace("|", "/")
    if obrigatorio and not s:
        raise ErroConhecimento(f'Faltou informar: {nome}. Nada foi gravado.')
    if _RE_DOCUMENTO.search(s):
        raise ErroConhecimento(
            "Este texto parece trazer um CPF ou CNPJ. Esse número não é gravado em lugar nenhum. "
            "Tire o número e tente de novo. Nada foi gravado."
        )
    return s


def conferir_sensivel(texto: str, liberado: bool):
    if liberado:
        return
    base = " " + sem_acento(texto) + " "
    achados = []
    for termo in TERMOS_SENSIVEIS:
        if termo.endswith("*"):
            padrao = r"(?<![a-z])" + re.escape(termo[:-1])
        else:
            padrao = r"(?<![a-z])" + re.escape(termo) + r"(?![a-z])"
        if re.search(padrao, base):
            achados.append(termo.rstrip("*"))
    if achados:
        raise ErroConhecimento(
            "Este texto parece ter dado pessoal sensível (palavras: " + ", ".join(achados[:5]) + "). "
            "Não guardamos saúde, religião, política nem finanças pessoais de cliente. Nada foi gravado. "
            "Reescreva sem essa parte. Se o assunto for o negócio e não a vida da pessoa, "
            "confirme com o vendedor e repita o comando com --nao-e-dado-sensivel."
        )


def ler_linhas(caminho: str) -> list:
    try:
        with open(caminho, "r", encoding="utf-8-sig") as f:
            return f.read().split("\n")
    except FileNotFoundError:
        raise ErroConhecimento(f'Arquivo não encontrado: "{caminho}".') from None
    except (OSError, UnicodeDecodeError) as e:
        raise ErroConhecimento(f'Não consegui ler "{caminho}": {e}.') from None


def gravar_linhas(caminho: str, linhas: list):
    try:
        os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
        tmp = caminho + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(linhas).rstrip("\n") + "\n")
        os.replace(tmp, caminho)
    except OSError as e:
        raise ErroConhecimento(f'Não consegui gravar "{caminho}": {e.strerror}.') from None


_RE_LINHA = re.compile(r"^- (\d{2}/\d{2}/\d{4}) \| ([a-z]{1,2}\d+) \| ([^|]+) \| (.*)$")


def interpretar(linha: str):
    """Transforma uma linha de conhecimento em dict. Linha que não é registro devolve None."""
    m = _RE_LINHA.match(linha.rstrip())
    if not m:
        return None
    resto = [p.strip() for p in m.group(4).split(" | ")]
    try:
        data_da_linha = ler_data(m.group(1))
    except ErroConhecimento:
        return None  # linha editada à mão com data que não existe: é ignorada
    reg = {
        "data": data_da_linha, "codigo": m.group(2), "quem_disse": m.group(3).strip(),
        "texto": resto[0] if resto else "", "origem": "", "resposta": "", "prazo": None,
        "quem_deve": "", "resolve": "", "corrige": "", "contato": "",
    }
    for parte in resto[1:]:
        chave, _, valor = parte.partition(":")
        chave, valor = sem_acento(chave), valor.strip()
        if chave == "origem":
            reg["origem"] = valor
        elif chave == "resposta que funcionou" or chave == "resposta":
            reg["resposta"] = valor
        elif chave == "prazo":
            try:
                reg["prazo"] = ler_data(valor)
            except ErroConhecimento:
                reg["prazo"] = None
        elif chave == "quem deve":
            reg["quem_deve"] = valor
        elif chave == "resolve":
            reg["resolve"] = valor
        elif chave == "corrige":
            reg["corrige"] = valor
        elif chave == "contato":
            reg["contato"] = valor
    return reg


def montar_linha(d: date, codigo: str, fonte: str, texto: str, origem: str, extras: list) -> str:
    partes = [fmt_data(d), codigo, FONTES[fonte], texto]
    partes += [f"{k}: {v}" for k, v in extras if v]
    partes.append(f"origem: {origem}")
    return "- " + " | ".join(partes)


def proximo_codigo(linhas: list, prefixo: str) -> str:
    maior = 0
    for l in linhas:
        reg = interpretar(l)
        if reg:
            m = re.fullmatch(re.escape(prefixo) + r"(\d+)", reg["codigo"])
            if m:
                maior = max(maior, int(m.group(1)))
    return f"{prefixo}{maior + 1:02d}"


def serializar(reg: dict) -> dict:
    s = dict(reg)
    s["data"] = reg["data"].isoformat()
    s["prazo"] = reg["prazo"].isoformat() if reg.get("prazo") else None
    return s


# --------------------------------------------------------------------------- #
# Fichas de cliente
# --------------------------------------------------------------------------- #

def pasta_clientes(pasta: str) -> str:
    return os.path.join(pasta, "clientes")


def pasta_empresa(pasta: str) -> str:
    return os.path.join(pasta, "empresa")


def listar_fichas(pasta: str) -> list:
    p = pasta_clientes(pasta)
    if not os.path.isdir(p):
        return []
    saida = []
    for nome in sorted(os.listdir(p)):
        if not nome.endswith(".md"):
            continue
        cid, _, apelido = nome[:-3].partition("-")
        caminho = os.path.join(p, nome)
        titulo = ""
        registros = []
        for l in ler_linhas(caminho):
            if l.startswith("# ") and not titulo:
                titulo = l[2:].replace("Ficha do cliente:", "").strip()
            reg = interpretar(l)
            if reg:
                registros.append(reg)
        saida.append({
            "contato_id": cid, "apelido": apelido, "cliente": titulo or apelido, "arquivo": caminho,
            "linhas": len(registros),
            "ultima_anotacao": max((r["data"] for r in registros), default=None),
        })
    return saida


def achar_ficha(pasta: str, contato_id: str = "", nome: str = "") -> str:
    fichas = listar_fichas(pasta)
    cid = limpar_id(contato_id)
    if cid:
        achadas = [f for f in fichas if f["contato_id"] == cid]
        if len(achadas) == 1:
            return achadas[0]["arquivo"]
        if len(achadas) > 1:
            raise ErroConhecimento(
                f'Há mais de uma ficha com o código {cid}: ' + ", ".join(os.path.basename(f["arquivo"]) for f in achadas)
                + ". Avise a Lumina para juntar as fichas."
            )
        raise ErroConhecimento(
            f'Não há ficha para o cliente de código {cid}. Crie com: conhecimento.py criar-ficha --contato-id {cid} --nome "Nome do cliente".'
        )
    alvo = sem_acento(nome)
    if not alvo:
        raise ErroConhecimento("Informe o cliente: --contato-id (código do cliente no Bling) ou --cliente (nome).")
    achadas = [f for f in fichas if alvo in sem_acento(f["cliente"]) or apelidar(nome) in f["apelido"]]
    if len(achadas) == 1:
        return achadas[0]["arquivo"]
    if not achadas:
        raise ErroConhecimento(f'Não achei ficha de cliente com o nome "{nome}". Veja as fichas com: conhecimento.py listar clientes.')
    raise ErroConhecimento(
        f'O nome "{nome}" bate com mais de uma ficha: ' + "; ".join(f'{f["cliente"]} (código {f["contato_id"]})' for f in achadas)
        + ". Repita com --contato-id."
    )


_RE_CODIGO_PROTEGIDO = re.compile(r"C\d{4,}")


def modo_protegido_ligado(pasta: str) -> bool:
    """Diz se a base do projeto desta pasta de conhecimento está no modo protegido.

    A base é procurada ao lado da pasta de conhecimento (base/base-de-acompanhamento.xlsx). Sem a base
    nesse lugar, vale só o desenho do código: código C0042 é sempre tratado como modo protegido.
    """
    base = os.path.join(os.path.dirname(os.path.abspath(pasta)), "base", "base-de-acompanhamento.xlsx")
    if not os.path.isfile(base):
        return False
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import vendas_core as vc
        return vc.modo_da_base(base) == vc.MODO_PROTEGIDO
    except Exception:
        return True   # na dúvida, o mais protegido


def nome_para_a_ficha(contato_id: str, nome: str, protegido: bool) -> str:
    """No modo protegido a ficha leva só o código do cliente: o nome fica na pasta privado/."""
    cid = str(contato_id or "").strip()
    nome = str(nome or "").strip()
    if protegido or _RE_CODIGO_PROTEGIDO.fullmatch(cid):
        if not _RE_CODIGO_PROTEGIDO.fullmatch(cid):
            raise ErroConhecimento(
                "Esta empresa está no modo protegido: a ficha é criada pelo código do cliente (por exemplo C0042), "
                "nunca pelo nome. Para achar o código, use o buscar_cliente.py. Nada foi gravado."
            )
        if nome and nome != cid:
            raise ErroConhecimento(
                f"No modo protegido o nome do cliente não entra na ficha: fica só o código {cid}. "
                "Tire a opção --nome e tente de novo. Nada foi gravado."
            )
        return cid
    return nome


def criar_ficha(pasta: str, contato_id: str, nome: str, apelido: str = "") -> dict:
    nome = nome_para_a_ficha(contato_id, nome, modo_protegido_ligado(pasta))
    if _RE_CODIGO_PROTEGIDO.fullmatch(str(contato_id or "").strip()):
        apelido = "cliente"
    nome = campo_limpo(nome, "nome do cliente (--nome)")
    cid = limpar_id(contato_id) or "semid"
    ap = apelidar(apelido or nome)
    if cid != "semid":
        existentes = [f for f in listar_fichas(pasta) if f["contato_id"] == cid]
        if existentes:
            return {"criada": False, "arquivo": existentes[0]["arquivo"],
                    "mensagem": f'Já existe ficha para o código {cid}: {existentes[0]["arquivo"]}. Nada foi mudado.'}
    caminho = os.path.join(pasta_clientes(pasta), f"{cid}-{ap}.md")
    if os.path.exists(caminho):
        return {"criada": False, "arquivo": caminho, "mensagem": f"Já existe a ficha {caminho}. Nada foi mudado."}
    linhas = [
        f"# Ficha do cliente: {nome}",
        "",
        f"- Código do cliente (contato_id): {cid if cid != 'semid' else 'sem código no Bling'}",
        f"- Ficha criada em: {fmt_data(hoje())}",
        "",
        "Como ler: cada linha tem data, código, quem disse, o texto e a origem.",
        "Nenhuma linha é apagada. Para corrigir, acrescenta-se uma linha nova que cita o código da antiga.",
        "Aqui não entram saúde, religião, política nem finanças pessoais de ninguém.",
        "",
    ]
    for _, titulo, _ in SECOES_FICHA:
        linhas += [f"## {titulo}", ""]
    gravar_linhas(caminho, linhas)
    return {"criada": True, "arquivo": caminho, "mensagem": f"Ficha criada: {caminho}"}


def acrescentar_na_secao(caminho: str, titulo_secao: str, prefixo: str, montar) -> dict:
    """Acrescenta uma linha no fim da seção. Só acrescenta: nenhuma linha existente muda."""
    linhas = ler_linhas(caminho)
    while linhas and linhas[-1] == "":
        linhas.pop()
    antes = [l for l in linhas if interpretar(l)]
    ini = next((i for i, l in enumerate(linhas) if l.strip() == f"## {titulo_secao}"), None)
    if ini is None:
        linhas += ["", f"## {titulo_secao}", ""]
        ini = len(linhas) - 2
    fim = next((i for i in range(ini + 1, len(linhas)) if linhas[i].startswith("## ")), len(linhas))
    pos = fim
    while pos > ini + 1 and linhas[pos - 1].strip() == "":
        pos -= 1
    codigo = proximo_codigo(linhas, prefixo)
    nova = montar(codigo)
    linhas.insert(pos, nova)
    if pos == ini + 1:
        linhas.insert(pos, "")
        pos += 1
    if pos + 1 < len(linhas) and linhas[pos + 1].startswith("## "):
        linhas.insert(pos + 1, "")
    depois = [l for l in linhas if interpretar(l)]
    if [l for l in depois if l != nova] != antes:
        raise ErroConhecimento("Erro interno: a gravação mudaria linhas antigas. Nada foi gravado. Avise a Lumina.")
    gravar_linhas(caminho, linhas)
    return {"arquivo": caminho, "codigo": codigo, "linha": nova}


def anotar(pasta: str, contato_id: str, cliente: str, secao: str, texto: str, fonte: str, origem: str,
           data=None, prazo=None, quem_deve: str = "", corrige: str = "", liberado: bool = False) -> dict:
    if secao not in SECAO_POR_CHAVE:
        raise ErroConhecimento(f'Seção desconhecida: "{secao}". Use uma destas: {", ".join(SECAO_POR_CHAVE)}.')
    if fonte not in FONTES:
        raise ErroConhecimento(
            f'Em --quem-disse use: {", ".join(FONTES)}. Opinião ou dedução do agente não entra na ficha.'
        )
    texto = campo_limpo(texto, "o texto da anotação (--texto)")
    origem = campo_limpo(origem, 'a origem (--origem), por exemplo "reunião de 02/12/2026" ou "contado pelo vendedor em 03/12/2026"')
    conferir_sensivel(texto, liberado)
    d = ler_data(data)
    extras = []
    if quem_deve or prazo:
        if secao != "combinados":
            raise ErroConhecimento("Prazo e quem deve só valem na seção combinados.")
    if secao == "combinados":
        qd = sem_acento(quem_deve)
        if qd not in ("nos", "cliente"):
            raise ErroConhecimento('Em um combinado, informe quem ficou de fazer: --quem-deve nos ou --quem-deve cliente.')
        extras.append(("quem deve", "nós" if qd == "nos" else "cliente"))
        extras.append(("prazo", fmt_data(ler_data(prazo, "data do prazo")) if prazo else "sem data combinada"))
    if corrige:
        extras.append(("corrige", campo_limpo(corrige, "código da linha corrigida")))
    caminho = achar_ficha(pasta, contato_id, cliente)
    titulo, prefixo = SECAO_POR_CHAVE[secao]
    return acrescentar_na_secao(caminho, titulo, prefixo,
                                lambda cod: montar_linha(d, cod, fonte, texto, origem, extras))


def resolver(pasta: str, contato_id: str, cliente: str, codigo: str, texto: str, fonte: str, origem: str, data=None) -> dict:
    if fonte not in FONTES:
        raise ErroConhecimento(f'Em --quem-disse use: {", ".join(FONTES)}.')
    codigo = campo_limpo(codigo, "o código do combinado (--codigo)").lower()
    texto = campo_limpo(texto, "o que aconteceu (--texto)")
    origem = campo_limpo(origem, "a origem (--origem)")
    caminho = achar_ficha(pasta, contato_id, cliente)
    registros = [r for r in (interpretar(l) for l in ler_linhas(caminho)) if r]
    alvo = next((r for r in registros if r["codigo"] == codigo), None)
    if alvo is None or not alvo["quem_deve"]:
        raise ErroConhecimento(f'Não achei o combinado {codigo} nesta ficha. Veja os abertos com: conhecimento.py pendencias.')
    if any(r["resolve"] == codigo for r in registros):
        raise ErroConhecimento(f"O combinado {codigo} já está marcado como resolvido. Nada foi gravado.")
    d = ler_data(data)
    titulo, prefixo = SECAO_POR_CHAVE["combinados"]
    return acrescentar_na_secao(caminho, titulo, prefixo,
                                lambda cod: montar_linha(d, cod, fonte, texto, origem, [("resolve", codigo)]))


def pendencias(pasta: str, referencia=None, contato_id: str = "") -> dict:
    """Combinados ainda abertos em todas as fichas, com os dias de atraso calculados."""
    ref = ler_data(referencia)
    cid_filtro = limpar_id(contato_id)
    itens = []
    for ficha in listar_fichas(pasta):
        if cid_filtro and ficha["contato_id"] != cid_filtro:
            continue
        registros = [r for r in (interpretar(l) for l in ler_linhas(ficha["arquivo"])) if r]
        resolvidos = {r["resolve"] for r in registros if r["resolve"]}
        for r in registros:
            if not r["quem_deve"] or r["codigo"] in resolvidos:
                continue
            if r["prazo"] is None:
                situacao, dias = "sem data", None
            else:
                dias = (ref - r["prazo"]).days
                situacao = "vencido" if dias > 0 else ("vence hoje" if dias == 0 else "no prazo")
            itens.append({
                "contato_id": ficha["contato_id"], "cliente": ficha["cliente"], "codigo": r["codigo"],
                "texto": r["texto"], "quem_deve": r["quem_deve"],
                "prazo": r["prazo"].isoformat() if r["prazo"] else None,
                "situacao": situacao, "dias_de_atraso": dias if (dias or 0) > 0 else 0,
                "dias_ate_o_prazo": -dias if dias is not None and dias < 0 else 0,
                "anotado_em": r["data"].isoformat(), "origem": r["origem"],
            })
    ordem = {"vencido": 0, "vence hoje": 1, "no prazo": 2, "sem data": 3}
    itens.sort(key=lambda i: (ordem[i["situacao"]], i["prazo"] or "9999", i["cliente"]))
    return {
        "data_de_referencia": ref.isoformat(),
        "total_abertos": len(itens),
        "vencidos": sum(1 for i in itens if i["situacao"] == "vencido"),
        "vencem_hoje": sum(1 for i in itens if i["situacao"] == "vence hoje"),
        "nossos_vencidos_ou_de_hoje": sum(1 for i in itens if i["quem_deve"] == "nós" and i["situacao"] in ("vencido", "vence hoje")),
        "itens": itens,
    }


# --------------------------------------------------------------------------- #
# Aprendizados da empresa
# --------------------------------------------------------------------------- #

def arquivo_empresa(pasta: str, tipo: str) -> str:
    return os.path.join(pasta_empresa(pasta), TIPOS_EMPRESA[tipo][0])


def aprender(pasta: str, tipo: str, texto: str, fonte: str, origem: str, resposta: str = "",
             contato_id: str = "", data=None, corrige: str = "", liberado: bool = False) -> dict:
    if tipo not in TIPOS_EMPRESA:
        raise ErroConhecimento(f'Tipo desconhecido: "{tipo}". Use: {", ".join(TIPOS_EMPRESA)}.')
    if fonte not in FONTES:
        raise ErroConhecimento(
            f'Em --quem-disse use: {", ".join(FONTES)}. Opinião ou dedução do agente não entra no conhecimento.'
        )
    texto = campo_limpo(texto, "o texto (--texto)")
    origem = campo_limpo(origem, "a origem (--origem)")
    resposta = campo_limpo(resposta, "resposta", obrigatorio=False)
    conferir_sensivel(texto + " " + resposta, liberado)
    d = ler_data(data)
    nome_arq, titulo, prefixo, explicacao = TIPOS_EMPRESA[tipo]
    caminho = arquivo_empresa(pasta, tipo)
    if not os.path.exists(caminho):
        gravar_linhas(caminho, [
            f"# {titulo}", "", explicacao,
            "Toda linha tem data, código, quem disse e origem. Nenhuma linha é apagada.", "",
            "## Registros", "",
        ])
    extras = []
    if resposta:
        extras.append(("resposta que funcionou" if tipo == "objecao" else "resposta", resposta))
    cid = limpar_id(contato_id)
    if cid:
        extras.append(("contato", cid))
    if corrige:
        extras.append(("corrige", campo_limpo(corrige, "código da linha corrigida")))
    r = acrescentar_na_secao(caminho, "Registros", prefixo,
                             lambda cod: montar_linha(d, cod, fonte, texto, origem, extras))
    r["tipo"] = tipo
    return r


def registros_empresa(pasta: str) -> list:
    saida = []
    for tipo, (nome_arq, *_resto) in TIPOS_EMPRESA.items():
        caminho = arquivo_empresa(pasta, tipo)
        if not os.path.exists(caminho):
            continue
        for l in ler_linhas(caminho):
            reg = interpretar(l)
            if reg:
                reg["tipo"] = tipo
                reg["arquivo"] = caminho
                saida.append(reg)
    return saida


# --------------------------------------------------------------------------- #
# Para saber hoje
# --------------------------------------------------------------------------- #

def historico_para_saber(pasta: str) -> list:
    caminho = os.path.join(pasta, ARQ_PARA_SABER)
    if not os.path.exists(caminho):
        return []
    saida = []
    for l in ler_linhas(caminho):
        m = re.match(r"^- (\d{2}/\d{2}/\d{4}) \| mostrado: ([^|]+?)(?: \| (.*))?$", l.rstrip())
        if m:
            saida.append({"data": ler_data(m.group(1)), "chave": m.group(2).strip()})
    return saida


def para_saber(pasta: str, referencia=None, clientes_do_dia=None, quantos: int = 3) -> dict:
    """Escolhe os candidatos ao "para saber hoje".

    Ordem: 1) ligado a cliente que está na agenda do dia; 2) mais recente.
    Nunca repete o que foi mostrado no último dia de uso anterior. O que já foi
    mostrado nos últimos 7 dias vai para o fim da fila.
    """
    ref = ler_data(referencia)
    ids_dia = {limpar_id(c) for c in (clientes_do_dia or []) if limpar_id(c)}
    hist = [h for h in historico_para_saber(pasta) if h["data"] < ref]
    ultimo_dia = max((h["data"] for h in hist), default=None)
    da_vespera = {h["chave"] for h in hist if h["data"] == ultimo_dia}
    recentes = {h["chave"] for h in hist if 0 < (ref - h["data"]).days <= 7}
    ja_hoje = [h["chave"] for h in historico_para_saber(pasta) if h["data"] == ref]

    corrigidos = set()
    todos = registros_empresa(pasta)
    for r in todos:
        if r["corrige"]:
            corrigidos.add((r["tipo"], r["corrige"]))
    candidatos = []
    for r in todos:
        if (r["tipo"], r["codigo"]) in corrigidos or r["data"] > ref:
            continue
        chave = f'{TIPOS_EMPRESA[r["tipo"]][0]}#{r["codigo"]}'
        if chave in da_vespera:
            continue
        ligado = bool(r["contato"]) and r["contato"] in ids_dia
        candidatos.append({
            "chave": chave, "tipo": r["tipo"], "codigo": r["codigo"], "data": r["data"].isoformat(),
            "quem_disse": r["quem_disse"], "texto": r["texto"], "resposta": r["resposta"],
            "origem": r["origem"], "contato": r["contato"],
            "ligado_a_agenda_de_hoje": ligado,
            "mostrado_nos_ultimos_7_dias": chave in recentes,
            "dias_desde_o_registro": (ref - r["data"]).days,
            "_ordem": (0 if ligado else 1, 1 if chave in recentes else 0, -r["data"].toordinal(), r["codigo"]),
        })
    candidatos.sort(key=lambda c: c["_ordem"])
    for c in candidatos:
        c.pop("_ordem")
    return {
        "data_de_referencia": ref.isoformat(),
        "ja_mostrado_hoje": ja_hoje,
        "nao_repetir_da_vespera": sorted(da_vespera),
        "candidatos": candidatos[:max(1, quantos)],
        "total_de_candidatos": len(candidatos),
        "observacao": (
            "Sem candidatos no conhecimento. Use uma novidade do perfil da empresa (lançamento ou oferta autorizada) "
            "que não seja a mesma da véspera, ou diga que hoje não há item novo."
        ) if not candidatos else "",
    }


def marcar_para_saber(pasta: str, chave: str, data=None, resumo: str = "") -> dict:
    chave = campo_limpo(chave, "o que foi mostrado (--chave)")
    d = ler_data(data)
    caminho = os.path.join(pasta, ARQ_PARA_SABER)
    if not os.path.exists(caminho):
        gravar_linhas(caminho, [
            '# Registro do "para saber hoje"', "",
            "Uma linha por item mostrado ao vendedor. Serve para não repetir o da véspera.", "",
        ])
    linhas = ler_linhas(caminho)
    while linhas and linhas[-1] == "":
        linhas.pop()
    nova = f"- {fmt_data(d)} | mostrado: {chave}"
    resumo = campo_limpo(resumo, "resumo", obrigatorio=False)
    if resumo:
        nova += f" | {resumo}"
    linhas.append(nova)
    gravar_linhas(caminho, linhas)
    return {"arquivo": caminho, "linha": nova}


# --------------------------------------------------------------------------- #
# Listar e buscar
# --------------------------------------------------------------------------- #

def listar(pasta: str, o_que: str = "tudo") -> dict:
    saida = {}
    if o_que in ("tudo", "clientes"):
        saida["clientes"] = [
            {"contato_id": f["contato_id"], "cliente": f["cliente"], "arquivo": f["arquivo"], "linhas": f["linhas"],
             "ultima_anotacao": f["ultima_anotacao"].isoformat() if f["ultima_anotacao"] else None}
            for f in listar_fichas(pasta)
        ]
    if o_que in ("tudo", "aprendizados"):
        regs = registros_empresa(pasta)
        saida["aprendizados"] = [
            {"tipo": t, "arquivo": arquivo_empresa(pasta, t),
             "linhas": sum(1 for r in regs if r["tipo"] == t),
             "ultima_anotacao": max((r["data"] for r in regs if r["tipo"] == t), default=None)}
            for t in TIPOS_EMPRESA
        ]
        for a in saida["aprendizados"]:
            a["ultima_anotacao"] = a["ultima_anotacao"].isoformat() if a["ultima_anotacao"] else None
    return saida


def buscar(pasta: str, termo: str) -> dict:
    alvo = sem_acento(termo)
    if len(alvo) < 2:
        raise ErroConhecimento("Informe um termo de busca com pelo menos 2 letras.")
    achados = []
    arquivos = [(f["arquivo"], f["cliente"]) for f in listar_fichas(pasta)]
    arquivos += [(arquivo_empresa(pasta, t), TIPOS_EMPRESA[t][1]) for t in TIPOS_EMPRESA if os.path.exists(arquivo_empresa(pasta, t))]
    for caminho, rotulo in arquivos:
        secao = ""
        for l in ler_linhas(caminho):
            if l.startswith("## "):
                secao = l[3:].strip()
            reg = interpretar(l)
            if reg and alvo in sem_acento(l):
                achados.append({"onde": rotulo, "secao": secao, "arquivo": caminho, **serializar(reg)})
    achados.sort(key=lambda a: a["data"], reverse=True)
    return {"termo": termo, "total": len(achados), "achados": achados}


def ver(pasta: str, contato_id: str, cliente: str) -> dict:
    caminho = achar_ficha(pasta, contato_id, cliente)
    linhas = ler_linhas(caminho)
    return {"arquivo": caminho, "texto": "\n".join(linhas).rstrip("\n")}


# --------------------------------------------------------------------------- #
# Linha de comando
# --------------------------------------------------------------------------- #

def _mostrar(dados: dict, em_json: bool, texto: str):
    if em_json:
        print(json.dumps(dados, ensure_ascii=False, indent=2, default=str))
    else:
        print(texto)


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="conhecimento.py",
        description=(
            "Guarda e consulta o conhecimento da empresa: fichas de cliente e aprendizados. "
            "Só acrescenta linhas, com data e origem. Nunca apaga."
        ),
        epilog=(
            "Exemplos:\n"
            '  python3 scripts/conhecimento.py criar-ficha --contato-id 1501 --nome "Empório Aurora"\n'
            '  python3 scripts/conhecimento.py anotar --contato-id 1501 --secao combinados --quem-disse cliente \\\n'
            '      --texto "Enviar a tabela nova" --quem-deve nos --prazo 05/12/2026 --origem "reunião de 02/12/2026"\n'
            '  python3 scripts/conhecimento.py aprender --tipo objecao --quem-disse cliente --texto "Pedido mínimo alto" \\\n'
            '      --resposta "Sugerir combinação de itens" --origem "reunião de 02/12/2026, Empório Aurora" --contato-id 1501\n'
            "  python3 scripts/conhecimento.py pendencias\n"
            "  python3 scripts/conhecimento.py buscar frete\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--pasta", default=PASTA_PADRAO, metavar="PASTA",
                       help=f"pasta do conhecimento (padrão: {PASTA_PADRAO})")
    comum.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sub = p.add_subparsers(dest="comando", metavar="comando")

    def cliente_args(sp):
        sp.add_argument("--contato-id", default="", metavar="CODIGO", help="código do cliente no Bling (contato_id)")
        sp.add_argument("--cliente", default="", metavar="NOME", help="nome do cliente, se não souber o código")

    def registro_args(sp):
        sp.add_argument("--texto", required=True, help="o que guardar, em uma frase")
        sp.add_argument("--quem-disse", required=True, choices=list(FONTES), dest="fonte",
                        help="de onde vem a informação. Não existe a opção agente: opinião do agente não é registrada")
        sp.add_argument("--origem", required=True, help='onde isso apareceu. Ex.: "reunião de 02/12/2026, arquivo aurora.vtt"')
        sp.add_argument("--data", default="", metavar="DATA", help="data do registro (padrão: hoje)")
        sp.add_argument("--corrige", default="", metavar="CODIGO", help="código da linha antiga que esta linha corrige")
        sp.add_argument("--nao-e-dado-sensivel", action="store_true", dest="liberado",
                        help="use só depois que o vendedor confirmar que o texto não é dado pessoal sensível")

    sp = sub.add_parser("criar-ficha", parents=[comum], help="cria a ficha de um cliente (não mexe em ficha que já existe)")
    sp.add_argument("--contato-id", default="", metavar="CODIGO", help="código do cliente no Bling. Sem código, a ficha fica como semid")
    sp.add_argument("--nome", default="", help="nome do cliente ou da loja (só no modo simples; no modo protegido a ficha leva o código)")
    sp.add_argument("--apelido", default="", help="nome curto para o arquivo (padrão: tirado do nome)")

    sp = sub.add_parser("anotar", parents=[comum], help="acrescenta uma linha na ficha de um cliente")
    cliente_args(sp)
    sp.add_argument("--secao", required=True, choices=list(SECAO_POR_CHAVE),
                    help="em que parte da ficha: " + "; ".join(f"{c} = {t}" for c, t, _ in SECOES_FICHA))
    registro_args(sp)
    sp.add_argument("--quem-deve", default="", choices=["", "nos", "cliente"], help="só em combinados: quem ficou de fazer")
    sp.add_argument("--prazo", default="", metavar="DATA", help="só em combinados: data combinada")

    sp = sub.add_parser("resolver", parents=[comum], help="marca um combinado como resolvido (acrescenta linha, não apaga)")
    cliente_args(sp)
    sp.add_argument("--codigo", required=True, help="código do combinado, por exemplo c02")
    sp.add_argument("--texto", required=True, help="o que aconteceu")
    sp.add_argument("--quem-disse", required=True, choices=list(FONTES), dest="fonte")
    sp.add_argument("--origem", required=True)
    sp.add_argument("--data", default="", metavar="DATA")

    sp = sub.add_parser("aprender", parents=[comum], help="acrescenta um aprendizado da empresa")
    sp.add_argument("--tipo", required=True, choices=list(TIPOS_EMPRESA), help="objecao, pergunta, concorrente ou aprendizado")
    registro_args(sp)
    sp.add_argument("--resposta", default="", help="a resposta que funcionou (objeção) ou a resposta certa (pergunta)")
    sp.add_argument("--contato-id", default="", metavar="CODIGO", help="cliente ligado a este aprendizado, se houver")

    sp = sub.add_parser("ver", parents=[comum], help="mostra a ficha de um cliente")
    cliente_args(sp)

    sp = sub.add_parser("listar", parents=[comum], help="lista as fichas e os arquivos de aprendizado")
    sp.add_argument("o_que", nargs="?", default="tudo", choices=["tudo", "clientes", "aprendizados"])

    sp = sub.add_parser("buscar", parents=[comum], help="procura um termo em todo o conhecimento")
    sp.add_argument("termo")

    sp = sub.add_parser("pendencias", parents=[comum], help="lista os combinados em aberto, com atraso calculado")
    sp.add_argument("--data", default="", metavar="DATA", help="data de referência (padrão: hoje)")
    sp.add_argument("--contato-id", default="", metavar="CODIGO", help="só os combinados deste cliente")

    sp = sub.add_parser("para-saber", parents=[comum], help='escolhe os candidatos ao "para saber hoje"')
    sp.add_argument("--data", default="", metavar="DATA", help="data de referência (padrão: hoje)")
    sp.add_argument("--clientes-do-dia", default="", metavar="CODIGOS", help="códigos dos clientes com reunião hoje, separados por vírgula")
    sp.add_argument("--quantos", type=int, default=3)

    sp = sub.add_parser("marcar-para-saber", parents=[comum], help='registra o que foi mostrado no "para saber hoje"')
    sp.add_argument("--chave", required=True, help='a chave do candidato (ex.: objecoes.md#ob03) ou "perfil: lançamento X"')
    sp.add_argument("--data", default="", metavar="DATA")
    sp.add_argument("--resumo", default="")

    args = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if not args.comando:
        p.print_help()
        return 1
    try:
        c = args.comando
        if c == "criar-ficha":
            r = criar_ficha(args.pasta, args.contato_id, args.nome, args.apelido)
            _mostrar(r, args.json, r["mensagem"])
        elif c == "anotar":
            r = anotar(args.pasta, args.contato_id, args.cliente, args.secao, args.texto, args.fonte, args.origem,
                       args.data, args.prazo, args.quem_deve, args.corrige, args.liberado)
            _mostrar(r, args.json, f'Anotado em {r["arquivo"]} (código {r["codigo"]}):\n{r["linha"]}')
        elif c == "resolver":
            r = resolver(args.pasta, args.contato_id, args.cliente, args.codigo, args.texto, args.fonte, args.origem, args.data)
            _mostrar(r, args.json, f'Combinado marcado como resolvido em {r["arquivo"]}:\n{r["linha"]}')
        elif c == "aprender":
            r = aprender(args.pasta, args.tipo, args.texto, args.fonte, args.origem, args.resposta,
                         args.contato_id, args.data, args.corrige, args.liberado)
            _mostrar(r, args.json, f'Guardado em {r["arquivo"]} (código {r["codigo"]}):\n{r["linha"]}')
        elif c == "ver":
            r = ver(args.pasta, args.contato_id, args.cliente)
            _mostrar(r, args.json, r["texto"])
        elif c == "listar":
            r = listar(args.pasta, args.o_que)
            linhas = []
            if "clientes" in r:
                linhas.append(f'Fichas de cliente: {len(r["clientes"])}')
                linhas += [f'  {f["contato_id"]}  {f["cliente"]}  ({f["linhas"]} linhas)' for f in r["clientes"]]
            if "aprendizados" in r:
                linhas.append("Aprendizados da empresa:")
                linhas += [f'  {a["tipo"]}: {a["linhas"]} linhas' for a in r["aprendizados"]]
            _mostrar(r, args.json, "\n".join(linhas))
        elif c == "buscar":
            r = buscar(args.pasta, args.termo)
            linhas = [f'{r["total"]} linha(s) com "{r["termo"]}".']
            linhas += [f'  [{a["onde"]}] {fmt_data(ler_data(a["data"]))} {a["codigo"]}: {a["texto"]} (origem: {a["origem"]})' for a in r["achados"]]
            _mostrar(r, args.json, "\n".join(linhas))
        elif c == "pendencias":
            r = pendencias(args.pasta, args.data, args.contato_id)
            linhas = [f'Combinados em aberto: {r["total_abertos"]}. Vencidos: {r["vencidos"]}. Vencem hoje: {r["vencem_hoje"]}.']
            for i in r["itens"]:
                prazo = fmt_data(ler_data(i["prazo"])) if i["prazo"] else "sem data"
                extra = f', {i["dias_de_atraso"]} dia(s) de atraso' if i["situacao"] == "vencido" else ""
                linhas.append(f'  {i["cliente"]} ({i["codigo"]}): {i["texto"]}. Quem deve: {i["quem_deve"]}. Prazo: {prazo} ({i["situacao"]}{extra}).')
            _mostrar(r, args.json, "\n".join(linhas))
        elif c == "para-saber":
            ids = [x for x in re.split(r"[,; ]+", args.clientes_do_dia) if x]
            r = para_saber(args.pasta, args.data, ids, args.quantos)
            linhas = [f'{c["chave"]}: {c["texto"]}' + (f' Resposta: {c["resposta"]}' if c["resposta"] else "") for c in r["candidatos"]]
            _mostrar(r, args.json, "\n".join(linhas) or r["observacao"])
        elif c == "marcar-para-saber":
            r = marcar_para_saber(args.pasta, args.chave, args.data, args.resumo)
            _mostrar(r, args.json, f'Registrado: {r["linha"]}')
        return 0
    except ErroConhecimento as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(principal())
