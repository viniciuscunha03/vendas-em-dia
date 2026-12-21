"""Apoio aos testes: painel em memória, relógio parado no dia fictício e servidor numa porta livre."""
import json
import os
import sys
import threading
import urllib.request
from datetime import datetime

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Desde 20/12 (tarefa 1, etapa 4) o painel mora dentro do agente de vendas: agente-de-vendas/painel-do-vendedor/.
AGENTE = os.path.dirname(RAIZ)
REPOSITORIO = os.path.dirname(AGENTE)
# As conversas fictícias de teste (até 21/12 ficavam em reunioes/entrada/, a pasta que hoje mora em privado/).
EXEMPLOS = os.path.join(RAIZ, "testes", "conversas-de-exemplo")
sys.path.insert(0, RAIZ)

from servidor.montar import montar  # noqa: E402
from servidor import api  # noqa: E402

RELOGIO = lambda: datetime(2026, 12, 7, 10, 40)  # noqa: E731


PASTAS = []


def pasta_temporaria():
    import atexit
    import shutil
    import tempfile
    d = tempfile.mkdtemp(prefix="reunioes-teste-")
    if not PASTAS:
        atexit.register(lambda: [shutil.rmtree(x, ignore_errors=True) for x in PASTAS])
    PASTAS.append(d)
    return d


def painel(config=None):
    """Painel em memória. A pasta de reuniões é temporária (os testes não mexem na pasta do projeto) e a análise
    simulada chega na hora."""
    c = dict(config if config is not None else globals()["config"]())
    c.setdefault("pasta_reunioes", pasta_temporaria())
    c.setdefault("atraso_analise", 0)
    return montar(config=c, caminho_db=":memory:", relogio=RELOGIO)


def config(**troca):
    with open(os.path.join(RAIZ, "config", "conectores.json"), encoding="utf-8") as f:
        c = json.load(f)
    c.update(troca)
    return c


def chamar(p, metodo, caminho, corpo=None, consulta=None):
    return api.tratar(p, metodo, caminho, consulta or {}, corpo)


def servidor(iteracoes=1000, p=None):
    from servidor.http_local import Servidor
    from servidor.seguranca import Guarda
    p = p or painel()
    g = Guarda(p.reg, iteracoes=iteracoes)
    s = Servidor(p, g, porta=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class Resposta:
    def __init__(self, status, cabecalhos, corpo):
        self.status, self.cabecalhos, self.corpo = status, cabecalhos, corpo

    def json(self):
        return json.loads(self.corpo.decode("utf-8"))


def http(s, metodo, caminho, corpo=None, cabecalhos=None, cookie=None):
    """Requisição crua ao servidor de teste (sem seguir redirecionamento, sem proxy)."""
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(s.origem + caminho, data=dados, method=metodo)
    if dados is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (cabecalhos or {}).items():
        req.add_header(k, v)
    if cookie:
        req.add_header("Cookie", cookie)
    abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with abridor.open(req, timeout=10) as r:
            return Resposta(r.status, r.headers, r.read())
    except urllib.error.HTTPError as e:
        return Resposta(e.code, e.headers, e.read())
