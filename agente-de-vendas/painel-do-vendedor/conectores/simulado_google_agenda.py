"""Google Agenda simulado: eventos fictícios em memória. Criar e remarcar mudam só esta memória."""
import itertools

from .agenda import Agenda


class Adaptador(Agenda):
    estado = "simulado"

    def __init__(self, ficticios=None, **_):
        self._eventos = {e["event_id"]: dict(e) for e in (ficticios or {}).get("google_agenda", {}).get("eventos", [])}
        self._seq = itertools.count(1)

    def listar_eventos(self, inicio, fim):
        return [dict(e) for e in self._eventos.values() if e["inicio"] < fim and e["fim"] > inicio]

    def criar_evento(self, evento):
        eid = "sim-ev-%d" % next(self._seq)
        while eid in self._eventos:
            eid = "sim-ev-%d" % next(self._seq)
        self._eventos[eid] = dict(evento, event_id=eid)
        return eid

    def mudar_evento(self, event_id, campos):
        if event_id in self._eventos:
            self._eventos[event_id].update(campos)

    def apagar_evento(self, event_id):
        self._eventos.pop(event_id, None)
