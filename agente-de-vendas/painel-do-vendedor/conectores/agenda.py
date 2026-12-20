"""Interface de agenda (hoje: Google Agenda). Gravar só com clique em Salvar."""
from ._base import descricao


class Agenda:
    sistema, le, grava, ia, passos = descricao("agenda")
    estado = "desligado"

    def listar_eventos(self, inicio, fim):
        """Eventos entre `inicio` e `fim` (AAAA-MM-DDTHH:MM). Cada um:
        {event_id, titulo, inicio, fim, local, participantes: [e-mail], descricao}."""
        raise NotImplementedError

    def criar_evento(self, evento):
        """Cria o evento e devolve o event_id."""
        raise NotImplementedError

    def mudar_evento(self, event_id, campos):
        """Muda horário, título ou local."""
        raise NotImplementedError

    def apagar_evento(self, event_id):
        """Usado pelo Desfazer de um evento que o painel acabou de criar."""
        raise NotImplementedError
