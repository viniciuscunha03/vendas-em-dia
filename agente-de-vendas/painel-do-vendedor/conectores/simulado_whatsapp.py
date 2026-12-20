"""WhatsApp simulado: diz exatamente o que o botão faria, sem abrir nada."""
import re
from urllib.parse import quote

from .mensageria import Mensageria


class Adaptador(Mensageria):
    estado = "simulado"

    def __init__(self, **_):
        pass

    def preparar(self, telefone, texto):
        digitos = re.sub(r"\D", "", telefone or "")
        return {"acao": "abrir_conversa", "telefone": telefone, "texto": texto, "simulado": True,
                "endereco": "https://wa.me/55%s?text=%s" % (digitos, quote(texto or ""))}
