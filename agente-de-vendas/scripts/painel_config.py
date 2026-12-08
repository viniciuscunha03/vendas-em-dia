#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel_config.py: muda a aparência do painel sem tocar no código.

Grava o arquivo painel/config.json, que o painel.py lê. Cada mudança é de uma opção por vez,
conferida antes de gravar, e fica anotada em painel/historico-config.jsonl, para dar para voltar.
Ninguém edita o config.json à mão: nem o agente, nem o vendedor.

Comandos:
  ver       mostra a configuração de agora e o que cada opção faz
  mudar     muda UMA opção (o valor é conferido; valor que não vale é recusado e nada muda)
  desfazer  volta à configuração de antes da última mudança
  padrao    volta à aparência de fábrica

Este script não mexe em dado de cliente, não faz conta e não muda o código do painel.
Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import resumo_periodo  # noqa: E402

CONFIG_PADRAO = os.path.join("painel", "config.json")
NOME_DO_HISTORICO = "historico-config.jsonl"


def _painel():
    """O painel.py é o dono das regras de cada opção. Se ele não abre, nada é mudado."""
    try:
        import painel
        return painel
    except Exception:
        raise vc.ErroVendas("Não consegui abrir o programa do painel para conferir a opção. Nada foi mudado. "
                            "Se o painel está em mudança, termine ou desfaça a mudança antes.") from None


def _so_o_que_mudou(p, cfg: dict) -> dict:
    """Guarda no arquivo só o que é diferente do padrão."""
    padrao = p.config_padrao()
    return {k: v for k, v in cfg.items() if padrao.get(k) != v}


def _ler(p, caminho: str):
    """Devolve (configuração completa, avisos, existe)."""
    existe = os.path.isfile(caminho)
    cfg, avisos = p.ler_config(caminho)
    return cfg, avisos, existe


def _gravar(caminho: str, dados: dict):
    pasta = os.path.dirname(os.path.abspath(caminho))
    try:
        os.makedirs(pasta, exist_ok=True)
        provisorio = caminho + ".novo"
        with open(provisorio, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(provisorio, caminho)
    except OSError as erro:
        raise vc.ErroVendas(f'Não consegui gravar a configuração do painel em "{caminho}": {erro.strerror}. Nada foi mudado.') from None


def _historico(caminho_config: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(caminho_config)), NOME_DO_HISTORICO)


def _ler_historico(caminho_config: str) -> list:
    linhas = []
    try:
        with open(_historico(caminho_config), encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    item = json.loads(linha)
                except ValueError:
                    continue
                if isinstance(item, dict):
                    linhas.append(item)
    except FileNotFoundError:
        pass
    except OSError as erro:
        raise vc.ErroVendas(f"Não consegui ler o histórico da configuração do painel: {erro.strerror}.") from None
    return linhas


def _anotar(caminho_config: str, item: dict):
    item = dict(item, quando=resumo_periodo.agora_brasilia().strftime("%Y-%m-%d %H:%M:%S"))
    try:
        os.makedirs(os.path.dirname(_historico(caminho_config)), exist_ok=True)
        with open(_historico(caminho_config), "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")
    except OSError as erro:
        raise vc.ErroVendas(f"Não consegui anotar a mudança no histórico: {erro.strerror}.") from None


def _mostra(valor) -> str:
    if valor is True:
        return "sim"
    if valor is False:
        return "nao"
    if isinstance(valor, list):
        return ", ".join(str(v) for v in valor) if valor else "(vazio)"
    return str(valor) if valor != "" else "(de fábrica)"


def cmd_ver(args):
    p = _painel()
    cfg, avisos, existe = _ler(p, args.config)
    padrao = p.config_padrao()
    if args.json:
        print(json.dumps({"arquivo": args.config, "existe": existe, "configuracao": cfg,
                          "diferente_do_padrao": _so_o_que_mudou(p, cfg), "avisos": avisos,
                          "opcoes": p.chaves_da_config()}, ensure_ascii=False, indent=2))
        return 0
    mudou = _so_o_que_mudou(p, cfg)
    if not mudou:
        print("O painel está com a aparência de fábrica.")
    else:
        print("O que está diferente da aparência de fábrica:")
        for k, v in mudou.items():
            print(f"  {k}: {_mostra(v)} (de fábrica: {_mostra(padrao[k])})")
    for a in avisos:
        print("Atenção: " + a)
    print("\nOpções que podem ser mudadas, uma por vez:")
    for k, explicacao in p.chaves_da_config().items():
        print(f"  {k} = {_mostra(cfg[k])}\n      {explicacao}")
    return 0


def cmd_mudar(args):
    p = _painel()
    chave = args.chave.strip()
    try:
        novo = p.validar_chave(chave, args.valor)
    except ValueError as erro:
        if chave not in p.chaves_da_config():
            raise vc.ErroVendas(f'A opção "{chave}" não existe no painel. Nada foi mudado. '
                                "Para ver as opções, use o comando ver.") from None
        raise vc.ErroVendas(f'O valor "{args.valor}" não vale para a opção "{chave}": {erro}. Nada foi mudado.') from None
    cfg, avisos, _ = _ler(p, args.config)
    if chave == p.CHAVE_EVOLUCAO and novo and not cfg[chave] and not args.pela_lumina:
        raise vc.ErroVendas("Quem liga de novo a evolução do painel pelo agente é a Lumina. Nada foi mudado.")
    antes = _so_o_que_mudou(p, cfg)
    if cfg[chave] == novo and not avisos:
        print(f'A opção "{chave}" já está com o valor {_mostra(novo)}. Nada foi mudado.')
        return 0
    anterior = cfg[chave]
    cfg[chave] = novo
    depois = _so_o_que_mudou(p, cfg)
    _gravar(args.config, depois)
    _anotar(args.config, {"comando": "mudar", "chave": chave, "antes": antes, "depois": depois})
    print(f'Mudei a opção "{chave}": de {_mostra(anterior)} para {_mostra(novo)}.')
    if avisos:
        print("O arquivo de configuração tinha valor que não valia. Esses pontos voltaram ao padrão.")
    print("Para ver como ficou, monte o painel de novo. Para voltar atrás, use o comando desfazer.")
    return 0


def cmd_desfazer(args):
    p = _painel()
    historico = _ler_historico(args.config)
    desfeitas = {h.get("desfez") for h in historico if h.get("comando") == "desfazer"}
    alvo = None
    for i in range(len(historico) - 1, -1, -1):
        if historico[i].get("comando") in ("mudar", "padrao") and i not in desfeitas and isinstance(historico[i].get("antes"), dict):
            alvo = i
            break
    if alvo is None:
        print("Não há mudança para desfazer. A configuração ficou como está.")
        return 0
    cfg_antes, _ = p.normalizar_config(historico[alvo]["antes"])
    atual, _, _ = _ler(p, args.config)
    # a chave de evolução do painel nunca é religada por um desfazer
    if not atual[p.CHAVE_EVOLUCAO]:
        cfg_antes[p.CHAVE_EVOLUCAO] = False
    depois = _so_o_que_mudou(p, cfg_antes)
    _gravar(args.config, depois)
    _anotar(args.config, {"comando": "desfazer", "desfez": alvo, "antes": _so_o_que_mudou(p, atual), "depois": depois})
    feito = historico[alvo]
    oque = f'a mudança da opção "{feito.get("chave")}"' if feito.get("comando") == "mudar" else "a volta à aparência de fábrica"
    print(f"Desfiz {oque}. A configuração voltou a ser a de antes dela.")
    print("Para ver como ficou, monte o painel de novo.")
    return 0


def cmd_padrao(args):
    p = _painel()
    cfg, _, _ = _ler(p, args.config)
    antes = _so_o_que_mudou(p, cfg)
    novo = p.config_padrao()
    novo[p.CHAVE_EVOLUCAO] = cfg[p.CHAVE_EVOLUCAO]   # voltar ao padrão não religa a evolução pelo agente
    depois = _so_o_que_mudou(p, novo)
    if antes == depois and os.path.isfile(args.config):
        print("O painel já está com a aparência de fábrica. Nada foi mudado.")
        return 0
    _gravar(args.config, depois)
    _anotar(args.config, {"comando": "padrao", "antes": antes, "depois": depois})
    print("O painel voltou à aparência de fábrica. Para voltar atrás, use o comando desfazer.")
    return 0


def principal(argv=None):
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--config", metavar="ARQUIVO.json", default=CONFIG_PADRAO,
                       help=f"arquivo de configuração do painel (padrão: {CONFIG_PADRAO})")
    p = argparse.ArgumentParser(
        description=("Muda a aparência do painel sem tocar no código: blocos, ordem, cor, letra, títulos e impressão.\n"
                     "Uma opção por vez, conferida antes de gravar. Toda mudança dá para desfazer."),
        epilog=("Exemplos:\n"
                "  python3 scripts/painel_config.py ver\n"
                "  python3 scripts/painel_config.py mudar mostrar_telefone nao\n"
                "  python3 scripts/painel_config.py mudar ordem placar\n"
                "  python3 scripts/painel_config.py mudar cor azul\n"
                "  python3 scripts/painel_config.py mudar letra grande\n"
                '  python3 scripts/painel_config.py mudar titulo.contatos "Clientes de hoje"\n'
                "  python3 scripts/painel_config.py desfazer\n"
                "  python3 scripts/painel_config.py padrao\n"
                "\n"
                "Depois de mudar, monte o painel de novo para ver como ficou."),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", metavar="comando")
    sp = sub.add_parser("ver", parents=[comum], help="mostra a configuração de agora e o que cada opção faz")
    sp.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sp.set_defaults(func=cmd_ver)
    sp = sub.add_parser("mudar", parents=[comum], help="muda uma opção, depois de conferir o valor")
    sp.add_argument("chave", help="nome da opção, como aparece no comando ver")
    sp.add_argument("valor", help="valor novo. Para lista, separe por vírgula")
    sp.add_argument("--pela-lumina", action="store_true",
                    help="só a Lumina usa: permite ligar de novo a evolução do painel pelo agente")
    sp.set_defaults(func=cmd_mudar)
    sp = sub.add_parser("desfazer", parents=[comum], help="volta à configuração de antes da última mudança")
    sp.set_defaults(func=cmd_desfazer)
    sp = sub.add_parser("padrao", parents=[comum], help="volta à aparência de fábrica")
    sp.set_defaults(func=cmd_padrao)
    args = p.parse_args(argv)
    if not args.comando:
        p.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    vc.executar(principal)
