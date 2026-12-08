#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conectar_bling.py: liga o computador da empresa ao Bling, pela API v3, para o modo protegido.

QUEM RODA ESTE SCRIPT É A PESSOA, SOZINHA, NO TERMINAL DELA. O agente de IA nunca roda, nunca pede,
nunca lê, nunca mostra e nunca digita credencial. Sem um terminal de verdade, o script recusa.

O que ele faz:
  1. pede o Client Id e o Client Secret do aplicativo cadastrado no Bling, com a digitação escondida;
  2. abre o navegador na página de autorização do Bling, para a pessoa entrar e autorizar;
  3. recebe o código de volta num endereço local (http://localhost:PORTA/bling), que só existe
     enquanto o script espera, e troca o código pelos tokens na hora (o Bling dá 30 segundos);
  4. guarda tudo em privado/bling-credenciais.json, com permissão só para o usuário do computador.

Nenhum segredo aparece na tela. Para testar a conexão sem mostrar dado nenhum: --testar.
Para apagar as credenciais deste computador: --desconectar.

ESTE ARQUIVO NÃO PODE SER ALTERADO PELO AGENTE. Só a Lumina altera.
Só usa a biblioteca padrão do Python.
"""
from __future__ import annotations

import argparse
import getpass
import os
import secrets
import sys
import threading
import time
import urllib.parse
import webbrowser
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendas_core as vc  # noqa: E402
import privado  # noqa: E402
from fontes import bling_api  # noqa: E402

PORTA_PADRAO = 8765
CAMINHO_DE_VOLTA = "/bling"
ESPERA_MAXIMA = 300   # segundos para a pessoa autorizar no navegador

PAGINA_OK = ("<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><title>Vendas em Dia</title>"
             "<body style='font-family:sans-serif;max-width:36rem;margin:3rem auto'><h1>Pronto</h1>"
             "<p>O Bling foi autorizado. Pode fechar esta janela e voltar ao terminal.</p></body></html>")
PAGINA_ERRO = ("<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><title>Vendas em Dia</title>"
               "<body style='font-family:sans-serif;max-width:36rem;margin:3rem auto'><h1>Não deu certo</h1>"
               "<p>A autorização não foi concluída. Volte ao terminal para ver o que fazer.</p></body></html>")


def link_de_redirecionamento(porta: int) -> str:
    return f"http://localhost:{porta}{CAMINHO_DE_VOLTA}"


class ReceptorDeCodigo:
    """Servidor local de uma página só, que recebe o código de autorização e confere o state."""

    def __init__(self, state: str, porta: int = PORTA_PADRAO):
        self.state, self.codigo, self.erro = state, None, None
        self.pronto = threading.Event()
        receptor = self

        class Tratador(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                url = urllib.parse.urlsplit(self.path)
                if url.path != CAMINHO_DE_VOLTA:
                    self.send_response(404)
                    self.end_headers()
                    return
                q = dict(urllib.parse.parse_qsl(url.query))
                ok = receptor.receber(q)
                corpo = (PAGINA_OK if ok else PAGINA_ERRO).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

        try:
            self.http = HTTPServer(("127.0.0.1", porta), Tratador)
        except OSError:
            raise vc.ErroVendas(f"A porta {porta} deste computador está ocupada. Rode de novo com outra porta "
                                "(--porta) e use o mesmo número no link de redirecionamento do aplicativo no Bling.") from None
        self.porta = self.http.server_address[1]
        self._fio = threading.Thread(target=self.http.serve_forever, daemon=True)
        self._fio.start()

    def receber(self, q: dict) -> bool:
        if self.pronto.is_set():
            return False
        if q.get("error"):
            self.erro = "O Bling não autorizou (a pessoa recusou ou houve um erro na página do Bling)."
        elif not secrets.compare_digest(str(q.get("state", "")), self.state):
            # state diferente: pode ser uma página de outra tentativa ou um ataque. Não usa o código.
            self.erro = "A resposta do navegador não confere com esta tentativa. Por segurança, nada foi guardado."
        elif not q.get("code"):
            self.erro = "O navegador voltou sem o código de autorização."
        else:
            self.codigo = q["code"]
        self.pronto.set()
        return self.codigo is not None

    def esperar(self, tempo: float = ESPERA_MAXIMA) -> str:
        try:
            if not self.pronto.wait(tempo):
                raise vc.ErroVendas("O tempo para autorizar no navegador acabou. Rode o comando de novo.")
            if self.erro:
                raise vc.ErroVendas(self.erro)
            return self.codigo
        finally:
            self.fechar()

    def fechar(self):
        try:
            self.http.shutdown()
            self.http.server_close()
        except Exception:
            pass


def codigo_da_url_colada(texto: str, state: str) -> str:
    """Para quando o navegador não volta sozinho: a pessoa cola o endereço que ficou na barra do navegador."""
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(str(texto).strip()).query))
    if not q.get("code"):
        raise vc.ErroVendas("O endereço colado não tem o código de autorização. Copie o endereço inteiro da barra do navegador.")
    if not secrets.compare_digest(str(q.get("state", "")), state):
        raise vc.ErroVendas("O endereço colado não é desta tentativa. Por segurança, nada foi guardado. Rode o comando de novo.")
    return q["code"]


def gravar_credenciais(projeto: str, cred: dict):
    privado.garantir_pasta(projeto)
    privado.gravar_json(privado.caminho(privado.ARQ_CREDENCIAIS, projeto=projeto), cred)


def ler_credenciais(projeto: str = ".") -> dict:
    cred = privado.ler_json(privado.caminho(privado.ARQ_CREDENCIAIS, projeto=projeto), "credenciais do Bling")
    if not cred:
        raise bling_api.ErroBling("O Bling ainda não foi conectado neste computador. A pessoa responsável precisa rodar, "
                                  "no terminal dela: python3 scripts/conectar_bling.py", "reconectar")
    return cred


def trocar_e_guardar(projeto: str, client_id: str, client_secret: str, codigo: str, contexto=None,
                     token_url: str = None, api_url: str = None) -> dict:
    """Troca o código pelos tokens e grava em privado/. Devolve as credenciais (para os testes)."""
    cred = {"client_id": client_id, "client_secret": client_secret, "refresh_token": "-", "conectado_em": date.today().isoformat()}
    if token_url:
        cred["token_url"] = token_url
    if api_url:
        cred["api_url"] = api_url
    cliente = bling_api.ClienteBling(cred, contexto=contexto)
    cliente.trocar_codigo(codigo)
    final = dict(cliente.cred)
    gravar_credenciais(projeto, final)
    return final


def cliente_do_projeto(projeto: str = ".", **kw) -> bling_api.ClienteBling:
    """Cliente da API com as credenciais de privado/. Grava o token novo a cada renovação."""
    cred = ler_credenciais(projeto)
    return bling_api.ClienteBling(cred, ao_renovar=lambda novo: gravar_credenciais(projeto, novo), **kw)


def testar(projeto: str = ".") -> str:
    cliente = cliente_do_projeto(projeto)
    hoje = date.today()
    itens = cliente.pagina_de_pedidos((hoje - timedelta(days=30)).isoformat(), hoje.isoformat(), 1, 1)
    return ("Funcionou: o Bling respondeu à leitura de teste."
            + (" Há pedidos nos últimos 30 dias." if itens else " Não há pedidos nos últimos 30 dias."))


def _perguntar_segredo(rotulo: str) -> str:
    valor = getpass.getpass(f"{rotulo} (a digitação fica escondida): ").strip()
    if not valor:
        raise vc.ErroVendas(f"{rotulo} ficou vazio. Nada foi guardado.")
    return valor


def principal(argv=None):
    p = argparse.ArgumentParser(
        description=("Liga este computador ao Bling pela API v3 (modo protegido). Só a própria pessoa roda, no terminal\n"
                     "dela: o script pede o Client Id e o Client Secret com a digitação escondida, abre o navegador\n"
                     "para autorizar e guarda as chaves só na pasta privado. Nenhum segredo aparece na tela."),
        epilog=("Exemplos (no terminal, na pasta do projeto):\n"
                "  python3 scripts/conectar_bling.py\n"
                "  python3 scripts/conectar_bling.py --testar\n"
                "  python3 scripts/conectar_bling.py --colar        (se o navegador não voltar sozinho)\n"
                "  python3 scripts/conectar_bling.py --desconectar\n"
                "Guia passo a passo: implantacao/primeiro-uso-modo-protegido.md"),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--porta", type=int, default=PORTA_PADRAO, metavar="N",
                   help=f"porta do endereço local que recebe a autorização (padrão: {PORTA_PADRAO})")
    p.add_argument("--colar", action="store_true",
                   help="em vez de esperar o navegador voltar sozinho, pede para colar o endereço da barra do navegador")
    p.add_argument("--testar", action="store_true", help="faz uma leitura de teste e diz só se funcionou, sem mostrar dado")
    p.add_argument("--desconectar", action="store_true", help="apaga as credenciais do Bling deste computador, com confirmação")
    p.add_argument("--projeto", default=".", metavar="PASTA", help="pasta do projeto (padrão: a atual)")
    args = p.parse_args(argv)

    privado.exigir_pessoa_no_terminal("conectar o Bling")

    if args.testar:
        print(testar(args.projeto))
        return 0

    if args.desconectar:
        arquivo = privado.caminho(privado.ARQ_CREDENCIAIS, projeto=args.projeto)
        if not os.path.isfile(arquivo):
            print("Não há credenciais do Bling guardadas neste computador.")
            return 0
        resposta = input('Para apagar as credenciais do Bling deste computador, digite DESCONECTAR e aperte Enter: ').strip()
        if resposta != "DESCONECTAR":
            print("Nada foi apagado.")
            return 0
        os.remove(arquivo)
        print("Credenciais apagadas. Para revogar também no Bling: Central de Extensões, Área do Integrador, "
              "aplicativo, Revogar usuários.")
        return 0

    volta = link_de_redirecionamento(args.porta)
    print("Conectar o Bling ao Vendas em Dia (modo protegido)")
    print()
    print("Antes, no Bling, o aplicativo precisa estar cadastrado com este Link de redirecionamento, exatamente:")
    print(f"  {volta}")
    print("e com o escopo de leitura de pedidos de venda e de contatos. Guia: implantacao/primeiro-uso-modo-protegido.md")
    print()
    client_id = _perguntar_segredo("Client Id do aplicativo")
    client_secret = _perguntar_segredo("Client Secret do aplicativo")
    state = secrets.token_urlsafe(24)
    url = bling_api.endereco_de_autorizacao(client_id, state)

    receptor = None if args.colar else ReceptorDeCodigo(state, args.porta)
    print()
    print("Vou abrir o navegador na página do Bling. Entre com o usuário da empresa e clique em autorizar.")
    print("Se o navegador não abrir, copie este endereço e abra à mão:")
    print(f"  {url}")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    if receptor is None:
        colado = getpass.getpass("Depois de autorizar, cole aqui o endereço que ficou na barra do navegador "
                                 "(a digitação fica escondida): ")
        codigo = codigo_da_url_colada(colado, state)
    else:
        print(f"Esperando a autorização (até {ESPERA_MAXIMA // 60} minutos)...")
        codigo = receptor.esperar()
    inicio = time.monotonic()
    trocar_e_guardar(args.projeto, client_id, client_secret, codigo)
    print()
    print("Bling conectado. As chaves ficaram guardadas só neste computador, na pasta privado.")
    if time.monotonic() - inicio > 25:
        print("Atenção: a troca do código demorou. Se a próxima leitura falhar, rode este comando de novo.")
    print("Para conferir: python3 scripts/conectar_bling.py --testar")
    return 0


if __name__ == "__main__":
    vc.executar(principal)
