#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
meu_dia.py: gera a tela Meu dia (saidas/meu-dia.html) a partir do plano do dia.

A tela é o protótipo aprovado (scripts/meu_dia_modelo.html). Este script troca só o objeto de dados embutido
(o que fica entre as marcas /*PLANO*/ e /*FIM-PLANO*/) pelo plano que o plano_do_dia.py gravou. Nada mais muda.

Modo simples: grava a tela sem senha.
Modo protegido: só na memória do computador, troca cada código de cliente (C0042) por "Nome (C0042)", põe o
telefone e a cidade da pasta privado na ficha e preenche o {nome} das mensagens; depois cifra a página com a
mesma senha e o mesmo mecanismo do painel (painel_senha.py, AES-GCM de 256 bits) e grava só a versão cifrada,
com a tela de senha que decifra no navegador, sem internet. Nenhuma cópia em texto claro vai para o disco.
A saída no terminal não traz nome, telefone, e-mail nem cidade.

A tela guarda o estado do dia no navegador (localStorage, chaves com o prefixo vendas-em-dia:meu-dia:), só com
referências (número da ação, id do item). Ela não grava na base e não envia nada: o único jeito de o dado sair
é o botão Copiar.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import vendas_core as vc  # noqa: E402
import plano_do_dia  # noqa: E402

MODELO = os.path.join(AQUI, "meu_dia_modelo.html")
SAIDA_PADRAO = os.path.join("saidas", "meu-dia.html")
BASE_PADRAO = os.path.join("base", "base-de-acompanhamento.xlsx")
MARCA_INICIO, MARCA_FIM = "/*PLANO*/", "/*FIM-PLANO*/"
MARCADOR = "{nome}"
RE_CODIGO = re.compile(r"\bC\d{4,}\b")
# campos que não são texto de cliente: ficam como estão
CHAVES_TECNICAS = {"id", "inicio", "fim", "ate", "categoria", "tipo", "prioridade", "estado", "data", "gerado_em", "hora", "modo",
                   "telefone", "cidade"}
TELA_TITULOS = (("<title>Painel protegido</title>", "<title>Meu dia protegido</title>"),
                ("<h1>Painel do dia: protegido por senha</h1>", "<h1>Meu dia: protegido por senha</h1>"),
                ('<button type="submit">Abrir o painel</button>', '<button type="submit">Abrir o meu dia</button>'))


# --------------------------------------------------------------------------- embutir o plano

def plano_em_js(plano: dict) -> str:
    """JSON que nunca fecha a tag de script nem abre comentário: /, <, >, & e os separadores de linha viram escape."""
    texto = json.dumps(plano, ensure_ascii=False, separators=(",", ":"))
    for a, b in (("/", "\\/"), ("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        texto = texto.replace(a, b)
    return texto


def ler_modelo(caminho: str = MODELO) -> str:
    try:
        with open(caminho, encoding="utf-8") as f:
            modelo = f.read()
    except OSError:
        raise vc.ErroVendas("Não encontrei o modelo da tela Meu dia (scripts/meu_dia_modelo.html). Chame a Lumina.") from None
    if modelo.count(MARCA_INICIO) != 1 or modelo.count(MARCA_FIM) != 1 or modelo.index(MARCA_INICIO) > modelo.index(MARCA_FIM):
        raise vc.ErroVendas("O modelo da tela Meu dia está sem as marcas do plano. Nenhuma tela foi gerada. Chame a Lumina.")
    return modelo


def montar_html(plano: dict, modelo: str) -> str:
    ini = modelo.index(MARCA_INICIO) + len(MARCA_INICIO)
    fim = modelo.index(MARCA_FIM)
    return modelo[:ini] + plano_em_js(plano) + modelo[fim:]


def conferir_plano(plano) -> dict:
    if not isinstance(plano, dict) or not isinstance(plano.get("blocos"), list):
        raise vc.ErroVendas("O plano do dia não está no formato esperado. Monte o plano de novo com o plano_do_dia.py.")
    for campo in ("data", "gerado_em", "jornada"):
        if not plano.get(campo):
            raise vc.ErroVendas(f'O plano do dia está sem o campo "{campo}". Monte o plano de novo com o plano_do_dia.py.')
    return plano


def ler_plano(caminho: str) -> dict:
    try:
        with open(caminho, encoding="utf-8-sig") as f:
            return conferir_plano(json.load(f))
    except FileNotFoundError:
        raise vc.ErroVendas("Não encontrei o plano do dia. Monte o plano antes com o plano_do_dia.py montar.") from None
    except (OSError, ValueError):
        raise vc.ErroVendas("O plano do dia está com problema e não pôde ser lido. Monte o plano de novo.") from None


def acoes(plano: dict):
    for b in plano["blocos"]:
        if not isinstance(b, dict):
            continue
        itens = b.get("itens") if isinstance(b.get("itens"), list) and b.get("itens") else [b]
        for it in itens:
            if isinstance(it, dict):
                yield b, it


# --------------------------------------------------------------------------- nomes, só na memória (modo protegido)

def _codigo_do_item(it: dict) -> str:
    titulo = str(it.get("titulo") or "").strip()
    if RE_CODIGO.fullmatch(titulo):
        return titulo
    m = re.search(r"-(C\d{4,})$", str(it.get("id") or ""))
    return m.group(1) if m else ""


def com_nomes(plano: dict, pessoas, cfg: dict) -> dict:
    """Cópia do plano com os nomes no lugar dos códigos. Nada disso é gravado no disco."""
    novo = copy.deepcopy(plano)

    def troca_texto(texto: str) -> str:
        return RE_CODIGO.sub(lambda m: pessoas.rotulo(m.group(0)) if m.group(0) in pessoas.p else m.group(0), texto)

    def anda(obj):
        if isinstance(obj, list):
            return [anda(x) for x in obj]
        if isinstance(obj, dict):
            return {k: (v if k in CHAVES_TECNICAS else anda(v)) for k, v in obj.items()}
        return troca_texto(obj) if isinstance(obj, str) else obj

    for _, it in acoes(novo):
        codigo = _codigo_do_item(it)
        conhecido = codigo in pessoas.p
        msg = it.get("mensagem")
        if isinstance(msg, dict) and isinstance(msg.get("texto"), str) and MARCADOR in msg["texto"]:
            nome = pessoas.nome(codigo) if conhecido else ""
            if nome:
                msg["texto"] = msg["texto"].replace(MARCADOR, nome)
        if conhecido:
            detalhe = it.get("detalhe") if isinstance(it.get("detalhe"), dict) else {}
            for campo, chave in (("telefone", "mostrar_telefone"), ("cidade", "mostrar_cidade")):
                valor = pessoas.campo(codigo, campo)
                if valor and cfg.get(chave, True):
                    detalhe[campo] = valor
            if detalhe:
                it["detalhe"] = detalhe
    return anda(novo)


def sem_marcador(plano: dict) -> dict:
    """Modo simples: o {nome} que sobrou na mensagem vira o nome que está no próprio item."""
    novo = copy.deepcopy(plano)
    for _, it in acoes(novo):
        msg = it.get("mensagem")
        if isinstance(msg, dict) and isinstance(msg.get("texto"), str) and MARCADOR in msg["texto"] and it.get("titulo"):
            msg["texto"] = msg["texto"].replace(MARCADOR, str(it["titulo"]))
    return novo


# --------------------------------------------------------------------------- gravar

def modo_do_projeto(projeto: str, base: str) -> str:
    try:
        return vc.modo_da_base(os.path.join(projeto, base) if not os.path.isabs(base) else base)
    except Exception:
        return vc.MODO_PROTEGIDO if os.path.isdir(os.path.join(projeto, "privado")) else vc.MODO_SIMPLES


def gravar_simples(caminho: str, conteudo: str):
    pasta = os.path.dirname(os.path.abspath(caminho))
    os.makedirs(pasta, exist_ok=True)
    provisorio = os.path.join(pasta, "_" + os.path.basename(caminho) + ".novo")
    try:
        with open(provisorio, "w", encoding="utf-8") as f:
            f.write(conteudo)
        os.replace(provisorio, caminho)
    finally:
        if os.path.exists(provisorio):
            os.remove(provisorio)


def tela_de_senha(pacote: dict, gerado: str) -> str:
    import painel_protegido
    pagina = painel_protegido.pagina_cifrada(pacote, gerado)
    for antes, depois in TELA_TITULOS:
        pagina = pagina.replace(antes, depois)
    return pagina


def gerar(opcoes: dict, projeto: str = ".") -> dict:
    plano = ler_plano(opcoes["plano"])
    modelo = ler_modelo(opcoes.get("modelo") or MODELO)
    modo = opcoes.get("modo") or modo_do_projeto(projeto, opcoes.get("base") or BASE_PADRAO)
    saida = opcoes.get("saida") or SAIDA_PADRAO
    cfg = plano_do_dia.ler_config_painel(opcoes.get("config") or os.path.join(projeto, plano_do_dia.CONFIG_PAINEL))
    info = {"saida": os.path.abspath(saida), "modo": modo, "acoes": sum(1 for _ in acoes(plano)), "clientes_com_nome": 0,
            "codigos_sem_nome": 0}
    limpeza = plano_do_dia.Limpeza()
    if modo == vc.MODO_PROTEGIDO:
        import painel_protegido
        import painel_senha
        import privado
        painel_senha._cripto()                      # sem a biblioteca, para aqui
        chave = painel_senha.ler_chave(projeto)     # sem senha definida, para aqui
        pessoas = painel_protegido.Pessoas(privado.ler_pessoas(projeto))
        cheio = limpeza.tudo(com_nomes(plano, pessoas, cfg))
        html = montar_html(cheio, modelo)
        pacote = painel_senha.cifrar(html, chave)
        d = vc.ler_data(plano["data"])
        painel_protegido.gravar_cifrado(saida, tela_de_senha(pacote, f"{vc.fmt_data(d)} às {plano['gerado_em']}"))
        info["clientes_com_nome"], info["codigos_sem_nome"] = len(pessoas.usados), len(pessoas.sem_nome)
    else:
        gravar_simples(saida, montar_html(limpeza.tudo(sem_marcador(plano)), modelo))
    info["documentos_omitidos"] = limpeza.omitidos
    return info


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Gera a tela Meu dia (saidas/meu-dia.html) a partir do plano do dia. No modo protegido, os nomes entram\n"
                     "só na memória e o arquivo sai cifrado, com a senha do painel. No modo simples, sai sem senha."),
        epilog=("Exemplo:\n"
                "  python3 scripts/meu_dia.py --plano saidas/plano-do-dia-2026-12-03.json\n"
                "O modo vem da base (linha modo_dados da aba Config). Para abrir: dois cliques em saidas/meu-dia.html."),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--plano", metavar="ARQUIVO.json", required=True, help="plano do dia, saída do plano_do_dia.py montar")
    p.add_argument("--saida", metavar="ARQUIVO.html", default=SAIDA_PADRAO, help=f"onde gravar a tela (padrão: {SAIDA_PADRAO})")
    p.add_argument("--base", metavar="ARQUIVO.xlsx", default=BASE_PADRAO, help="base de acompanhamento, de onde vem o modo")
    p.add_argument("--modo", choices=(vc.MODO_PROTEGIDO, vc.MODO_SIMPLES), help="força o modo (padrão: o da base)")
    p.add_argument("--config", metavar="ARQUIVO.json", help="aparência do painel (mostrar telefone e cidade)")
    p.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto, onde fica a pasta privado (padrão: a atual)")
    args = p.parse_args(argv)
    r = gerar({k: v for k, v in vars(args).items() if k != "projeto"}, args.projeto)
    print(f"Meu dia gravado em: {r['saida']}")
    print(f"{vc.plural(r['acoes'], 'ação', 'ações')} no plano.")
    if r["modo"] == vc.MODO_PROTEGIDO:
        print("Ele só abre com a senha do painel. O arquivo guarda a tela cifrada: sem a senha, não mostra nada.")
        if r["codigos_sem_nome"]:
            print(f"Atenção: {vc.plural(r['codigos_sem_nome'], 'código de cliente não tem nome', 'códigos de cliente não têm nome')} "
                  "na pasta privado e apareceu só como código. Atualize os pedidos ou chame a Lumina.")
    else:
        print("Modo simples: a tela abre sem senha.")
    if r["documentos_omitidos"]:
        print("Atenção: um número com formato de CPF ou CNPJ foi omitido da tela. Avise a Lumina.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
