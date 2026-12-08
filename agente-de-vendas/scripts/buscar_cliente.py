#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
buscar_cliente.py: acha o código de um cliente (C0042) pelo nome ou pelo telefone, no modo protegido.

  procurar   procura por um trecho do nome ou do telefone. A saída é SÓ o código (ou os códigos),
             nunca o nome, o telefone, o e-mail ou a cidade. É assim que o agente usa.
             A própria pessoa, no terminal dela, pode pedir --mostrar-nomes para conferir quem é quem.
  novo       cadastra um cliente que não veio do Bling (por exemplo, um contato novo) e devolve o código.

Atenção, com honestidade: o nome que o vendedor escreve na conversa, e que o agente repassa a este
script, passa pelo modelo de IA. O que este script garante é que a resposta volta só com o código
e que nenhum outro dado do cliente sai daqui.

Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import privado  # noqa: E402

MAXIMO = 10


def procurar(projeto: str, nome: str = "", telefone: str = "") -> list:
    if not str(nome or "").strip() and not "".join(c for c in str(telefone or "") if c.isdigit()):
        raise vc.ErroVendas("Diga um trecho do nome (--nome) ou do telefone (--telefone) para procurar.")
    if nome and len(vc.normalizar_texto(nome)) < 3:
        raise vc.ErroVendas("Use pelo menos 3 letras do nome para procurar.")
    return privado.buscar(privado.ler_pessoas(projeto), nome, telefone)


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Acha o código de um cliente (C0042) pelo nome ou pelo telefone, no modo protegido.\n"
                     "A resposta traz só o código: nome, telefone, e-mail e cidade nunca saem daqui."),
        epilog=("Exemplos:\n"
                '  python3 scripts/buscar_cliente.py procurar --nome "aurora"\n'
                '  python3 scripts/buscar_cliente.py procurar --telefone "98765"\n'
                '  python3 scripts/buscar_cliente.py novo --nome "Loja Nova" --telefone "(11) 90000-0000"'),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto (padrão: a atual)")
    comum.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")
    sp = sub.add_parser("procurar", parents=[comum], help="procura pelo nome ou pelo telefone e devolve só o código")
    sp.add_argument("--nome", default="", metavar="TRECHO", help="um trecho do nome do cliente (sem acento e sem maiúscula também vale)")
    sp.add_argument("--telefone", default="", metavar="NÚMEROS", help="um trecho do telefone")
    sp.add_argument("--mostrar-nomes", action="store_true",
                    help="só para a pessoa, no terminal dela: mostra o nome ao lado do código. O agente não usa")
    sp = sub.add_parser("novo", parents=[comum], help="cadastra um cliente que não veio do Bling e devolve o código")
    sp.add_argument("--nome", required=True, metavar="NOME", help="nome do cliente ou da loja")
    sp.add_argument("--telefone", default="", metavar="TELEFONE", help="telefone (opcional)")
    sp.add_argument("--cidade", default="", metavar="CIDADE", help="cidade (opcional)")
    args = p.parse_args(argv)

    if args.comando == "novo":
        vc.recusar_documento(args.nome + " " + args.telefone + " " + args.cidade, "nome, telefone ou cidade")
        dados = privado.ler_pessoas(args.projeto)
        ja = privado.buscar(dados, args.nome)
        codigo = privado.pessoa_nova_manual(dados, args.nome, telefone=args.telefone, cidade=args.cidade)
        privado.gravar_pessoas(dados, args.projeto)
        r = {"codigo": codigo, "parecidos": [c for c in ja if c != codigo][:MAXIMO]}
        if args.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            print(f"Cliente cadastrado com o código {codigo}. O nome ficou só na pasta privado.")
            if r["parecidos"]:
                print(f"Atenção: já havia cliente com nome parecido: {', '.join(r['parecidos'])}. Confira no painel se não é o mesmo.")
        return 0

    codigos = procurar(args.projeto, args.nome, args.telefone)
    if args.mostrar_nomes:
        privado.exigir_pessoa_no_terminal("mostrar nomes de clientes")
        pessoas = privado.ler_pessoas(args.projeto)["pessoas"]
        for c in codigos[:MAXIMO * 3]:
            print(f"{c}  {pessoas[c].get('nome', '')}")
        if not codigos:
            print("Nenhum cliente encontrado.")
        return 0
    r = {"encontrados": len(codigos), "codigos": codigos[:MAXIMO]}
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    elif not codigos:
        print("Nenhum cliente encontrado com esse trecho.")
    elif len(codigos) == 1:
        print(f"1 cliente encontrado: {codigos[0]}.")
    else:
        mais = f" (mostrando os {MAXIMO} primeiros)" if len(codigos) > MAXIMO else ""
        print(f"{len(codigos)} clientes encontrados{mais}: {', '.join(codigos[:MAXIMO])}. "
              "Peça para o vendedor conferir no painel qual é.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
