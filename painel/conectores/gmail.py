"""Gmail real. Vai fazer: ler as conversas recentes (OAuth da própria pessoa, leitura e envio), enviar somente
depois do clique em Enviar, segurando o envio alguns segundos para o Desfazer funcionar como no próprio Gmail."""
from ._base import AindaNaoConectado
from .email import Email


class Adaptador(Email):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def listar_conversas(self, desde):
        raise AindaNaoConectado(self.sistema)

    def enviar(self, thread_id, para, assunto, corpo, quando=""):
        raise AindaNaoConectado(self.sistema)

    def desfazer_envio(self, mensagem_id):
        raise AindaNaoConectado(self.sistema)
