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
MARCA_DOCUMENTO = "[documento descartado]"

# Tarefa 19, etapa 9 (revisor, 22/12): CPF e CNPJ que chegam de fora saem do texto guardado e do que vai para a IA; o resto da
# frase fica. Mesma regra do agente (scripts/vendas_core.py, _RE_DOCUMENTO); 11 números seguidos só se fecharem a conta do
# CPF, porque é também o jeito de escrever telefone. O que ela digita é recusado antes (util.limpo). Igual na demonstração.
RE_DOCUMENTO = re.compile(
    r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)"
    r"|(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)"
    r"|(?<!\d)\d{14}(?!\d)",
    re.ASCII)
RE_ONZE = re.compile(r"(?<!\d)\d{11}(?!\d)", re.ASCII)
# revisor (23/12): com a palavra CPF ou CNPJ ao lado não é telefone; entra com espaço, ponto ou conta errada (4ª regra do agente)
RE_DOCUMENTO_DITO = re.compile(r"(\b(?:cpf|cnpj)\b\D{0,15})(\d[\d.\-/ ]{9,}\d)", re.ASCII | re.IGNORECASE)


def parece_cpf(d):
    """11 números com os dois dígitos de conferência de CPF certos. Igual na demonstração (pareceCpf)."""
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def tirar_documentos(texto):
    """O texto com cada CPF e CNPJ trocado pela marca, e quantos saíram."""
    n = [0]

    def troca(m):
        n[0] += 1
        return MARCA_DOCUMENTO

    t = RE_DOCUMENTO_DITO.sub(lambda m: m.group(1) + troca(m), str(texto or ""))
    t = RE_DOCUMENTO.sub(troca, t)
    t = RE_ONZE.sub(lambda m: troca(m) if parece_cpf(m.group(0)) else m.group(0), t)
    return t, n[0]

# Sem acento e em minúsculas. Termo terminado em * vale como começo de palavra; os outros, como palavra ou expressão inteira.
# Palavra que também aparece em pedido (igreja, hospital, missa, padre, exame, remédio, UTI, voto, eleição, crente)
# não entra solta: entra só em expressão sobre a própria pessoa ("vou à igreja", "fiz exame", "votei em").
TERMOS = [
    # saúde (de propósito fora: "coração" sozinho, por "obrigada de coração"; "tratamento" sozinho; "médica", por "equipe médica")
    "saude", "doenca*", "doente*", "adoec*", "medico", "medicos", "meu medico", "minha medica", "a medica mandou",
    "consulta medica", "medicament*", "tomando remedio*", "tomo remedio*", "tomar remedio*", "tomou remedio*",
    "remedio para pressao", "remedio pra pressao", "remedio de pressao", "remedio controlado", "remedios controlados",
    "remedio para dormir", "remedio pra dormir", "fui ao hospital", "fui no hospital", "fui pro hospital",
    "foi ao hospital", "foi pro hospital", "foi para o hospital", "estou no hospital", "esta no hospital", "ta no hospital",
    "to no hospital", "levando ela no hospital", "levando ele no hospital", "levar ela no hospital",
    "levar ele no hospital", "hospitaliz*", "internad*", "internacao", "esta na uti", "ta na uti", "foi pra uti",
    "foi para a uti", "saiu da uti", "pronto socorro", "pronto-socorro", "cirurgi*", "operei", "fiz uma operacao",
    "vou fazer uma operacao", "vai fazer uma operacao", "operacao no joelho", "quimio*", "radioterapia", "dialise",
    "hemodialise", "cancer", "tumor*", "metastase", "leucemia", "oncolog*", "fiz exame*", "fiz um exame", "fiz uns exames",
    "fazer exame*", "tirar sangue", "tirei sangue", "tirou sangue", "tira sangue", "tiro sangue", "tiraram sangue",
    "tirando sangue", "tirado sangue", "doar sangue", "doei sangue", "doou sangue", "doando sangue", "doador de sangue",
    "doadora de sangue", "tomo sangue", "toma sangue", "tomei sangue", "tomou sangue", "tomar sangue", "tomando sangue",
    "sangramento*", "hemorrag*", "transfus*", "hemograma*", "gastrite*", "ulcera*", "exame de sangue", "exames de sangue", "de sangue", "urina", "de fezes", "exame do coracao", "exames do coracao", "resultado do exame",
    "resultado dos exames", "exame medico", "exames medicos", "diagnostic*", "tratamento medico", "tratamento de saude",
    "em tratamento", "problema no coracao", "problema de coracao", "problemas no coracao", "problemas de coracao",
    "cardiac*", "cardiolog*", "infarto", "enfarte", "avc", "derrame", "pressao alta", "pressao baixa", "hipertens*",
    "diabet*", "insulina", "colesterol", "depressao", "depressiv*", "ansiedade", "psiquiatr*", "psicolog*", "terapia",
    "antidepressiv*", "rivotril", "clonazepam", "fluoxetina", "sertralina", "enxaqueca*", "lupus", "burnout", "dengue",
    "alcoolatra*", "alcoolismo", "dependente quimic*", "autis*", "tdah", "alzheimer", "parkinson", "demencia", "hiv",
    "aids", "covid", "gravida", "gravidez", "gestante", "aborto", "deficiencia", "deficiente", "cadeirante",
    "fisioterapia", "sindrome", "convalesc*", "atestado", "licenca medica", "licenca saude", "licenca por saude",
    "asma", "asmatic*", "bronquite", "pneumonia", "calmante*", "ansiolitic*", "tarja preta",
    # devolução do revisor em 11/12 (tarefa 8): internação dita de outro jeito, especialidades, INSS e recuperação
    "dias no hospital", "dia no hospital", "semana no hospital", "semanas no hospital", "noite no hospital", "noites no hospital", "fiquei no hospital", "passei no hospital", "ortopedist*", "neurologist*", "dermatologist*", "ginecologist*", "endocrinologist*", "reumatologist*", "urologist*", "gastroenterologist*", "nefrologist*", "otorrino*", "pneumologist*", "pelo inss", "auxilio doenca", "auxilio-doenca", "afastada pelo medico", "afastado pelo medico", "me recuperando", "recuperando em casa",
    # religião (de propósito fora, soltas: "igreja", "missa", "padre", "pastor", "crente", por pedido de igreja e paróquia)
    "religia*", "religio*", "vou a igreja", "vou na igreja", "vou pra igreja", "fui a igreja", "fui na igreja",
    "ir a igreja", "ir na igreja", "ir pra igreja", "frequento a igreja", "minha igreja", "sou da igreja",
    "membro da igreja", "vou a missa", "vou na missa", "fui a missa", "fui na missa", "ir a missa", "ir na missa",
    "ir pra missa", "culto", "cultos", "terreiro", "umbanda", "candomble", "evangelic*", "catolic*", "espirita*",
    "budista*", "judeu", "judia", "judaic*", "muculman*", "islam*", "ateu", "ateia", "meu pastor", "minha pastora",
    "rezar", "rezo", "rezando", "oracao", "biblia", "sou crente", "somos crentes", "e crente", "macumba",
    "assembleia de deus", "testemunha de jeova", "testemunhas de jeova", "adventista*", "ramada", "ramadan",
    "congregacao crista", "sou crista", "sou cristao", "somos cristaos", "somos cristas", "e crista", "e cristao",
    "sao cristaos", "cristianismo",
    # política (de propósito fora: "política" sozinha, por "política de preço"; "partido", por "chegou partido";
    # "voto", "votar" e "eleição" soltos, por "votar no modelo" e "eleição do síndico")
    "politico", "politicos", "politica partidaria", "posicao politica", "politica dele", "politica dela",
    "partido politico", "eleicao presidencial", "eleicoes presidenciais", "eleicao para prefeito",
    "eleicao para presidente", "eleicao municipal", "eleicoes municipais", "eleitor*", "vou votar em", "vou votar no", "vou votar nele", "vou votar nela", "vamos votar nele", "vamos votar nela",
    "voto nele", "voto nela", "vota nele", "vota nela", "votamos nele", "votamos nela", "votamos em", "votarei*",
    "votaremos nele", "votaremos nela", "votaram nele", "votaram nela", "deu pt", "segundo turno",
    "voto no", "voto em", "votei", "votou", "vota no", "vota em", "petista*", "bolsonar*", "lulista*", "o lula",
    "do lula", "no lula", "pro lula", "ao lula", "esquerdista*", "direitista*", "de esquerda", "de direita",
    "comunista*", "fascista*", "esse governo", "odeio o governo", "contra o governo", "sou filiad*", "do pt", "ao pt",
    "no pt", "pro pt", "psol", "do pl", "ao pl", "no pl", "pro pl", "mdb", "psdb", "pdt", "pcdob", "faco campanha",
    "fazendo campanha", "campanha politica", "meu candidato", "minha candidata", "nosso candidato", "candidato a prefeito",
    "candidato a presidente",
    # filiação sindical
    "sindicaliz*", "filiado ao sindicato", "filiada ao sindicato", "sou do sindicato", "membro do sindicato",
    "socio do sindicato", "socia do sindicato",
    # vida sexual e orientação sexual
    "orientacao sexual", "homossexua*", "heterossexua*", "bissexua*", "gay", "gays", "lesbica*", "transexua*",
    "transgener*", "vida sexual", "identidade de genero", "nao binari*", "sou trans", "somos trans", "ele e trans",
    "ela e trans", "mulher trans", "mulheres trans", "homem trans", "homens trans", "pessoa trans", "pessoas trans",
    "menina trans", "menino trans", "filho trans", "filha trans",
    # origem racial ou étnica, genético e biométrico (de propósito fora: "raça", de "ração por raça", e "DNA", de "no DNA da loja")
    "racial", "racismo", "etnia", "etnic*", "indigena*", "quilombola*", "ele e negro", "ela e negra", "sou negro",
    "sou negra", "ele e pardo", "ela e parda", "sou pardo", "sou parda", "descendente de", "descendentes de",
    "descendencia", "genetic*", "biometri*",
]

# Expressões que parecem sensíveis mas não são. Cada uma é uma expressão regular com dois grupos: o 1º fica como está
# e o 2º (só o termo ambíguo) vira espaço; o resto da frase continua sendo conferido pelos outros termos.
# "é crente que" é achar que (menos "crente que nem", "que só", "que vai pro céu"); "PT" com veículo por perto é perda
# total; "exame do lote" é conferência; "Hotel Ramada" e "Colégio Adventista" são nomes; "Saúde!" sozinho é brinde;
# "de sangue de dragão" é sabor ou planta (menos "chá de sangue de dragão", que é remédio); "Deu PT? Não, deu certo."
# é gíria de perda total, só quando a resposta é "não" e "deu certo" (ou "chegou inteiro", "tudo bem") e acaba ali.
# A pergunta "Deu PT?" fica numa frase e a resposta na seguinte: por isso limpar_texto confere cada frase junto com a
# próxima (tem_sensivel(frase, seguinte)), sem nunca soltar a próxima frase por causa disso.
# Vale igual em web/demo/backend-demo.js (EXCECOES), aplicadas uma por vez, na ordem.
EXCECOES = [
    "(?<![a-z0-9])(e )(crente)(?= que (?!nem(?![a-z0-9])|so(?![a-z0-9])|vai pr[oa] (?:o )?(?:ceu|paraiso)|vai para o (?:ceu|paraiso)|deus|jesus))",
    "(?<![a-z0-9])()(exames?)(?= (?:no|do|na|da|nos|dos|nas|das) (?:lote|estoque|mercadoria|produto)s?(?![a-z0-9]))",
    "(?<![a-z0-9])((?:bairro|vila|jardim|parque|hotel|rua|avenida|pousada) )(ramada)(?![a-z0-9])",
    "(?<![a-z0-9])((?:colegio|escola|instituto|faculdade|universidade|hospital|clinica|igreja) )(adventistas?)(?![a-z0-9])",
    "(?<![a-z0-9])()(pt)(?= (?:d[oa]|n[oa]) (?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9]))",
    "(?<![a-z0-9])(deu )(pt)(?=(?![a-z0-9])[^.!?\\n]*(?<![a-z0-9])(?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9]))",
    "((?<![a-z0-9])(?:caminhao|carro|moto|veiculo|van|onibus|caminhonete|furgao|kombi|utilitario|trator)(?![a-z0-9])[^.!?\\n]*?(?<![a-z0-9])deu )(pt)(?![a-z0-9])",
    "(?<![a-z0-9])((?:vou votar|vamos votar|votar|voto|vota|votamos) )(no|na|nos|nas|em)(?= (?:o |a |os |as )?(?:modelo|sabor|tamanho|cor|kit|bolo|produto|caixa|doce|recheio|embalagem|opcao|azul|verde|vermelh|rosa|amarel|preto|preta)(?![a-z0-9]))",
    "^( *)(saude)(?= *(?:!|$))",
    "(?<![a-z0-9])(gorduras? )(trans)(?![a-z0-9])",
    "(?<![a-z0-9])(?<!cha )(de )(sangue)(?= de dragao(?![a-z0-9]))",
    "(?<![a-z0-9])(deu )(pt)(?=\\?+ +nao(?![a-z0-9]),? *(?:(?:ja|so|que|foi) )?(?:(?:deu|ta|esta|saiu|chegou|ficou|funcionou) )?(?:tudo )?(?:certo|certinho|bem|ok|beleza|inteir[oa]s?) *(?:[.!?]|$))",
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


# Parente no hospital ou na UTI (usuária de teste e revisor, 25/12; revisor, 28/12): "a mãe dela no hospital" passava, porque
# "hospital" sozinho é de pedido; com um parente logo antes, é saúde de alguém da vida do cliente. Não conta quando há entrega,
# venda ou trabalho no meio ("a mãe da Rita entrega no hospital", "a filha dela é enfermeira na UTI"), menos quando a frase diz que a pessoa passou mal,
# foi atendida, levada ou internada (2º padrão do parente); alta, saída ou volta do hospital conta sempre (3º); bebê e criança só com
# "dela" ou "dele", por "chá de bebê" e "kit da bebê". Limite: sem parente na frase passa ("ela ainda está lá no hospital").
# Consulta com especialista dita por extenso (devolução do revisor em 11/12): a lista de especialidades nunca fecha,
# então vale qualquer palavra terminada em -logista, -iatra, -ólogo, -óloga, dentista ou oculista depois de "fui no", "levei minha mãe na", "consulta com".
PADROES = ["(?<![a-z0-9])(?:fui|foi|fomos|vou|vai|ir|levei|levo|levar|levou|levamos|levando) (?:[a-z]+ ){0,2}(?:no|na|ao|a|pro|pra|para o|para a) (?:[a-z]+ ){0,2}[a-z]*(?:logista|iatra|dentista|oculista|ologo|ologa)s?(?![a-z0-9])", "(?<![a-z0-9])consultas? (?:com|no|na|do|da) (?:[a-z]+ ){0,2}[a-z]*(?:logista|iatra|dentista|oculista|ologo|ologa)s?(?![a-z0-9])", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:(?!(?:(?:entreg|vend|trabalh|enfermeir|plantao|plantonist|fornec|compr|caix|pedid|encomend|produt|kit|bolo|doce|lembranc|cest|diretor|recepcionist|secretari|residente|lanchonet|cantin|cozinh|faxin|gerent|funcionari|fisioterapeut|tecnic)[a-z]*|medic[oa]s?)(?![a-z0-9]))[a-z]+ ){0,5}(?:no|na|pro|pra|ao|a|num|numa|para o|para a|em um|em uma) (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])(?! (?:para |pra )?(?:entreg|lev|vend|busc)[a-z]*(?![a-z])(?! (?:o |os |a |as |um |uns )?(?:exame|resultado|remedio|receita)))", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:[a-z]+ ){0,5}(?:atendid|socorrid|medicad|operad|levad|internad|passou mal|passando mal|febre|machuc|infart|caiu|desmai|acident)[a-z]* (?:[a-z]+ ){0,5}(?:no|na|pro|pra|ao|a|num|numa|para o|para a|em um|em uma) (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])", "(?<![a-z0-9])(?:(?:mae|pai|filh[oa]|espos[oa]|marido|avo|irma|irmao|sogr[oa]|ti[oa]|net[oa]|sobrinh[oa]|prim[oa]|namorad[oa]|noiv[oa]|cunhad[oa]|genro|nora)s?|(?:bebe|crianca)s? del[ea]s?) (?:[a-z]+ ){0,5}(?:alta|saiu|saindo|voltou|volta) d[oa] (?:hospital|uti|cti|upa|emergencia|santa casa|pronto atendimento)(?![a-z0-9])"]

RE_TERMOS = _padrao(TERMOS)
RE_PADROES = [re.compile(p) for p in PADROES]
RE_EXCECOES = [re.compile(e) for e in EXCECOES]
RE_SEPARA = re.compile(r"([.!?]+\s+|\n+)")


def _apagar_excecoes(n):
    for r in RE_EXCECOES:  # só o termo ambíguo vira espaço; o resto da frase continua na busca
        n = r.sub(lambda m: m.group(1) + " " * len(m.group(2)), n)
    return n


def tem_sensivel(texto, seguinte=""):
    """Verdadeiro se o texto tem um termo sensível da lista. "seguinte" é o que vem depois (separador e próxima frase):
    serve só para a exceção enxergar a resposta de "Deu PT?"; a busca continua só no texto."""
    n = _apagar_excecoes(_norm(texto))
    if seguinte:
        n = _apagar_excecoes(n + _norm(seguinte))[:len(n)]
    return bool(RE_TERMOS.search(n)) or any(r.search(n) for r in RE_PADROES)


def limpar_texto(texto, marca=True):
    """Troca cada frase com termo sensível pela marca (ou a tira, se marca=False). Devolve (texto, frases descartadas).
    Pergunta sensível leva junto a resposta que vem logo depois, na mesma linha ("Deu PT? Sim, ganhou a eleição.")."""
    texto, docs = tirar_documentos(texto)
    pedacos = RE_SEPARA.split(texto)
    saida, n, resposta = [], 0, False
    for i in range(0, len(pedacos), 2):
        frase = pedacos[i]
        sep = pedacos[i + 1] if i + 1 < len(pedacos) else ""
        if resposta or tem_sensivel(frase, sep + (pedacos[i + 2] if i + 2 < len(pedacos) else "")):
            resposta = sep.startswith("?") and "\n" not in sep
            n += 1
            if marca:
                saida.append(MARCA + sep)
            elif "\n" in sep and saida and not saida[-1].endswith("\n"):
                saida.append("\n")
        else:
            resposta = False
            saida.append(frase + sep)
    return ("".join(saida).strip() if n else texto), n + docs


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
