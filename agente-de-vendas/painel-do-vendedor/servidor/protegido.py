"""Modo protegido do painel (tarefa 1): antes de um texto ir para o assistente de IA, o que identifica o cliente vira uma
marca, e volta ao normal, aqui no computador, quando a resposta chega. A mesma ideia do agente de vendas, que só vê o código.

Sai o que dá para reconhecer: o nome da loja (inteiro, em partes ou junto, como "emporioaurora"), o nome e o sobrenome da pessoa,
telefone (também dito algarismo por algarismo ou de dois em dois), e-mail e site. Cada trecho trocado tem a sua marca e volta igual ao que era;
por isso a busca de telefone pode errar para mais sem estragar uma quantidade. Apelido, endereço e nome de terceiros não são
reconhecidos e passam: a tela diz isso antes de analisar.
"""
import re
import unicodedata

from . import util as u

_EMAIL = re.compile(r"[^\s<>,;\"(){}@]{1,64}@[^\s<>,;\"(){}@]{1,120}\.[a-z]{2,20}", re.I)
_SITE = re.compile(r"(?:https?://|\bwww\.)[^\s{}]+|(?<![a-z0-9-])[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63}){0,4}\.(?:com|net|org)(?:\.br)?\b[^\s{}]*", re.I)
# a vírgula só vale colada aos dois lados ("98888,7777"): "10, 20, 30" segue legível
_NUMEROS = re.compile("(?<![0-9])[+]?[(]?[0-9](?:(?:[ .()/\u2013\u2014-]{0,2}|,)[0-9]){7,40}(?![0-9])")
# o telefone falado: algarismo por algarismo ("nove, oito, oito") ou de dois em dois ("noventa e oito, oitenta e oito")
_ALGARISMO = r"(?:zero|uma?|dois|duas|tr[eê]s|quatro|cinco|seis|meia|sete|oito|nove)"
_DOIS = r"(?:dez|onze|doze|treze|quatorze|catorze|quinze|dezesseis|dezessete|dezoito|dezenove|(?:vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa)(?:\s+e\s+" + _ALGARISMO + r"\b)?)"
_FALADO = re.compile(r"\b(?:" + _DOIS + "|" + _ALGARISMO + r")\b(?:[\s,;.-]+(?:e\s+)?(?:" + _DOIS + "|" + _ALGARISMO + r")\b){3,}", re.I)
_PARTE_FALADA = re.compile(r"\b(?:(" + _DOIS + r")|" + _ALGARISMO + r")\b", re.I)
# data, hora, dinheiro e milhar (até 99 milhões: com mais algarismos é telefone escrito com ponto; decimal com até 3 casas,
# porque "98888,7777" é telefone) ficam legíveis: a busca de telefone só olha o que sobra entre eles
_FICA = re.compile(r"((?<!\d)(?<!\d\.)(?:\d{4}-\d{2}-\d{2}|\d{1,2}([/.-])\d{1,2}\2\d{4}|\d{1,2}:\d{2}(?::\d{2})?|(?:\d{1,2}(?:\.\d{3}){2}|\d{1,3}\.\d{3})(?:,\d{1,3})?|\d{1,6},\d{1,3})(?![\d]|[.,-]\d))")
# auditor (18/12): CPF e CNPJ com pontos e barra (no formato de pontos, barra e hífen) e telefone com vírgula e espaço ("98888, 7777")
# passavam; saem antes de tudo, como número. O mesmo padrão de documento do painel (util._DOC)
_DOCUMENTO = re.compile(r"(?<!\d)(\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2})(?!\d)")
_FONE_VIRGULA = re.compile(r"(?<!\d)(?:\(?\d{2}\)?\s?)?\d{4,5},\s?\d{4}(?!\d)")
_MARCA = re.compile(r"\{([a-z_]+?)(_\d+)?\}", re.I)
_TIPOS_DE_MARCA = {"cliente", "nome", "nome_completo", "sobrenome", "numero", "email", "site"}
_LIGACOES = {"da", "de", "do", "das", "dos", "e", "a", "o"}
# o tipo do comércio não identifica ninguém: "o empório dela" pode passar
_TIPOS = set("""emporio bistro casa mercado quitanda armazem padaria cafe mercearia sabor cantina doceria venda loja floricultura papelaria
feira doces atelie restaurante mercadinho lanchonete bar confeitaria boutique distribuidora comercial presentes""".split())

# palavra do dia a dia que também é nome: só vale com a inicial maiúscula
_COMUNS = set("rosa flor clara branca vitoria gloria pilar sol natal pascoa festa preco campo campos papel caixa sacola embalagem entrega pedido".split())
# estas, só no nome da loja e no sobrenome; o primeiro nome ("a luz confirmou") sai sempre. Sem acento, como a busca
_COMUNS_FORA_DO_PRIMEIRO_NOME = set("""mar lua lar rio vale vila luz paz mel sal cha uva ipe pao flor bom boa bem bela belo doce dias reis lima mata
pena leal nova novo neve rua mesa fina dona dono tia tio cor tom dom fe ve se sa so la ja ai eu tu sim nao mais uma uns um com sem por que ele ela meu
sua seu era ser as os no na nos nas em ou ao kit tudo arte vida dois duas tres quatro cinco seis sete oito nove dez onze doze quinze vinte trinta cem
mil""".split())


def _letra_a_letra(t):
    """Sem acento e em minúsculas, com o mesmo tamanho, para a posição achada valer no texto original."""
    return "".join((u.sem_acento(c) or c)[:1] for c in t)


def _algarismos_falados(trecho):
    return sum(2 if m.group(1) else 1 for m in _PARTE_FALADA.finditer(trecho))


class Protecao:
    """A troca de um cliente. `volta` diz o que cada marca era: fica no registro (privado/) até a resposta chegar."""

    def __init__(self, loja, pessoa):
        loja, pessoa = " ".join((loja or "").split()), " ".join((pessoa or "").split())
        self.volta, self._marcas = {}, {}
        self._nomes = []  # (texto a procurar, tipo, só com inicial maiúscula)
        partes_p = [x for x in pessoa.split() if x.lower() not in _LIGACOES]
        if loja != pessoa:
            self._nome(loja, "cliente", False)
            palavras = loja.split()
            for i in range(len(palavras)):
                for j in range(i + 1, len(palavras) + 1):
                    parte = palavras[i:j]
                    proprias = [x for x in parte if x.lower() not in _LIGACOES and u.sem_acento(x) not in _TIPOS]
                    if proprias and parte[0].lower() not in _LIGACOES and parte[-1].lower() not in _LIGACOES:
                        self._nome(" ".join(parte), "cliente", self._comum(parte))
            if len(palavras) > 1:
                self._nome("".join(palavras), "cliente", False)
        if len(partes_p) > 1:
            self._nome(pessoa, "nome_completo", False)
            self._nome("".join(partes_p), "nome_completo", False)
        for i, x in enumerate(partes_p):
            self._nome(x, "nome" if i == 0 else "sobrenome", u.sem_acento(x) in _COMUNS if i == 0 else self._comum([x]))
        self._nomes.sort(key=lambda n: -len(n[0]))
        self.volta.setdefault("{cliente}", pessoa)

    @staticmethod
    def _comum(partes):
        """Palavra do dia a dia ("sol", "natal") só vale como nome com a inicial maiúscula, para a conversa seguir legível."""
        return len(partes) == 1 and u.sem_acento(partes[0]) in _COMUNS | _COMUNS_FORA_DO_PRIMEIRO_NOME

    def _nome(self, texto, tipo, maiuscula):
        if len(texto) >= 2 and all(u.sem_acento(texto) != u.sem_acento(n[0]) for n in self._nomes):
            self._nomes.append((texto, tipo, maiuscula))
            if "{%s}" % tipo not in self.volta:  # as marcas de sempre ("Oi, {nome}") valem mesmo sem aparecer na conversa
                self.volta["{%s}" % tipo] = texto
                self._marcas[(tipo, texto)] = "{%s}" % tipo

    def _marca(self, tipo, trecho):
        m = self._marcas.get((tipo, trecho))
        if not m:
            n = 2 if "{%s}" % tipo in self.volta else 1
            while "{%s_%d}" % (tipo, n) in self.volta:
                n += 1
            m = self._marcas[(tipo, trecho)] = "{%s_%d}" % (tipo, n)
            self.volta[m] = trecho
        return m

    def ocultar(self, texto):
        texto = unicodedata.normalize("NFC", str(texto or ""))
        for padrao, tipo in ((_EMAIL, "email"), (_SITE, "site")):
            texto = padrao.sub(lambda m: self._marca(tipo, m.group(0)), texto)
        for padrao in (_DOCUMENTO, _FONE_VIRGULA):
            texto = padrao.sub(lambda m: self._marca("numero", m.group(0)), texto)
        texto = _FALADO.sub(lambda m: self._marca("numero", m.group(0)) if _algarismos_falados(m.group(0)) >= 7 else m.group(0), texto)
        partes, fim = [], 0
        for fica in [*_FICA.finditer(texto), None]:
            partes.append(_NUMEROS.sub(lambda m: self._marca("numero", m.group(0)), texto[fim:fica.start() if fica else len(texto)]))
            if fica:
                partes.append(fica.group(0))
                fim = fica.end()
        texto = "".join(partes)
        for nome, tipo, maiuscula in self._nomes:
            padrao = re.compile("(?<![a-z0-9{])" + r"[\s_.-]+".join(map(re.escape, _letra_a_letra(nome).split())) + "(?![a-z0-9}])")
            partes, fim = [], 0
            for m in padrao.finditer(_letra_a_letra(texto)):
                achado = texto[m.start():m.end()]
                if maiuscula and not achado[:1].isupper():
                    continue
                partes += [texto[fim:m.start()], self._marca(tipo, achado)]
                fim = m.end()
            texto = "".join(partes) + texto[fim:]
        return texto


def revelar(o, volta):
    """A resposta do assistente com os nomes de volta, em qualquer lugar do conteúdo. A chave dos campos não muda."""
    if isinstance(o, dict):
        return {k: revelar(v, volta) for k, v in o.items()}
    if isinstance(o, list):
        return [revelar(x, volta) for x in o]
    if isinstance(o, str):
        # marca nossa que não existe foi inventada pelo assistente: a vendedora vê que precisa conferir
        return _MARCA.sub(lambda m: volta.get(m.group(0).lower(), "[conferir]" if m.group(1).lower() in _TIPOS_DE_MARCA else m.group(0)), o)
    return o
