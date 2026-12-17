#!/usr/bin/env python3
"""Vendas em Dia: painel do vendedor. Abre com:  python3 app.py

Sobe o servidor local (só em 127.0.0.1) e abre o navegador. Na primeira vez, pede para criar a senha.
Opções: --porta 8765   --sem-navegador   --dados caminho/do/banco.db
"""
import argparse
import os
import sys
import threading
import webbrowser

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)

from servidor.http_local import Servidor  # noqa: E402
from servidor.montar import montar  # noqa: E402
from servidor.seguranca import Guarda  # noqa: E402


def principal(argv=None):
    ap = argparse.ArgumentParser(description="Painel do vendedor (Vendas em Dia)")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--sem-navegador", action="store_true")
    ap.add_argument("--dados", default=None, help="arquivo do registro (padrão: privado/painel.db)")
    a = ap.parse_args(argv)
    painel = montar(caminho_db=a.dados)
    guarda = Guarda(painel.reg)
    try:
        srv = Servidor(painel, guarda, porta=a.porta)
    except OSError:
        srv = Servidor(painel, guarda, porta=0)  # porta ocupada: usa uma livre
    url = srv.origem + "/"
    print("Painel aberto em %s  (Ctrl+C para fechar)" % url, flush=True)
    if not a.sem_navegador:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nPainel fechado.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    principal()
