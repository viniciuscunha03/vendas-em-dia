"""Filtro de dado pessoal sensível (LGPD, art. 5º, II): saúde, religião, política, filiação sindical, vida sexual,
origem racial ou étnica, dado genético ou biométrico.

O painel não guarda nem manda para a IA a frase em que o cliente comenta um desses assuntos (documento-do-produto.md,
seção 6). O filtro roda em três pontos de servidor/reunioes.py: antes de gravar a transcrição, antes de mandar o texto
ao assistente e de novo no que volta do assistente, antes de gravar a sugestão.

A mesma lista e as mesmas regras existem em JavaScript em web/demo/backend-demo.js (SENSIVEL); o teste
testes/test_filtro_sensivel.py confere que os dois dão o mesmo resultado. A lista parte de
agente-de-vendas/scripts/conhecimento.py (TERMOS_SENSIVEIS), ampliada com as frases dos cenários de 08/12.
"""
import re
import unicodedata

MARCA = "[trecho pessoal descartado]"

# Sem acento e em minúsculas. Termo terminado em * vale como começo de palavra; os outros, como palavra ou expressão inteira.
TERMOS = [
    # saúde (de propósito fora: "coração" sozinho, por causa de "obrigada de coração", e "tratamento" sozinho)
    "saude", "doenca*", "doente*", "adoec*", "medico", "medica", "medicos", "medicas", "remedio*", "medicament*",
    "hospital", "hospitais", "hospitaliz*", "internad*", "internacao", "uti", "pronto socorro", "pronto-socorro",
    "cirurgi*", "quimio*", "radioterapia", "dialise", "hemodialise", "cancer", "tumor*", "metastase", "leucemia",
    "oncolog*", "exame", "exames", "diagnostic*", "tratamento medico", "tratamento de saude", "em tratamento",
    "problema no coracao", "problema de coracao", "problemas no coracao", "problemas de coracao", "cardiac*",
    "cardiolog*", "infarto", "enfarte", "avc", "derrame", "pressao alta", "pressao baixa", "hipertens*", "diabet*",
    "insulina", "colesterol", "depressao", "depressiv*", "ansiedade", "psiquiatr*", "psicolog*", "terapia",
    "antidepressiv*", "autis*", "tdah", "alzheimer", "parkinson", "demencia", "hiv", "aids", "covid", "gravida",
    "gravidez", "gestante", "aborto", "deficiencia", "deficiente", "cadeirante", "fisioterapia", "sindrome",
    "convalesc*", "atestado",
    # religião
    "religia*", "religio*", "igreja*", "culto", "cultos", "missa", "missas", "terreiro", "umbanda", "candomble",
    "evangelic*", "catolic*", "espirita*", "budista*", "judeu", "judia", "judaic*", "muculman*", "islam*", "ateu", "ateia",
    "pastor", "padre", "rezar", "rezo", "rezando", "oracao", "biblia", "crente", "macumba",
    # política (de propósito fora: "política" sozinha, por causa de "política de preço", e "partido", de "chegou partido")
    "politico", "politicos", "politica partidaria", "posicao politica", "politica dele", "politica dela",
    "partido politico", "eleicao", "eleicoes", "eleitor*", "votar", "voto", "votei", "votou", "vota no", "vota em",
    "petista*", "bolsonar*", "lulista*", "esquerdista*", "direitista*", "de esquerda", "de direita", "comunista*",
    "fascista*", "sindicaliz*", "filiado ao sindicato", "filiada ao sindicato",
    # vida sexual e orientação sexual
    "orientacao sexual", "homossexua*", "heterossexua*", "bissexua*", "gay", "gays", "lesbica*", "transexua*",
    "transgener*", "vida sexual",
    # origem racial ou étnica, genético e biométrico (de propósito fora: "raça", de "ração por raça", e "DNA", de "no DNA da loja")
    "racial", "racismo", "etnia", "etnic*", "indigena*", "quilombola*", "genetic*", "biometri*",
]


def _norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if not ("̀" <= c <= "ͯ")).lower()


def _padrao(termos):
    partes = []
    for t in termos:
        if t.endswith("*"):
            partes.append(re.escape(t[:-1]).replace("\\ ", " "))
        else:
            partes.append(re.escape(t).replace("\\ ", " ") + "(?![a-z0-9])")
    return re.compile("(?<![a-z0-9])(?:" + "|".join(partes) + ")")


RE_TERMOS = _padrao(TERMOS)
RE_SEPARA = re.compile(r"([.!?]+\s+|\n+)")


def tem_sensivel(texto):
    """Verdadeiro se o texto tem um termo sensível da lista."""
    return bool(RE_TERMOS.search(_norm(texto)))


def limpar_texto(texto, marca=True):
    """Troca cada frase com termo sensível pela marca (ou a tira, se marca=False). Devolve (texto, frases descartadas)."""
    pedacos = RE_SEPARA.split(str(texto or ""))
    saida, n = [], 0
    for i in range(0, len(pedacos), 2):
        frase = pedacos[i]
        sep = pedacos[i + 1] if i + 1 < len(pedacos) else ""
        if tem_sensivel(frase):
            n += 1
            if marca:
                saida.append(MARCA + sep)
            elif "\n" in sep and saida and not saida[-1].endswith("\n"):
                saida.append("\n")
        else:
            saida.append(frase + sep)
    return ("".join(saida).strip() if n else str(texto or "")), n


def limpar_falas(falas):
    """Falas da transcrição sem as frases sensíveis (a fala fica, com a marca no lugar). Devolve (falas, frases descartadas)."""
    saida, total = [], 0
    for f in falas:
        texto, n = limpar_texto(f.get("texto", ""))
        total += n
        saida.append(dict(f, texto=texto) if n else f)
    return saida, total


def contar_marcas(falas):
    return sum(str(f.get("texto", "")).count(MARCA) for f in falas)


def limpar_conteudo(o):
    """O que volta da IA, conferido de novo: item de lista com termo sensível sai inteiro; nos textos soltos
    (resumo, e-mail) sai só a frase. Devolve (conteúdo, quantos trechos saíram)."""
    if isinstance(o, dict):
        saida, total = {}, 0
        for k, v in o.items():
            saida[k], n = limpar_conteudo(v)
            total += n
        return saida, total
    if isinstance(o, list):
        saida, total = [], 0
        for x in o:
            if isinstance(x, (dict, list)) and _tem_no_fundo(x):
                total += 1
                continue
            if isinstance(x, str) and tem_sensivel(x):
                total += 1
                continue
            y, n = limpar_conteudo(x)
            total += n
            saida.append(y)
        return saida, total
    if isinstance(o, str):
        return limpar_texto(o, marca=False)
    return o, 0


def _tem_no_fundo(o):
    if isinstance(o, dict):
        return any(_tem_no_fundo(v) for v in o.values())
    if isinstance(o, list):
        return any(_tem_no_fundo(v) for v in o)
    return isinstance(o, str) and tem_sensivel(o)
