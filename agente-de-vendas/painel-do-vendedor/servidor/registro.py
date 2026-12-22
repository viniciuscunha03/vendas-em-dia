"""Registro próprio do Vendas em Dia (o nosso CRM), em SQLite local.

Modelo no formato do HubSpot: contatos, empresas, negócios (funil e etapa), atividades (anotação, reunião,
ligação, e-mail, WhatsApp, tarefa) e associações entre eles. Cada registro tem identificadores externos
(bling_id, hubspot_id, google_event_id, gmail_thread_id), vazios enquanto o sistema não estiver ligado.
Pedidos (Bling), conversas (Gmail) e eventos (Google Agenda) ficam guardados aqui como cópia ligada ao cliente.

Toda gravação feita a pedido do vendedor entra num grupo do diário, e "Desfazer" volta o último grupo.
"""
import json
import sqlite3
import threading
from contextlib import contextmanager

ESQUEMA = """
CREATE TABLE IF NOT EXISTS empresas(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, cidade TEXT DEFAULT '', segmento TEXT DEFAULT '',
  bling_id TEXT DEFAULT '', hubspot_id TEXT DEFAULT '', criado_em TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS contatos(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, cargo TEXT DEFAULT '', email TEXT DEFAULT '',
  telefone TEXT DEFAULT '', cidade TEXT DEFAULT '', roteiro TEXT DEFAULT 'lojistas', etapa TEXT DEFAULT '',
  proximo_passo TEXT DEFAULT '', proximo_data TEXT DEFAULT '', nao_chamar INTEGER DEFAULT 0,
  bling_id TEXT DEFAULT '', hubspot_id TEXT DEFAULT '', criado_em TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS negocios(id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, valor REAL DEFAULT 0, funil TEXT NOT NULL,
  etapa TEXT NOT NULL, etapa_desde TEXT DEFAULT '', criado_em TEXT DEFAULT '', hubspot_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS atividades(id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, titulo TEXT DEFAULT '', corpo TEXT DEFAULT '',
  quando TEXT DEFAULT '', vence TEXT DEFAULT '', feito INTEGER DEFAULT 1, origem TEXT DEFAULT 'painel', resultado TEXT DEFAULT '',
  hubspot_id TEXT DEFAULT '', gmail_thread_id TEXT DEFAULT '', google_event_id TEXT DEFAULT '', whatsapp_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS associacoes(id INTEGER PRIMARY KEY, a_tipo TEXT, a_id INTEGER, b_tipo TEXT, b_id INTEGER);
CREATE INDEX IF NOT EXISTS assoc_a ON associacoes(a_tipo, a_id);
CREATE INDEX IF NOT EXISTS assoc_b ON associacoes(b_tipo, b_id);
CREATE TABLE IF NOT EXISTS pedidos(id INTEGER PRIMARY KEY, bling_id TEXT UNIQUE, numero TEXT DEFAULT '', data TEXT, valor REAL,
  situacao TEXT DEFAULT '', itens TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS conversas(id INTEGER PRIMARY KEY, gmail_thread_id TEXT DEFAULT '', assunto TEXT DEFAULT '',
  categoria TEXT DEFAULT 'principal', estado TEXT DEFAULT 'precisa', ultima_em TEXT DEFAULT '', outro_nome TEXT DEFAULT '',
  outro_email TEXT DEFAULT '', rascunho TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS mensagens(id INTEGER PRIMARY KEY, conversa_id INTEGER, externo_id TEXT DEFAULT '', de TEXT DEFAULT '',
  nome TEXT DEFAULT '', quando TEXT DEFAULT '', corpo TEXT DEFAULT '', minha INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS eventos(id INTEGER PRIMARY KEY, google_event_id TEXT DEFAULT '', titulo TEXT DEFAULT '',
  inicio TEXT, fim TEXT, local TEXT DEFAULT '', registrado INTEGER DEFAULT 0, tipo TEXT DEFAULT '', convite TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS sugestoes(id INTEGER PRIMARY KEY, chave TEXT UNIQUE, tipo TEXT, alvo_tipo TEXT, alvo_id INTEGER,
  origem TEXT, fontes TEXT, criado_em TEXT, conteudo TEXT, estado TEXT DEFAULT 'nova', gravados TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS transcricoes(id INTEGER PRIMARY KEY, evento_id INTEGER, contato_id INTEGER, nome TEXT DEFAULT '',
  formato TEXT DEFAULT '', origem TEXT DEFAULT '', recebida_em TEXT DEFAULT '', consentimento TEXT DEFAULT '', falas TEXT DEFAULT '[]',
  palavras INTEGER DEFAULT 0, arquivo TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS analises(id INTEGER PRIMARY KEY, evento_id INTEGER, codigo TEXT DEFAULT '', pedido_em TEXT DEFAULT '',
  estado TEXT DEFAULT 'analisando');
CREATE TABLE IF NOT EXISTS combinados(id INTEGER PRIMARY KEY, evento_id INTEGER, contato_id INTEGER, negocio_id INTEGER,
  quem TEXT DEFAULT 'Nós', tipo TEXT DEFAULT 'tarefa', texto TEXT DEFAULT '', data TEXT DEFAULT '', atividade_id INTEGER,
  agenda_id INTEGER, cumprido INTEGER DEFAULT 0, cumprido_em TEXT DEFAULT '', cobrado_em TEXT DEFAULT '', criado_em TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS retornos(id INTEGER PRIMARY KEY, contato_id INTEGER, vence TEXT DEFAULT '', passo TEXT DEFAULT '',
  fechado_em TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS plano(id INTEGER PRIMARY KEY, data TEXT, chave TEXT, valor TEXT, UNIQUE(data, chave));
CREATE TABLE IF NOT EXISTS preferencias(chave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS usuario(id INTEGER PRIMARY KEY CHECK(id = 1), hash TEXT, sal TEXT, iteracoes INTEGER, criado_em TEXT);
CREATE TABLE IF NOT EXISTS sessoes(token_hash TEXT PRIMARY KEY, csrf TEXT, criada REAL, ultimo REAL);
CREATE TABLE IF NOT EXISTS grupos(id INTEGER PRIMARY KEY, rotulo TEXT, desfeito INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS diario(id INTEGER PRIMARY KEY, grupo INTEGER, tabela TEXT, chave INTEGER, antes TEXT);
"""

TABELAS = {"empresas", "contatos", "negocios", "atividades", "associacoes", "pedidos", "conversas", "mensagens",
           "eventos", "sugestoes", "plano", "transcricoes", "analises", "combinados", "retornos"}
# colunas acrescentadas depois da primeira versão: entram em bancos antigos na abertura
# feito_em (tarefa 6, etapa 3): quando a atividade foi marcada feita, para contar os retornos em dia
COLUNAS_NOVAS = [("eventos", "tipo", "TEXT DEFAULT ''"), ("eventos", "convite", "TEXT DEFAULT ''"),
                 ("atividades", "feito_em", "TEXT DEFAULT ''"),
                 # proximo_desde (tarefa 6, revisor 13/12): quando a data do próximo passo foi marcada; trocar no mesmo dia é correção
                 ("contatos", "proximo_desde", "TEXT DEFAULT ''"),
                 # marcas (tarefa 1): o que saiu do pedido ao assistente, para voltar na resposta; some quando ela chega
                 ("analises", "marcas", "TEXT DEFAULT ''"),
                 # rascunho_dia (sobra de 17/12): o dia da reunião que gerou o rascunho, para o aviso dizer "a reunião foi ontem"
                 ("conversas", "rascunho_dia", "TEXT DEFAULT ''"),
                 # pede_orcamento (tarefa 19, revisor 22/12): visto no e-mail inteiro, antes de a parte pessoal sair da cópia
                 ("mensagens", "pede_orcamento", "INTEGER DEFAULT 0"),
                 # origem (tarefa 18, revisor 18/12): "proposta" é a conversa aberta pela proposta, com assunto próprio
                 ("conversas", "origem", "TEXT DEFAULT ''"),
                 # o total da proposta levada ao e-mail, em centavos: é ele que vai ao Funil quando sai (revisor, 18/12)
                 ("conversas", "proposta_centavos", "INTEGER DEFAULT 0"),
                 # até quando vale a proposta levada ao e-mail, para lembrar antes de vencer (tarefa 18, etapa 3)
                 ("conversas", "proposta_validade", "TEXT DEFAULT ''"),
                 # sobra de 18/12: o texto que a proposta trouxe e o que ela tinha mudado à mão quando a proposta nova o trocou
                 ("conversas", "proposta_texto", "TEXT DEFAULT ''"), ("conversas", "rascunho_anterior", "TEXT DEFAULT ''"),
                 # só as frases que ela escreveu à mão, para pôr de volta num toque (usuária de teste, 19/12)
                 ("conversas", "rascunho_mao", "TEXT DEFAULT ''")]
TIPOS_ATIVIDADE = {"anotacao", "reuniao", "ligacao", "email", "whatsapp", "tarefa"}
GRUPOS_GUARDADOS = 60  # um dia cheio: tirar um contato por engano também depende deles


class Registro:
    def __init__(self, caminho=":memory:"):
        self.db = sqlite3.connect(caminho, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        # o que se apaga é sobrescrito no arquivo (transcrição apagada não fica nas páginas livres do banco)
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.executescript(ESQUEMA)
        for tabela, coluna, tipo in COLUNAS_NOVAS:
            if coluna not in {r[1] for r in self.db.execute("PRAGMA table_info(%s)" % tabela)}:
                self.db.execute("ALTER TABLE %s ADD COLUMN %s %s" % (tabela, coluna, tipo))
        self.db.commit()
        self.trava = threading.RLock()
        self._grupo = None
        self.relogio = None  # o painel liga o seu relógio aqui (hora de Brasília, com o avanço da demonstração)

    # ------------------------------------------------------------ leitura
    def um(self, tabela, id_):
        self._tabela(tabela)
        r = self.db.execute("SELECT * FROM %s WHERE id=?" % tabela, (id_,)).fetchone()
        return dict(r) if r else None

    def todos(self, tabela, onde="", args=(), ordem="id"):
        self._tabela(tabela)
        sql = "SELECT * FROM %s%s ORDER BY %s" % (tabela, (" WHERE " + onde) if onde else "", ordem)
        return [dict(r) for r in self.db.execute(sql, args)]

    def achar(self, tabela, **campos):
        self._tabela(tabela)
        onde = " AND ".join("%s=?" % k for k in campos)
        r = self.db.execute("SELECT * FROM %s WHERE %s LIMIT 1" % (tabela, onde), tuple(campos.values())).fetchone()
        return dict(r) if r else None

    def associados(self, tipo, id_, outro):
        """Ids de `outro` ligados a (tipo, id_), nos dois sentidos, na ordem em que foram ligados."""
        rows = self.db.execute(
            "SELECT b_id AS i, id FROM associacoes WHERE a_tipo=? AND a_id=? AND b_tipo=? "
            "UNION SELECT a_id AS i, id FROM associacoes WHERE b_tipo=? AND b_id=? AND a_tipo=? ORDER BY id",
            (tipo, id_, outro, tipo, id_, outro)).fetchall()
        vistos, saida = set(), []
        for r in rows:
            if r["i"] not in vistos:
                vistos.add(r["i"])
                saida.append(r["i"])
        return saida

    def primeiro(self, tipo, id_, outro):
        ids = self.associados(tipo, id_, outro)
        return ids[0] if ids else None

    # ------------------------------------------------------------ escrita com diário
    @contextmanager
    def grupo(self, rotulo):
        """Tudo o que for gravado dentro vira um passo do Desfazer."""
        with self.trava:
            if self._grupo is not None:  # grupo dentro de grupo: junta no de fora
                yield self._grupo
                return
            cur = self.db.execute("INSERT INTO grupos(rotulo) VALUES(?)", (rotulo,))
            self._grupo = cur.lastrowid
            try:
                yield self._grupo
                self._podar()
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            finally:
                self._grupo = None

    @contextmanager
    def sem_diario(self):
        """Para a sincronização com os sistemas: não entra no Desfazer."""
        with self.trava:
            anterior, self._grupo = self._grupo, -1
            try:
                yield
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
            finally:
                self._grupo = anterior

    def _anotar(self, tabela, chave, antes):
        if self._grupo is None:
            raise RuntimeError("Gravação fora de um grupo do diário")
        if self._grupo == -1:
            return
        self.db.execute("INSERT INTO diario(grupo, tabela, chave, antes) VALUES(?,?,?,?)",
                        (self._grupo, tabela, chave, json.dumps(antes, ensure_ascii=False) if antes is not None else None))

    def compensar(self, conector, acao, dados):
        """Guarda o que fazer no sistema externo se o vendedor desfizer (por exemplo, apagar o evento criado)."""
        if self._grupo not in (None, -1):
            self.db.execute("INSERT INTO diario(grupo, tabela, chave, antes) VALUES(?,?,?,?)",
                            (self._grupo, "__conector__", 0, json.dumps({"conector": conector, "acao": acao, "dados": dados})))

    def inserir(self, tabela, campos):
        self._tabela(tabela)
        if tabela == "atividades" and campos.get("feito", 1) and not campos.get("feito_em"):
            campos = dict(campos, feito_em=campos.get("quando", ""))
        ks = list(campos)
        cur = self.db.execute("INSERT INTO %s(%s) VALUES(%s)" % (tabela, ",".join(ks), ",".join("?" * len(ks))),
                              tuple(campos[k] for k in ks))
        self._anotar(tabela, cur.lastrowid, None)
        return cur.lastrowid

    def atualizar(self, tabela, id_, campos):
        antes = self.um(tabela, id_)
        if antes is None:
            raise KeyError((tabela, id_))
        mudou = {k: v for k, v in campos.items() if antes.get(k) != v}
        if not mudou:
            return
        if tabela == "atividades" and "feito" in mudou and "feito_em" not in campos:
            # um lugar só para todos os caminhos que marcam ou desmarcam feito (Tarefas, ficha, reunião, Hoje)
            mudou["feito_em"] = (self.relogio() if self.relogio else "") if mudou["feito"] else ""
        self._anotar(tabela, id_, antes)
        self.db.execute("UPDATE %s SET %s WHERE id=?" % (tabela, ",".join("%s=?" % k for k in mudou)),
                        tuple(mudou.values()) + (id_,))

    def apagar(self, tabela, id_):
        antes = self.um(tabela, id_)
        if antes is None:
            return
        self._anotar(tabela, id_, antes)
        self.db.execute("DELETE FROM %s WHERE id=?" % tabela, (id_,))
        if tabela == "atividades":
            # o próximo contato ganha o mesmo id (maior id + 1): a ligação com o cliente não pode sobrar (17/12)
            for r in self.todos("associacoes", "(a_tipo='atividade' AND a_id=?) OR (b_tipo='atividade' AND b_id=?)", (id_, id_)):
                self.apagar("associacoes", r["id"])

    def associar(self, a_tipo, a_id, b_tipo, b_id):
        if a_id is None or b_id is None:
            return
        if b_id in self.associados(a_tipo, a_id, b_tipo):
            return
        self.inserir("associacoes", {"a_tipo": a_tipo, "a_id": a_id, "b_tipo": b_tipo, "b_id": b_id})

    def desassociar(self, a_tipo, a_id, b_tipo):
        for r in self.todos("associacoes", "(a_tipo=? AND a_id=? AND b_tipo=?) OR (b_tipo=? AND b_id=? AND a_tipo=?)",
                            (a_tipo, a_id, b_tipo, a_tipo, a_id, b_tipo)):
            self.apagar("associacoes", r["id"])

    def desfazer(self):
        """Volta o último grupo. Devolve (rotulo, compensacoes) ou (None, [])."""
        with self.trava:
            g = self.db.execute("SELECT * FROM grupos WHERE desfeito=0 AND id IN (SELECT grupo FROM diario) "
                                "ORDER BY id DESC LIMIT 1").fetchone()
            if not g:
                return None, []
            comp = []
            for d in self.db.execute("SELECT * FROM diario WHERE grupo=? ORDER BY id DESC", (g["id"],)).fetchall():
                if d["tabela"] == "__conector__":
                    comp.append(json.loads(d["antes"]))
                    continue
                self.db.execute("DELETE FROM %s WHERE id=?" % self._tabela(d["tabela"]), (d["chave"],))
                if d["antes"] is not None:
                    antes = json.loads(d["antes"])
                    ks = list(antes)
                    self.db.execute("INSERT INTO %s(%s) VALUES(%s)" % (d["tabela"], ",".join(ks), ",".join("?" * len(ks))),
                                    tuple(antes[k] for k in ks))
            self.db.execute("UPDATE grupos SET desfeito=1 WHERE id=?", (g["id"],))
            self.db.execute("DELETE FROM diario WHERE grupo=?", (g["id"],))
            self.db.commit()
            return g["rotulo"], comp

    # ------------------------------------------------------------ voltar um grupo que não é o último
    def grupo_que_criou(self, tabela, chave, rotulos):
        """O grupo, ainda não desfeito, em que a linha nasceu, se for de um dos rótulos."""
        r = self.db.execute("SELECT d.grupo, g.rotulo FROM diario d JOIN grupos g ON g.id=d.grupo WHERE d.tabela=? AND d.chave=? AND d.antes IS NULL "
                            "AND g.desfeito=0 ORDER BY d.id DESC LIMIT 1", (self._tabela(tabela), chave)).fetchone()
        return r["grupo"] if r and r["rotulo"] in rotulos else None

    def _mudancas(self, grupo):
        """O que o grupo gravou, linha por linha: (tabela, chave, antes, depois). Uma linha gravada duas vezes conta uma."""
        saida = {}
        for d in self.db.execute("SELECT * FROM diario WHERE grupo=? AND tabela<>'__conector__' ORDER BY id", (grupo,)).fetchall():
            saida.setdefault((d["tabela"], d["chave"]), json.loads(d["antes"]) if d["antes"] else None)
        for (tabela, chave), antes in saida.items():
            # a linha que saiu depois pode ter dado o id a outra, de outro cliente: essa não é deste grupo (revisor, 17/12)
            if self.db.execute("SELECT 1 FROM diario WHERE tabela=? AND chave=? AND grupo>? AND antes IS NULL", (tabela, chave, grupo)).fetchone():
                continue
            prox = self.db.execute("SELECT antes FROM diario WHERE tabela=? AND chave=? AND grupo>? ORDER BY id LIMIT 1", (tabela, chave, grupo)).fetchone()
            yield tabela, chave, antes, (json.loads(prox["antes"]) if prox["antes"] else None) if prox else self.um(tabela, chave)

    def reverter(self, grupo):
        """Volta o que aquele grupo mudou e ninguém mexeu depois, como gravação nova (entra no Desfazer). Numa linha que já
        existia, volta só os campos que ele mudou, e só se todos ainda estão como ele deixou; no plano do dia, que é de todos os
        clientes, chave por chave. O que nasceu nele sai. Devolve as linhas que ficaram como estão, com o que eram antes dele."""
        ficaram = {}
        # o que já existia volta primeiro: o retorno guardado só sai se o próximo passo dele voltou para a ficha
        for tabela, chave, antes, depois in sorted(self._mudancas(grupo), key=lambda m: m[2] is None and m[0] != "plano"):
            agora = self.um(tabela, chave)
            if tabela == "plano":
                base = antes or depois
                va, vd, vh = (json.loads(x["valor"]) if x else {} for x in (antes, depois, agora))
                for k in set(va) | set(vd):
                    if va.get(k) != vd.get(k) and vh.get(k) == vd.get(k):
                        vh.pop(k, None)
                        if k in va:
                            vh[k] = va[k]
                self.definir_plano(base["data"], base["chave"], vh)
            elif antes is None:
                if not (tabela == "retornos" and agora and ("contatos", agora["contato_id"]) in ficaram):
                    self.apagar(tabela, chave)
            elif agora:
                campos = [k for k in antes if antes[k] != depois[k]]
                if all(agora[k] == depois[k] for k in campos):
                    self.atualizar(tabela, chave, {k: antes[k] for k in campos})
                else:
                    ficaram[(tabela, chave)] = antes
        return ficaram

    def esquecer(self, tabela, chave):
        """Tira do diário do Desfazer tudo o que guarda uma linha (usado ao apagar uma transcrição de vez)."""
        self.db.execute("DELETE FROM diario WHERE tabela=? AND chave=?", (self._tabela(tabela), chave))

    def apagar_de_vez(self, tabela, id_):
        """Apaga fora do Desfazer e sem deixar cópia no diário."""
        with self.trava:
            self.db.execute("DELETE FROM %s WHERE id=?" % self._tabela(tabela), (id_,))
            self.esquecer(tabela, id_)
            self.db.commit()

    def _podar(self):
        velhos = [r[0] for r in self.db.execute(
            "SELECT id FROM grupos WHERE desfeito=0 ORDER BY id DESC LIMIT -1 OFFSET ?", (GRUPOS_GUARDADOS,))]
        for v in velhos:
            self.db.execute("DELETE FROM diario WHERE grupo=?", (v,))
            self.db.execute("UPDATE grupos SET desfeito=1 WHERE id=?", (v,))

    @staticmethod
    def _tabela(t):
        if t not in TABELAS:
            raise ValueError("Tabela desconhecida: %s" % t)
        return t

    # ------------------------------------------------------------ preferências e plano (fora do Desfazer)
    def pref(self, chave, padrao=None):
        r = self.db.execute("SELECT valor FROM preferencias WHERE chave=?", (chave,)).fetchone()
        return json.loads(r[0]) if r else padrao

    def definir_pref(self, chave, valor):
        with self.trava:
            self.db.execute("INSERT OR REPLACE INTO preferencias(chave, valor) VALUES(?,?)", (chave, json.dumps(valor)))
            self.db.commit()

    def plano(self, data, chave, padrao=None):
        r = self.achar("plano", data=data, chave=chave)
        return json.loads(r["valor"]) if r else padrao

    def definir_plano(self, data, chave, valor):
        r = self.achar("plano", data=data, chave=chave)
        v = json.dumps(valor, ensure_ascii=False, sort_keys=True)
        if r:
            self.atualizar("plano", r["id"], {"valor": v})
        else:
            self.inserir("plano", {"data": data, "chave": chave, "valor": v})

    # ------------------------------------------------------------ carga inicial
    def vazio(self):
        return self.db.execute("SELECT COUNT(*) FROM contatos").fetchone()[0] == 0

    def importar(self, registro):
        """Carga inicial do registro (dados fictícios ou importação de planilha). Fora do Desfazer."""
        with self.sem_diario():
            for e in registro.get("empresas", []):
                self.inserir("empresas", e)
            for c in registro.get("contatos", []):
                self.inserir("contatos", c)
            for n in registro.get("negocios", []):
                self.inserir("negocios", n)
            for a in registro.get("atividades", []):
                self.inserir("atividades", a)
            for a_tipo, a_id, b_tipo, b_id in registro.get("associacoes", []):
                self.inserir("associacoes", {"a_tipo": a_tipo, "a_id": a_id, "b_tipo": b_tipo, "b_id": b_id})
            for k in registro.get("combinados", []):
                self.inserir("combinados", k)
