"""Monta o painel a partir da configuração: registro, conectores, sugestões e relógio."""
import json
import os

import conectores
import sugestoes

from .nucleo import Painel
from .registro import Registro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def completar_com_base(registro):
    """Clientes da base que simula o CRM (tarefa 15) que ainda não estão no registro inicial entram nele."""
    try:
        from conectores.simulado_crm_planilhas import Adaptador as Crm
        return Crm().completar_registro(registro)
    except (ImportError, OSError):
        return registro


def montar(config=None, caminho_db=None, relogio=None):
    cfg = config if config is not None else conectores.ler_config(os.path.join(RAIZ, "config", "conectores.json"))
    with open(os.path.join(RAIZ, cfg.get("dados_ficticios", "dados/ficticios.json")), encoding="utf-8") as f:
        ficticios = json.load(f)
    if caminho_db is None:
        os.makedirs(os.path.join(RAIZ, "dados"), exist_ok=True)
        caminho_db = os.path.join(RAIZ, "dados", "painel.db")
    reg = Registro(caminho_db)
    novo = reg.vazio()
    if novo:
        reg.importar(completar_com_base(ficticios["registro"]))
    ativos = conectores.carregar(cfg, RAIZ, ficticios)
    fonte = sugestoes.carregar(cfg, RAIZ, ficticios)
    painel = Painel(reg, ativos, fonte, ficticios, cfg, relogio=relogio)
    if novo:  # registro do zero: as transcrições fictícias voltam para a pasta de entrada
        painel.pasta().semear(ficticios.get("reunioes_entrada", []))
    painel.sincronizar()
    return painel
