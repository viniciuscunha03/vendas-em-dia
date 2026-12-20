"""Camada de conectores do Vendas em Dia.

Uma interface por tipo de sistema, e para cada tipo um adaptador simulado (funciona com dados fictícios)
e um adaptador real (vazio, com a assinatura das funções). config/conectores.json escolhe qual está ativo.
O painel só fala com o que carregar() devolve; nunca chama um sistema diretamente.
"""
import importlib
import json
import os

from ._base import Desligado, ConectorDesligado, AindaNaoConectado  # noqa: F401
from .pedidos import FontePedidos
from .agenda import Agenda
from .email import Email
from .mensageria import Mensageria
from .crm_externo import CrmExterno

TIPOS = {
    "pedidos": (FontePedidos, {"simulado_bling", "bling_api"}),
    "agenda": (Agenda, {"simulado_google_agenda", "google_agenda"}),
    "email": (Email, {"simulado_gmail", "gmail"}),
    "mensageria": (Mensageria, {"simulado_whatsapp", "whatsapp_app"}),
    "crm_externo": (CrmExterno, {"simulado_hubspot", "hubspot"}),
}


def ler_config(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def carregar(config, raiz, ficticios=None):
    """Devolve {tipo: adaptador}. Nome desconhecido na configuração é erro, para não ligar nada por engano."""
    ativos = {}
    for tipo, (interface, nomes) in TIPOS.items():
        nome = config.get(tipo, "desligado")
        if nome == "desligado":
            ativos[tipo] = Desligado(tipo)
            continue
        if nome not in nomes:
            raise ValueError("Adaptador desconhecido para %s: %s" % (tipo, nome))
        modulo = importlib.import_module("conectores." + nome)
        adaptador = modulo.Adaptador(raiz=raiz, ficticios=ficticios, config=config)
        if not isinstance(adaptador, interface):
            raise TypeError("%s não segue a interface %s" % (nome, interface.__name__))
        ativos[tipo] = adaptador
    return ativos
