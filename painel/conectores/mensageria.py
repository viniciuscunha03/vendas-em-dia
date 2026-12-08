"""Interface de mensageria (hoje: WhatsApp Business). O painel não envia: prepara e abre a conversa."""
from ._base import descricao


class Mensageria:
    sistema, le, grava, ia, passos = descricao("mensageria")
    estado = "desligado"

    def preparar(self, telefone, texto):
        """Devolve o que acontece ao tocar em "Abrir no WhatsApp":
        {acao, telefone, texto, endereco, simulado}."""
        raise NotImplementedError
