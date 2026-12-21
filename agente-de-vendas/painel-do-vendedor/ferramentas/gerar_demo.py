#!/usr/bin/env python3
"""Gera demo/painel-demo.html: um arquivo único que abre com dois cliques, sem servidor.

Leva a mesma interface do aplicativo (web/estilo.css e web/app.js), os dados fictícios e o backend da
demonstração (web/demo/backend-demo.js), tudo dentro do arquivo. A política de segurança do arquivo só deixa
rodar exatamente estes scripts e estilos (por hash) e proíbe qualquer conexão de rede.
"""
import base64
import hashlib
import json
import os
import sys

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "ferramentas"))
import montar_web  # noqa: E402


def ler(*c):
    with open(os.path.join(RAIZ, *c), encoding="utf-8") as f:
        return f.read()


def json_no_script(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def sha(texto):
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode()


def gerar():
    app = montar_web.montar()
    css = ler("web", "estilo.css")
    dados = json.loads(ler("dados", "ficticios.json"))
    desc = json.loads(ler("conectores", "descricoes.json"))
    sys.path.insert(0, RAIZ)
    from conectores.simulado_crm_planilhas import Adaptador as Crm  # base de clientes que simula o CRM (tarefa 15)
    crm = Crm().resumo_por_email(dados["registro"])  # antes de completar: marca os novos da base
    dados["registro"] = Crm().completar_registro(dados["registro"])  # os clientes novos da base entram na demonstração
    # tarefa 16: as conversas fictícias de teste (testes/conversas-de-exemplo/) também ficam na pasta da demonstração
    ja = {a["nome"] for a in dados.get("reunioes_entrada", [])}
    entrada = os.path.join(RAIZ, "testes", "conversas-de-exemplo")
    for nome in sorted(os.listdir(entrada)) if os.path.isdir(entrada) else []:
        if nome not in ja and nome.rsplit(".", 1)[-1].lower() in ("vtt", "srt", "txt", "md"):
            with open(os.path.join(entrada, nome), encoding="utf-8") as f:
                dados.setdefault("reunioes_entrada", []).append({"nome": nome, "conteudo": f.read()})
    js = ("window.DADOS_FICTICIOS=%s;\nwindow.DESCRICOES_CONEXOES=%s;\nwindow.CRM_BASE=%s;\n%s\n%s"
          % (json_no_script(dados), json_no_script(desc), json_no_script(crm), ler("web", "demo", "backend-demo.js"), app))
    if "</script" in js.lower() or "</style" in css.lower():
        raise SystemExit("Fechamento de tag dentro do conteúdo embutido")
    csp = ("default-src 'none'; script-src %s; style-src %s; img-src data:; connect-src 'none'; "
           "base-uri 'none'; form-action 'none'" % (sha(js), sha(css)))
    corpo = ler("web", "index.html")
    corpo = corpo.replace('<link rel="stylesheet" href="/web/estilo.css">', "<style>%s</style>" % css)
    corpo = corpo.replace('<script src="/web/app.js"></script>', "<script>%s</script>" % js)
    corpo = corpo.replace('<meta name="referrer" content="no-referrer">',
                          '<meta name="referrer" content="no-referrer">\n<meta http-equiv="Content-Security-Policy" content="%s">' % csp)
    corpo = corpo.replace("<title>Vendas em Dia</title>", "<title>Vendas em Dia: demonstração</title>")
    assert "<style>" in corpo and "<script>" in corpo and "Content-Security-Policy" in corpo
    os.makedirs(os.path.join(RAIZ, "demo"), exist_ok=True)
    saida = os.path.join(RAIZ, "demo", "painel-demo.html")
    # troca de uma vez só: quem abre a demonstração no meio da gravação (outro teste) pegava o arquivo pela metade
    novo = "%s.%d.novo" % (saida, os.getpid())  # um nome por processo: vários testes geram ao mesmo tempo
    with open(novo, "w", encoding="utf-8") as f:
        f.write(corpo)
    os.replace(novo, saida)
    return saida


if __name__ == "__main__":
    s = gerar()
    print(s, os.path.getsize(s), "bytes")
