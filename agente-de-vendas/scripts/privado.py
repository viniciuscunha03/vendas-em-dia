#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
privado.py: a pasta privado/, o único lugar onde ficam os dados que identificam uma pessoa.

No modo protegido, tudo que identifica um cliente (nome, telefone, e-mail, cidade) fica em
privado/pessoas.json, só no computador da empresa. Cada cliente ganha um código interno que
não muda (C0001, C0002...). Os outros arquivos do projeto, e toda saída de script, usam só o código.

O que fica em privado/:
  pessoas.json             código -> nome, tipo de pessoa, telefone, e-mail e cidade
  excluidos.json           marcas sem nome (HMAC) de clientes que pediram exclusão, para não voltarem na próxima leitura
  bling-credenciais.json   chaves do aplicativo do Bling e tokens (gravado pelo conectar_bling.py)
  painel-chave.json        o necessário para cifrar o painel (gravado pelo painel_senha.py)
  importar/                arquivos CSV exportados de outro sistema, antes de virar pedidos com código
  do-modo-simples/         páginas antigas, com nome, guardadas quando a empresa passa do modo simples para o protegido

O documento (CPF ou CNPJ) não é guardado em lugar nenhum.

A pasta é criada com permissão só para o usuário do computador (0700) e os arquivos com 0600.
No Windows essas permissões não se aplicam do mesmo jeito: lá a proteção vem da conta do usuário.
Em qualquer sistema, quem protege a pasta com o computador desligado, perdido ou roubado é a
criptografia de disco (BitLocker ou FileVault). Este módulo não é um cofre.

O agente de IA não lê esta pasta: o .claude/settings.json do projeto nega a leitura e a edição.
Os scripts leem, e nenhuma saída de script mostra nome, telefone, e-mail ou cidade.

Só usa a biblioteca padrão do Python e o vendas_core.py.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import stat
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import fontes  # noqa: E402

PASTA = "privado"
ARQ_PESSOAS = "pessoas.json"
ARQ_EXCLUIDOS = "excluidos.json"
ARQ_CREDENCIAIS = "bling-credenciais.json"
ARQ_CHAVE_DO_PAINEL = "painel-chave.json"
PASTA_IMPORTAR = "importar"
PASTA_MODO_SIMPLES = "do-modo-simples"
CAMPOS_DA_PESSOA = ("nome", "tipo_pessoa", "telefone", "email", "cidade")
VERSAO = 1


def caminho(*partes, projeto: str = ".") -> str:
    return os.path.join(projeto, PASTA, *partes)


def garantir_pasta(projeto: str = ".", *sub) -> str:
    """Cria privado/ (e uma subpasta, se pedida) só para o usuário do computador."""
    pasta = caminho(*sub, projeto=projeto)
    try:
        os.makedirs(pasta, mode=0o700, exist_ok=True)
        for p in (caminho(projeto=projeto), pasta):
            try:
                os.chmod(p, 0o700)
            except OSError:
                pass
    except OSError as e:
        raise vc.ErroVendas(f'Não consegui criar a pasta "{pasta}": {e.strerror}.') from None
    return pasta


def permissao_restrita(arquivo: str) -> bool:
    """Diz se o arquivo ou pasta só pode ser lido pelo dono (vale para Linux e macOS)."""
    if os.name == "nt":
        return True
    try:
        return stat.S_IMODE(os.stat(arquivo).st_mode) & 0o077 == 0
    except OSError:
        return False


def gravar_json(arquivo: str, dados: dict):
    """Grava um JSON em privado/ com permissão 0600, trocando o arquivo inteiro de uma vez."""
    pasta = os.path.dirname(os.path.abspath(arquivo))
    os.makedirs(pasta, mode=0o700, exist_ok=True)
    provisorio = arquivo + ".novo"
    try:
        fd = os.open(provisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=1)
            f.write("\n")
        try:
            os.chmod(provisorio, 0o600)
        except OSError:
            pass
        os.replace(provisorio, arquivo)
    except OSError as e:
        try:
            if os.path.exists(provisorio):
                os.remove(provisorio)
        except OSError:
            pass
        raise vc.ErroVendas(f'Não consegui gravar na pasta privado ({os.path.basename(arquivo)}): {e.strerror}.') from None


def ler_json(arquivo: str, o_que: str):
    """Lê um JSON de privado/. Devolve None se o arquivo não existe."""
    if not os.path.isfile(arquivo):
        return None
    try:
        with open(arquivo, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        raise vc.ErroVendas(
            f"O arquivo de {o_que} na pasta privado está com problema e não pôde ser lido. Chame a Lumina."
        ) from None
    if not isinstance(dados, dict):
        raise vc.ErroVendas(f"O arquivo de {o_que} na pasta privado não está no formato esperado. Chame a Lumina.")
    return dados


# ---------------------------------------------------------------------------
# Pessoas e códigos
# ---------------------------------------------------------------------------

def pessoas_vazias() -> dict:
    return {"versao": VERSAO, "proximo": 1, "pessoas": {}, "por_origem": {}}


def ler_pessoas(projeto: str = ".") -> dict:
    dados = ler_json(caminho(ARQ_PESSOAS, projeto=projeto), "pessoas")
    if dados is None:
        return pessoas_vazias()
    dados.setdefault("proximo", 1)
    dados.setdefault("pessoas", {})
    dados.setdefault("por_origem", {})
    return dados


def gravar_pessoas(dados: dict, projeto: str = "."):
    garantir_pasta(projeto)
    gravar_json(caminho(ARQ_PESSOAS, projeto=projeto), dados)


def chave_de_origem(origem: str, id_origem: str, nome: str = "") -> str:
    """Como um cliente é reconhecido de uma leitura para outra: pelo código no sistema de origem ou, sem ele, pelo nome."""
    if id_origem:
        return f"{origem}:{id_origem}"
    n = vc.normalizar_texto(nome)
    return f"{origem}:nome:{n}" if n else ""


def _novo_codigo(dados: dict) -> str:
    n = int(dados.get("proximo") or 1)
    while f"C{n:04d}" in dados["pessoas"]:
        n += 1
    dados["proximo"] = n + 1
    return f"C{n:04d}"


def registrar_pessoa(dados: dict, origem: str, cliente: dict, hoje: date = None) -> str:
    """Acha ou cria o código de um cliente e atualiza os dados dele. Devolve o código, ou "" se não há como identificar."""
    chave = chave_de_origem(origem, cliente.get("id_origem", ""), cliente.get("nome", ""))
    if not chave:
        return ""
    codigo = dados["por_origem"].get(chave)
    if not codigo or codigo not in dados["pessoas"]:
        codigo = _novo_codigo(dados)
        dados["por_origem"][chave] = codigo
        dados["pessoas"][codigo] = {"origem": origem, "id_origem": cliente.get("id_origem", ""), "contato_lido_em": None}
    pessoa = dados["pessoas"][codigo]
    for campo in CAMPOS_DA_PESSOA:
        valor = fontes.sem_documento(cliente.get(campo))
        if valor:
            pessoa[campo] = valor
        else:
            pessoa.setdefault(campo, "")
    pessoa["atualizado_em"] = (hoje or date.today()).isoformat()
    return codigo


def separar(registros: list, origem: str, dados: dict, excluidos: dict = None, hoje: date = None):
    """Separa o que identifica pessoa do resto.

    Recebe registros de fonte (com nome) e devolve (pedidos no formato interno, só com código; contagens).
    Os dados da pessoa vão para `dados` (privado/pessoas.json). Pedido de cliente que pediu exclusão fica de fora.
    """
    pedidos, info = [], {"novos_clientes": 0, "sem_cliente": 0, "de_clientes_excluidos": 0}
    antes = len(dados["pessoas"])
    for reg in registros:
        cliente = reg.get("cliente") or {}
        chave = chave_de_origem(origem, cliente.get("id_origem", ""), cliente.get("nome", ""))
        if not chave:
            info["sem_cliente"] += 1
            continue
        if excluidos and esta_excluido(excluidos, chave):
            info["de_clientes_excluidos"] += 1
            continue
        codigo = registrar_pessoa(dados, origem, cliente, hoje)
        pedidos.append(fontes.pedido_protegido(reg, codigo))
    info["novos_clientes"] = len(dados["pessoas"]) - antes
    return pedidos, info


def pessoa_nova_manual(dados: dict, nome: str, telefone: str = "", cidade: str = "", email: str = "", tipo: str = "",
                       hoje: date = None) -> str:
    """Cria um cliente que não veio de nenhum sistema (por exemplo, um contato novo). Devolve o código."""
    nome = fontes.sem_documento(nome)
    if not nome:
        raise vc.ErroVendas("Faltou o nome do cliente.")
    cliente = {"id_origem": "", "nome": nome, "tipo_pessoa": fontes.tipo_pessoa(tipo), "telefone": telefone,
               "email": email, "cidade": cidade}
    return registrar_pessoa(dados, "manual", cliente, hoje)


def buscar(dados: dict, nome: str = "", telefone: str = "") -> list:
    """Procura por um trecho do nome (sem acento e sem maiúsculas) ou do telefone. Devolve os códigos, em ordem."""
    alvo = vc.normalizar_texto(nome)
    digitos = "".join(c for c in str(telefone or "") if c.isdigit())
    achados = []
    for codigo, p in dados["pessoas"].items():
        if alvo and alvo not in vc.normalizar_texto(p.get("nome")):
            continue
        if digitos and digitos not in "".join(c for c in str(p.get("telefone") or "") if c.isdigit()):
            continue
        if alvo or digitos:
            achados.append(codigo)
    return sorted(achados)


# ---------------------------------------------------------------------------
# Clientes que pediram exclusão: marca sem nome, para não voltarem na próxima leitura
# ---------------------------------------------------------------------------

def ler_excluidos(projeto: str = ".") -> dict:
    dados = ler_json(caminho(ARQ_EXCLUIDOS, projeto=projeto), "clientes excluídos")
    if dados is None:
        return {"versao": VERSAO, "sal": secrets.token_hex(16), "marcas": []}
    dados.setdefault("marcas", [])
    return dados


def _marca(excluidos: dict, chave: str) -> str:
    return hmac.new(bytes.fromhex(excluidos["sal"]), chave.encode("utf-8"), hashlib.sha256).hexdigest()


def esta_excluido(excluidos: dict, chave: str) -> bool:
    return bool(chave) and _marca(excluidos, chave) in set(excluidos.get("marcas", []))


def marcar_excluido(excluidos: dict, chave: str):
    if chave:
        m = _marca(excluidos, chave)
        if m not in excluidos["marcas"]:
            excluidos["marcas"].append(m)


def gravar_excluidos(excluidos: dict, projeto: str = "."):
    garantir_pasta(projeto)
    gravar_json(caminho(ARQ_EXCLUIDOS, projeto=projeto), excluidos)


# ---------------------------------------------------------------------------
# Quem pode rodar os comandos que pedem segredo
# ---------------------------------------------------------------------------

def tem_pessoa_no_terminal() -> bool:
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


def exigir_pessoa_no_terminal(o_que: str):
    """Recusa o comando quando não há uma pessoa digitando em um terminal de verdade.

    O agente de IA roda comandos sem terminal interativo. Por isso estes comandos (credenciais, senha do
    painel, apagar dados, busca com nome na tela) só funcionam quando a própria pessoa abre o terminal.
    """
    if not tem_pessoa_no_terminal():
        raise vc.ErroVendas(
            f"Este comando ({o_que}) só pode ser rodado pela própria pessoa, no terminal do computador dela. "
            "O agente de IA não roda este comando, não vê e não digita senha, chave nem nome de cliente. "
            "Peça para a pessoa abrir o terminal na pasta do projeto e rodar o comando ela mesma."
        )


# ---------------------------------------------------------------------------
# Situação, sem nenhum dado pessoal
# ---------------------------------------------------------------------------

def situacao(projeto: str = ".") -> dict:
    pasta = caminho(projeto=projeto)
    existe = os.path.isdir(pasta)
    pessoas = ler_pessoas(projeto) if existe else pessoas_vazias()
    cred = ler_json(caminho(ARQ_CREDENCIAIS, projeto=projeto), "credenciais do Bling") if existe else None
    chave = os.path.isfile(caminho(ARQ_CHAVE_DO_PAINEL, projeto=projeto))
    abertos = []
    if existe:
        for raiz, _, nomes in os.walk(pasta):
            for n in [raiz] + [os.path.join(raiz, x) for x in nomes]:
                if not permissao_restrita(n):
                    abertos.append(os.path.relpath(n, projeto))
    vence = None
    if cred and cred.get("expira_em"):
        try:
            vence = datetime.fromtimestamp(float(cred["expira_em"])).strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError, OSError):
            vence = None
    return {
        "pasta_privado": existe,
        "clientes_guardados": len(pessoas["pessoas"]),
        "bling_conectado": bool(cred and cred.get("refresh_token")),
        "conectado_em": (cred or {}).get("conectado_em"),
        "acesso_atual_vence_em": vence,
        "senha_do_painel_definida": chave,
        "arquivos_com_permissao_aberta": len(abertos),
    }


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Mostra a situação da pasta privado/ sem mostrar nenhum dado pessoal: quantos clientes estão\n"
                     "guardados, se o Bling está conectado e se a senha do painel foi definida."),
        epilog="Exemplo:\n  python3 scripts/privado.py situacao",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="comando", required=True, metavar="comando")
    sp = sub.add_parser("situacao", help="situação da pasta privado, só com contagens")
    sp.add_argument("--json", action="store_true", help="devolve a resposta em JSON")
    sp.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto (padrão: a atual)")
    args = p.parse_args(argv)
    r = situacao(args.projeto)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print(f"Pasta privado: {'existe' if r['pasta_privado'] else 'ainda não existe'}.")
    print(f"Clientes guardados: {r['clientes_guardados']}.")
    print("Bling: " + ("conectado." if r["bling_conectado"] else "não conectado. A pessoa precisa rodar o conectar_bling.py no terminal dela."))
    print("Senha do painel: " + ("definida." if r["senha_do_painel_definida"] else "não definida. A pessoa precisa rodar o painel_senha.py no terminal dela."))
    if r["arquivos_com_permissao_aberta"]:
        print(f"Atenção: {r['arquivos_com_permissao_aberta']} arquivos da pasta privado podem ser lidos por outros usuários "
              "do computador. Chame a Lumina.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
