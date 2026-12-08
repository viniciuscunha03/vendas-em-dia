#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vendas_core.py: funções compartilhadas do Vendas em Dia.

Reúne o que os outros scripts usam:
  - leitura de pedidos: os adaptadores da pasta scripts/fontes/ convertem cada fonte (páginas do
    conector do Bling, páginas no formato interno gravadas pela leitura local, CSV) para o formato
    interno descrito em implantacao/formato-de-pedidos.md. Lista, placar, resumo e painel só
    conhecem esse formato;
  - leitura da base de acompanhamento (.xlsx) e da aba Config;
  - regras de data, número, situação de pedido e formatação em português do Brasil.

Regra de ouro: toda conta do sistema é feita aqui ou nos scripts que importam este
módulo. O agente de IA nunca calcula "de cabeça".

Convenção de dias usada em todo o sistema:
  "pedido nos últimos N dias" quer dizer 0 <= (data de referência - data do pedido) < N.
  Logo, com dias_parado = 60, quem pediu há 59 dias NÃO está parado; há 60 ou 61, está.

Só usa a biblioteca padrão do Python e o openpyxl.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

# --------------------------------------------------------------------------- #
# Constantes
# --------------------------------------------------------------------------- #

ABA_CONTATOS = "Contatos"
ABA_CLIENTES = "Clientes"
ABA_CONFIG = "Config"
ABA_LEIA_ME = "Leia-me"

COLUNAS_CONTATOS = [
    "data_contato", "contato_id", "cliente", "motivo", "canal", "mensagem",
    "respondeu", "resposta", "etapa", "proximo_passo", "data_proximo_contato",
    "responsavel",
]
COLUNAS_CLIENTES = ["contato_id", "cliente", "telefone", "cidade", "observacoes", "nao_contatar"]

# Colunas opcionais da aba Contatos (não vêm no modelo). Se existirem e tiverem
# data com horário, o placar mede o tempo de resposta do roteiro consumidor.
COLUNA_RECEBIDO_EM = "recebido_em"
COLUNA_RESPONDIDO_EM = "respondido_em"

MOTIVOS = ["cliente parado", "proposta em aberto", "retorno combinado", "novo contato"]
SIM_NAO = ["sim", "não"]

ETAPAS_PADRAO = [
    "Novo contato", "Em conversa", "Proposta enviada", "Ativo", "Parado",
    "Em retomada", "Encerrado",
    # roteiro consumidor
    "Em atendimento", "Oferta enviada", "Comprou", "Em reativação",
]
CANAIS_PADRAO = ["WhatsApp", "Telefone", "E-mail", "Instagram", "Loja física", "Reunião", "Outro"]

# chave -> (valor padrão, descrição). A ordem é a ordem das linhas na aba Config.
CONFIG_PADRAO = [
    ("dias_parado", 60, "Cliente parado: sem pedido válido há este número de dias ou mais."),
    ("intervalo_minimo_contato_dias", 15, "Não sugerir de novo quem foi contatado há menos dias que isto (retorno combinado é exceção)."),
    ("max_contatos_dia", 15, "Tamanho máximo da lista do dia."),
    ("janela_historico_dias", 365, "Só entra como parado quem tem pedido válido dentro desta janela de dias."),
    ("dias_cliente_ativo", 60, "Placar: cliente ativo é quem tem pedido válido nos últimos N dias, contados até o último dia do mês. Mantenha igual a dias_parado, para ativo e parado terem uma definição só."),
    ("situacoes_validas", "6, 9, 15", "Situações do pedido que contam como pedido válido (IDs do Bling ou textos do CSV, separados por vírgula). Confirmar na conta do Bling de cada empresa."),
    ("situacoes_canceladas", "12", "Situações que contam como cancelado. Pedido cancelado nunca conta."),
    ("dias_reativacao", 30, "Placar: prazo, em dias depois do contato, para o pedido contar como reativação."),
    ("dias_proposta_aberta", 7, "Lista do dia: proposta em aberto há MAIS dias corridos que isto entra na lista (só com --propostas). Este é o único lugar onde o prazo de cobrança de proposta é definido."),
    ("etapas_fora_da_lista", "Encerrado", "Quem está nesta etapa no último contato registrado não entra na lista do dia."),
    ("tentativas_sem_resposta", 3, "Limite de contatos seguidos sem resposta. Ao chegar neste número, a lista do dia avisa para a pessoa decidir se encerra. O script não encerra ninguém sozinho."),
    ("recorte_min_pedidos", 2, "Recorte de cliente parado: entra na lista quem tem pelo menos este número de pedidos válidos na janela. Use 1 para desligar o recorte."),
    ("recorte_incluir_pj", "sim", "Recorte de cliente parado: sim = pessoa jurídica entra mesmo com menos pedidos que o mínimo. Sem tipo de pessoa nos pedidos, vale só a regra de pedidos."),
    ("modo_dados", "protegido", "Como os dados dos clientes são tratados. protegido (padrão): os pedidos são lidos pelo computador, nome, telefone, e-mail e cidade ficam só na pasta privado e o agente de IA vê só o código do cliente (C0042). simples: os pedidos passam pelo conector do Bling e o agente vê o nome. Quem muda é a Lumina, com o dono, junto com a ficha da empresa."),
]
CHAVES_INTEIRAS = {
    "dias_parado", "intervalo_minimo_contato_dias", "max_contatos_dia",
    "janela_historico_dias", "dias_cliente_ativo", "dias_reativacao",
    "dias_proposta_aberta", "tentativas_sem_resposta", "recorte_min_pedidos",
}
CHAVES_SIM_NAO = {"recorte_incluir_pj"}
CHAVES_LISTA = {"situacoes_validas", "situacoes_canceladas", "etapas_fora_da_lista"}
MODO_PROTEGIDO, MODO_SIMPLES = "protegido", "simples"
# Base criada antes da versão 0.2 não tem a linha modo_dados: ela era, por definição, do modo simples.
MODO_SEM_A_LINHA = MODO_SIMPLES

# Na aba Config, as listas ficam nestas colunas (cabeçalho na linha 1).
CONFIG_COL_ETAPAS = 5   # coluna E
CONFIG_COL_CANAIS = 6   # coluna F
CONFIG_MAX_LINHA_LISTA = 40

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


class ErroVendas(Exception):
    """Erro com mensagem pronta para uma pessoa leiga ler."""


# --------------------------------------------------------------------------- #
# Texto, datas, números
# --------------------------------------------------------------------------- #

def normalizar_texto(valor) -> str:
    """Minúsculas, sem acento, sem espaços sobrando. Usado para comparar textos."""
    if valor is None:
        return ""
    s = unicodedata.normalize("NFKD", str(valor))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def normalizar_id(valor) -> str:
    """Transforma um identificador em texto ('1501.0' vira '1501')."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return ""
    if isinstance(valor, float) and valor == int(valor):
        return str(int(valor))
    s = str(valor).strip()
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return s


_RE_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2}))?.*)?$")
_RE_BR = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:[ T,]+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$")


def ler_data_hora(valor, onde: str = ""):
    """Devolve (datetime, tem_horario) ou (None, False) se vazio.

    Aceita AAAA-MM-DD e DD/MM/AAAA, com ou sem horário, e datas do Excel.
    """
    if valor is None:
        return None, False
    if isinstance(valor, datetime):
        tem = (valor.hour, valor.minute, valor.second) != (0, 0, 0)
        return valor.replace(microsecond=0), tem
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day), False
    s = str(valor).strip()
    if not s:
        return None, False
    for regex, ordem in ((_RE_ISO, "amd"), (_RE_BR, "dma")):
        m = regex.match(s)
        if not m:
            continue
        a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
        ano, mes, dia = (a, b, c) if ordem == "amd" else (c, b, a)
        tem = m.group(4) is not None
        hh = int(m.group(4)) if tem else 0
        mm = int(m.group(5)) if tem else 0
        ss = int(m.group(6)) if (tem and m.group(6)) else 0
        try:
            return datetime(ano, mes, dia, hh, mm, ss), tem
        except ValueError:
            break
    raise ErroVendas(
        f'Data inválida: "{s}"{(" (" + onde + ")") if onde else ""}. '
        "Use AAAA-MM-DD (2026-12-03) ou DD/MM/AAAA (03/12/2026)."
    )


def ler_data(valor, onde: str = ""):
    """Devolve um date ou None se vazio. Aceita AAAA-MM-DD e DD/MM/AAAA."""
    dh, _ = ler_data_hora(valor, onde)
    return dh.date() if dh else None


def ler_numero(valor, onde: str = "") -> Decimal:
    """Lê um valor em dinheiro. Aceita 1092.5, '1092,50', '1.092,50' e 'R$ 1.092,50'.

    Sem vírgula, um texto como '1.092' (grupos de três dígitos) é lido como milhar.
    """
    if isinstance(valor, bool) or valor is None:
        raise ErroVendas(f"Valor vazio onde era esperado um número{(' (' + onde + ')') if onde else ''}.")
    if isinstance(valor, (int, Decimal)):
        return Decimal(valor)
    if isinstance(valor, float):
        return Decimal(str(valor))
    original = str(valor)
    s = original.replace("R$", "").replace(" ", "").replace(" ", "").strip()
    if not s:
        raise ErroVendas(f"Valor vazio onde era esperado um número{(' (' + onde + ')') if onde else ''}.")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return Decimal(s)
    except InvalidOperation:
        raise ErroVendas(
            f'Número inválido: "{original}"{(" (" + onde + ")") if onde else ""}. '
            "Exemplos aceitos: 1092.50 ou 1.092,50."
        ) from None


_RE_DOCUMENTO = re.compile(
    r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)"            # CPF com pontuação
    r"|(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)"      # CNPJ com pontuação
    r"|(?<!\d)\d{14}(?!\d)"                               # CNPJ só com números
    r"|\b(?:cpf|cnpj)\b\D{0,15}\d[\d.\-/ ]{9,}\d",          # "CPF 12345678909"
    re.IGNORECASE,
)


def tem_documento(valor) -> bool:
    """Diz se o texto parece trazer um CPF ou CNPJ. Esses números nunca são gravados."""
    return bool(valor) and bool(_RE_DOCUMENTO.search(str(valor)))


def recusar_documento(valor, nome_campo: str):
    if tem_documento(valor):
        raise ErroVendas(
            f"O campo {nome_campo} parece trazer um CPF ou CNPJ. Esse número não é gravado em lugar nenhum. "
            "Tire o número e tente de novo. Nada foi gravado."
        )


def fmt_data(d) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


def fmt_moeda(v) -> str:
    """Decimal -> 'R$ 1.092,00'."""
    q = Decimal(v).quantize(Decimal("0.01"))
    sinal = "-" if q < 0 else ""
    inteiro, _, cent = f"{abs(q):.2f}".partition(".")
    grupos = []
    while len(inteiro) > 3:
        grupos.insert(0, inteiro[-3:])
        inteiro = inteiro[:-3]
    grupos.insert(0, inteiro)
    return f"{sinal}R$ {'.'.join(grupos)},{cent}"


def fmt_numero(v, casas: int = 2) -> str:
    """Número com vírgula decimal, sem zeros sobrando (2.0 -> '2', 2.5 -> '2,5')."""
    if v is None:
        return "não medido"
    if isinstance(v, int):
        return str(v)
    s = f"{v:.{casas}f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def dinheiro(v) -> float:
    """Decimal -> float com 2 casas, para gravar em JSON."""
    return float(Decimal(v).quantize(Decimal("0.01")))


def plural(n: int, um: str, muitos: str) -> str:
    return f"{n} {um if n == 1 else muitos}"


def ler_mes(texto: str):
    """'2026-11' ou '11/2026' -> (primeiro dia, último dia)."""
    s = str(texto).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", s)
    if m:
        ano, mes = int(m.group(1)), int(m.group(2))
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{4})", s)
        if not m:
            raise ErroVendas(f'Mês inválido: "{s}". Use AAAA-MM (2026-11) ou MM/AAAA (11/2026).')
        mes, ano = int(m.group(1)), int(m.group(2))
    if not 1 <= mes <= 12:
        raise ErroVendas(f'Mês inválido: "{s}". O mês vai de 01 a 12.')
    inicio = date(ano, mes, 1)
    return inicio, ultimo_dia_do_mes(inicio)


def ultimo_dia_do_mes(d: date) -> date:
    prox = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return prox - timedelta(days=1)


def somar_meses(primeiro_dia: date, n: int) -> date:
    """Primeiro dia do mês que fica n meses depois (n pode ser negativo)."""
    total = primeiro_dia.year * 12 + (primeiro_dia.month - 1) + n
    return date(total // 12, total % 12 + 1, 1)


def nos_ultimos(dias_passados: int, n: int) -> bool:
    """Convenção única do sistema para 'nos últimos N dias'."""
    return 0 <= dias_passados < n


def ler_lista_texto(valor) -> list:
    """'6, 9; 15' -> ['6', '9', '15']. Aceita vírgula, ponto e vírgula ou quebra de linha."""
    if valor is None:
        return []
    if isinstance(valor, (list, tuple, set)):
        partes = [normalizar_id(x) for x in valor]
    else:
        partes = re.split(r"[;,\n]", normalizar_id(valor))
    return [p.strip() for p in partes if p and p.strip()]


# --------------------------------------------------------------------------- #
# Situação do pedido
# --------------------------------------------------------------------------- #

def chave_situacao(valor) -> str:
    return normalizar_texto(normalizar_id(valor))


def classificar_situacao(situacao, validas: set, canceladas: set) -> str:
    """Devolve 'valido', 'cancelado' ou 'ignorado'.

    - situação na lista de canceladas: 'cancelado' (nunca conta);
    - lista de válidas vazia: tudo que não é cancelado conta;
    - situação ausente (CSV sem coluna de situação): conta como válido;
    - situação fora das duas listas: 'ignorado' (não conta, e o script avisa).
    """
    if situacao is None:
        return "valido"
    s = chave_situacao(situacao)
    if s in canceladas:
        return "cancelado"
    if not validas or s in validas:
        return "valido"
    return "ignorado"


# --------------------------------------------------------------------------- #
# Leitura de pedidos
# --------------------------------------------------------------------------- #

def _fontes():
    """A camada de fontes (scripts/fontes/) é carregada na hora do uso, porque ela também usa este módulo."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    if aqui not in sys.path:
        sys.path.insert(0, aqui)
    import fontes
    return fontes


def _ordem_natural(caminho: str):
    nome = os.path.basename(caminho)
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", nome)]


def expandir_entradas(entradas) -> list:
    """Recebe pastas e/ou arquivos e devolve a lista de arquivos a ler."""
    if isinstance(entradas, str):
        entradas = [entradas]
    arquivos = []
    for e in entradas or []:
        if os.path.isdir(e):
            # Arquivo que começa com "_" é rascunho (por exemplo _recebido.json) e não é página de pedidos.
            nomes = sorted((os.path.join(e, n) for n in os.listdir(e) if not n.startswith("_")), key=_ordem_natural)
            jsons = [n for n in nomes if n.lower().endswith(".json") and os.path.isfile(n)]
            csvs = [n for n in nomes if n.lower().endswith(".csv") and os.path.isfile(n)]
            achados = jsons or csvs
            if not achados:
                raise ErroVendas(f'A pasta "{e}" não tem arquivos .json nem .csv de pedidos.')
            arquivos.extend(achados)
        elif os.path.isfile(e):
            arquivos.append(e)
        else:
            raise ErroVendas(
                f'Arquivo ou pasta não encontrado: "{e}". Confira o caminho e se o arquivo foi salvo.'
            )
    if not arquivos:
        raise ErroVendas("Nenhum arquivo de pedidos foi informado.")
    return arquivos


def _formato_do_arquivo(caminho: str) -> str:
    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".json":
        return "json"
    if ext in (".csv", ".txt", ".tsv"):
        return "csv"
    try:
        with open(caminho, "rb") as f:
            inicio = f.read(200).lstrip(b"\xef\xbb\xbf \t\r\n")
    except OSError as e:
        raise ErroVendas(f'Não consegui abrir "{caminho}": {e.strerror}.') from None
    return "json" if inicio[:1] in (b"{", b"[") else "csv"


def _chave_cliente(contato_id: str, nome: str) -> str:
    if contato_id:
        return contato_id
    n = normalizar_texto(nome)
    return ("nome:" + n) if n else ""


def _ler_json(caminho: str, info: dict) -> list:
    """Lê um arquivo JSON de pedidos: página no formato interno ou página do conector do Bling.

    Devolve pedidos no formato interno (scripts/fontes/__init__.py e implantacao/formato-de-pedidos.md).
    """
    fontes = _fontes()
    from fontes import bling_conector
    try:
        with open(caminho, "r", encoding="utf-8-sig") as f:
            obj = json.load(f)
    except json.JSONDecodeError as e:
        raise ErroVendas(
            f'O arquivo "{caminho}" não é um JSON válido (problema na linha {e.lineno}). '
            "Salve de novo a página que veio do conector, sem editar."
        ) from None
    except (OSError, UnicodeDecodeError) as e:
        raise ErroVendas(f'Não consegui ler "{caminho}": {e}.') from None

    if fontes.e_pagina_interna(obj):
        meta = obj["_meta"]
        if meta.get("pagina_atual") is not None:
            info["_paginas"].append((meta.get("pagina_atual"), bool(meta.get("has_more"))))
        return fontes.pedidos_da_pagina_interna(obj, caminho)
    if bling_conector.e_pagina(obj):
        _, meta = bling_conector.itens_e_meta(obj)
        if meta.get("pagina_atual") is not None:
            info["_paginas"].append((meta.get("pagina_atual"), bool(meta.get("has_more"))))
        return [fontes.pedido_simples(r) for r in bling_conector.registros(obj, caminho)]
    raise ErroVendas(
        f'O arquivo "{caminho}" não tem a lista "data" com os pedidos. '
        'O formato esperado é o da página do conector: {"_meta": {...}, "data": [...]}.'
    )


def _ler_csv(caminho: str, mapa: dict, info: dict) -> list:
    """Lê um CSV de pedidos pelo adaptador csv e devolve pedidos no formato interno (modo simples)."""
    fontes = _fontes()
    from fontes import arquivo_csv
    return [fontes.pedido_simples(r) for r in arquivo_csv.registros(caminho, mapa or {}, info["avisos"])]


def ler_pedidos(entradas, situacoes_validas=None, situacoes_canceladas=None, mapa_csv=None,
                avisar_situacao_ignorada: bool = True):
    """Lê pedidos (ou propostas) de páginas JSON do conector e/ou de CSV.

    Devolve (pedidos, info).
    Cada pedido é um dict: id, contato_id, cliente, tipo_pessoa, data (date),
    total (Decimal), situacao (texto), status ('valido', 'cancelado' ou 'ignorado')
    e chave (identificador do cliente usado para cruzar com a base).
    CPF/CNPJ nunca é lido.
    """
    validas = {chave_situacao(s) for s in ler_lista_texto(situacoes_validas)}
    canceladas = {chave_situacao(s) for s in ler_lista_texto(situacoes_canceladas)}
    arquivos = expandir_entradas(entradas)
    info = {
        "arquivos": len(arquivos), "formatos": [], "linhas_lidas": 0,
        "duplicados_removidos": 0, "pedidos": 0, "validos": 0, "cancelados": 0,
        "ignorados_por_situacao": {}, "sem_cliente": 0, "sem_total": 0,
        "avisos": [], "_paginas": [],
    }
    # Pedido repetido (mesmo id): vale a leitura mais nova, que é a do arquivo lido por último.
    # Assim, um pedido cancelado depois da varredura completa passa a contar como cancelado
    # quando reaparece na leitura do que é novo.
    posicao = {}
    todos = []
    for arq in arquivos:
        formato = _formato_do_arquivo(arq)
        if formato not in info["formatos"]:
            info["formatos"].append(formato)
        brutos = _ler_json(arq, info) if formato == "json" else _ler_csv(arq, mapa_csv or {}, info)
        for b in brutos:
            info["linhas_lidas"] += 1
            if b["id"]:
                if b["id"] in posicao:
                    info["duplicados_removidos"] += 1
                    todos[posicao[b["id"]]] = None
                posicao[b["id"]] = len(todos)
            todos.append(b)
    pedidos = []
    for b in todos:
        if b is None:
            continue
        chave = _chave_cliente(b["contato_id"], b["cliente"])
        if not chave:
            info["sem_cliente"] += 1
            continue
        d = ler_data(b["data"], b["_onde"])
        if d is None:
            raise ErroVendas(f'Pedido sem data ({b["_onde"]}).')
        if b["total"] is None or str(b["total"]).strip() == "":
            total = Decimal("0")
            info["sem_total"] += 1
        else:
            total = ler_numero(b["total"], b["_onde"])
        status = classificar_situacao(b["situacao"], validas, canceladas)
        situ_txt = normalizar_id(b["situacao"]) if b["situacao"] is not None else ""
        if status == "valido":
            info["validos"] += 1
        elif status == "cancelado":
            info["cancelados"] += 1
        else:
            info["ignorados_por_situacao"][situ_txt] = info["ignorados_por_situacao"].get(situ_txt, 0) + 1
        pedidos.append({
            "id": b["id"], "contato_id": b["contato_id"], "cliente": b["cliente"],
            "tipo_pessoa": b["tipo_pessoa"], "data": d, "total": total,
            "situacao": situ_txt, "status": status, "chave": chave,
        })
    info["pedidos"] = len(pedidos)

    # Conferência das páginas do conector: página faltando ou coleta interrompida.
    paginas = info.pop("_paginas")
    if paginas:
        numeros = sorted({int(p) for p, _ in paginas if str(p).isdigit()})
        if numeros:
            faltam = [n for n in range(1, numeros[-1] + 1) if n not in numeros]
            if faltam:
                info["avisos"].append(
                    "Páginas de pedidos faltando: " + ", ".join(map(str, faltam)) +
                    ". Os números podem estar incompletos. Baixe as páginas que faltam e rode de novo."
                )
            ultima_tem_mais = any(mais for p, mais in paginas if str(p).isdigit() and int(p) == numeros[-1])
            if ultima_tem_mais:
                info["avisos"].append(
                    f"A última página lida ({numeros[-1]}) indica que ainda há mais páginas no Bling. "
                    "Os números podem estar incompletos. Baixe as páginas seguintes e rode de novo."
                )
    if info["sem_cliente"]:
        info["avisos"].append(
            f'{plural(info["sem_cliente"], "pedido sem identificação de cliente foi deixado", "pedidos sem identificação de cliente foram deixados")} de fora.'
        )
    if info["sem_total"]:
        info["avisos"].append(
            f'{plural(info["sem_total"], "pedido sem valor total foi lido", "pedidos sem valor total foram lidos")} com valor R$ 0,00.'
        )
    if info["ignorados_por_situacao"] and avisar_situacao_ignorada:
        det = ", ".join(f'"{k}" ({v})' for k, v in sorted(info["ignorados_por_situacao"].items()))
        info["avisos"].append(
            "Pedidos que não contaram porque a situação não está nem na lista de válidas nem na de canceladas: "
            + det + ". Se alguma dessas situações deve contar, acrescente em situacoes_validas na aba Config."
        )
    return pedidos, info


# --------------------------------------------------------------------------- #
# Leitura da base de acompanhamento
# --------------------------------------------------------------------------- #

def abrir_planilha(caminho: str, somente_valores: bool = True):
    """Abre o .xlsx da base com mensagens de erro compreensíveis."""
    try:
        import openpyxl
    except ImportError:
        raise ErroVendas("Falta instalar a biblioteca openpyxl (pip install openpyxl).") from None
    if not os.path.isfile(caminho):
        raise ErroVendas(
            f'Base de acompanhamento não encontrada: "{caminho}". '
            "Confira o caminho ou gere uma base nova com criar_base.py."
        )
    try:
        return openpyxl.load_workbook(caminho, data_only=somente_valores)
    except PermissionError:
        raise ErroVendas(f'Não consegui abrir "{caminho}". Feche a planilha no Excel e tente de novo.') from None
    except Exception:
        raise ErroVendas(
            f'O arquivo "{caminho}" não é uma planilha .xlsx válida. '
            "A base precisa ser um arquivo do Excel (.xlsx)."
        ) from None


def _aba(wb, nome: str, caminho: str):
    if nome not in wb.sheetnames:
        raise ErroVendas(
            f'A planilha "{caminho}" não tem a aba "{nome}". '
            f'Abas encontradas: {", ".join(wb.sheetnames)}. Não renomeie as abas da base.'
        )
    return wb[nome]


def _mapa_cabecalho(ws, obrigatorias, nome_aba: str) -> dict:
    mapa = {}
    for c in range(1, (ws.max_column or 0) + 1):
        v = ws.cell(row=1, column=c).value
        if v is not None and str(v).strip():
            mapa.setdefault(normalizar_texto(v), c)
    faltando = [col for col in obrigatorias if col not in mapa]
    if faltando:
        raise ErroVendas(
            f'Na aba "{nome_aba}" falta a coluna: {", ".join(faltando)}. '
            "Os nomes das colunas ficam na linha 1 e não podem ser trocados."
        )
    return mapa


def ler_config_da_planilha(wb, caminho: str = "") -> dict:
    ws = _aba(wb, ABA_CONFIG, caminho)
    cfg = {chave: valor for chave, valor, _ in CONFIG_PADRAO}
    cfg["modo_dados"] = MODO_SEM_A_LINHA
    for r in range(2, (ws.max_row or 1) + 1):
        chave = normalizar_texto(ws.cell(row=r, column=1).value)
        if not chave or chave not in cfg:
            continue
        valor = ws.cell(row=r, column=2).value
        if chave == "modo_dados" and (valor is None or str(valor).strip() == ""):
            raise ErroVendas('Na aba Config, "modo_dados" está vazio. Escreva protegido ou simples. Chame a Lumina.')
        if valor is None or str(valor).strip() == "":
            continue  # vazio: fica o padrão
        cfg[chave] = valor
    for chave in CHAVES_INTEIRAS:
        v = cfg[chave]
        try:
            if isinstance(v, bool):
                raise ValueError
            n = int(v) if not isinstance(v, float) else (int(v) if v == int(v) else None)
            if n is None or n < 0:
                raise ValueError
        except (TypeError, ValueError):
            raise ErroVendas(
                f'Na aba Config, "{chave}" precisa ser um número inteiro (sem texto). Encontrei: "{v}".'
            ) from None
        cfg[chave] = n
    for chave in CHAVES_LISTA:
        cfg[chave] = ler_lista_texto(cfg[chave])
    modo = normalizar_texto(cfg["modo_dados"])
    if modo not in (MODO_PROTEGIDO, MODO_SIMPLES):
        raise ErroVendas(f'Na aba Config, "modo_dados" precisa ser protegido ou simples. Encontrei: "{cfg["modo_dados"]}".')
    cfg["modo_dados"] = modo
    for chave in CHAVES_SIM_NAO:
        v = _sim(cfg[chave])
        if v is None:
            raise ErroVendas(f'Na aba Config, "{chave}" precisa ser sim ou não. Encontrei: "{cfg[chave]}".')
        cfg[chave] = v

    def coluna_lista(col):
        itens = []
        for r in range(2, CONFIG_MAX_LINHA_LISTA + 1):
            v = ws.cell(row=r, column=col).value
            if v is not None and str(v).strip():
                itens.append(str(v).strip())
        return itens

    cfg["etapas"] = coluna_lista(CONFIG_COL_ETAPAS) or list(ETAPAS_PADRAO)
    cfg["canais"] = coluna_lista(CONFIG_COL_CANAIS) or list(CANAIS_PADRAO)
    return cfg


def ler_config(caminho_base: str) -> dict:
    """Lê só a aba Config da base."""
    wb = abrir_planilha(caminho_base)
    try:
        return ler_config_da_planilha(wb, caminho_base)
    finally:
        wb.close()


def modo_da_base(caminho_base: str) -> str:
    """Devolve "protegido" ou "simples", pela linha modo_dados da aba Config."""
    return ler_config(caminho_base)["modo_dados"]


def _sim(valor):
    """'sim' -> True, 'não'/vazio -> False, outro texto -> None (não reconhecido)."""
    s = normalizar_texto(valor)
    if s in ("sim", "s", "x", "yes", "true", "1"):
        return True
    if s in ("", "nao", "n", "no", "false", "0"):
        return False
    return None


def ler_base(caminho: str) -> dict:
    """Lê a base de acompanhamento inteira.

    Devolve dict com: config, contatos (lista), clientes (lista), avisos (lista) e
    tem_colunas_horario (bool).
    Linhas com problema (data inválida, por exemplo) não derrubam o script:
    viram um aviso com o número da linha, para a pessoa corrigir.
    """
    wb = abrir_planilha(caminho)
    try:
        cfg = ler_config_da_planilha(wb, caminho)
        avisos = []

        ws = _aba(wb, ABA_CONTATOS, caminho)
        mapa = _mapa_cabecalho(ws, COLUNAS_CONTATOS, ABA_CONTATOS)
        tem_horario = COLUNA_RECEBIDO_EM in mapa and COLUNA_RESPONDIDO_EM in mapa
        colunas = list(COLUNAS_CONTATOS) + ([COLUNA_RECEBIDO_EM, COLUNA_RESPONDIDO_EM] if tem_horario else [])
        contatos = []
        for r in range(2, (ws.max_row or 1) + 1):
            bruto = {c: ws.cell(row=r, column=mapa[c]).value for c in colunas}
            if all(v is None or str(v).strip() == "" for v in bruto.values()):
                continue
            onde = f"aba Contatos, linha {r}"
            try:
                d = ler_data(bruto["data_contato"], onde)
            except ErroVendas as e:
                avisos.append(f"{e} Essa linha foi deixada de fora.")
                continue
            if d is None:
                avisos.append(f"Aba Contatos, linha {r}: sem data_contato. Essa linha foi deixada de fora.")
                continue
            try:
                prox = ler_data(bruto["data_proximo_contato"], onde)
            except ErroVendas as e:
                avisos.append(f"{e} A data do próximo contato dessa linha foi desconsiderada.")
                prox = None
            resp = _sim(bruto["respondeu"])
            if resp is None:
                avisos.append(
                    f'Aba Contatos, linha {r}: "respondeu" deve ser sim ou não '
                    f'(encontrei "{bruto["respondeu"]}"). Foi contado como não.'
                )
                resp = False
            motivo = normalizar_texto(bruto["motivo"])
            motivo_ok = next((m for m in MOTIVOS if normalizar_texto(m) == motivo), "")
            if motivo and not motivo_ok:
                avisos.append(f'Aba Contatos, linha {r}: motivo "{bruto["motivo"]}" não está na lista de motivos.')
            c = {
                "linha": r, "data_contato": d,
                "contato_id": normalizar_id(bruto["contato_id"]),
                "cliente": str(bruto["cliente"] or "").strip(),
                "motivo": motivo_ok or str(bruto["motivo"] or "").strip(),
                "canal": str(bruto["canal"] or "").strip(),
                "mensagem": str(bruto["mensagem"] or "").strip(),
                "respondeu": resp,
                "resposta": str(bruto["resposta"] or "").strip(),
                "etapa": str(bruto["etapa"] or "").strip(),
                "proximo_passo": str(bruto["proximo_passo"] or "").strip(),
                "data_proximo_contato": prox,
                "responsavel": str(bruto["responsavel"] or "").strip(),
                "recebido_em": None, "respondido_em": None,
            }
            if not c["contato_id"] and not c["cliente"]:
                avisos.append(f"Aba Contatos, linha {r}: sem contato_id e sem nome do cliente. Essa linha foi deixada de fora.")
                continue
            if tem_horario:
                for campo in (COLUNA_RECEBIDO_EM, COLUNA_RESPONDIDO_EM):
                    try:
                        dh, tem = ler_data_hora(bruto[campo], onde)
                    except ErroVendas as e:
                        avisos.append(f"{e} O horário dessa linha foi desconsiderado.")
                        dh, tem = None, False
                    c[campo] = dh if (dh and tem) else None
            contatos.append(c)

        ws = _aba(wb, ABA_CLIENTES, caminho)
        mapa = _mapa_cabecalho(ws, COLUNAS_CLIENTES, ABA_CLIENTES)
        clientes = []
        for r in range(2, (ws.max_row or 1) + 1):
            bruto = {c: ws.cell(row=r, column=mapa[c]).value for c in COLUNAS_CLIENTES}
            if all(v is None or str(v).strip() == "" for v in bruto.values()):
                continue
            nc = _sim(bruto["nao_contatar"])
            if nc is None:
                avisos.append(
                    f'Aba Clientes, linha {r}: "nao_contatar" deve ser sim ou não '
                    f'(encontrei "{bruto["nao_contatar"]}"). Por segurança, foi lido como sim.'
                )
                nc = True
            cli = {
                "linha": r,
                "contato_id": normalizar_id(bruto["contato_id"]),
                "cliente": str(bruto["cliente"] or "").strip(),
                "telefone": normalizar_id(bruto["telefone"]),
                "cidade": str(bruto["cidade"] or "").strip(),
                "observacoes": str(bruto["observacoes"] or "").strip(),
                "nao_contatar": nc,
            }
            if not cli["contato_id"] and not cli["cliente"]:
                continue
            clientes.append(cli)
        return {"config": cfg, "contatos": contatos, "clientes": clientes,
                "avisos": avisos, "tem_colunas_horario": tem_horario}
    finally:
        wb.close()


# --------------------------------------------------------------------------- #
# Cruzamento entre pedidos e base
# --------------------------------------------------------------------------- #

class Resolvedor:
    """Decide qual é a 'chave' de um cliente para cruzar pedidos, contatos e cadastro.

    Regra: vale o contato_id quando ele existe nos pedidos ou no cadastro; se não,
    tenta casar pelo nome (sem diferenciar maiúsculas e acentos); nomes repetidos
    em clientes diferentes não são usados para casar.
    """

    def __init__(self, *listas):
        self.ids = set()
        self._nomes = {}
        self.nome_de = {}
        for lista in listas:
            for item in lista or []:
                cid = item.get("contato_id") or ""
                nome = item.get("cliente") or ""
                chave = item.get("chave") or _chave_cliente(cid, nome)
                if not chave:
                    continue
                if cid:
                    self.ids.add(cid)
                n = normalizar_texto(nome)
                if n:
                    self._nomes.setdefault(n, set()).add(chave)
                    self.nome_de.setdefault(chave, nome)
        # Um mesmo nome ligado a um id e a uma chave "nome:..." é a mesma empresa.
        for n, chaves in self._nomes.items():
            com_id = {c for c in chaves if not c.startswith("nome:")}
            if len(com_id) == 1:
                self._nomes[n] = com_id

    def chave(self, contato_id: str, nome: str) -> str:
        if contato_id and contato_id in self.ids:
            return contato_id
        n = normalizar_texto(nome)
        if n:
            achadas = self._nomes.get(n)
            if achadas and len(achadas) == 1:
                return next(iter(achadas))
        return _chave_cliente(contato_id, nome)


def id_para_saida(chave: str) -> str:
    """Chaves criadas a partir do nome não são um contato_id de verdade."""
    return "" if chave.startswith("nome:") else chave


# --------------------------------------------------------------------------- #
# Apoio para a linha de comando
# --------------------------------------------------------------------------- #

def adicionar_argumentos_csv(parser):
    g = parser.add_argument_group(
        "colunas do CSV",
        "Só para pedidos em CSV. Informe o nome da coluna como está no cabeçalho do arquivo. "
        "Se não informar, o script tenta os nomes mais comuns (cliente, data, total, situacao...).",
    )
    g.add_argument("--col-contato-id", metavar="NOME", help="coluna com o código do cliente no ERP")
    g.add_argument("--col-cliente", metavar="NOME", help="coluna com o nome do cliente")
    g.add_argument("--col-data", metavar="NOME", help="coluna com a data do pedido (AAAA-MM-DD ou DD/MM/AAAA)")
    g.add_argument("--col-total", metavar="NOME", help="coluna com o valor total (aceita 1.092,50)")
    g.add_argument("--col-situacao", metavar="NOME", help="coluna com a situação do pedido")
    g.add_argument("--col-id", metavar="NOME", help="coluna com o número do pedido (usada para tirar repetidos)")
    g.add_argument("--col-tipo-pessoa", metavar="NOME", help="coluna com o tipo de pessoa (F ou J)")


def adicionar_argumentos_situacao(parser):
    g = parser.add_argument_group(
        "situações do pedido",
        "Por padrão vêm da aba Config da base (situacoes_validas e situacoes_canceladas).",
    )
    g.add_argument("--situacoes-validas", metavar="LISTA",
                   help='situações que contam como pedido válido, separadas por vírgula. Ex.: "6,9,15" ou "Atendido,Em aberto"')
    g.add_argument("--situacoes-canceladas", metavar="LISTA",
                   help='situações que contam como cancelado. Ex.: "12" ou "Cancelado"')


def mapa_csv_dos_argumentos(args) -> dict:
    return {
        "contato_id": getattr(args, "col_contato_id", None),
        "cliente": getattr(args, "col_cliente", None),
        "data": getattr(args, "col_data", None),
        "total": getattr(args, "col_total", None),
        "situacao": getattr(args, "col_situacao", None),
        "id": getattr(args, "col_id", None),
        "tipo_pessoa": getattr(args, "col_tipo_pessoa", None),
    }


def gravar_json(caminho: str, dados: dict):
    pasta = os.path.dirname(os.path.abspath(caminho))
    try:
        os.makedirs(pasta, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except OSError as e:
        raise ErroVendas(f'Não consegui gravar "{caminho}": {e.strerror}.') from None


def executar(principal):
    """Roda a função principal de um script e mostra erros de forma legível."""
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    try:
        sys.exit(principal() or 0)
    except ErroVendas as e:
        print(f"ERRO: {e}", file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print("Interrompido.", file=sys.stderr)
        sys.exit(130)
