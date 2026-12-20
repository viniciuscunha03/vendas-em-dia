"""WhatsApp Business real. Vai fazer: montar o endereço de conversa (wa.me) com o telefone e o texto pronto, que o
navegador abre no aplicativo do vendedor. Não envia nada sozinho e não usa a API de envio em massa."""
from ._base import AindaNaoConectado
from .mensageria import Mensageria


class Adaptador(Mensageria):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def preparar(self, telefone, texto):
        raise AindaNaoConectado(self.sistema)
