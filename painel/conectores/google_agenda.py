"""Google Agenda real. Vai fazer: ler os eventos da semana (OAuth da própria pessoa, permissão só da agenda principal),
criar e remarcar evento somente depois do clique em Salvar, e apagar só o evento que o painel acabou de criar (Desfazer)."""
from ._base import AindaNaoConectado
from .agenda import Agenda


class Adaptador(Agenda):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def listar_eventos(self, inicio, fim):
        raise AindaNaoConectado(self.sistema)

    def criar_evento(self, evento):
        raise AindaNaoConectado(self.sistema)

    def mudar_evento(self, event_id, campos):
        raise AindaNaoConectado(self.sistema)

    def apagar_evento(self, event_id):
        raise AindaNaoConectado(self.sistema)
