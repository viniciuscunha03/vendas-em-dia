"""Utilidades comuns: datas, rótulos, dinheiro e limpeza de texto. Espelhadas em web/backend-demo.js."""
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

BRASILIA = timezone(timedelta(hours=-3))  # sem horário de verão desde 2019; não depende da base de fusos do computador
_ENTRE_SINAIS = re.compile(r"<([^<>\s]+@[^<>\s]+)>")
_ENDERECO = re.compile(r"[^\s<>,;\"()]+@[^\s<>,;\"()]+")

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
                "outubro", "novembro", "dezembro"]
_DOC = re.compile(r"(?<!\d)(\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2})(?!\d)")
_HORA = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Erro(Exception):
    """Erro mostrado ao vendedor, em linguagem de gente."""

    def __init__(self, mensagem, status=400, extra=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status
        self.extra = extra or {}  # o que a tela precisa para oferecer a saída (por exemplo, o cliente que já existe)


def tem_documento(texto):
    return bool(_DOC.search(texto or ""))


def limpo(texto, maximo=2000, obrigatorio=False, nome="texto"):
    t = str(texto if texto is not None else "").replace("\r\n", "\n").strip()
    if obrigatorio and not t:
        raise Erro("Preencha o %s." % nome)
    if len(t) > maximo:
        raise Erro("O %s passou de %d letras." % (nome, maximo))
    if tem_documento(t):
        raise Erro("Tire o CPF ou CNPJ do texto. O painel não guarda documento.")
    return t


def data_valida(d, obrigatorio=False):
    d = str(d or "").strip()
    if not d:
        if obrigatorio:
            raise Erro("Escolha a data.")
        return ""
    if not _DATA.match(d):
        raise Erro("Data inválida.")
    try:
        date.fromisoformat(d)
    except ValueError:
        raise Erro("Data inválida.")
    return d


def hora_valida(h):
    h = str(h or "").strip()
    if not _HORA.match(h):
        raise Erro("Horário inválido.")
    return h


def minutos(hhmm):
    a, b = hhmm.split(":")
    return int(a) * 60 + int(b)


def hh(m):
    m = max(0, int(m))
    return "%02d:%02d" % (m // 60, m % 60)


def dias_entre(a, b):
    """Dias de a até b (datas AAAA-MM-DD)."""
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days


def mais_dias(d, n):
    return (date.fromisoformat(d[:10]) + timedelta(days=n)).isoformat()


def ddmm(d):
    return "%s/%s" % (d[8:10], d[5:7])


def ddmmaaaa(d):
    return "%s/%s/%s" % (d[8:10], d[5:7], d[0:4])


def rotulo_dia(d):
    x = date.fromisoformat(d[:10])
    return "%s, %d %s" % (DIAS[x.weekday()], x.day, MESES[x.month - 1])


def rotulo_data(d, hoje):
    if not d:
        return ""
    n = dias_entre(hoje, d)
    if n == 0:
        return "Hoje"
    if n == 1:
        return "Amanhã"
    if n == -1:
        return "Ontem"
    return ddmm(d)


def rotulo_quando(q, hoje):
    """Para mensagens e atividades: hora se hoje, Ontem, ou dd/mm."""
    if not q:
        return ""
    n = dias_entre(q[:10], hoje)
    if n == 0 and len(q) >= 16:
        return q[11:16]
    if n == 1:
        return "Ontem"
    return ddmm(q)


def rotulo_resposta(q, hoje):
    """Quando o cliente respondeu, para seguir "Respondeu": "hoje, 10:30", "ontem, 18:40" (a hora desempata quem respondeu
    antes) ou "em 15/12". Curto para caber numa linha no celular (revisor, 27/12)."""
    n = dias_entre(q[:10], hoje)
    hora = ",\u00a0" + q[11:16] if len(q) >= 16 else ""  # espaço que não quebra: a hora não vai sozinha para a linha de baixo
    return ("hoje" if n == 0 else "ontem") + hora if n <= 1 else "em\u00a0" + ddmm(q)


def rotulo_ha(q, hoje):
    if not q:
        return "Nunca"
    n = dias_entre(q[:10], hoje)
    if n <= 0:
        return "Hoje"
    if n == 1:
        return "Ontem"
    return "Há %d dias" % n


def porcentagem(parte, total):
    """Porcentagem inteira com o meio para cima (1 de 8 = 13), em conta inteira. Igual na demonstração (porcentagem)."""
    return (200 * parte + total) // (2 * total) if total else 0


def plural(n, um, muitos):
    return "%d %s" % (n, um if n == 1 else muitos)


def dinheiro(v):
    v = round(float(v or 0) + 0.0, 2)
    negativo = v < 0
    inteiro, cent = divmod(int(round(abs(v) * 100)), 100)
    s = "{:,}".format(inteiro).replace(",", ".")
    return ("-" if negativo else "") + "R$ %s,%02d" % (s, cent)


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if unicodedata.category(c) != "Mn").lower()


def enderecos(t):
    """Todos os endereços, sem os nomes e em minúsculas: "Rezende, Caio <CAIO@loja.example>, socio@loja.example" traz dois.
    O e-mail de verdade traz o nome junto, às vezes com vírgula. Igual na demonstração."""
    t = str(t or "").lower()
    return _ENTRE_SINAIS.findall(t) + _ENDERECO.findall(re.sub(r'"[^"]*"|<[^<>]*>', " ", t))


def endereco(t):
    return (enderecos(t) or [""])[0]


def hora_de_brasilia(q):
    """A hora que vem de fora ("2026-12-07T12:30:00Z" ou "Mon, 7 Dec 2026 12:30:00 +0000"), em "AAAA-MM-DDTHH:MM" de
    Brasília. Sem fuso escrito, já é a de Brasília. Se não der para ler, devolve "". Igual na demonstração."""
    q = str(q or "").strip()
    try:
        d = datetime.fromisoformat(q.replace("Z", "+00:00")) if q[:4].isdigit() else parsedate_to_datetime(q)
    except (ValueError, TypeError):
        return ""
    return agora_iso(d.astimezone(BRASILIA) if d.tzinfo else d)


def agora_iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M")


def parse_iso(q):
    return datetime.strptime(q[:16], "%Y-%m-%dT%H:%M")
