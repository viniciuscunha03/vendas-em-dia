"""Gmail simulado: conversas fictícias em memória. Enviar grava só aqui; nada sai do computador."""
import itertools

from .email import Email


class Adaptador(Email):
    estado = "simulado"

    def __init__(self, ficticios=None, config=None, **_):
        self._conversas = {c["thread_id"]: {**c, "mensagens": [dict(m) for m in c["mensagens"]]}
                           for c in (ficticios or {}).get("gmail", {}).get("conversas", [])}
        self._eu = (ficticios or {}).get("vendedor_email", "eu@exemplo.example")
        self._seq = itertools.count(1)
        self.enviados = []

    def listar_conversas(self, desde):
        return [{**c, "mensagens": [dict(m) for m in c["mensagens"]]}
                for c in self._conversas.values() if c["mensagens"] and c["mensagens"][-1]["quando"] >= desde]

    def enviar(self, thread_id, para, assunto, corpo, quando=""):
        mid = "sim-msg-%d" % next(self._seq)
        if not thread_id or thread_id not in self._conversas:
            thread_id = thread_id or "sim-th-%d" % next(self._seq)
            self._conversas[thread_id] = {"thread_id": thread_id, "assunto": assunto, "categoria": "principal", "mensagens": []}
        self._conversas[thread_id]["mensagens"].append(
            {"id": mid, "de": self._eu, "nome": "", "para": para, "quando": quando, "corpo": corpo})
        self.enviados.append(mid)
        return {"id": mid, "thread_id": thread_id}

    def desfazer_envio(self, mensagem_id):
        for c in self._conversas.values():
            c["mensagens"] = [m for m in c["mensagens"] if m["id"] != mensagem_id]
        if mensagem_id in self.enviados:
            self.enviados.remove(mensagem_id)
