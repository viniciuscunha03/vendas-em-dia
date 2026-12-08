"""HubSpot simulado: conta o que seria sincronizado. Nada sai do computador."""
from .crm_externo import CrmExterno


class Adaptador(CrmExterno):
    estado = "simulado"

    def __init__(self, **_):
        pass

    def resumo(self, contagens):
        return dict(contagens, ligados=0)

    def enviar_alteracoes(self, alteracoes):
        return {}

    def buscar_alteracoes(self, desde):
        return []
