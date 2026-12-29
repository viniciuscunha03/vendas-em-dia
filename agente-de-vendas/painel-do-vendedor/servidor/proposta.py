"""Envio de Proposta (tarefa 18, etapa 1, primeira parte): as contas da proposta, sem tela e sem gravar nada.

Decisões do Vini (17/12): a proposta é montada no painel; desconto só até um teto do dono (ainda sem valor: por enquanto,
sem desconto). Regras da descoberta de 16/12 (descoberta/2026-12-16/proposta.md):
  - o preço vem da tabela, com a data dela; quem monta não digita preço;
  - item sem preço na tabela trava a proposta: o painel não inventa preço;
  - total abaixo do pedido mínimo da empresa avisa, sem travar;
  - contas em centavos inteiros, nunca em ponto flutuante.
Funções puras: recebem a tabela e os pedidos e devolvem o resultado; quem lê o Bling e o registro é o nucleo.
"""
import re
from datetime import date, timedelta
from decimal import Decimal

from .giro import quantidade_do_item
from .util import Erro

MAX_ITENS = 30
MAX_QUANTIDADE = 1_000_000
MAX_FRETE_CENTAVOS = 10_000_000  # R$ 100.000,00


def centavos(valor):
    """Reais (número ou texto "1.234,56" ou "1234.56") em centavos inteiros. Valor estranho é erro, nunca zero calado."""
    if isinstance(valor, bool):
        raise Erro("Valor inválido.")
    texto = str(valor if valor is not None else "").strip().replace("R$", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    # revisor (18/12): só algarismos e um ponto; "1e999999" quebrava a conta, e número negativo virava desconto escondido
    if not re.fullmatch(r"\d{1,12}(\.\d{1,2})?", texto):
        raise Erro("Valor inválido: use reais com até dois centavos, como 25,90.")
    return int(Decimal(texto) * 100)


def rotulo(cent):
    """Centavos em "R$ 1.234,56". Nesta conta nada é negativo: negativo é erro, não rótulo errado."""
    if int(cent) < 0:
        raise Erro("Valor negativo na proposta.")
    inteiro, resto = divmod(int(cent), 100)
    return "R$ %s,%02d" % ("{:,}".format(inteiro).replace(",", "."), resto)


def tabela_por_codigo(tabela):
    return {str(i["codigo"]): i for i in (tabela or {}).get("itens", []) if i.get("codigo")}


def itens_sugeridos(pedidos, tabela, hoje, dias_entre):
    """O que o cliente compra: os itens do último pedido do último ano, com as quantidades dele. Usuária de teste (19/12):
    juntar todo produto do ano trazia 10 itens e R$ 6.798,75 para a Rita, que só pediu a tabela; ela acrescenta o resto.
    Produto que não está na tabela vem com "sem_preco"."""
    precos = tabela_por_codigo(tabela)
    vistos, saida = set(), []
    recentes = [p for p in sorted(pedidos, key=lambda x: x["data"], reverse=True) if dias_entre(p["data"], hoje) <= 365]
    for p in recentes[:1]:
        for it in p.get("itens") or []:
            if not isinstance(it, dict):  # revisor (19/12): item antigo só com o nome fica fora, sem erro
                continue
            codigo = str(it.get("codigo") or "")
            if not codigo or codigo in vistos:
                continue
            vistos.add(codigo)
            q = int(round(quantidade_do_item(it)))  # "1.000" é mil, como no giro
            saida.append({"codigo": codigo, "produto": (precos.get(codigo) or it).get("produto", ""), "quantidade": max(q, 1),
                          "sem_preco": codigo not in precos})
    return saida


def _quantidade(v):
    if isinstance(v, bool):
        raise Erro("Quantidade inválida.")
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v if v is not None else "").strip()
    if not re.fullmatch(r"[+-]?[0-9]{1,9}", s):  # igual à demonstração: "1_000" e "2.5" não passam
        raise Erro("Quantidade inválida: use um número inteiro, como 100.")
    q = int(s)
    if not 1 <= q <= MAX_QUANTIDADE:
        raise Erro("Quantidade inválida: de 1 a 1.000.000.")
    return q


def calcular(itens, frete, tabela, pedido_minimo_centavos=0, frete_centavos=None):
    """Confere e soma a proposta. Devolve {itens, subtotal, frete, total (centavos e rótulos), tabela_em, trava, avisos}.
    `trava` lista o que impede enviar (item sem preço, nenhum item); `avisos` lista o que só avisa (abaixo do mínimo)."""
    if not isinstance(itens, list) or len(itens) > MAX_ITENS:
        raise Erro("Itens inválidos: no máximo %d." % MAX_ITENS)
    precos = tabela_por_codigo(tabela)
    linhas, trava, vistos = [], [], set()
    for it in itens:
        if not isinstance(it, dict):
            raise Erro("Item inválido.")
        codigo = str(it.get("codigo") or "").strip()[:40]
        if not codigo:
            raise Erro("Item sem código.")
        if codigo in vistos:
            raise Erro("O item %s aparece duas vezes: junte as quantidades." % codigo)
        vistos.add(codigo)
        q = _quantidade(it.get("quantidade"))
        t = precos.get(codigo)
        if not t:
            trava.append("%s não tem preço na tabela: tire o item ou peça o preço ao dono." % (str(it.get("produto") or codigo)[:80]))
            linhas.append({"codigo": codigo, "produto": str(it.get("produto") or codigo)[:80], "quantidade": q, "unidade": "",
                           "preco": None, "preco_rotulo": "sem preço", "valor": None, "valor_rotulo": ""})
            continue
        preco = int(t["preco_centavos"])
        linhas.append({"codigo": codigo, "produto": t["produto"], "quantidade": q, "unidade": t.get("unidade", ""),
                       "preco": preco, "preco_rotulo": rotulo(preco), "valor": q * preco, "valor_rotulo": rotulo(q * preco)})
    if not linhas:
        trava.append("A proposta não tem nenhum item.")
    # revisor (19/12): frete em branco é "a definir", não grátis; grátis só com 0 escrito por ela
    informado = frete_centavos is not None or str(frete if frete is not None else "").strip() != ""
    frete_c = int(frete_centavos) if frete_centavos is not None else centavos(frete if informado else 0)
    if frete_c > MAX_FRETE_CENTAVOS:
        raise Erro("Frete alto demais: confira o valor.")
    subtotal = sum(x["valor"] for x in linhas if x["valor"] is not None)
    avisos = []
    if linhas and not trava and pedido_minimo_centavos and subtotal < pedido_minimo_centavos:
        avisos.append("Abaixo do pedido mínimo da empresa (%s): faltam %s." % (rotulo(pedido_minimo_centavos), rotulo(pedido_minimo_centavos - subtotal)))
    # sobra de 18/12: frete zero diz que é grátis, na tela e no texto do cliente
    return {"itens": linhas, "subtotal": subtotal, "subtotal_rotulo": rotulo(subtotal), "frete": frete_c, "frete_informado": informado,
            "frete_rotulo": rotulo(frete_c) if frete_c else ("Grátis" if informado else "A definir"),
            "total": subtotal + frete_c, "total_rotulo": rotulo(subtotal + frete_c), "tabela_em": (tabela or {}).get("em", ""),
            "trava": trava, "avisos": avisos}


_DATAS = re.compile(r"\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2}")
# sobra de 18/12: chave Pix aleatória, inteira ou em pedaço ("7d9f8b6a-3c2e", "ab12cd34"): 8 ou mais letras, números ou
# hífens, com 3 números e 1 letra. Passa o prazo escrito junto, em que cada pedaço entre hífens é números e depois letras, ou
# letras e depois números ("30-60-90DDL", "1x-2x-3x", "NF-e123456"; revisor, 18/12). Sobra fechada em 19/12: a chave em letras de a a f
# e números, com hífen ("abcdef12-3456") ou em pedaços separados por espaço ("7d9f 8b6a 3c2e"), também trava
_PALAVRA_CHAVE = re.compile(r"^(?=(?:[^0-9]*[0-9]){3})(?=.*[A-Za-z])[A-Za-z0-9-]{8,}$")
_PEDACO_SIMPLES = re.compile(r"^(?:[0-9]*[A-Za-z]*|[A-Za-z]*[0-9]*)$")


_PEDACO_HEX = re.compile(r"^(?=.*[0-9])[0-9A-Fa-f-]+$")
_PRAZO_D = re.compile(r"^[0-9]+[dD]+$")
_GRUPO_LETRAS = re.compile(r"^[A-Fa-f]{4}$")  # um grupo de 4, como a chave aleatória vem escrita


def _parece_chave(palavra):
    return bool(_PALAVRA_CHAVE.match(palavra)) and not all(_PEDACO_SIMPLES.match(p) for p in palavra.split("-"))


def _chave_em_pedacos(palavras):
    """Pedaços seguidos só de 0 a 9, a a f e hífen, cada um com número, que juntos dão 8 ou mais, com 3 números e 1 letra.
    Prazo com d ("30dd", "15d") e pedaço curto, de menos de 4 ("30", "1a"), são pulados sem zerar (revisor, 19/12:
    "30dd 60dd 90dd" e "30 60 90 1a parcela" travavam). Grupo de 4 só de letras de a a f ("abcd") entre dois pedaços de chave, com letra no de antes, conta junto (sobra de 19/12);
    "1500 cada" não.
    Igual na demonstração."""
    junto = ""
    palavras = palavras + [""]
    for i, p in enumerate(palavras):
        if _PEDACO_HEX.match(p) and (_PRAZO_D.match(p) or len(p.replace("-", "")) < 4):
            continue
        if _PEDACO_HEX.match(p):
            junto += p.replace("-", "")
            continue
        # sobra de 19/12: "7d9f abcd 8b6a", grupo só de letras no meio da chave; só entre dois pedaços de chave e com letra no
        # de antes (revisor, 20/12: "3 boletos de 1500 cada" travava)
        if _GRUPO_LETRAS.match(p) and any(ch.isalpha() for ch in junto) and i + 1 < len(palavras) and _PEDACO_HEX.match(palavras[i + 1]):
            junto += p
            continue
        if len(junto) >= 8 and sum(ch.isdigit() for ch in junto) >= 3 and any(ch.isalpha() for ch in junto):
            return True
        junto = ""
    return False


_CONTATO = re.compile(r"@|(?<!\d)(?:\d[\s.,()/-]?){8,}")  # auditor (18/12): também com vírgulas ("123,456,789,09")  # e-mail, telefone ou chave Pix escritos no pagamento


def _data_do_campo(data_valida, valor, campo):
    """usuária de teste (28/12): "Data inválida." não dizia qual das duas datas estava errada."""
    try:
        return data_valida(valor)
    except Erro:
        raise Erro("%s: data inválida." % campo)


def condicoes(corpo, hoje, data_valida, limpo):
    """Chegada, pagamento e validade (parte 3). Vazio pode ficar no rascunho; data passada ou impossível, não.
    A validade vai até 60 dias: proposta longa demais vira preço velho (descoberta de 16/12: vencida não é cobrada)."""
    corpo = corpo if isinstance(corpo, dict) else {}
    chegada = _data_do_campo(data_valida, corpo.get("chegada"), "Chega até")
    validade = _data_do_campo(data_valida, corpo.get("validade"), "Vale até")
    # revisor (18/12): o pagamento vai no texto ao cliente; CPF, CNPJ, e-mail, telefone ou chave Pix não entram
    pagamento = limpo(" ".join(str(corpo.get("pagamento") or "").split()), 120, False, "pagamento")
    sem_datas = _DATAS.sub(" ", pagamento)  # revisor (18/12): "boleto em 15/01/2027" é data, não chave
    if _CONTATO.search(sem_datas) or any(_parece_chave(t) for t in sem_datas.split()) or _chave_em_pedacos(sem_datas.split()):
        raise Erro("Não ponha documento, telefone, e-mail nem chave Pix no pagamento.")
    if chegada and chegada < hoje:
        raise Erro("A chegada não pode ser antes de hoje.")
    if validade and validade < hoje:
        raise Erro("A validade não pode ser antes de hoje.")
    if validade and validade > limite_validade(hoje):
        raise Erro("A validade vai até 60 dias a partir de hoje.")
    return {"chegada": chegada, "pagamento": pagamento, "validade": validade}


def faltam(conta, cond, hoje):
    """O que falta para a proposta poder sair: a trava da conta, as condições em branco e as datas que já passaram
    (revisor, 18/12: rascunho vencido não pode aparecer pronto; vencida não sai sem rever)."""
    f = list(conta["trava"])
    if not conta.get("frete_informado", True):
        f.append("Falta o frete: ponha 0 se for grátis.")
    for k, nome in (("chegada", "a data de chegada"), ("pagamento", "a forma de pagamento"), ("validade", "até quando vale")):
        if not cond.get(k):
            f.append("Falta " + nome + ".")
    if cond.get("chegada") and cond["chegada"] < hoje:
        f.append("A data de chegada já passou: reveja.")
    if cond.get("validade") and cond["validade"] < hoje:
        f.append("A proposta venceu em %s: reveja os preços e a validade." % _dm(cond["validade"]))
    return f


def limite_validade(hoje):
    return (date.fromisoformat(hoje) + timedelta(days=60)).isoformat()


def avisar_datas(conta, chegada, validade, hoje):
    """Sobra de 18/12: a proposta que vence antes de a mercadoria chegar só avisa (pode ser de propósito). A tela mostra
    junto das datas (usuária de teste, 19/12). Usuária de teste (29/12): a validade além de 60 dias também avisa ali, com o
    último dia aceito, antes de ela tentar guardar."""
    if validade and validade > limite_validade(hoje):
        conta["aviso_datas"] = "Vale até no máximo %s (60 dias a partir de hoje)." % _dm(limite_validade(hoje))
    else:
        conta["aviso_datas"] = ("Vale até %s, antes da chegada em %s: confira as datas." % (_dm(validade)[:5], _dm(chegada)[:5])
                                if chegada and validade and validade < chegada else "")
    return conta


def _dm(d):
    return "%s/%s/%s" % (d[8:10], d[5:7], d[0:4])


def texto(pessoa, empresa, vendedor, conta, cond):
    """O texto que o cliente vai ler, igual ao que ela confere na tela. Só com a proposta completa."""
    nome = (pessoa or "").split()[0] if (pessoa or "").split() else ""
    linhas = ["Oi%s! Tudo bem?" % (", " + nome if nome else ""), "", "Segue a proposta da %s:" % empresa]
    for x in conta["itens"]:  # usuária de teste (18/12): "1.000 Caixa para presente" ficava sem plural
        q = "{:,}".format(x["quantidade"]).replace(",", ".")
        linhas.append("- %s: %s %s a %s, %s" % (x["produto"], q, "unidade" if x["quantidade"] == 1 else "unidades", x["preco_rotulo"], x["valor_rotulo"]))
    linhas.append("Frete: " + (conta["frete_rotulo"] if conta["frete"] else "grátis"))
    linhas += ["Total: " + conta["total_rotulo"], "", "Chegada: até %s." % _dm(cond["chegada"]), "Pagamento: %s." % cond["pagamento"].rstrip("."),
               "Proposta válida até %s." % _dm(cond["validade"]), "", "%s, %s" % (vendedor, empresa)]
    return "\n".join(linhas)


def frases_a_mao(mao, auto):
    """Usuária de teste (19/12): o que ela escreveu à mão no texto da proposta, sem o resto do e-mail antigo, para pôr de
    volta no texto novo num toque. Linha por linha: linha igual à do texto da proposta, ou só com um pedaço apagado, não
    conta; linha da proposta inteira com algo antes ou depois dá só esse acréscimo; mudança no meio de uma linha não é
    oferecida (revisor, 19/12: virava pedaço sem sentido no e-mail) e fica só no texto antigo inteiro. Igual na
    demonstração (frasesAMao)."""
    linhas_auto = [x.strip() for x in (auto or "").split("\n") if x.strip()]
    saida = []
    for linha in (x.strip() for x in (mao or "").split("\n")):
        if not linha or any(linha in a for a in linhas_auto):  # igual ou só com um pedaço apagado
            continue
        extra = linha
        for a in linhas_auto:
            if len(a) < 5:
                continue
            if linha.startswith(a) and len(linha) - len(a) < len(extra):
                extra = linha[len(a):]
                frase = re.search(r"[.!?]$", a) and re.match(r"[A-ZÀ-Ý]", extra.strip())
            if linha.endswith(a) and len(linha) - len(a) < len(extra):
                extra = linha[:-len(a)]
                frase = re.search(r"[.!?]$", extra.strip())
        # revisor (19/12): só frase inteira volta; um pedaço (", grátis se fechar hoje") fica no texto antigo inteiro
        if extra == linha and any(_parecida(linha, a) for a in linhas_auto) or extra != linha and not frase:
            continue
        extra = extra.strip()
        if re.search(r"[A-Za-zÀ-ÿ]", extra) and extra not in saida:
            saida.append(extra)
    return "\n".join(saida)


def _parecida(linha, a):
    """A linha dela é uma linha da proposta mexida no meio: começo e fim iguais somam 10 letras ou mais (revisor, 19/12)."""
    p = 0
    while p < min(len(linha), len(a)) and linha[p] == a[p]:
        p += 1
    s = 0
    while s < min(len(linha), len(a)) - p and linha[-1 - s] == a[-1 - s]:
        s += 1
    return p + s >= 10
