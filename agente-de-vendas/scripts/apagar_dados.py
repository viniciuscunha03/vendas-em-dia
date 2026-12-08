#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apagar_dados.py: atende pedido de exclusão de dados de um cliente e o encerramento de contrato.

QUEM RODA É A PESSOA, NO TERMINAL DELA, E SEMPRE COM CONFIRMAÇÃO DIGITADA. O agente de IA não roda este
script (o .claude/settings.json nega) e, sem um terminal de verdade, o script recusa.

  cliente    apaga um cliente: tira os dados dele da pasta privado, os pedidos dele de dados/pedidos/,
             as linhas dele na base (abas Contatos e Clientes), a ficha dele, as linhas de aprendizado ligadas a
             ele e as saídas do dia que citam o código. Guarda uma marca sem nome (HMAC) para que a próxima
             leitura do Bling não traga o cliente de volta. Confirmação: digitar o código do cliente.
  encerrar   fim de contrato: apaga tudo que é pessoal no projeto (pasta privado inteira, pedidos, linhas da
             base, fichas, aprendizados, saídas, transcrições e agenda exportada). Ficam as regras, os scripts,
             a configuração do painel e a base vazia. Confirmação: digitar APAGAR TUDO.

O relatório diz o que foi apagado e o que este script NÃO alcança (o próprio Bling, cópias de segurança,
a lixeira do computador e o histórico das conversas no serviço de IA).

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import fontes  # noqa: E402
import privado  # noqa: E402

RE_CODIGO = re.compile(r"^C\d{4,}$")
FRASE_ENCERRAR = "APAGAR TUDO"
NAO_ALCANCA = [
    "o próprio Bling (ou o sistema de origem): se o cliente pediu exclusão lá também, a empresa apaga no Bling",
    "cópias de segurança do computador e a lixeira: confira e esvazie",
    "o histórico das conversas no serviço de IA: o que foi dito na conversa (por exemplo, um nome digitado pelo vendedor) segue as regras do fornecedor de IA",
    "mensagens já enviadas ao cliente pelo WhatsApp, e-mail ou outro canal",
]


def _base(projeto):
    return os.path.join(projeto, "base", "base-de-acompanhamento.xlsx")


def _apagar_linhas_da_base(projeto: str, deve_sair) -> dict:
    """Apaga, nas abas Contatos e Clientes, as linhas em que deve_sair(contato_id, cliente) é verdadeiro."""
    caminho = _base(projeto)
    r = {"Contatos": 0, "Clientes": 0}
    if not os.path.isfile(caminho):
        return r
    wb = vc.abrir_planilha(caminho, somente_valores=False)
    try:
        for aba in r:
            if aba not in wb.sheetnames:
                continue
            ws = wb[aba]
            cab = {vc.normalizar_texto(ws.cell(row=1, column=c).value): c for c in range(1, (ws.max_column or 0) + 1)
                   if ws.cell(row=1, column=c).value}
            for linha in range((ws.max_row or 1), 1, -1):
                cid = vc.normalizar_id(ws.cell(row=linha, column=cab["contato_id"]).value) if "contato_id" in cab else ""
                nome = str(ws.cell(row=linha, column=cab["cliente"]).value or "").strip() if "cliente" in cab else ""
                if deve_sair(cid, nome):
                    ws.delete_rows(linha, 1)
                    r[aba] += 1
        if r["Contatos"] or r["Clientes"]:
            provisorio = caminho + ".novo.xlsx"
            try:
                wb.save(provisorio)
                os.replace(provisorio, caminho)
            except PermissionError:
                raise vc.ErroVendas("Não consegui gravar a base. Feche a planilha no Excel e rode de novo. "
                                    "Parte da exclusão pode já ter sido feita: rode de novo para terminar.") from None
            finally:
                if os.path.exists(provisorio):
                    os.remove(provisorio)
    finally:
        wb.close()
    return r


def _paginas(projeto):
    for raiz, _, nomes in os.walk(os.path.join(projeto, "dados", "pedidos")):
        for n in sorted(nomes):
            if n.lower().endswith(".json"):
                yield os.path.join(raiz, n)


def _tirar_pedidos(projeto: str, codigo: str, id_origem: str) -> dict:
    r = {"pedidos": 0, "arquivos_mudados": 0, "csv_nao_tratados": 0}
    for arq in _paginas(projeto):
        try:
            with open(arq, encoding="utf-8-sig") as f:
                obj = json.load(f)
        except (OSError, ValueError):
            continue
        antes = 0
        if fontes.e_pagina_interna(obj):
            antes = len(obj["pedidos"])
            obj["pedidos"] = [p for p in obj["pedidos"] if str(p.get("contato_id")) != codigo]
            depois = len(obj["pedidos"])
        elif isinstance(obj, dict) and isinstance(obj.get("data"), list):
            antes = len(obj["data"])
            alvo = {codigo, id_origem} - {""}
            obj["data"] = [p for p in obj["data"] if not (isinstance(p, dict) and isinstance(p.get("contato"), dict)
                                                          and vc.normalizar_id(p["contato"].get("id")) in alvo)]
            depois = len(obj["data"])
        else:
            continue
        if depois != antes:
            vc.gravar_json(arq, obj)
            r["pedidos"] += antes - depois
            r["arquivos_mudados"] += 1
    for raiz, _, nomes in os.walk(os.path.join(projeto, "dados", "pedidos")):
        r["csv_nao_tratados"] += sum(1 for n in nomes if n.lower().endswith(".csv"))
    return r


def _tirar_do_conhecimento(projeto: str, codigo: str) -> dict:
    r = {"fichas": 0, "linhas_de_aprendizado": 0}
    pasta = os.path.join(projeto, "conhecimento", "clientes")
    if os.path.isdir(pasta):
        for n in os.listdir(pasta):
            if n.startswith(codigo + "-") and n.endswith(".md"):
                os.remove(os.path.join(pasta, n))
                r["fichas"] += 1
    marca = re.compile(r"(^|[^\w])" + re.escape(codigo) + r"($|[^\w])")
    for raiz in (os.path.join(projeto, "conhecimento", "empresa"), os.path.join(projeto, "conhecimento")):
        if not os.path.isdir(raiz):
            continue
        for n in os.listdir(raiz):
            arq = os.path.join(raiz, n)
            if not (os.path.isfile(arq) and n.endswith(".md")):
                continue
            with open(arq, encoding="utf-8") as f:
                linhas = f.read().split("\n")
            ficam = [l for l in linhas if not (l.startswith("- ") and marca.search(l))]
            if len(ficam) != len(linhas):
                with open(arq, "w", encoding="utf-8") as f:
                    f.write("\n".join(ficam))
                r["linhas_de_aprendizado"] += len(linhas) - len(ficam)
    return r


def _tirar_das_saidas(projeto: str, codigo: str) -> int:
    pasta = os.path.join(projeto, "saidas")
    apagados = 0
    if not os.path.isdir(pasta):
        return 0
    for n in os.listdir(pasta):
        arq = os.path.join(pasta, n)
        if not os.path.isfile(arq) or n == ".gitkeep":
            continue
        if n.startswith("painel"):   # o painel cifrado tem o nome dentro: sai, e é montado de novo
            os.remove(arq)
            apagados += 1
            continue
        try:
            with open(arq, encoding="utf-8", errors="replace") as f:
                tem = codigo in f.read()
        except OSError:
            tem = False
        if tem:
            os.remove(arq)
            apagados += 1
    return apagados


def _arquivos_que_citam(pastas, textos) -> int:
    textos = [t for t in textos if t and len(t) >= 3]
    achados = 0
    for pasta in pastas:
        for raiz, _, nomes in os.walk(pasta):
            for n in nomes:
                try:
                    with open(os.path.join(raiz, n), encoding="utf-8", errors="replace") as f:
                        conteudo = vc.normalizar_texto(f.read())
                except OSError:
                    continue
                if any(vc.normalizar_texto(t) in conteudo for t in textos):
                    achados += 1
    return achados


def apagar_cliente(projeto: str, codigo: str) -> dict:
    codigo = str(codigo or "").strip()
    pessoas = privado.ler_pessoas(projeto)
    pessoa = pessoas["pessoas"].get(codigo)
    if pessoa is None and RE_CODIGO.match(codigo):
        raise vc.ErroVendas(f"Não há cliente com o código {codigo} na pasta privado. Nada foi apagado.")
    nome = (pessoa or {}).get("nome", "")
    id_origem = (pessoa or {}).get("id_origem", "") if pessoa else codigo
    # 1. pasta privado: dados da pessoa e marca sem nome para não voltar
    chaves = [k for k, v in pessoas["por_origem"].items() if v == codigo]
    excluidos = privado.ler_excluidos(projeto)
    for k in chaves:
        privado.marcar_excluido(excluidos, k)
        del pessoas["por_origem"][k]
    if pessoa is not None:
        del pessoas["pessoas"][codigo]
        privado.gravar_pessoas(pessoas, projeto)
    if chaves:
        privado.gravar_excluidos(excluidos, projeto)
    # 2. pedidos, base, conhecimento e saídas
    pedidos = _tirar_pedidos(projeto, codigo, id_origem)
    alvo_nome = vc.normalizar_texto(nome)
    base = _apagar_linhas_da_base(projeto, lambda cid, nm: cid in ({codigo, id_origem} - {""})
                                  or (alvo_nome and vc.normalizar_texto(nm) == alvo_nome) or nm == codigo)
    conhecimento = _tirar_do_conhecimento(projeto, codigo)
    saidas = _tirar_das_saidas(projeto, codigo)
    # 3. o que o script não apaga sozinho, mas aponta
    citam = _arquivos_que_citam([os.path.join(projeto, "reunioes"), os.path.join(projeto, "agenda"),
                                 privado.caminho(privado.PASTA_IMPORTAR, projeto=projeto),
                                 privado.caminho(privado.PASTA_MODO_SIMPLES, projeto=projeto)], [nome])
    return {"codigo": codigo, "dados_da_pessoa_apagados": pessoa is not None, "marcas_para_nao_voltar": len(chaves),
            "pedidos_apagados": pedidos["pedidos"], "arquivos_de_pedidos_mudados": pedidos["arquivos_mudados"],
            "csv_de_pedidos_nao_tratados": pedidos["csv_nao_tratados"],
            "linhas_da_base_apagadas": base, "fichas_apagadas": conhecimento["fichas"],
            "linhas_de_aprendizado_apagadas": conhecimento["linhas_de_aprendizado"], "saidas_apagadas": saidas,
            "arquivos_para_conferir_a_mao": citam, "nao_alcanca": NAO_ALCANCA}


def _esvaziar(pasta: str, manter=(".gitkeep",)) -> int:
    n = 0
    if not os.path.isdir(pasta):
        return 0
    for nome in os.listdir(pasta):
        if nome in manter:
            continue
        caminho = os.path.join(pasta, nome)
        if os.path.isdir(caminho) and not os.path.islink(caminho):
            for _, _, arquivos in os.walk(caminho):
                n += len(arquivos)
            shutil.rmtree(caminho)
        else:
            os.remove(caminho)
            n += 1
    return n


def encerrar(projeto: str) -> dict:
    r = {}
    pasta_privado = privado.caminho(projeto=projeto)
    n = 0
    if os.path.isdir(pasta_privado):
        for _, _, arquivos in os.walk(pasta_privado):
            n += len(arquivos)
        shutil.rmtree(pasta_privado)
    r["pasta_privado"] = n
    r["pedidos"] = _esvaziar(os.path.join(projeto, "dados", "pedidos"))
    r["propostas"] = _esvaziar(os.path.join(projeto, "dados", "propostas"))
    for nome in ("estado.json",):
        arq = os.path.join(projeto, "dados", nome)
        if os.path.isfile(arq):
            os.remove(arq)
            r["pedidos"] += 1
    r["linhas_da_base"] = _apagar_linhas_da_base(projeto, lambda cid, nm: True)
    r["fichas_e_aprendizados"] = _esvaziar(os.path.join(projeto, "conhecimento", "clientes")) + \
        _esvaziar(os.path.join(projeto, "conhecimento", "empresa"), manter=())
    para_saber = os.path.join(projeto, "conhecimento", "para-saber-hoje.md")
    if os.path.isfile(para_saber):
        os.remove(para_saber)
        r["fichas_e_aprendizados"] += 1
    r["saidas"] = _esvaziar(os.path.join(projeto, "saidas"))
    r["transcricoes"] = _esvaziar(os.path.join(projeto, "reunioes", "entrada")) + \
        _esvaziar(os.path.join(projeto, "reunioes", "processadas"))
    r["agenda"] = _esvaziar(os.path.join(projeto, "agenda"))
    r["nao_alcanca"] = NAO_ALCANCA + ["a medição de partida (dados/medicao-de-partida.json) e a configuração do painel ficam: não têm dado de cliente"]
    return r


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Apaga dados pessoais: de um cliente que pediu exclusão, ou de todos, no fim do contrato.\n"
                     "Só a própria pessoa roda, no terminal dela, e sempre com confirmação digitada."),
        epilog=("Exemplos (no terminal, na pasta do projeto):\n"
                "  python3 scripts/apagar_dados.py cliente --codigo C0042\n"
                "  python3 scripts/apagar_dados.py encerrar\n"
                "Para achar o código pelo nome: python3 scripts/buscar_cliente.py procurar --nome \"trecho\" --mostrar-nomes"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto (padrão: a atual)")
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")
    sp = sub.add_parser("cliente", parents=[comum], help="apaga os dados de um cliente (pedido de exclusão)")
    sp.add_argument("--codigo", required=True, metavar="CÓDIGO",
                    help="código do cliente: C0042 no modo protegido, ou o código do Bling no modo simples")
    sub.add_parser("encerrar", parents=[comum], help="apaga tudo que é pessoal no projeto (fim de contrato)")
    args = p.parse_args(argv)
    privado.exigir_pessoa_no_terminal("apagar dados")
    if args.comando == "cliente":
        codigo = args.codigo.strip()
        print(f"Vai apagar os dados do cliente {codigo} da pasta privado, dos pedidos, da base, das fichas e das saídas.")
        print("Isso não tem volta.")
        if input(f"Para confirmar, digite o código {codigo} e aperte Enter: ").strip() != codigo:
            print("Nada foi apagado.")
            return 0
        r = apagar_cliente(args.projeto, codigo)
        print("RELATÓRIO DA EXCLUSÃO")
        print(f"- Cliente {codigo}: dados da pessoa apagados da pasta privado: {'sim' if r['dados_da_pessoa_apagados'] else 'não havia'}.")
        print(f"- Pedidos apagados: {r['pedidos_apagados']} (em {r['arquivos_de_pedidos_mudados']} arquivos).")
        print(f"- Linhas da base apagadas: {r['linhas_da_base_apagadas']['Contatos']} na aba Contatos, "
              f"{r['linhas_da_base_apagadas']['Clientes']} na aba Clientes.")
        print(f"- Fichas apagadas: {r['fichas_apagadas']}. Linhas de aprendizado apagadas: {r['linhas_de_aprendizado_apagadas']}.")
        print(f"- Saídas do dia apagadas (montadas de novo no próximo uso): {r['saidas_apagadas']}.")
        if r["marcas_para_nao_voltar"]:
            print("- Ficou uma marca sem nome para a próxima leitura do Bling não trazer o cliente de volta.")
        if r["arquivos_para_conferir_a_mao"] or r["csv_de_pedidos_nao_tratados"]:
            print(f"- Confira à mão: {r['arquivos_para_conferir_a_mao']} arquivos de reunião, agenda ou importação citam o cliente, "
                  f"e {r['csv_de_pedidos_nao_tratados']} arquivos CSV de pedidos não foram mexidos.")
    else:
        print("Vai apagar TODOS os dados pessoais deste projeto: pasta privado, pedidos, linhas da base, fichas,")
        print("aprendizados, saídas, transcrições e agenda exportada. Isso não tem volta.")
        if input(f"Para confirmar, digite {FRASE_ENCERRAR} e aperte Enter: ").strip() != FRASE_ENCERRAR:
            print("Nada foi apagado.")
            return 0
        r = encerrar(args.projeto)
        print("RELATÓRIO DO ENCERRAMENTO")
        print(f"- Pasta privado: {r['pasta_privado']} arquivos apagados.")
        print(f"- Pedidos e controle: {r['pedidos']} arquivos. Propostas: {r['propostas']}.")
        print(f"- Base: {r['linhas_da_base']['Contatos']} linhas da aba Contatos e {r['linhas_da_base']['Clientes']} da aba Clientes.")
        print(f"- Fichas e aprendizados: {r['fichas_e_aprendizados']}. Saídas: {r['saidas']}. "
              f"Transcrições: {r['transcricoes']}. Agenda: {r['agenda']}.")
    print("O que este script NÃO alcança:")
    for item in r["nao_alcanca"]:
        print(f"- {item}")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
