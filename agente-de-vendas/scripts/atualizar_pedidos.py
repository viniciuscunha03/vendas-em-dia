#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
atualizar_pedidos.py: atualiza os pedidos no MODO PROTEGIDO. Quem lê é o computador, não o modelo de IA.

  ler            lê os pedidos de venda direto da API v3 do Bling, página por página, separa o que
                 identifica pessoa (vai para privado/pessoas.json) e grava em dados/pedidos/ só o código
                 do cliente (C0042), as datas, os valores e as situações
  importar-csv   faz o mesmo a partir de um CSV exportado de qualquer sistema, guardado em privado/importar/

O agente roda este script e vê só contagens e datas. Nenhuma linha de saída traz nome, telefone,
e-mail, cidade ou documento. O documento (CPF ou CNPJ) não é lido nem guardado em lugar nenhum.

As regras de varredura são as mesmas do pedidos_bling.py: varredura completa na primeira vez, quando
a última tem 30 dias ou mais, ou quando o filtro de vendedor ou de loja mudou; nos outros dias, só o que
é novo desde a última atualização. No máximo 365 dias por consulta e 100 pedidos por página, parada
pela página com menos registros que o limite. A data fica em dados/estado.json.

Só usa a biblioteca padrão do Python e o openpyxl (para ler a aba Config).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import fontes  # noqa: E402
import pedidos_bling as pb  # noqa: E402
import privado  # noqa: E402
from fontes import arquivo_csv, bling_api  # noqa: E402

CONTATOS_POR_LEITURA = 50


def _exigir_protegido(cfg: dict):
    if cfg.get("modo_dados") != vc.MODO_PROTEGIDO:
        raise vc.ErroVendas(
            "Esta empresa está no modo simples (linha modo_dados da aba Config): os pedidos são lidos pelo conector, "
            "pela skill atualizar-pedidos. Para usar a leitura protegida, a Lumina muda a Config e a ficha da empresa."
        )


def _projeto_da_pasta(pasta: str) -> str:
    """dados/pedidos -> pasta do projeto (duas acima)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(pasta)))


def guardar_paginas_com_nome(pasta: str, projeto: str) -> int:
    """Leva para privado/do-modo-simples/ toda página que não esteja no formato interno do modo protegido.

    Acontece quando a empresa passa do modo simples para o protegido: as páginas antigas têm nome de cliente
    e não podem ficar em dados/, que o modelo de IA pode ler.
    """
    movidos = 0
    for raiz in (pasta, os.path.join(pasta, pb.PASTA_ANTERIORES)):
        if not os.path.isdir(raiz):
            continue
        for nome in sorted(os.listdir(raiz)):
            arq = os.path.join(raiz, nome)
            if not os.path.isfile(arq) or nome == ".gitkeep":
                continue
            protegida = False
            if nome.lower().endswith(".json"):
                try:
                    with open(arq, encoding="utf-8-sig") as f:
                        obj = json.load(f)
                    protegida = fontes.e_pagina_interna(obj) and obj["_meta"].get("modo_dados") == vc.MODO_PROTEGIDO
                except (OSError, ValueError):
                    protegida = False
            if protegida:
                continue
            destino = privado.garantir_pasta(projeto, privado.PASTA_MODO_SIMPLES)
            shutil.move(arq, os.path.join(destino, f"{os.path.basename(raiz)}-{nome}"))
            movidos += 1
    return movidos


def _gravar_pagina(estado: dict, pasta: str, pagina: int, pedidos: list, recebidos: int, limite: int, fonte: str):
    """Grava uma página no formato interno. recebidos: quantos pedidos o sistema mandou (antes de tirar excluídos)."""
    coleta = estado["coleta_em_andamento"]
    continuar = recebidos == limite
    meta = {"modo": coleta["modo"], "has_more": continuar, "dataInicial": coleta["dataInicial"], "dataFinal": coleta["dataFinal"]}
    meta["pagina_atual" if coleta["modo"] == "completa" else "pagina"] = pagina
    nome = pb._nome_arquivo(coleta["modo"], pagina, coleta["dataInicial"])
    vc.gravar_json(os.path.join(pasta, nome), fontes.pagina_interna(pedidos, fonte, vc.MODO_PROTEGIDO, **meta))
    datas = [p["data"] for p in pedidos if p.get("data")]
    coleta["paginas"][str(pagina)] = {"arquivo": nome, "registros": recebidos,
                                      "data_mais_nova": max(datas) if datas else None,
                                      "data_mais_antiga": min(datas) if datas else None}


def completar_contatos(cliente, pessoas: dict, maximo: int) -> dict:
    """Busca telefone, e-mail e cidade dos clientes do Bling que ainda não foram lidos. Devolve contagens."""
    faltam = [c for c, p in sorted(pessoas["pessoas"].items())
              if p.get("origem") == bling_api.NOME and p.get("id_origem") and not p.get("contato_lido_em")]
    lidos, aviso = 0, None
    for codigo in faltam[:maximo]:
        try:
            dados = cliente.contato(pessoas["pessoas"][codigo]["id_origem"])
        except bling_api.ErroBling as e:
            if e.tipo == "permissao":
                aviso = ("O aplicativo do Bling não tem permissão para ler contatos: telefone, e-mail e cidade não foram lidos. "
                         "Os pedidos foram lidos normalmente. Para o painel mostrar o telefone, acrescente o escopo de contatos "
                         "no aplicativo e conecte de novo.")
                break
            raise
        p = pessoas["pessoas"][codigo]
        for campo, valor in dados.items():
            if valor:
                p[campo] = valor
        p["contato_lido_em"] = date.today().isoformat()
        lidos += 1
    return {"contatos_lidos": lidos, "contatos_que_faltam": max(0, len(faltam) - lidos), "aviso": aviso}


def ler(base: str, pasta: str, estado_arq: str, hoje, completa=False, id_vendedor=None, id_loja=None,
        limite: int = pb.LIMITE_PADRAO, contatos: int = CONTATOS_POR_LEITURA, cliente=None, projeto: str = None) -> dict:
    cfg = vc.ler_config(base)
    _exigir_protegido(cfg)
    projeto = projeto or _projeto_da_pasta(pasta)
    os.makedirs(pasta, exist_ok=True)
    if cliente is None:
        import conectar_bling
        cliente = conectar_bling.cliente_do_projeto(projeto)
    # Páginas com nome (do modo simples) saem de dados/ antes de tudo, e a leitura passa a ser completa.
    movidos = guardar_paginas_com_nome(pasta, projeto)
    estado = pb.ler_estado(estado_arq)
    plano = pb.plano(estado, hoje, cfg, pasta, completa or movidos > 0, id_vendedor, id_loja, limite)
    estado["coleta_em_andamento"]["leitura_local"] = True
    vc.gravar_json(estado_arq, estado)
    par = plano["parametros"]
    pessoas = privado.ler_pessoas(projeto)
    excluidos = privado.ler_excluidos(projeto)
    antes = len(pessoas["pessoas"])
    contagem = {"sem_cliente": 0, "de_clientes_excluidos": 0}
    pagina = 1
    while True:
        itens = cliente.pagina_de_pedidos(par["dataInicial"], par["dataFinal"], pagina, limite,
                                          par.get("idVendedor"), par.get("idLoja"))
        regs = bling_api.registros(itens, f"página {pagina} do Bling")
        pedidos, info = privado.separar(regs, bling_api.NOME, pessoas, excluidos, hoje)
        for k in contagem:
            contagem[k] += info[k]
        # a parada é pelo tamanho da página que o Bling mandou, antes de tirar excluídos
        _gravar_pagina(estado, pasta, pagina, pedidos, len(itens), limite, bling_api.NOME)
        privado.gravar_pessoas(pessoas, projeto)   # o código de cada cliente fica guardado antes da próxima página
        vc.gravar_json(estado_arq, estado)
        if len(itens) < limite:
            break
        pagina += 1
        if pagina > 2000:
            raise vc.ErroVendas("A leitura passou de 2000 páginas e foi interrompida por segurança. Chame a Lumina.")
    contatos_info = {"contatos_lidos": 0, "contatos_que_faltam": 0, "aviso": None}
    if contatos > 0:
        contatos_info = completar_contatos(cliente, pessoas, contatos)
        privado.gravar_pessoas(pessoas, projeto)
    fechado = pb.fechar(estado, pasta, cfg)
    vc.gravar_json(estado_arq, estado)
    avisos = list(plano.get("avisos", [])) + list(fechado.get("avisos", []))
    if contagem["sem_cliente"]:
        avisos.append(f"{vc.plural(contagem['sem_cliente'], 'pedido veio', 'pedidos vieram')} sem cliente e "
                      f"{'ficou' if contagem['sem_cliente'] == 1 else 'ficaram'} de fora.")
    if contatos_info["aviso"]:
        avisos.append(contatos_info["aviso"])
    if movidos:
        avisos.append(f"{vc.plural(movidos, 'página antiga, com nome de cliente, foi guardada', 'páginas antigas, com nome de cliente, foram guardadas')} "
                      "na pasta privado (vinham do modo simples).")
    return {
        "modo": fechado["modo"], "paginas_lidas": fechado["paginas_lidas"], "registros_lidos_agora": fechado["registros_lidos_agora"],
        "pedidos_guardados": fechado["pedidos_guardados"], "validos": fechado["validos"], "cancelados": fechado["cancelados"],
        "repetidos_removidos": fechado["repetidos_removidos"], "situacoes_que_nao_contaram": fechado["situacoes_que_nao_contaram"],
        "data_do_pedido_mais_novo": fechado["data_do_pedido_mais_novo"], "ultima_atualizacao": fechado["ultima_atualizacao"],
        "clientes_novos": len(pessoas["pessoas"]) - antes, "clientes_guardados": len(pessoas["pessoas"]),
        "pedidos_de_clientes_excluidos": contagem["de_clientes_excluidos"],
        "contatos_lidos": contatos_info["contatos_lidos"], "contatos_que_faltam": contatos_info["contatos_que_faltam"],
        "requisicoes_ao_bling": getattr(cliente, "requisicoes", None), "avisos": avisos,
    }


def importar_csv(base: str, pasta: str, estado_arq: str, hoje, arquivos: list, mapa: dict, projeto: str = None) -> dict:
    cfg = vc.ler_config(base)
    _exigir_protegido(cfg)
    projeto = projeto or _projeto_da_pasta(pasta)
    if not arquivos:
        pasta_imp = privado.caminho(privado.PASTA_IMPORTAR, projeto=projeto)
        arquivos = sorted(os.path.join(pasta_imp, n) for n in os.listdir(pasta_imp)
                          if n.lower().endswith(".csv")) if os.path.isdir(pasta_imp) else []
    if not arquivos:
        raise vc.ErroVendas("Não achei arquivo CSV para importar. Salve a exportação de pedidos na pasta privado/importar "
                            "e rode de novo.")
    pessoas, excluidos = privado.ler_pessoas(projeto), privado.ler_excluidos(projeto)
    antes = len(pessoas["pessoas"])
    avisos, pedidos, contagem = [], [], {"sem_cliente": 0, "de_clientes_excluidos": 0}
    for arq in arquivos:
        regs = arquivo_csv.registros(arq, mapa, avisos)
        p, info = privado.separar(regs, arquivo_csv.NOME, pessoas, excluidos, hoje)
        pedidos += p
        for k in contagem:
            contagem[k] += info[k]
    for p in pedidos:
        if p["data"] is None:
            raise vc.ErroVendas("Há pedido sem data no CSV. Confira a coluna de data e rode de novo.")
    os.makedirs(pasta, exist_ok=True)
    # importação é sempre completa: as páginas anteriores saem da pasta (as com nome vão para privado/)
    movidos = guardar_paginas_com_nome(pasta, projeto)
    destino_ant = os.path.join(pasta, pb.PASTA_ANTERIORES)
    for nome in sorted(os.listdir(pasta)):
        arq = os.path.join(pasta, nome)
        if os.path.isfile(arq) and nome.lower().endswith(".json") and not nome.startswith("_"):
            os.makedirs(destino_ant, exist_ok=True)
            os.replace(arq, os.path.join(destino_ant, nome))
    tam = pb.LIMITE_PADRAO * 10
    paginas = [pedidos[i:i + tam] for i in range(0, len(pedidos), tam)] or [[]]
    for n, fatia in enumerate(paginas, start=1):
        meta = {"modo": "completa", "pagina_atual": n, "has_more": n < len(paginas)}
        vc.gravar_json(os.path.join(pasta, f"csv-p{n:02d}.json"), fontes.pagina_interna(fatia, arquivo_csv.NOME, vc.MODO_PROTEGIDO, **meta))
    privado.gravar_pessoas(pessoas, projeto)
    todos, info = vc.ler_pedidos(pasta, cfg.get("situacoes_validas"), cfg.get("situacoes_canceladas"))
    estado = pb.ler_estado(estado_arq)
    estado.pop("coleta_em_andamento", None)
    datas = [p["data"] for p in todos]
    estado.update({"ultima_atualizacao": hoje.isoformat(), "ultima_varredura_completa": hoje.isoformat(), "filtros": {},
                   "pedidos_guardados": info["pedidos"], "data_do_pedido_mais_novo": max(datas).isoformat() if datas else None,
                   "ultima_coleta": {"modo": "importacao de csv", "arquivos": len(arquivos), "registros": len(pedidos)}})
    vc.gravar_json(estado_arq, estado)
    if movidos:
        avisos.append(f"{vc.plural(movidos, 'página antiga, com nome de cliente, foi guardada', 'páginas antigas, com nome de cliente, foram guardadas')} na pasta privado.")
    return {"arquivos_importados": len(arquivos), "pedidos_guardados": info["pedidos"], "validos": info["validos"],
            "cancelados": info["cancelados"], "repetidos_removidos": info["duplicados_removidos"],
            "situacoes_que_nao_contaram": info["ignorados_por_situacao"],
            "data_do_pedido_mais_novo": estado["data_do_pedido_mais_novo"], "clientes_novos": len(pessoas["pessoas"]) - antes,
            "clientes_guardados": len(pessoas["pessoas"]), "pedidos_de_clientes_excluidos": contagem["de_clientes_excluidos"],
            "avisos": avisos + info["avisos"]}


def _mostrar(r: dict, em_json: bool, linhas: list):
    if em_json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    print("\n".join(linhas))
    for a in r.get("avisos", []):
        print(f"AVISO: {a}")


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Atualiza os pedidos no modo protegido. O computador lê o Bling (ou um CSV) e separa os dados:\n"
                     "nome, telefone, e-mail e cidade vão para a pasta privado; em dados/pedidos/ fica só o código do\n"
                     "cliente. A saída mostra só contagens e datas."),
        epilog=("Exemplos:\n"
                "  python3 scripts/atualizar_pedidos.py ler --base base/base-de-acompanhamento.xlsx\n"
                "  python3 scripts/atualizar_pedidos.py ler --base base/base-de-acompanhamento.xlsx --completa\n"
                "  python3 scripts/atualizar_pedidos.py importar-csv --base base/base-de-acompanhamento.xlsx\n"
                "Antes da primeira leitura, a pessoa conecta o Bling no terminal dela: python3 scripts/conectar_bling.py"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--base", required=True, metavar="ARQUIVO.xlsx", help="base de acompanhamento (a janela, as situações e o modo vêm da aba Config)")
    comum.add_argument("--hoje", metavar="DATA", help="data de referência (padrão: hoje em Brasília)")
    comum.add_argument("--pasta", default=pb.PASTA_PADRAO, metavar="PASTA", help=f"pasta das páginas de pedidos (padrão: {pb.PASTA_PADRAO})")
    comum.add_argument("--estado", default=pb.ESTADO_PADRAO, metavar="ARQUIVO.json", help=f"arquivo de controle (padrão: {pb.ESTADO_PADRAO})")
    comum.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")

    sp = sub.add_parser("ler", parents=[comum], help="lê os pedidos do Bling pela API, no computador")
    sp.add_argument("--completa", action="store_true", help="refaz a varredura completa da janela")
    sp.add_argument("--id-vendedor", metavar="NÚMERO", help="opcional: só os pedidos deste vendedor (idVendedor do Bling)")
    sp.add_argument("--id-loja", metavar="NÚMERO", help="opcional: só os pedidos desta loja de origem (idLoja do Bling)")
    sp.add_argument("--limite", type=int, default=pb.LIMITE_PADRAO, metavar="N", help=f"registros por página (padrão e máximo: {pb.LIMITE_PADRAO})")
    sp.add_argument("--contatos", type=int, default=CONTATOS_POR_LEITURA, metavar="N",
                    help=f"quantos clientes novos têm telefone, e-mail e cidade buscados nesta leitura (padrão: {CONTATOS_POR_LEITURA}; 0 desliga)")

    sp = sub.add_parser("importar-csv", parents=[comum], help="converte um CSV exportado (em privado/importar) em pedidos com código")
    sp.add_argument("--arquivo", nargs="+", metavar="ARQUIVO.csv", help="CSV a importar (padrão: todos os .csv de privado/importar)")
    for campo, opcao in (("data", "--col-data"), ("total", "--col-total"), ("cliente", "--col-cliente"),
                         ("contato_id", "--col-contato-id"), ("situacao", "--col-situacao"), ("id", "--col-id"),
                         ("telefone", "--col-telefone"), ("cidade", "--col-cidade")):
        sp.add_argument(opcao, dest="col_" + campo, metavar="NOME", help=f"nome da coluna de {campo.replace('_', ' ')} no CSV")

    args = p.parse_args(argv)
    hoje = pb._data_hoje(args.hoje)
    if args.comando == "ler":
        r = ler(args.base, args.pasta, args.estado, hoje, args.completa, args.id_vendedor, args.id_loja, args.limite, args.contatos)
        mais_novo = vc.fmt_data(vc.ler_data(r["data_do_pedido_mais_novo"])) if r["data_do_pedido_mais_novo"] else "nenhum"
        _mostrar(r, args.json, [
            f"Leitura protegida terminada ({'varredura completa' if r['modo'] == 'completa' else 'só o que é novo'}): "
            f"{vc.plural(r['paginas_lidas'], 'página', 'páginas')}, {vc.plural(r['registros_lidos_agora'], 'registro lido', 'registros lidos')} agora.",
            f"Pedidos guardados: {r['pedidos_guardados']} ({r['validos']} válidos, {r['cancelados']} cancelados, "
            f"{r['repetidos_removidos']} repetidos removidos). Pedido mais novo: {mais_novo}.",
            f"Clientes: {r['clientes_guardados']} guardados na pasta privado ({r['clientes_novos']} novos nesta leitura). "
            "Nos arquivos que o agente lê, só o código.",
        ] + ([f"Telefone e cidade: {r['contatos_lidos']} clientes lidos agora, {r['contatos_que_faltam']} ficam para as próximas atualizações."]
             if r["contatos_lidos"] or r["contatos_que_faltam"] else []))
        return 0
    mapa = {campo: getattr(args, "col_" + campo) for campo in ("data", "total", "cliente", "contato_id", "situacao", "id", "telefone", "cidade")
            if getattr(args, "col_" + campo)}
    r = importar_csv(args.base, args.pasta, args.estado, hoje, args.arquivo or [], mapa)
    _mostrar(r, args.json, [
        f"Importação protegida terminada: {vc.plural(r['arquivos_importados'], 'arquivo', 'arquivos')}.",
        f"Pedidos guardados: {r['pedidos_guardados']} ({r['validos']} válidos, {r['cancelados']} cancelados).",
        f"Clientes: {r['clientes_guardados']} guardados na pasta privado ({r['clientes_novos']} novos). Nos arquivos que o agente lê, só o código.",
    ])
    return 0


if __name__ == "__main__":
    vc.executar(principal)
