#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Programa de teste: roda o caminho do modo protegido como se fosse o painel.py, para as REGRAS FIXAS do painel
valerem também sobre o conteúdo decifrado.

Recebe as mesmas opções do painel.py (é assim que testes/test_painel_regras.py roda qualquer painel), e:
  1. troca, nos arquivos de entrada, o cliente com código numérico pelo código do modo protegido (7101 vira C7101)
     e guarda o nome numa pasta privado de teste, como o atualizar_pedidos.py faria;
  2. define uma senha de teste (com poucas iterações, só para o teste ser rápido);
  3. roda o painel_protegido.py, que grava o painel cifrado;
  4. decifra com a senha de teste, do mesmo jeito que o navegador, e põe o conteúdo decifrado em saidas/painel.html,
     para as regras olharem.

Só existe para os testes, sempre numa pasta temporária que o teste apaga. Dados fictícios.
"""
import json
import os
import re
import sys

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
sys.path.insert(0, SCRIPTS)
import painel_protegido  # noqa: E402
import painel_senha  # noqa: E402
import privado  # noqa: E402
import vendas_core as vc  # noqa: E402

SENHA = "senha-de-teste-das-regras"
ENTRADAS = ("--lista", "--placar", "--agenda", "--resumo", "--mensagens", "--para-saber")


def proteger(obj, pessoas):
    if isinstance(obj, list):
        return [proteger(x, pessoas) for x in obj]
    if not isinstance(obj, dict):
        return obj
    saida = {k: proteger(v, pessoas) for k, v in obj.items()}
    cid, nome = obj.get("contato_id"), obj.get("cliente")
    if isinstance(cid, str) and re.fullmatch(r"\d{4,}", cid) and isinstance(nome, str) and nome.strip():
        codigo = "C" + cid
        pessoa = pessoas["pessoas"].setdefault(codigo, {"nome": nome})
        for campo in ("telefone", "cidade"):
            if isinstance(obj.get(campo), str) and obj[campo]:
                pessoa[campo] = obj[campo]
        saida["contato_id"] = saida["cliente"] = codigo
    return saida


def main():
    args = sys.argv[1:]
    pessoas = privado.pessoas_vazias()
    for i, a in enumerate(args[:-1]):
        if a in ENTRADAS and os.path.isfile(args[i + 1]):
            try:
                with open(args[i + 1], encoding="utf-8") as f:
                    dados = json.load(f)
            except (OSError, ValueError):
                continue   # entrada quebrada fica como está: o painel mostra o aviso
            with open(args[i + 1], "w", encoding="utf-8") as f:
                json.dump(proteger(dados, pessoas), f, ensure_ascii=False)
    privado.gravar_pessoas(pessoas, ".")
    painel_senha.gravar_chave(".", painel_senha.nova_chave(SENHA, iteracoes=1000))
    try:
        painel_protegido.principal(args)
    except vc.ErroVendas as e:
        print(f"ERRO: {e}", file=sys.stderr)
        sys.exit(2)
    saida = os.path.join("saidas", "painel.html")
    with open(saida, encoding="utf-8") as f:
        cifrado = f.read()
    pacote = json.loads(re.search(r'<script type="application/json" id="dados-cifrados">(.*?)</script>', cifrado, re.S).group(1))
    with open(saida, "w", encoding="utf-8") as f:
        f.write(painel_senha.decifrar(pacote, SENHA))


if __name__ == "__main__":
    main()
