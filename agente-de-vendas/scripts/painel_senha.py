#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel_senha.py: define a senha do painel no modo protegido, e guarda a criptografia do painel.

QUEM DEFINE A SENHA É A PESSOA, SOZINHA, NO TERMINAL DELA. O agente de IA nunca pede, nunca vê e nunca
digita a senha. Sem um terminal de verdade, o script recusa.

Desenho (o mais simples que cumpre a exigência):
  - na hora de definir a senha, o script sorteia uma chave de conteúdo de 256 bits (K);
  - da senha sai uma chave de embrulho pela PBKDF2-SHA256, com sal aleatório de 16 bytes e 600.000
    iterações; K é cifrada com ela em AES-GCM (a "chave embrulhada");
  - em privado/painel-chave.json ficam K, o sal, o número de iterações e a chave embrulhada.
    A senha não é guardada em lugar nenhum;
  - cada painel é cifrado com K em AES-GCM (256 bits), com um nonce novo a cada vez. O arquivo do
    painel leva só o texto cifrado, o sal, as iterações e a chave embrulhada. No navegador, a senha
    refaz a chave de embrulho, abre K e decifra o painel, tudo com a Web Crypto API, sem internet;
  - senha errada: a verificação do AES-GCM falha e nada é mostrado.

Por que K fica em privado/: para o agente gerar o painel sem conhecer a senha. Quem lê privado/ já
lê os nomes dos clientes, que ficam ali também; a senha protege o arquivo do painel, que pode ser
copiado, sincronizado ou aberto por outra pessoa. A pasta privado/ depende da criptografia de disco
(BitLocker ou FileVault).

Usa a biblioteca cryptography do Python. Sem ela, nada é cifrado e nenhum painel é gerado.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import json
import os
import secrets
import sys
import unicodedata
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import privado  # noqa: E402

ITERACOES = 600_000
TAMANHO_MINIMO = 10
AAD_CHAVE = "vendas-em-dia/painel/chave/v1"
AAD_CONTEUDO = "vendas-em-dia/painel/conteudo/v1"
COMO_INSTALAR = ("Falta a biblioteca cryptography, que faz a criptografia do painel. Nenhum painel foi gerado. "
                 "Para instalar, no terminal: pip install cryptography (no Windows: py -m pip install cryptography). "
                 "Se não souber fazer, chame a Lumina.")


def _cripto():
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    except ImportError:
        raise vc.ErroVendas(COMO_INSTALAR) from None
    return hashes, AESGCM, PBKDF2HMAC


def b64(dados: bytes) -> str:
    return base64.b64encode(dados).decode("ascii")


def de_b64(texto: str) -> bytes:
    return base64.b64decode(texto.encode("ascii"))


def _senha_em_bytes(senha: str) -> bytes:
    return unicodedata.normalize("NFC", senha).encode("utf-8")


def chave_de_embrulho(senha: str, sal: bytes, iteracoes: int) -> bytes:
    hashes, _, PBKDF2HMAC = _cripto()
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=iteracoes).derive(_senha_em_bytes(senha))


def nova_chave(senha: str, iteracoes: int = ITERACOES) -> dict:
    """Sorteia K e embrulha com a senha. Devolve o conteúdo de privado/painel-chave.json."""
    _, AESGCM, _ = _cripto()
    if len(senha) < TAMANHO_MINIMO:
        raise vc.ErroVendas(f"A senha precisa ter pelo menos {TAMANHO_MINIMO} caracteres. Nada foi guardado.")
    k, sal, nonce = AESGCM.generate_key(bit_length=256), secrets.token_bytes(16), secrets.token_bytes(12)
    embrulhada = AESGCM(chave_de_embrulho(senha, sal, iteracoes)).encrypt(nonce, k, AAD_CHAVE.encode())
    return {"versao": 1, "algoritmo": "AES-GCM-256, chave da senha por PBKDF2-SHA256", "iteracoes": iteracoes,
            "sal": b64(sal), "chave_nonce": b64(nonce), "chave_cifrada": b64(embrulhada), "chave_conteudo": b64(k),
            "definida_em": date.today().isoformat()}


def gravar_chave(projeto: str, dados: dict):
    privado.garantir_pasta(projeto)
    privado.gravar_json(privado.caminho(privado.ARQ_CHAVE_DO_PAINEL, projeto=projeto), dados)


def ler_chave(projeto: str = ".") -> dict:
    dados = privado.ler_json(privado.caminho(privado.ARQ_CHAVE_DO_PAINEL, projeto=projeto), "chave do painel")
    if not dados:
        raise vc.ErroVendas("A senha do painel ainda não foi definida neste computador. Nenhum painel foi gerado. "
                            "A pessoa responsável define a senha no terminal dela: python3 scripts/painel_senha.py")
    for campo in ("iteracoes", "sal", "chave_nonce", "chave_cifrada", "chave_conteudo"):
        if not dados.get(campo):
            raise vc.ErroVendas("O arquivo da chave do painel está incompleto. Defina a senha de novo com o painel_senha.py.")
    return dados


def cifrar(html: str, chave: dict) -> dict:
    """Cifra o painel com K. Devolve o que vai dentro do arquivo: só dados cifrados e públicos."""
    _, AESGCM, _ = _cripto()
    nonce = secrets.token_bytes(12)
    cifrado = AESGCM(de_b64(chave["chave_conteudo"])).encrypt(nonce, html.encode("utf-8"), AAD_CONTEUDO.encode())
    return {"versao": 1, "iteracoes": int(chave["iteracoes"]), "sal": chave["sal"], "chave_nonce": chave["chave_nonce"],
            "chave_cifrada": chave["chave_cifrada"], "aad_chave": AAD_CHAVE, "aad": AAD_CONTEUDO, "nonce": b64(nonce),
            "cifrado": b64(cifrado)}


def decifrar(pacote: dict, senha: str) -> str:
    """Faz em Python o mesmo que o navegador faz. Usado nos testes e na conferência da senha."""
    _, AESGCM, _ = _cripto()
    from cryptography.exceptions import InvalidTag
    try:
        kek = chave_de_embrulho(senha, de_b64(pacote["sal"]), int(pacote["iteracoes"]))
        k = AESGCM(kek).decrypt(de_b64(pacote["chave_nonce"]), de_b64(pacote["chave_cifrada"]), pacote["aad_chave"].encode())
        return AESGCM(k).decrypt(de_b64(pacote["nonce"]), de_b64(pacote["cifrado"]), pacote["aad"].encode()).decode("utf-8")
    except InvalidTag:
        raise vc.ErroVendas("Senha errada: o painel não abriu.") from None


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Define a senha do painel no modo protegido. Só a própria pessoa roda, no terminal dela, com a\n"
                     "digitação escondida. A senha não é guardada: fica só o necessário para cifrar o painel."),
        epilog=("Exemplos (no terminal, na pasta do projeto):\n"
                "  python3 scripts/painel_senha.py\n"
                "  python3 scripts/painel_senha.py --conferir\n"
                "Guia: implantacao/primeiro-uso-modo-protegido.md"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--conferir", action="store_true", help="confere se uma senha digitada é a senha atual, sem mudar nada")
    p.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto (padrão: a atual)")
    args = p.parse_args(argv)
    _cripto()
    privado.exigir_pessoa_no_terminal("definir a senha do painel")
    if args.conferir:
        chave = ler_chave(args.projeto)
        senha = getpass.getpass("Digite a senha do painel (a digitação fica escondida): ")
        decifrar(cifrar("ok", chave), senha)
        print("A senha confere.")
        return 0
    if os.path.isfile(privado.caminho(privado.ARQ_CHAVE_DO_PAINEL, projeto=args.projeto)):
        print("Já existe uma senha. Se continuar, a senha antiga deixa de abrir os painéis novos.")
    print(f"Escolha uma senha com pelo menos {TAMANHO_MINIMO} caracteres. Uma frase curta é fácil de lembrar e difícil de adivinhar.")
    print("Guarde a senha num lugar seguro. Sem ela o painel não abre, e ninguém consegue recuperar.")
    senha = getpass.getpass("Nova senha do painel (a digitação fica escondida): ")
    if getpass.getpass("Repita a senha: ") != senha:
        raise vc.ErroVendas("As duas senhas não são iguais. Nada foi guardado. Rode de novo.")
    gravar_chave(args.projeto, nova_chave(senha))
    print("Senha definida. A partir do próximo painel, ele só abre com esta senha.")
    print("Peça ao agente: abre o painel.")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
