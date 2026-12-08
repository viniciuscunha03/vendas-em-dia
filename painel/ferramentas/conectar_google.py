#!/usr/bin/env python3
"""conectar_google.py: liga este computador ao Google (Agenda e envio pelo Gmail).

QUEM RODA É A PESSOA, SOZINHA, NO TERMINAL DELA. O assistente de IA nunca roda, nunca lê e nunca digita
credencial. Sem um terminal de verdade, o script recusa.

O que faz:
  1. pede o Client Id e o Client Secret do projeto Google da empresa, com a digitação escondida;
  2. abre o navegador na página de autorização do Google (PKCE S256, retorno em http://127.0.0.1:PORTA);
  3. recebe o código num endereço local que só existe enquanto espera e troca pelo token na hora;
  4. grava em privado/google-credenciais.json, com permissão só do usuário (0600).

Escopos: calendar.events.owned e gmail.send (nenhuma leitura de e-mail).
Para apagar a conexão deste computador: --desconectar.
Endereços e parâmetros: https://developers.google.com/identity/protocols/oauth2/native-app
Só usa a biblioteca padrão do Python.
"""
import argparse
import base64
import getpass
import hashlib
import json
import os
import secrets
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from conectores import _google  # noqa: E402

ESCOPOS = [_google.ESCOPO_AGENDA, _google.ESCOPO_ENVIO]
ESPERA_MAXIMA = 300
PAGINA = ("<!DOCTYPE html><html lang='pt-BR'><meta charset='utf-8'><title>Vendas em Dia</title>"
          "<body style='font-family:sans-serif;max-width:36rem;margin:3rem auto'><h1>%s</h1><p>%s</p></body></html>")


def gerar_pkce():
    """code_verifier aleatório e code_challenge S256 (base64url sem '=')."""
    verificador = secrets.token_urlsafe(64)[:96]
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode("ascii")).digest()).rstrip(b"=").decode()
    return verificador, desafio


def link_de_autorizacao(client_id, retorno, desafio, state, autorizar_url=_google.AUTORIZAR_URL):
    q = {"client_id": client_id, "redirect_uri": retorno, "response_type": "code", "scope": " ".join(ESCOPOS),
         "code_challenge": desafio, "code_challenge_method": "S256", "state": state}
    return autorizar_url + "?" + urllib.parse.urlencode(q)


def trocar_codigo(client_id, client_secret, codigo, verificador, retorno, token_url=_google.TOKEN_URL, cafile=None,
                  relogio=time.time):
    """Troca o código pelo token. Devolve o dicionário para gravar em privado/."""
    campos = {"client_id": client_id, "code": codigo, "code_verifier": verificador, "grant_type": "authorization_code",
              "redirect_uri": retorno}
    if client_secret:
        campos["client_secret"] = client_secret
    abridor = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_google.contexto_ssl(cafile)),
                                          _google._SemRedirecionar())
    req = urllib.request.Request(_google.exigir_https(token_url), data=urllib.parse.urlencode(campos).encode(),
                                 method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with abridor.open(req, timeout=_google.TEMPO_LIMITE) as r:
            dados = json.loads(r.read().decode("utf-8"))
    except Exception:
        raise _google.ErroGoogle("O Google não aceitou a autorização. Rode de novo e autorize em até 5 minutos.",
                                 "reconectar") from None
    if not dados.get("refresh_token"):
        raise _google.ErroGoogle("O Google não devolveu a autorização de longo prazo. Veja o passo a passo.", "reconectar")
    return {"client_id": client_id, "client_secret": client_secret or "", "refresh_token": dados["refresh_token"],
            "access_token": dados.get("access_token", ""),
            "expira_em": int(relogio()) + int(dados.get("expires_in", 0)), "escopos": dados.get("scope", ""),
            "conectado_em": time.strftime("%Y-%m-%d %H:%M")}


class Receptor:
    """Página local de uma rota só, em 127.0.0.1, que recebe o código e confere o state."""

    def __init__(self, state):
        self.state, self.codigo, self.erro = state, None, None
        self.pronto = threading.Event()
        receptor = self

        class Tratador(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
                ok = q.get("state") == receptor.state and q.get("code")
                if ok:
                    receptor.codigo = q["code"]
                else:
                    receptor.erro = q.get("error") or "resposta inesperada"
                texto = PAGINA % (("Pronto", "O Google foi autorizado. Pode fechar e voltar ao terminal.") if ok else
                                  ("Não deu certo", "Volte ao terminal para ver o que fazer."))
                corpo = texto.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)
                receptor.pronto.set()

        self.http = HTTPServer(("127.0.0.1", 0), Tratador)
        self.retorno = "http://127.0.0.1:%d" % self.http.server_address[1]

    def esperar(self, segundos=ESPERA_MAXIMA):
        fio = threading.Thread(target=self.http.serve_forever, daemon=True)
        fio.start()
        self.pronto.wait(segundos)
        self.http.shutdown()
        self.http.server_close()
        return self.codigo


def principal(argv=None):
    args = argparse.ArgumentParser(description="Conecta o Google (Agenda e envio pelo Gmail).")
    args.add_argument("--desconectar", action="store_true", help="apaga a conexão deste computador")
    a = args.parse_args(argv)
    caminho = os.path.join(RAIZ, _google.ARQUIVO_CREDENCIAIS)
    if a.desconectar:
        if os.path.exists(caminho):
            os.remove(caminho)
        print("Conexão apagada deste computador. Para retirar também no Google: myaccount.google.com, Segurança.")
        return 0
    if not sys.stdin.isatty():
        print("Este script só roda num terminal, digitado pela própria pessoa.")
        return 2
    client_id = getpass.getpass("Client Id (não aparece na tela): ").strip()
    client_secret = getpass.getpass("Client Secret (não aparece na tela): ").strip()
    verificador, desafio = gerar_pkce()
    state = secrets.token_urlsafe(24)
    receptor = Receptor(state)
    link = link_de_autorizacao(client_id, receptor.retorno, desafio, state)
    print("Abrindo o navegador. Se não abrir, copie este endereço no navegador:\n" + link)
    webbrowser.open(link)
    codigo = receptor.esperar()
    if not codigo:
        print("A autorização não chegou (%s). Rode de novo." % (receptor.erro or "tempo esgotado"))
        return 1
    try:
        cred = trocar_codigo(client_id, client_secret, codigo, verificador, receptor.retorno)
    except _google.ErroGoogle as e:
        print(str(e))
        return 1
    _google.gravar_credenciais(caminho, cred)
    print("Pronto. Google conectado. Em app de teste a autorização vence em 7 dias: rode de novo quando o painel avisar.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
