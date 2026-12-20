"""Interface de CRM externo (futuro: HubSpot). O registro próprio já guarda tudo no formato dele."""
from ._base import descricao


class CrmExterno:
    sistema, le, grava, ia, passos = descricao("crm_externo")
    estado = "desligado"

    def resumo(self, registro):
        """O que seria sincronizado agora: {contatos, empresas, negocios, atividades, ligados}."""
        raise NotImplementedError

    def enviar_alteracoes(self, alteracoes):
        """Manda ao CRM externo e devolve {tipo_id_local: id_externo} para gravar em hubspot_id."""
        raise NotImplementedError

    def buscar_alteracoes(self, desde):
        """O que mudou lá desde `desde`."""
        raise NotImplementedError
