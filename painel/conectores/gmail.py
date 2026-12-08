"""Gmail real, fase 1: só envio (escopo gmail.send). Envia somente depois do clique em Enviar e segura o envio
alguns segundos (config "gmail_espera_segundos", padrão 10) para o Desfazer funcionar como no próprio Gmail.
Leitura das conversas fica para depois: todo escopo de leitura do Gmail é restrito (docs/conexoes.md, seção 6),
por isso listar_conversas devolve lista vazia."""
import base64
import itertools
import threading
from email.message import EmailMessage

from ._base import AindaNaoConectado
from ._google import cliente_da_raiz
from .email import Email

ESPERA_PADRAO = 10


class Adaptador(Email):
    estado = "real"

    def __init__(self, raiz=None, config=None, cliente=None, ficticios=None, **_):
        config = config or {}
        self._raiz = raiz
        self._cliente = cliente
        self.espera = float(config.get("gmail_espera_segundos", ESPERA_PADRAO))
        self._seq = itertools.count(1)
        self._trava = threading.Lock()
        self.pendentes = {}     # id local: (relógio, mensagem, thread_id)
        self.enviados = {}      # id local: id do Gmail
        self.falhas = {}        # id local: {"para", "erro"}, lido pelo painel em falhas_de_envio

    @property
    def cliente(self):
        if self._cliente is None:
            if self._raiz is None:
                raise AindaNaoConectado(self.sistema)
            self._cliente = cliente_da_raiz(self._raiz)
        return self._cliente

    def listar_conversas(self, desde):
        return []

    @staticmethod
    def montar(para, assunto, corpo):
        msg = EmailMessage()
        msg["To"] = para
        msg["Subject"] = assunto
        msg.set_content(corpo)
        return base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")

    def enviar(self, thread_id, para, assunto, corpo, quando=""):
        if not para or "@" not in para:
            raise ValueError("Endereço de e-mail inválido.")
        mid = "envio-%d" % next(self._seq)
        bruto = self.montar(para, assunto, corpo)
        with self._trava:
            relogio = threading.Timer(self.espera, self.despachar, args=(mid,))
            relogio.daemon = True
            self.pendentes[mid] = (relogio, bruto, thread_id, para)
        if self.espera <= 0:
            self.despachar(mid)
        else:
            relogio.start()
        return {"id": mid, "thread_id": thread_id or ""}

    def despachar(self, mid):
        """Envia de fato. Roda sozinho depois da espera; o Desfazer antes disso cancela."""
        with self._trava:
            pendente = self.pendentes.pop(mid, None)
        if pendente is None:
            return None
        _, bruto, thread_id, para = pendente
        corpo = {"raw": bruto}
        if thread_id:
            corpo["threadId"] = thread_id
        try:
            resposta = self.cliente.pedir("POST", self.cliente.gmail_url + "/users/me/messages/send", None, corpo)
        except Exception as e:      # falha vira aviso no painel; nunca reenvia sozinho
            with self._trava:
                self.falhas[mid] = {"para": para, "erro": str(e)}
            return None
        with self._trava:
            self.enviados[mid] = resposta.get("id", "")
            # saiu um e-mail para o mesmo endereço: o aviso da falha anterior não vale mais
            for antigo in [k for k, v in self.falhas.items() if v["para"].lower() == para.lower()]:
                del self.falhas[antigo]
        return self.enviados[mid]

    def falhas_de_envio(self):
        with self._trava:
            return [{"id": k, "para": v["para"]} for k, v in self.falhas.items()]

    def desfazer_envio(self, mensagem_id):
        with self._trava:
            pendente = self.pendentes.pop(mensagem_id, None)
        if pendente is None:
            if mensagem_id in self.enviados:
                raise RuntimeError("Este e-mail já saiu e não pode mais ser desfeito.")
            return
        pendente[0].cancel()
