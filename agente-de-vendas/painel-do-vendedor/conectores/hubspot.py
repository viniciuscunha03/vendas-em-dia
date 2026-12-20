"""HubSpot real. Vai fazer: sincronizar contatos, empresas, negócios (funil e etapas) e atividades com o registro
próprio, usando o hubspot_id de cada registro, com o token de aplicativo privado guardado em privado/."""
from ._base import AindaNaoConectado
from .crm_externo import CrmExterno


class Adaptador(CrmExterno):
    estado = "desligado"

    def __init__(self, **_):
        pass

    def resumo(self, contagens):
        raise AindaNaoConectado(self.sistema)

    def enviar_alteracoes(self, alteracoes):
        raise AindaNaoConectado(self.sistema)

    def buscar_alteracoes(self, desde):
        raise AindaNaoConectado(self.sistema)
