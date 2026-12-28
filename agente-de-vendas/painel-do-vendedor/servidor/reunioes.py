"""Reuniões e combinados: transcrição, leitura, análise pelo assistente e combinados que viram tarefas, agenda e cobrança.

Parte do Painel (servidor/nucleo.py). A mesma lógica existe em JavaScript em web/demo/backend-demo.js.
Regras: nada grava, agenda ou envia sem o clique da vendedora; toda criação entra no Desfazer; a transcrição só entra
com a confirmação de que os participantes concordaram com a gravação, fica só no computador e "Apagar" apaga de vez.
"""
import base64
import binascii
import json
import os
import re
import shutil
from datetime import timedelta

from . import espera as esp_
from . import protegido
from . import sensivel
from . import transcricao as tr
from . import util as u
from .util import Erro

ESTADOS = {"sem": "Sem transcrição", "recebida": "Transcrição recebida", "analisando": "Analisando",
           "sugestao": "Sugestão pronta", "registrada": "Registrada"}
ORIGENS = {"arquivo": "Arquivo escolhido", "colado": "Texto colado", "pasta": "Pasta de reuniões"}
FORA_DA_AGENDA = "Fora da agenda"
CONSENTIMENTO = "Os participantes concordaram com a gravação"
PRIVACIDADE = "Para analisar, o texto da transcrição é lido pelo assistente de IA. Nomes e trechos da conversa passam por ele."
PRIVACIDADE_PROTEGIDO = ("Para analisar, o texto da transcrição é lido pelo assistente de IA. Antes, o painel tira o nome, o telefone e o "
                         "e-mail do cliente que reconhecer. Apelido, endereço e outros nomes da conversa passam por ele.")
RE_DATA = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b|\b(\d{4}-\d{2}-\d{2})\b")
# hora colada ao nome de quem fala, como em "Bia (10h05)": sai na conferência, que mostra só os nomes
RE_HORA_NOME = re.compile(r"\s*[\[(]\s*\d{1,2}\s*[h:]\s*\d{0,2}(?::\d{2})?\s*[\])]\s*$", re.I)


def texto_das_falas(falas):
    """Falas de volta em texto, uma por linha: "[00:01:10] Marta: ...". É o formato que o painel lê de novo."""
    return "".join("%s%s%s\n" % ("[%s] " % f["inicio"] if f.get("inicio") else "", f["falante"] + ": " if f.get("falante") else "",
                                  f["texto"]) for f in falas)


LIGA_NOME = {"da", "de", "do", "das", "dos", "e", "di", "du", "van", "von"}


def parece_titulo(nome):
    """ "Reunião de fim de ano" não é gente: começa com maiúscula e tem palavra minúscula que não liga nome."""
    p = nome.split()
    return len(p) > 1 and p[0][:1].isupper() and any(w[:1].islower() and w.lower() not in LIGA_NOME for w in p[1:])


def nomes_falantes(falas):
    """Nomes de quem fala, sem hora, sem repetir e sem título de cabeçalho."""
    saida = []
    for x in tr.falantes(falas):
        n = RE_HORA_NOME.sub("", x).strip() or x
        if n not in saida and not parece_titulo(n):
            saida.append(n)
    return saida
TIPOS_NOS = ("tarefa", "bloco", "reuniao")
NOME_TIPO_COMB = {"tarefa": "Tarefa", "bloco": "Tarefa e tempo na agenda", "reuniao": "Próxima reunião", "aguardando": "Aguardando o cliente"}


def dm(d):
    """7/12 (sem zero à esquerda), para a origem em uma linha."""
    return "%d/%d" % (int(d[8:10]), int(d[5:7]))



PALAVRAS_FRACAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem que se ao aos e ou mas
mais menos muito muita bem ate sobre entre como quando onde isso essa esse esta este ela ele elas eles voce voces nos gente
vai vou ver fazer faz ter tem tinha ficar fica ficou dia dias semana hoje amanha cliente nossa nosso sua seu suas seus""".split())


# cortadas em 5 letras, como em palavras_principais: pedido, cliente, retorno, ligar, mandar, enviar, falar, contato (contat),
# WhatsApp, e-mail, mensagem, compra. Igual na demonstração (PALAVRAS_DE_TODA_TAREFA)
PALAVRAS_DE_TODA_TAREFA = {"pedid", "clien", "retor", "ligar", "manda", "envia", "falar", "contat", "whats", "email", "mensa", "compr"}


def _raiz(w):
    """Revisor (23/12): cortado em 5 letras, "contas" (de pagar) virava "conta", como "contato", e caía nas palavras de toda
    tarefa. A família de contato (contato, contatar, contactar) fica "contat"; o resto, 5 letras."""
    return "contat" if w.startswith(("contat", "contac")) else w[:5]


def palavras_principais(texto):
    """Palavras que carregam o sentido (sem acento, 4 letras ou mais, fora as palavras fracas), cortadas em 5 letras
    para casar plural e tempo do verbo (pedido, pedidos; enviar, enviamos)."""
    ws = re.findall(r"[a-z0-9]+", u.sem_acento(str(texto or "")).lower())
    return {_raiz(w) for w in ws if (len(w) >= 4 or w.isdigit()) and w not in PALAVRAS_FRACAS}


def fala_prova_item(fala, item):
    """A fala prova o item se tem pelo menos uma das palavras principais dele (duas, se o item tiver cinco ou mais)."""
    p = palavras_principais(item)
    if not p:
        return False
    return len(p & palavras_principais(fala)) >= (2 if len(p) >= 5 else 1)


def melhor_fala(falas, item):
    """A fala de gente com mais palavras principais do item (a primeira, no empate), ou None. Sem a fala apontada, a regra é
    mais dura que fala_prova_item: pelo menos duas palavras em comum (ou todas, se o item tiver uma só)."""
    p, melhor = palavras_principais(item), None
    n_melhor = min(2, len(p)) - 1
    for f in falas:
        if f.get("falante") and fala_prova_item(f["texto"], item):
            n = len(p & palavras_principais(f["texto"]))
            if n > n_melhor:
                melhor, n_melhor = f["id"], n
    return melhor


RE_DATA_NOME = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def cabecalho(falas):
    """Linhas antes da primeira fala de gente (título e data da conversa)."""
    saida = []
    for f in falas:
        if f.get("falante") and not parece_titulo(RE_HORA_NOME.sub("", f["falante"]).strip() or f["falante"]):
            break
        saida.append(f)
    return saida


def data_da_conversa(falas, nome=""):
    """Tarefa 16: a data escrita no cabeçalho da conversa ou, sem ela, a do nome do arquivo (AAAA-MM-DD). Vazio se não há."""
    for f in cabecalho(falas):
        m = RE_DATA.search(f["texto"])
        if m:
            return "%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1))) if m.group(1) else m.group(4)
    m = RE_DATA_NOME.search(nome or "")
    return "%s-%s-%s" % m.groups() if m else ""


RE_HORA_CAB = re.compile(r"\b([01]?\d|2[0-3])\s*(?:h|:)\s*([0-5]\d)?\b", re.I)


def hora_da_conversa(falas):
    """Hora escrita no cabeçalho ("às 10h05", "10:05"), sem contar a data. Vazio se não há."""
    for f in cabecalho(falas):
        m = RE_HORA_CAB.search(RE_DATA.sub("", f["texto"]))
        if m:
            return "%02d:%s" % (int(m.group(1)), m.group(2) or "00")
    return ""


def titulo_da_conversa(falas):
    """"Transcrição: Visita Ateliê Margarida, 10/12/2026" vira "Visita Ateliê Margarida"."""
    for f in cabecalho(falas):
        t = re.sub(r"^\s*transcri[cç][aã]o\s*:\s*", "", f["texto"], flags=re.I)
        t = RE_DATA.sub("", t).strip(" ,.-")
        if t:
            return t[:80]
    return ""


def _nome_simples(t):
    return " %s " % " ".join(re.findall(r"[a-z0-9]+", u.sem_acento(t)))


def loja_aparece(loja, texto):
    """O nome da loja aparece no texto (sem acento). Sem a primeira palavra também vale ("Boa Mesa" de "Restaurante Boa Mesa")."""
    if not loja:
        return False
    n, t = _nome_simples(loja), _nome_simples(texto)
    resto = " " + n.strip().split(" ", 1)[-1] + " " if " " in n.strip() else ""
    return n in t or (len(resto.strip()) >= 5 and resto in t)


class PastaReunioes:
    """As conversas de reunião no computador. No uso normal (locais.py), as novas ficam em privado/reunioes-entrada, onde a
    ferramenta de reunião salva, e as já ligadas a uma reunião em privado/reunioes-processadas: as duas dentro da trava do
    agente. Com outra pasta (testes), entrada/ e processadas/ ficam dentro dela."""
    estado = "local"
    sistema = "Pasta de reuniões"

    def __init__(self, pasta, processadas=None, entrada=None, rotulo="privado/reunioes-entrada"):
        self.pasta = pasta
        self.entrada = entrada or os.path.join(pasta, "entrada")
        self.rotulo = rotulo  # como a tela diz onde salvar
        self.processadas = processadas or os.path.join(pasta, "processadas")

    def _dentro(self, base, nome):
        if not nome or nome != os.path.basename(nome) or nome.startswith("."):
            raise Erro("Arquivo não encontrado na pasta.", 404)
        c = os.path.join(base, nome)
        if os.path.islink(c) or not os.path.isfile(c) or os.path.dirname(os.path.realpath(c)) != os.path.realpath(base):
            raise Erro("Arquivo não encontrado na pasta.", 404)
        return c

    def listar(self):
        if not os.path.isdir(self.entrada):
            return []
        saida = []
        for nome in sorted(os.listdir(self.entrada)):
            c = os.path.join(self.entrada, nome)
            if nome.startswith(".") or os.path.islink(c) or not os.path.isfile(c):
                continue
            if nome.rsplit(".", 1)[-1].lower() not in tr.EXTENSOES:
                continue
            saida.append({"nome": nome, "tamanho": os.path.getsize(c)})
        return saida

    def ler(self, nome):
        c = self._dentro(self.entrada, nome)
        if os.path.getsize(c) > tr.LIMITE_BYTES:
            raise Erro("O arquivo passou de 1 MB.")
        with open(c, "rb") as f:
            return f.read()

    def arquivar(self, nome, codigo, conteudo=None, novo_nome=None):
        """Tira o arquivo da entrada: passa a morar em processadas/, ligado à reunião.

        Com conteudo, o que fica guardado é esse texto (a versão filtrada, sem frase sensível) e o original sai da entrada."""
        c = self._dentro(self.entrada, nome)
        os.makedirs(self.processadas, mode=0o700, exist_ok=True)
        destino = "%s-%s" % (codigo, os.path.basename(novo_nome or nome))
        if conteudo is None:
            shutil.move(c, os.path.join(self.processadas, destino))
            return destino
        fd = os.open(os.path.join(self.processadas, destino), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(conteudo)
        os.remove(c)
        return destino

    def devolver(self, arquivo, nome):
        """Desfazer: volta o arquivo para a entrada."""
        try:
            shutil.move(os.path.join(self.processadas, os.path.basename(arquivo)), os.path.join(self.entrada, os.path.basename(nome)))
        except OSError:
            pass

    def apagar(self, arquivo):
        """Também a cópia da versão antiga com o mesmo nome (locais.py): apagada é apagada."""
        nome = os.path.basename(arquivo or "")
        for x in os.listdir(self.processadas) if nome and os.path.isdir(self.processadas) else []:
            if x == nome or re.fullmatch(r"copia-\d+-" + re.escape(nome), x):
                try:
                    os.remove(os.path.join(self.processadas, x))
                except OSError:
                    pass

    def semear(self, arquivos):
        """Coloca as transcrições fictícias na entrada quando o registro começa do zero."""
        os.makedirs(self.entrada, mode=0o700, exist_ok=True)
        for a in arquivos:
            c = os.path.join(self.entrada, os.path.basename(a["nome"]))
            if not os.path.exists(c):
                with os.fdopen(os.open(c, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
                    f.write(a["conteudo"])


class Reunioes:
    """Métodos de reuniões e combinados do Painel."""

    # ------------------------------------------------------------ leitura do registro
    def pasta(self):
        return self.con["reunioes"]

    def transcricao_de(self, eid):
        return self.reg.achar("transcricoes", evento_id=eid)

    def analise_de(self, eid):
        a = self.reg.todos("analises", "evento_id=?", (eid,), "id DESC")
        return a[0] if a else None

    def ja_aconteceu(self, ev):
        """Passou, ou é conversa gravada registrada fora da agenda (já aconteceu, mesmo com data depois de hoje no painel)."""
        return ev["fim"] <= self.agora() or ev.get("local") == FORA_DA_AGENDA

    def _e_reuniao(self, ev):
        return ev.get("tipo", "") != "bloco" and bool(self._evento_cliente(ev))

    def origem_reuniao(self, ev):
        return "%s, %s" % (ev["titulo"], dm(ev["inicio"]))

    def estado_reuniao(self, ev):
        if ev["registrado"]:
            return "registrada"
        a = self.analise_de(ev["id"])
        if a and a["estado"] == "analisando":
            return "analisando"
        s = self.reg.achar("sugestoes", chave="pos_reuniao:evento:%d" % ev["id"])
        if s and s["estado"] == "nova":
            return "sugestao"
        if self.transcricao_de(ev["id"]):
            return "recebida"
        return "sem"

    def _comb(self, c):
        """Um combinado para a tela. Cumprido vem da tarefa ligada, quando há."""
        hoje = self.hoje()
        cumprido = bool(c["cumprido"])
        if c["atividade_id"]:
            at = self.reg.um("atividades", c["atividade_id"])
            cumprido = bool(at and at["feito"])
        ev = self.reg.um("eventos", c["evento_id"]) if c["evento_id"] else None
        ag = self.reg.um("eventos", c["agenda_id"]) if c["agenda_id"] else None
        if c["tipo"] == "reuniao" and ag and ag["fim"] <= self.agora():
            cumprido = True  # a reunião combinada já aconteceu
        return {"id": c["id"], "quem": c["quem"], "tipo": c["tipo"], "tipo_rotulo": NOME_TIPO_COMB.get(c["tipo"], ""),
                "texto": c["texto"], "data": c["data"], "data_rotulo": dm(c["data"]) if c["data"] else "",
                "cumprido": cumprido, "atrasado": bool(not cumprido and c["data"] and c["data"] < hoje),
                "origem": self.origem_reuniao(ev) if ev else "", "evento_id": c["evento_id"],
                "agenda": ({"id": ag["id"], "data_rotulo": dm(ag["inicio"]), "inicio": ag["inicio"][11:16],
                            "convite": ag["convite"]} if ag else None)}

    def combinados_do_cliente(self, cid):
        lista = [self._comb(c) for c in self.reg.todos("combinados", "contato_id=?", (cid,), "data, id")]
        grupos = {}
        for lado in ("Nós", "Cliente"):
            do_lado = [c for c in lista if c["quem"] == lado]
            grupos["nos" if lado == "Nós" else "cliente"] = {
                "abertos": [c for c in do_lado if not c["cumprido"]], "cumpridos": [c for c in do_lado if c["cumprido"]]}
        return grupos

    def ultimo_combinado(self, cid):
        """Tarefa 12: o último combinado ainda aberto do cliente (o mais recente), com quem deve e o prazo."""
        abertos = [x for x in (self._comb(c) for c in self.reg.todos("combinados", "contato_id=?", (cid,), "id")) if not x["cumprido"]]
        if not abertos:
            return None
        k = abertos[-1]
        quem = "Você deve" if k["quem"] == "Nós" else "Cliente deve"
        prazo = (", até " + k["data_rotulo"] + (", atrasado" if k["atrasado"] else "")) if k["data"] else ", sem prazo"
        return {"id": k["id"], "texto": k["texto"], "quem": k["quem"], "prazo": k["data"], "atrasado": k["atrasado"],
                "quando_rotulo": quem + prazo}

    def combinados_vencendo(self, cid):
        """Usuária de teste (14/12 e 15/12): a ficha dizia só "último combinado até 8/12" com dois atrasados desde 4/12. Os
        abertos que já passaram do prazo ou vencem hoje, os nossos antes dos do cliente, do mais antigo para o mais novo. A reunião combinada para hoje fica
        de fora: está na agenda. Igual na demonstração (combinadosVencendo)."""
        hoje = self.hoje()
        l = [x for x in (self._comb(c) for c in self.reg.todos("combinados", "contato_id=?", (cid,), "data, id"))
             if x["atrasado"] or (not x["cumprido"] and x["data"] == hoje and x["tipo"] != "reuniao")]
        l.sort(key=lambda x: x["quem"] == "Cliente")
        return [{"id": x["id"], "texto": x["texto"], "quem": x["quem"], "data": x["data"], "atrasado": x["atrasado"],
                 "quando_rotulo": ("Você deve" if x["quem"] == "Nós" else "Cliente deve")
                                  + (", era até " + x["data_rotulo"] if x["atrasado"] else ", até hoje")} for x in l]

    def situacao_prazo(self, a):
        """O prazo do problema aberto ou da nota baixa, dito igual em Tarefas e na ficha (usuária de teste, 16/12: "na ficha
        de quem reclamou o prazo some"). No dia do prazo já é urgente. Igual na demonstração (situacaoPrazo)."""
        prazo, hoje = esp_.prazo_problema(a["quando"]), self.hoje()
        dia, verbo = "hoje" if prazo == hoje else u.ddmm(prazo), "Ligar" if a["resultado"] == "detrator" else "Resolver"
        passou = prazo < hoje
        return {"prazo": dia, "prazo_rotulo": "Passou do prazo, era até " + dia if passou else verbo + " até " + dia,
                "passou": passou, "urgente": prazo <= hoje}

    def problema_aberto(self, cid):
        """Tarefa 12: o problema aberto mais recente do cliente (atividade com resultado "problema" ainda não resolvida)."""
        for a in reversed(self.atividades_de(cid)):
            if a["resultado"] == "problema" and not a["feito"]:
                desde = a["quando"][:10]
                return dict(self.situacao_prazo(a), id=a["id"], texto=a["corpo"] or a["titulo"], desde=desde, quando_rotulo="desde " + u.ddmm(desde))
        return None

    def nota_baixa_aberta(self, cid):
        """Usuária de teste (13/12, cenário do detrator): a ficha diz em "Por que falar hoje" que a nota baixa espera a
        ligação, com o motivo e o prazo. Quem pediu para não ser chamado não tem. Igual na demonstração (notaBaixaAberta)."""
        if self.nao_chamar(self.reg.um("contatos", cid)):
            return None
        for a in reversed(self.atividades_de(cid)):
            if a["resultado"] == "detrator" and not a["feito"]:
                return dict(self.situacao_prazo(a), **{"id": a["id"], "nota": a["titulo"].lower(), "texto": "Ligar sobre a %s que deu em %s" % (a["titulo"].lower(), u.ddmm(a["quando"][:10])),
                        "motivo": a["corpo"]})
        return None

    def proxima_reuniao(self, cid):
        agora = self.agora()
        for e in self.reg.todos("eventos", "fim>? AND tipo<>'bloco'", (agora,), "inicio, id"):
            if cid in self.reg.associados("evento", e["id"], "contato"):
                return {"id": e["id"], "titulo": e["titulo"], "data_rotulo": u.rotulo_dia(e["inicio"]), "inicio": e["inicio"][11:16],
                        "convite": e["convite"]}
        return None

    def proximo_combinado(self, nid):
        for c in self.reg.todos("combinados", "negocio_id=?", (nid,), "data, id"):
            x = self._comb(c)
            if not x["cumprido"]:
                return ("Aguardando: " if x["quem"] == "Cliente" else "") + x["texto"] + (", até " + x["data_rotulo"] if x["data"] else "")
        return ""

    def tarefa_igual(self, cid, titulo, data):
        """A tarefa aberta do cliente com o mesmo texto e a mesma data: a próxima tarefa da reunião costuma repetir um
        combinado, e a vendedora via o mesmo item duas vezes (Cantina, 14/12). Igual na demonstração (tarefaIgual)."""
        alvo = u.sem_acento(titulo).strip(" .")
        for a in self.atividades_de(cid) if cid else []:
            if a["tipo"] == "tarefa" and not a["feito"] and a["vence"] == data and u.sem_acento(a["titulo"]).strip(" .") == alvo:
                return a
        return None

    def tarefas_de_combinado(self):
        return {c["atividade_id"]: c for c in self.reg.todos("combinados", "atividade_id IS NOT NULL")}

    # ------------------------------------------------------------ respostas do assistente
    def receber_analises(self):
        """Guarda as análises que chegaram para pedidos em aberto. Fora do Desfazer (é o assistente, não a vendedora)."""
        if self.reg._grupo is not None:
            return
        abertos = {a["codigo"]: a for a in self.reg.todos("analises", "estado='analisando'")}
        if not abertos:
            return
        respostas = self.sug.respostas()
        if hasattr(self, "lidos"):
            self.lidos["sugestoes"] = self.agora()
        for s in respostas:
            a = abertos.get(s.get("pedido"))
            if not a:
                continue
            com_nomes = protegido.revelar(s["conteudo"], json.loads(a["marcas"])) if a["marcas"] else s["conteudo"]
            conteudo, _ = sensivel.limpar_conteudo(com_nomes)  # segunda conferência: o que volta da IA
            with self.reg.sem_diario():
                chave = "pos_reuniao:evento:%d" % a["evento_id"]
                campos = {"origem": s.get("origem", "Assistente"), "fontes": json.dumps(s.get("fontes", []), ensure_ascii=False),
                          "criado_em": s.get("criado_em", ""), "conteudo": json.dumps(conteudo, ensure_ascii=False), "estado": "nova"}
                atual = self.reg.achar("sugestoes", chave=chave)
                if atual:
                    self.reg.atualizar("sugestoes", atual["id"], campos)
                else:
                    self.reg.inserir("sugestoes", dict(campos, chave=chave, tipo="pos_reuniao", alvo_tipo="evento",
                                                       alvo_id=a["evento_id"], gravados="[]"))
                self.reg.atualizar("analises", a["id"], {"estado": "pronta", "marcas": ""})
            self._tirar_pedido(a["codigo"])  # respondido: o pedido, a cópia da conversa e a resposta não ficam no disco

    def _tirar_pedido(self, codigo):
        try:
            self.sug.cancelar_pedido(codigo)
        except (OSError, ValueError):
            pass

    def limpar_pedidos_soltos(self):
        """Ao abrir: pedidos já respondidos por uma versão antiga do painel ficavam no disco, com o nome do cliente."""
        abertos = {a["codigo"] for a in self.reg.todos("analises", "estado='analisando'")}
        for codigo in self.sug.pedidos_guardados():
            if codigo not in abertos:
                self._tirar_pedido(codigo)

    # ------------------------------------------------------------ lista e reunião
    def _linha_reuniao(self, ev):
        cid = self._evento_cliente(ev)
        est = self.estado_reuniao(ev)
        abertos = sum(1 for c in self.reg.todos("combinados", "contato_id=?", (cid,)) if not self._comb(c)["cumprido"]) if cid else 0
        return {"id": ev["id"], "titulo": ev["titulo"], "data": ev["inicio"][:10], "data_rotulo": u.rotulo_dia(ev["inicio"]),
                "inicio": ev["inicio"][11:16], "fim": ev["fim"][11:16], "cliente": self.resumo_cliente(cid),
                "passado": self.ja_aconteceu(ev), "estado": est, "estado_rotulo": ESTADOS[est], "abertos": abertos}

    def reunioes(self):
        self.receber_analises()
        agora, hoje = self.agora(), self.hoje()
        evs = [e for e in self.reg.todos("eventos", ordem="inicio, id") if self._e_reuniao(e)]
        passadas = [self._linha_reuniao(e) for e in evs if self.ja_aconteceu(e) and u.dias_entre(e["inicio"], hoje) <= 7]
        proximas = [self._linha_reuniao(e) for e in evs if not self.ja_aconteceu(e) and u.dias_entre(hoje, e["inicio"]) <= 14]
        passadas.reverse()
        return {"passadas": passadas, "proximas": proximas, "pasta_novos": len(self.pasta().listar())}

    def _resumo_transcricao(self, t):
        falas = json.loads(t["falas"])
        d = tr.duracao(falas)
        return {"id": t["id"], "nome": t["nome"], "formato": t["formato"], "origem": t["origem"], "origem_rotulo": ORIGENS.get(t["origem"], ""),
                "recebida_rotulo": u.rotulo_quando(t["recebida_em"], self.hoje()), "falas": len(falas), "palavras": t["palavras"], "descartados": sensivel.contar_marcas(falas),
                "duracao_rotulo": ("%d min" % max(1, int(d / 60 + 0.5))) if d else "", "falantes": tr.falantes(falas),
                "consentimento": t["consentimento"]}

    def reuniao(self, eid):
        self.receber_analises()
        ev = self.reg.um("eventos", eid)
        if not ev or not self._e_reuniao(ev):
            raise Erro("Reunião não encontrada.", 404)
        cid = self._evento_cliente(ev)
        nid = self.reg.primeiro("evento", eid, "negocio")
        n = self.reg.um("negocios", nid) if nid else None
        t = self.transcricao_de(eid)
        a = self.analise_de(eid)
        est = self.estado_reuniao(ev)
        decididos = [self._comb(c) for c in self.reg.todos("combinados", "evento_id=?", (eid,), "quem DESC, data, id")]
        return {"evento": {"id": ev["id"], "titulo": ev["titulo"], "data_rotulo": u.rotulo_dia(ev["inicio"]), "inicio": ev["inicio"][11:16],
                           "fim": ev["fim"][11:16], "local": ev["local"], "passado": self.ja_aconteceu(ev), "convite": ev["convite"]},
                "cliente": self.resumo_cliente(cid), "negocio": {"id": n["id"], "titulo": n["titulo"], "etapa": n["etapa"]} if n else None,
                "estado": est, "estado_rotulo": ESTADOS[est], "transcricao": self._resumo_transcricao(t) if t else None,
                "analise": {"hora": a["pedido_em"][11:16], "estado": a["estado"]} if a else None,
                "privacidade": self._privacidade(), "assistente": getattr(self.sug, "estado", ""),
                "decididos": decididos, "abertos": self.combinados_do_cliente(cid) if cid else None}

    # ------------------------------------------------------------ trazer a transcrição
    def pasta_arquivos(self):
        hoje = self.hoje()
        arqs = self.pasta().listar()
        pasta = self.pasta()
        return {"pasta": getattr(pasta, "rotulo", "privado/reunioes-entrada"), "caminho": os.path.abspath(pasta.entrada), "arquivos": [{"nome": a["nome"], "formato": a["nome"].rsplit(".", 1)[-1].lower(),
                                                           "tamanho_rotulo": "%d KB" % max(1, int(a["tamanho"] / 1024 + 0.5))} for a in arqs],
                "hoje": hoje}

    # ------------------------------------------------------------ tarefa 16: conversa da pasta, conferida e fora da agenda
    def _ler_conversa(self, corpo):
        origem = corpo.get("origem") or "pasta"
        nome = u.limpo(corpo.get("nome") or "", 120, False, "nome do arquivo")
        if origem == "pasta":
            _, falas = tr.converter_arquivo(nome, self.pasta().ler(nome))
        elif origem == "arquivo":
            try:
                dados = base64.b64decode(str(corpo.get("conteudo") or ""), validate=True)
            except (binascii.Error, ValueError):
                raise Erro("Não deu para ler o arquivo.")
            _, falas = tr.converter_arquivo(nome or "arquivo.txt", dados)
        else:
            raise Erro("Escolha de onde vem a transcrição.")
        falas, _ = sensivel.limpar_falas(falas)
        return nome, falas

    def _conversa_do_cliente(self, cid, falas, nome):
        """A pessoa do cliente fala na conversa, ou o nome da loja aparece no texto ou no nome do arquivo."""
        c = self.contato(cid)
        pessoa = u.sem_acento(c["nome"]).split()
        fal = [u.sem_acento(x).split() for x in nomes_falantes(falas)]
        if pessoa and any(x and x[0] == pessoa[0] for x in fal):
            return True
        e = self.empresa_de(cid)
        texto = nome.replace("-", " ").replace("_", " ") + " " + " ".join(f["texto"] for f in falas)
        return bool(e) and loja_aparece(e["nome"], texto)

    def cliente_da_conversa(self, falas, nome):
        """Cliente sugerido: quem fala com o nome completo da pessoa, ou a loja no nome do arquivo ou no texto."""
        fal = {_nome_simples(x).strip() for x in nomes_falantes(falas)}
        texto = nome.replace("-", " ").replace("_", " ") + " " + " ".join(f["texto"] for f in cabecalho(falas))
        melhor, nota = None, 0
        for c in self.reg.todos("contatos", ordem="id"):
            e = self.empresa_de(c["id"])
            n = (3 if _nome_simples(c["nome"]).strip() in fal else 0) + (2 if e and loja_aparece(e["nome"], texto) else 0)
            if n > nota:
                melhor, nota = c["id"], n
        return self.resumo_cliente(melhor) if melhor else None

    def conferir_conversa(self, corpo):
        """Antes de ligar a conversa: a data e o cliente batem? Com evento_id, confere com a reunião; com cliente_id, com o cliente."""
        nome, falas = self._ler_conversa(corpo)
        data = data_da_conversa(falas, nome)
        ev, cid = None, int(corpo["cliente_id"]) if corpo.get("cliente_id") else None
        if corpo.get("evento_id"):
            ev = self.reg.um("eventos", int(corpo["evento_id"]))
            if not ev or not self._e_reuniao(ev):
                raise Erro("Reunião não encontrada.", 404)
            cid = self._evento_cliente(ev)
        motivos = []
        if ev and data and data != ev["inicio"][:10]:
            motivos.append("A conversa é de %s e a reunião é de %s." % (u.ddmmaaaa(data), u.ddmmaaaa(ev["inicio"][:10])))
        if cid and not self._conversa_do_cliente(cid, falas, nome):
            r = self.resumo_cliente(cid)
            motivos.append("%s não fala na conversa e o nome %s não aparece." % (r["pessoa"], r["nome"]) if r["nome"] != r["pessoa"]
                           else "%s não fala na conversa." % r["pessoa"])
        return {"nome": nome, "data": data, "data_rotulo": u.ddmmaaaa(data) if data else "", "falantes": nomes_falantes(falas),
                "sugerido": self.cliente_da_conversa(falas, nome), "motivos": motivos, "bate": not motivos, "privacidade": self._privacidade()}

    def _privacidade(self):
        """O que a tela diz antes de analisar. Um lugar só, para nunca prometer o que o modo não faz."""
        return PRIVACIDADE if self.cfg.get("modo_dados") == "simples" else PRIVACIDADE_PROTEGIDO

    def registrar_conversa(self, corpo):
        """Reunião fora da agenda: cria o evento passado com a data da conversa, ligado ao cliente escolhido, e guarda a
        transcrição (mesmas regras de consentimento e de dado sensível). Entra no Desfazer inteiro."""
        if corpo.get("consentimento") is not True:
            raise Erro("Confirme que os participantes concordaram com a gravação. Sem isso, a transcrição não é guardada.")
        if not corpo.get("cliente_id"):
            raise Erro("Escolha o cliente da conversa.")
        cid = self.contato(int(corpo["cliente_id"]))["id"]
        nome, falas = self._ler_conversa(corpo)
        # 10/12 16h30 (vendedora): a reunião fica com a data e a hora da conversa, mesmo depois de hoje no painel;
        # sem data na conversa, hoje; sem hora, 9h
        data = data_da_conversa(falas, nome) or self.hoje()
        hora = hora_da_conversa(falas) or ("09:00" if data != self.hoje() else "")
        dur = max(30, int(tr.duracao(falas) / 60 + 0.5))
        if hora:
            ini = u.parse_iso(data + "T" + hora)
            fim = ini + timedelta(minutes=dur)
        else:
            fim = u.parse_iso(self.agora())
            ini = fim - timedelta(minutes=dur)
        titulo = titulo_da_conversa(falas) or "Conversa com " + self.nome_cliente(self.contato(cid))
        with self.reg.grupo("Conversa registrada fora da agenda"):
            eid = self.reg.inserir("eventos", {"titulo": titulo, "inicio": u.agora_iso(ini), "fim": u.agora_iso(fim),
                                               "local": FORA_DA_AGENDA, "registrado": 0, "tipo": "", "convite": ""})
            self.reg.associar("evento", eid, "contato", cid)
            for nid in self.reg.associados("contato", cid, "negocio"):
                n = self.reg.um("negocios", nid)
                if n and n["etapa"] != "Encerrado":
                    self.reg.associar("evento", eid, "negocio", nid)
                    break
            self.adicionar_transcricao(eid, dict(corpo, origem=corpo.get("origem") or "pasta"))
        return {"ok": True, "mensagem": "Conversa registrada", "desfazer": True, "id": eid}

    def adicionar_transcricao(self, eid, corpo):
        ev = self.reg.um("eventos", eid)
        if not ev or not self._e_reuniao(ev):
            raise Erro("Reunião não encontrada.", 404)
        if not self.ja_aconteceu(ev):
            raise Erro("A reunião ainda não aconteceu.")
        if corpo.get("consentimento") is not True:
            raise Erro("Confirme que os participantes concordaram com a gravação. Sem isso, a transcrição não é guardada.")
        if self.transcricao_de(eid):
            raise Erro("Esta reunião já tem transcrição. Apague a atual para trocar.")
        origem = corpo.get("origem")
        nome = u.limpo(corpo.get("nome") or "", 120, False, "nome do arquivo")
        if origem == "colado":
            texto = str(corpo.get("texto") or "")
            if len(texto) > tr.LIMITE_BYTES:
                raise Erro("O texto passou do tamanho que o painel guarda.")
            formato, falas = "txt", tr.converter_texto_bruto(texto, "txt")
            nome = "Texto colado"
        elif origem == "arquivo":
            try:
                dados = base64.b64decode(str(corpo.get("conteudo") or ""), validate=True)
            except (binascii.Error, ValueError):
                raise Erro("Não deu para ler o arquivo.")
            formato, falas = tr.converter_arquivo(nome or "arquivo.txt", dados)
        elif origem == "pasta":
            formato, falas = tr.converter_arquivo(nome, self.pasta().ler(nome))
        else:
            raise Erro("Escolha de onde vem a transcrição.")
        falas, descartadas = sensivel.limpar_falas(falas)  # a frase sensível não é guardada
        cid = self._evento_cliente(ev)
        quando = self.agora()
        with self.reg.grupo("Transcrição adicionada"):
            tid = self.reg.inserir("transcricoes", {
                "evento_id": eid, "contato_id": cid, "nome": nome, "formato": formato, "origem": origem, "recebida_em": quando,
                "consentimento": "%s. Confirmado por %s em %s às %s." % (CONSENTIMENTO, self.vendedor, u.ddmm(quando), quando[11:16]),
                "falas": json.dumps(falas, ensure_ascii=False), "palavras": sum(len(f["texto"].split()) for f in falas), "arquivo": ""})
            if origem == "pasta":
                # com frase sensível, o arquivo guardado (e o que o Desfazer devolve) é só a versão filtrada, em texto
                novo = (nome.rsplit(".", 1)[0] + ".txt") if descartadas else nome
                arquivo = self.pasta().arquivar(nome, "T%d" % tid, texto_das_falas(falas) if descartadas else None, novo)
                self.reg.atualizar("transcricoes", tid, {"arquivo": arquivo})
                self.reg.compensar("reunioes", "devolver", {"arquivo": arquivo, "nome": novo})
        return {"ok": True, "mensagem": "Transcrição guardada", "desfazer": True}

    def apagar_transcricao(self, eid):
        t = self.transcricao_de(eid)
        if not t:
            raise Erro("Esta reunião não tem transcrição.", 404)
        with self.reg.trava:
            for a in self.reg.todos("analises", "evento_id=?", (eid,)):
                self._tirar_pedido(a["codigo"])
            s = self.reg.achar("sugestoes", chave="pos_reuniao:evento:%d" % eid)
            if s and s["estado"] == "nova" and json.loads(s["gravados"]) == []:
                self.reg.apagar_de_vez("sugestoes", s["id"])
            self.pasta().apagar(t["arquivo"])
            # o grupo do Desfazer que trouxe a transcrição sai inteiro (não há mais o que voltar)
            for g in self.reg.db.execute("SELECT DISTINCT grupo FROM diario WHERE tabela='transcricoes' AND chave=?", (t["id"],)).fetchall():
                self.reg.db.execute("DELETE FROM diario WHERE grupo=?", (g[0],))
            self.reg.apagar_de_vez("transcricoes", t["id"])
            self.reg.db.execute("UPDATE analises SET estado='apagada', marcas='' WHERE evento_id=? AND estado='analisando'", (eid,))
            self.reg.db.commit()
        return {"ok": True, "mensagem": "Transcrição apagada", "desfazer": False}

    # ------------------------------------------------------------ leitura
    def _lado(self, falante):
        if not falante:
            return ""
        return "nos" if u.sem_acento(falante).split()[0] == u.sem_acento(self.vendedor).split()[0] else "cliente"

    def itens_com_trecho(self, conteudo, falas):
        """Itens da sugestão com as falas de origem: combinados, pedidos do cliente, objeções e datas."""
        itens = []

        def junta(tipo, rotulo, texto, trecho, chave):
            ids = tr.resolver_trecho(falas, trecho) if falas else []
            itens.append({"id": "i%d" % (len(itens) + 1), "tipo": tipo, "rotulo": rotulo, "texto": texto, "falas": ids, "chave": chave})

        for i, c in enumerate(conteudo.get("combinados") or []):
            if isinstance(c, dict):
                junta("combinado", "Combinado, " + ("Cliente" if c.get("quem") == "Cliente" else "Nós"), str(c.get("texto", "")),
                      c.get("trecho"), "combinados:%d" % i)
        for i, x in enumerate(conteudo.get("quer_itens") or []):
            if isinstance(x, dict):
                junta("pedido", "Pedido do cliente", str(x.get("texto", "")), x.get("trecho"), "quer:%d" % i)
        for i, x in enumerate(conteudo.get("objecoes_itens") or []):
            if isinstance(x, dict):
                junta("objecao", "Objeção", str(x.get("texto", "")), x.get("trecho"), "objecoes:%d" % i)
        tarefa = conteudo.get("tarefa") or {}
        if isinstance(tarefa, dict) and tarefa.get("trecho"):
            junta("data", "Próxima tarefa, até " + (dm(tarefa["data"]) if tarefa.get("data") else "sem data"), str(tarefa.get("titulo", "")),
                  tarefa.get("trecho"), "tarefa:0")
        return itens

    def conferencia(self, ev, cid, s, falas):
        """Confere se a análise é desta conversa: data, falantes e trechos. Se não bater, "Confirmar tudo" fica desligado."""
        if not s or not falas:
            return None
        c = s["conteudo"]
        dia = ev["inicio"][:10]
        motivos = []
        data_conversa = ""
        for f in falas:  # só o cabeçalho: linhas sem falante ou com título, antes da primeira fala de gente
            if f.get("falante") and not parece_titulo(RE_HORA_NOME.sub("", f["falante"]).strip() or f["falante"]):
                break
            m = RE_DATA.search(f["texto"])
            if m:
                d = "%s-%02d-%02d" % (m.group(3), int(m.group(2)), int(m.group(1))) if m.group(1) else m.group(4)
                data_conversa = d[8:10] + "/" + d[5:7] + "/" + d[0:4]
                if d != dia:
                    motivos.append("A conversa colada é de %s e a reunião é de %s." % (data_conversa, dia[8:10] + "/" + dia[5:7] + "/" + dia[0:4]))
                break
        falantes = nomes_falantes(falas)
        c_obj = self.reg.um("contatos", cid) if cid else None
        pessoa = c_obj["nome"].split()[0] if c_obj and c_obj["nome"].split() else ""
        if pessoa and falantes and not any(u.sem_acento(x).split()[0] == u.sem_acento(pessoa) for x in falantes if x.split()):
            motivos.append("%s, cliente desta reunião, não fala na conversa colada." % pessoa)
        itens = self.itens_com_trecho(c, falas)
        por_id = {f["id"]: f for f in falas}
        # prova só vale se a fala tem as palavras principais do item; fala apontada sem relação não conta
        # usuária de teste (28/12): a conversa colada sem os horários não achava nada, porque a análise apontava o trecho pelo
        # horário. Sem horário nenhum na conversa, o item que não achou a fala apontada procura a fala que o prova no texto todo
        sem_hora = not any(f.get("inicio") for f in falas)
        for i in itens:
            i["prova"] = next((x for x in i["falas"] if x in por_id and fala_prova_item(por_id[x]["texto"], i["texto"])), None)
            if not i["prova"] and not i["falas"] and sem_hora:
                i["prova"] = melhor_fala(falas, i["texto"])
        achados = [i for i in itens if i["prova"]]
        if itens and not achados:
            motivos.append("Nenhum item da análise aparece na conversa colada.")
        trechos = [{"rotulo": i["rotulo"], "texto": i["texto"], "fala": i["prova"], "falante": por_id[i["prova"]]["falante"],
                    "trecho": por_id[i["prova"]]["texto"][:160]} for i in achados[:3]]
        nao_achei = [{"rotulo": i["rotulo"], "texto": i["texto"]} for i in itens if not i["prova"]]
        return {"exemplo": "simulado" in str(s.get("origem", "")).lower(), "bate": not motivos, "motivos": motivos,
                "data_reuniao": u.rotulo_dia(ev["inicio"]), "data_conversa": data_conversa, "falantes": falantes,
                "itens": len(itens), "achados": len(achados), "trechos": trechos, "nao_achei": nao_achei}

    def leitura(self, eid):
        self.receber_analises()
        ev = self.reg.um("eventos", eid)
        if not ev or not self._e_reuniao(ev):
            raise Erro("Reunião não encontrada.", 404)
        t = self.transcricao_de(eid)
        if not t:
            raise Erro("Esta reunião ainda não tem transcrição.", 404)
        falas = json.loads(t["falas"])
        cores, lista = {}, []
        for f in falas:
            if f["falante"] and f["falante"] not in cores:
                lado = self._lado(f["falante"])
                cores[f["falante"]] = 0 if lado == "nos" else min(2, 1 + sum(1 for k in cores if self._lado(k) == "cliente"))
                lista.append({"nome": f["falante"], "cor": cores[f["falante"]], "lado": lado})
        s = self.sugestao("pos_reuniao", "evento", eid)
        itens = self.itens_com_trecho(s["conteudo"], falas) if s and s["estado"] != "descartada" else []
        return {"evento": {"id": ev["id"], "titulo": ev["titulo"], "data_rotulo": u.rotulo_dia(ev["inicio"]), "inicio": ev["inicio"][11:16]},
                "cliente": self.resumo_cliente(self._evento_cliente(ev)), "transcricao": self._resumo_transcricao(t),
                "falas": [dict(f, cor=cores.get(f["falante"], -1), lado=self._lado(f["falante"])) for f in falas],
                "falantes": lista, "itens": itens, "estado": self.estado_reuniao(ev)}

    # ------------------------------------------------------------ análise
    def _esconde_nomes(self):
        """Modo protegido (padrão): vale quando o pedido sai de verdade para o assistente. O simulado não sai daqui e acha a
        análise de exemplo pelo nome do arquivo."""
        return self.cfg.get("modo_dados", "protegido") != "simples" and getattr(self.sug, "estado", "") != "simulado"

    def analisar(self, eid):
        ev = self.reg.um("eventos", eid)
        if not ev or not self._e_reuniao(ev):
            raise Erro("Reunião não encontrada.", 404)
        t = self.transcricao_de(eid)
        if not t:
            raise Erro("Adicione a transcrição antes de analisar.")
        if self.estado_reuniao(ev) == "analisando":
            return {"ok": True, "mensagem": "Já está analisando", "desfazer": False}
        quando = self.agora()
        codigo = "R%d-%s" % (eid, quando.replace("-", "").replace(":", ""))
        n = len(self.reg.todos("analises", "codigo LIKE ?", (codigo + "%",)))
        if n:
            codigo += "-%d" % (n + 1)
        cid = self._evento_cliente(ev)
        c = self.reg.um("contatos", cid)
        nid = self.reg.primeiro("evento", eid, "negocio")
        neg = self.reg.um("negocios", nid) if nid else None
        falas, _ = sensivel.limpar_falas(json.loads(t["falas"]))  # de novo antes da IA (vale para o que foi guardado antes do filtro); o título também passa
        protecao = protegido.Protecao(self.nome_cliente(c), c["nome"]) if self._esconde_nomes() else None
        esconder = protecao.ocultar if protecao else (lambda x: x)
        pedido = {
            "formato": "vendas-em-dia/pedido-analise@1", "tipo": "analise_reuniao", "codigo": codigo, "pedido_em": quando,
            "reuniao": {"evento_id": eid, "google_event_id": "" if self._esconde_nomes() else ev["google_event_id"], "titulo": esconder(sensivel.limpar_texto(ev["titulo"])[0]),
                        "inicio": ev["inicio"], "fim": ev["fim"],
                        "cliente": {"codigo": "C%04d" % cid, "nome": esconder(self.nome_cliente(c)), "pessoa": esconder(c["nome"])},
                        "negocio": ({"titulo": esconder(neg["titulo"]), "etapa": neg["etapa"], "etapas": self.funis[neg["funil"]]} if neg else None)},
            "empresa": self.empresa, "vendedor": self.vendedor, "hoje": self.hoje(),
            "transcricao": {"caminho": "reunioes/analise/%s.txt" % codigo, "arquivo": "conversa." + t["formato"] if self._esconde_nomes() else sensivel.limpar_texto(t["nome"])[0],
                            "formato": t["formato"], "falas": len(falas), "consentimento": t["consentimento"]},
            "responder_em": "sugestoes/entrada/%s.json" % codigo}
        texto = "\n".join("%s%s%s%s" % (f["id"], " [%s]" % f["inicio"] if f["inicio"] else "", " " + esconder(f["falante"]) + ":" if f["falante"] else "",
                                        " " + esconder(f["texto"])) for f in falas) + "\n"
        with self.reg.grupo("Análise pedida"):
            self.reg.inserir("analises", {"evento_id": eid, "codigo": codigo, "pedido_em": quando, "estado": "analisando",
                                          "marcas": json.dumps(protecao.volta, ensure_ascii=False) if protecao else ""})
            self.sug.pedir_analise(pedido, texto)
            self.reg.compensar("sugestoes", "cancelar_pedido", {"codigo": codigo})
        return {"ok": True, "mensagem": "Análise pedida", "desfazer": True, "codigo": codigo}

    # ------------------------------------------------------------ combinados na sugestão
    def primeiro_livre(self, ate, dur):
        """Primeiro horário livre (de 30 em 30 min, dentro da jornada, fora do almoço e dos eventos) antes do fim do prazo."""
        agora = self.agora()
        J = self.jornada
        ini_j, fim_j = u.minutos(J["inicio"]), u.minutos(J["fim"])
        alm = (u.minutos(J["almoco"]["inicio"]), u.minutos(J["almoco"]["fim"])) if J.get("almoco") else None
        d = self.hoje()
        ate = ate if ate and ate >= d else u.mais_dias(d, 1)
        while d <= ate:
            if u.rotulo_dia(d)[:3] not in ("Sáb", "Dom"):
                ocup = [(u.minutos(e["inicio"][11:16]), u.minutos(e["fim"][11:16])) for e in self.eventos_do_dia(d)]
                if alm:
                    ocup.append(alm)
                t = ini_j
                if d == agora[:10]:
                    t = max(t, ((u.minutos(agora[11:16]) + 15 + 29) // 30) * 30)
                while t + dur <= fim_j:
                    if all(t + dur <= a or t >= b for a, b in ocup):
                        return {"data": d, "inicio": u.hh(t), "fim": u.hh(t + dur)}
                    t += 30
            d = u.mais_dias(d, 1)
        return {"data": ate, "inicio": J["inicio"], "fim": u.hh(ini_j + dur)}

    def preparar_combinados(self, conteudo, falas):
        """Normaliza os combinados da sugestão e propõe o horário dos que vão para a agenda (sem gravar nada)."""
        saida = []
        for c in conteudo.get("combinados") or []:
            if not isinstance(c, dict):
                continue
            quem = "Cliente" if c.get("quem") == "Cliente" else "Nós"
            tipo = c.get("tipo") if quem == "Nós" and c.get("tipo") in TIPOS_NOS else ("aguardando" if quem == "Cliente" else "tarefa")
            x = {"quem": quem, "tipo": tipo, "texto": str(c.get("texto", "")), "data": str(c.get("data", "") or ""),
                 "falas": tr.resolver_trecho(falas, c.get("trecho")) if falas else []}
            if not x["data"] and c.get("pergunta"):  # combinado vago: a pergunta para a vendedora escolher a data
                x["pergunta"] = str(c["pergunta"])[:200]
            dur = int(c.get("duracao") or (30 if tipo == "reuniao" else 45))
            if tipo == "reuniao" and c.get("hora") and x["data"]:
                h = str(c["hora"])
                x["agenda"] = {"data": x["data"], "inicio": h, "fim": u.hh(u.minutos(h) + dur)}
            elif tipo in ("bloco", "reuniao"):
                x["agenda"] = self.primeiro_livre(x["data"], dur)
            saida.append(x)
        return saida

    def criar_combinados(self, ev, cid, nid, lista, origem_ia):
        """Dentro do grupo do Confirmar: cria tarefas, eventos e cobranças. Devolve o que foi criado."""
        criado = {"tarefas": 0, "eventos": 0, "cobrancas": []}
        origem = self.origem_reuniao(ev)
        c = self.reg.um("contatos", cid) if cid else None
        for i, k in enumerate(lista[:12]):
            if not isinstance(k, dict):
                raise Erro("Combinados inválidos.")
            texto = u.limpo(k.get("texto"), 200, True, "combinado")
            # tarefa 19, etapa 6: o combinado vira tarefa e evento; com parte pessoal (escrita por ela ao editar), recusado
            if sensivel.limpar_texto(texto)[1]:
                # revisor (23/12): a recusa não repete a parte pessoal; diz o número do combinado
                raise Erro("Tire a parte pessoal do combinado %d: o painel não guarda dado sensível." % (i + 1))
            quem = "Cliente" if k.get("quem") == "Cliente" else "Nós"
            tipo = k.get("tipo") if quem == "Nós" and k.get("tipo") in TIPOS_NOS else ("aguardando" if quem == "Cliente" else "tarefa")
            # combinado sem data não ganha data inventada (gabarito da Boa Mesa): a vendedora escolhe antes de confirmar
            data = u.data_valida(k.get("data"))
            if not data and not (tipo == "reuniao" and isinstance(k.get("agenda"), dict)):
                raise Erro("Falta a data do combinado: " + texto + ".")
            data = data or u.data_valida((k.get("agenda") or {}).get("data"), True)
            campos = {"evento_id": ev["id"], "contato_id": cid, "negocio_id": nid, "quem": quem, "tipo": tipo, "texto": texto,
                      "data": data, "cumprido": 0, "criado_em": self.agora()}
            if tipo in ("tarefa", "bloco"):
                igual = self.tarefa_igual(cid, texto, data)
                if igual and igual["id"] not in self.tarefas_de_combinado():
                    campos["atividade_id"] = igual["id"]
                else:
                    campos["atividade_id"] = self.nova_atividade("tarefa", texto, "Combinado na " + origem, cid, nid, vence=data, feito=0,
                                                                  origem="ia" if origem_ia else "painel", google_event_id=ev["google_event_id"])
                    criado["tarefas"] += 1
            if tipo in ("bloco", "reuniao"):
                ag = k.get("agenda") or {}
                dia = u.data_valida(ag.get("data"), True)
                a, b = u.hora_valida(ag.get("inicio")), u.hora_valida(ag.get("fim"))
                if u.minutos(b) <= u.minutos(a):
                    raise Erro("O fim precisa ser depois do início.")
                titulo = ("Reservado: " + texto)[:120] if tipo == "bloco" else texto[:120]
                # 11/12 11h (vendedora): a próxima reunião combinada numa conversa fora da agenda não herda o "Fora da agenda";
                # se herdasse, contava como já acontecida e caía em Para registrar antes da data
                local = ev["local"] if tipo == "reuniao" and ev["local"] != FORA_DA_AGENDA else ""
                evc = {"titulo": titulo, "inicio": dia + "T" + a, "fim": dia + "T" + b, "local": local}
                gid = self.con["agenda"].criar_evento(dict(evc, participantes=[]))
                self.reg.compensar("agenda", "apagar_evento", {"event_id": gid})
                agid = self.reg.inserir("eventos", dict(evc, google_event_id=gid, registrado=0, tipo="bloco" if tipo == "bloco" else "",
                                                        convite="rascunho" if tipo == "reuniao" and not (c and self.nao_chamar(c)) else ""))
                if tipo == "reuniao":
                    self.reg.associar("evento", agid, "contato", cid)
                    self.reg.associar("evento", agid, "negocio", nid)
                campos["agenda_id"] = agid
                criado["eventos"] += 1
            if quem == "Cliente" and not (c and self.nao_chamar(c)):
                criado["cobrancas"].append(u.mais_dias(data, 1))
            self.reg.inserir("combinados", campos)
        return criado

    @staticmethod
    def frase_criado(criado):
        partes = []
        if criado["tarefas"]:
            partes.append(u.plural(criado["tarefas"], "tarefa", "tarefas"))
        if criado["eventos"]:
            partes.append(u.plural(criado["eventos"], "evento na agenda", "eventos na agenda"))
        cob = sorted(criado["cobrancas"])
        if cob:
            partes.append(u.plural(len(cob), "cobrança", "cobranças") + " em " + ", ".join(sorted({dm(x) for x in cob})))
        return ", ".join(partes)

    # ------------------------------------------------------------ cumprido, convite e cobrança
    def marcar_combinado(self, kid, corpo):
        k = self.reg.um("combinados", kid)
        if not k:
            raise Erro("Combinado não encontrado.", 404)
        sim = corpo.get("cumprido") is not False
        with self.reg.grupo("Combinado cumprido" if sim else "Combinado reaberto"), self._feito_fica_no_dia():
            self.reg.atualizar("combinados", kid, {"cumprido": 1 if sim else 0, "cumprido_em": self.agora() if sim else ""})
            if k["atividade_id"]:
                self.reg.atualizar("atividades", k["atividade_id"], {"feito": 1 if sim else 0})
        r = {"ok": True, "mensagem": ("Cumprido: " if sim else "Reaberto: ") + k["texto"], "desfazer": True}
        falta = self.falta_fechar(k["contato_id"]) if sim and k["contato_id"] and k["quem"] != "Cliente" else None
        return dict(r, cumprir=dict(falta, cliente=self.nome_cliente(self.reg.um("contatos", k["contato_id"])))) if falta else r

    def falta_fechar(self, cid):
        """Usuária de teste (17/12): resolveu o problema e cumpriu o combinado, e o próximo passo da ficha, o mesmo assunto, voltou
        atrasado no dia seguinte. Depois do combinado, a pergunta do próximo passo que já venceu. Igual na demonstração."""
        passo = self._passo_vencido(cid)
        return self.falta_cumprir(cid) or ({"passo": True, "texto": passo, "cid": cid} if passo else None)

    def resolver_problema(self, aid, corpo):
        """Tarefa 12, etapa 12: "Resolvido" no problema aberto da ficha, com Desfazer. Resolvido = atividade feita."""
        a = self.reg.um("atividades", aid)
        if not a or a["resultado"] != "problema":
            raise Erro("Problema não encontrado.", 404)
        sim = corpo.get("resolvido") is not False
        with self.reg.grupo("Problema resolvido" if sim else "Problema reaberto"), self._feito_fica_no_dia():
            self.reg.atualizar("atividades", aid, {"feito": 1 if sim else 0})
        # usuária de teste (12/12, 06h13): resolvido o problema, o que você combinou com o cliente pode seguir aberto; o aviso lembra
        r = {"ok": True, "mensagem": ("Problema resolvido" + self.ainda_aberto(aid)) if sim else "Problema reaberto", "desfazer": True}
        cid = self.reg.primeiro("atividade", aid, "contato")
        return dict(r, cumprir=self.cumprir_depois_do_problema(cid)) if sim and cid else r

    def cumprir_depois_do_problema(self, cid):
        """Usuária de teste (21/12: "pareceu dar baixa três vezes"): resolvido o problema, a pergunta do combinado que segue
        aberto leva junto o próximo passo vencido, para fechar os dois com um toque (Cumpri os dois). Igual na demonstração."""
        k = self.falta_cumprir(cid)
        passo = self._passo_vencido(cid) if k else ""
        if not (k and passo and passo != k["texto"]):
            return k
        # usuária de teste (21/12): a tarefa de conferir o prazo, da mesma entrega, ficava de fora da pergunta
        t = self.tarefa_junto(cid, (k["texto"], passo))
        return dict(k, passo_junto=passo, tarefa_junto=t) if t else dict(k, passo_junto=passo)

    def tarefa_junto(self, cid, textos):
        """A única tarefa sua do cliente que segue aberta, com data até hoje, do mesmo assunto do combinado ou do passo (uma
        palavra principal em comum) e que não os repete: vai junto na pergunta depois do Resolvido. Fica de fora a de um
        combinado e a de responder o cliente (espera), que só fecha quando ela responde (revisor, 22/12). Mais de uma,
        nenhuma: o painel não sabe qual é. Igual na demonstração (tarefaJunto)."""
        de_combinado = {k["atividade_id"] for k in self.reg.todos("combinados", "contato_id=?", (cid,)) if k["atividade_id"]}
        iguais = {u.sem_acento(x).strip(" .") for x in textos}
        assunto = set().union(*(palavras_principais(x) for x in textos))
        ts = [a for a in self.atividades_de(cid) if a["tipo"] == "tarefa" and not a["feito"] and a["id"] not in de_combinado
              and a["resultado"] != "espera" and a["vence"] and a["vence"] <= self.hoje()]
        comuns = palavras_principais(ts[0]["titulo"]) & assunto if len(ts) == 1 else set()
        # revisor (22/12): uma palavra em comum bastava; sozinha, palavra que está em quase toda tarefa de venda não diz o assunto
        if len(ts) != 1 or u.sem_acento(ts[0]["titulo"]).strip(" .") in iguais or not (len(comuns) >= 2 or comuns - PALAVRAS_DE_TODA_TAREFA):
            return None
        return {"id": ts[0]["id"], "texto": ts[0]["titulo"]}

    def resolver_junto(self, cid, corpo):
        """Sobra de 19/12 (usuária de teste: "três perguntas sobre a mesma coisa"): com o problema aberto, a ficha pergunta uma
        vez só e "Resolvi tudo" fecha o problema, o próximo passo e o combinado que ela viu na pergunta, num passo só do
        Desfazer. Cada um é conferido de novo aqui: o que mudou desde a pergunta não fecha. Igual na demonstração."""
        c = self.contato(cid)
        prob = self.problema_aberto(cid)
        # 21/12: sem problema_id, fecha só o passo e o combinado da pergunta que vem logo depois do Resolvido
        sem_problema = corpo.get("problema_id") is None
        if sem_problema and prob or not sem_problema and (not prob or prob["id"] != corpo.get("problema_id")):
            raise Erro("O problema mudou. Confira na ficha.", 409)
        passo = corpo.get("passo") or ""
        if sem_problema and not (passo and corpo.get("combinado_id")):
            raise Erro("Nada para fechar junto. Confira na ficha.", 409)
        if passo and passo != self.proximo_do_cliente(c)[0]:
            raise Erro("O próximo passo mudou. Confira na ficha.", 409)
        kid = corpo.get("combinado_id")
        k = self.reg.um("combinados", kid) if kid else None
        # revisor (20/12): só o combinado que a pergunta oferece (o de falta_cumprir), nunca outro aberto do cliente
        if kid and (not k or k["contato_id"] != cid or k["cumprido"] or (self.falta_cumprir(cid) or {}).get("id") != kid):
            raise Erro("O combinado mudou. Confira na ficha.", 409)
        tid = corpo.get("tarefa_id")
        # usuária de teste (21/12): só a tarefa que a pergunta oferece, conferida de novo aqui
        if tid and not (sem_problema and k and (self.tarefa_junto(cid, (k["texto"], passo)) or {}).get("id") == tid):
            raise Erro("A tarefa mudou. Confira na ficha.", 409)
        feito = [] if sem_problema else ["o problema"]
        # usuária de teste (22/12): o Desfazer dizia "Cumprido junto", palavra que não é dela; agora diz o botão que ela tocou
        rotulo = ("Cumpri os três" if tid else "Cumpri sem a tarefa" if self.tarefa_junto(cid, (k["texto"], passo)) else "Cumpri os dois") \
            if sem_problema else "Resolvi tudo"
        with self.reg.grupo(rotulo):
            if not sem_problema:
                self.resolver_problema(prob["id"], {"resolvido": True})
            if passo:
                self._proximo_feito(c)
                feito.append("o próximo passo")
            if k and not self.reg.um("combinados", kid)["cumprido"]:  # o passo igual ao combinado já o fechou
                self.marcar_combinado(kid, {"cumprido": True})
            if k:
                feito.append("o combinado")
            if tid:
                self.concluir_tarefa(tid, {"feito": True})
                feito.append("a tarefa")
        return {"ok": True, "mensagem": ("Feito: " if sem_problema else "Resolvido: ") + (feito[0] if len(feito) == 1 else ", ".join(feito[:-1]) + " e " + feito[-1]), "desfazer": True}

    def falta_cumprir(self, cid):
        """Usuária de teste (15/12: "tenho que dar baixa três vezes na mesma coisa"): depois de resolver o problema ou de falar
        com o cliente, o único combinado nosso que segue aberto, sem data ou já no prazo, pode ser cumprido ali mesmo na ficha,
        com um toque. O painel pergunta em vez de fechar sozinho: não sabe se é o mesmo assunto. Igual na demonstração."""
        nos = self.combinados_do_cliente(cid)["nos"]["abertos"]
        if len(nos) != 1 or nos[0]["tipo"] == "reuniao" or nos[0]["data"] > self.hoje():
            return None
        return {"id": nos[0]["id"], "texto": nos[0]["texto"]}

    def ainda_aberto(self, aid):
        """Resolvido o problema (na ficha ou no dia), o aviso lembra o que você combinou com o cliente e segue aberto."""
        cid = self.reg.primeiro("atividade", aid, "contato")
        nos = self.combinados_do_cliente(cid)["nos"]["abertos"] if cid else []
        if not nos:
            return ""
        return ". Ainda aberto: " + nos[0]["texto"] if len(nos) == 1 else ". Ainda abertos: %d combinados seus" % len(nos)

    def tarefa_mudou(self, aid, feito):
        """Tarefa ligada a um combinado: marcar num lugar vale para todos."""
        for k in self.reg.todos("combinados", "atividade_id=?", (aid,)):
            self.reg.atualizar("combinados", k["id"], {"cumprido": 1 if feito else 0, "cumprido_em": self.agora() if feito else ""})

    def marcar_cobrado(self, kid):
        if kid:
            k = self.reg.um("combinados", int(kid))
            if k and k["quem"] == "Cliente":
                self.reg.atualizar("combinados", k["id"], {"cobrado_em": self.agora()})

    def cobranca(self, kid):
        k = self.reg.um("combinados", kid)
        if not k or k["quem"] != "Cliente":
            raise Erro("Combinado não encontrado.", 404)
        c = self.contato(k["contato_id"])
        self.exigir_pode_chamar(c)
        ev = self.reg.um("eventos", k["evento_id"]) if k["evento_id"] else None
        primeiro = c["nome"].split()[0]
        oque = k["texto"][:1].lower() + k["texto"][1:]
        quando = "Na nossa reunião de %s" % dm(ev["inicio"]) if ev else "Na nossa conversa"
        texto = "Oi, %s, tudo bem? Aqui é a %s, da %s. %s você ficou de %s até %s. Consegue me mandar hoje?" % (
            primeiro, self.vendedor, self.empresa, quando, oque, dm(k["data"]))
        return {"combinado_id": kid, "cliente": self.resumo_cliente(c["id"]), "telefone": c["telefone"], "email": c["email"],
                "whatsapp": bool(c["telefone"]), "texto": texto,
                "assunto": "Sobre o combinado de " + (dm(ev["inicio"]) if ev else dm(k["data"])),
                "corpo": "Oi, %s, tudo bem?\n\n%s você ficou de %s até %s. Consegue me mandar hoje?\n\nObrigada,\n%s, %s" % (
                    primeiro, quando, oque, dm(k["data"]), self.vendedor, self.empresa)}

    def enviar_convite(self, eid):
        ev = self.reg.um("eventos", eid)
        if not ev:
            raise Erro("Evento não encontrado.", 404)
        cid = self._evento_cliente(ev)
        c = self.reg.um("contatos", cid) if cid else None
        if not c or not c["email"]:
            raise Erro("Este evento não tem cliente com e-mail.")
        if ev["convite"] == "enviado":
            return {"ok": True, "mensagem": "O convite já foi enviado", "desfazer": False}
        self.exigir_pode_chamar(c)
        # tarefa 19 (revisor, 22/12): o convite leva ao cliente o título e o local inteiros, que estão na Agenda dela
        if any(x in ev["titulo"] + ev["local"] for x in (sensivel.MARCA, sensivel.MARCA_DOCUMENTO)) or ev["titulo"] == "Compromisso pessoal":
            raise Erro("Este evento tem uma parte pessoal no título ou no local. Tire na sua Agenda antes de convidar o cliente.")
        with self.reg.grupo("Convite enviado"):
            self.con["agenda"].mudar_evento(ev["google_event_id"], {"participantes": [c["email"]]})
            self.reg.compensar("agenda", "mudar_evento", {"event_id": ev["google_event_id"], "campos": {"participantes": []}})
            self.reg.atualizar("eventos", eid, {"convite": "enviado"})
        return {"ok": True, "mensagem": "Convite enviado" + self._sufixo("agenda"), "desfazer": True}

    # ------------------------------------------------------------ relógio da demonstração
    def mudar_relogio(self, corpo):
        if not self.relogio_simulado:
            raise Erro("O relógio só muda no modo de demonstração.", 403)
        dias = max(0, min(30, int(corpo.get("dias") or 0)))
        self.desloc_dias = dias
        self.sincronizar()
        return {"ok": True, "mensagem": "Relógio em " + u.rotulo_dia(self.hoje()), "desfazer": False}
