#!/usr/bin/env python3
"""Roda todos os testes de navegador (testes/navegador*.py) e diz quais falharam.

Por que existe: em 15/12 o navegador_fora_da_agenda.py falhava desde a véspera sem ninguém notar, porque cada sessão
rodava só os das telas que mexeu. Um arquivo novo entra sozinho. Quatro de cada vez, para caber em poucos minutos.

Uso: python3 testes/navegador_todos.py
"""
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))


def rodar(arq):
    try:
        r = subprocess.run([sys.executable, arq], capture_output=True, text=True, timeout=600, cwd=os.path.dirname(AQUI))
        return os.path.basename(arq), r.returncode, (r.stdout + r.stderr).strip().split("\n")[-6:]
    except subprocess.TimeoutExpired:
        return os.path.basename(arq), 1, ["passou de 10 minutos"]


def main():
    arquivos = sorted(a for a in glob.glob(os.path.join(AQUI, "navegador*.py")) if a != os.path.abspath(__file__))
    with ThreadPoolExecutor(4) as fila:
        resultados = list(fila.map(rodar, arquivos))
    ruins = [r for r in resultados if r[1]]
    for nome, _, fim in ruins:
        print("FALHOU %s\n  %s" % (nome, "\n  ".join(x[:300] for x in fim)))
    print("%d de %d testes de navegador OK" % (len(resultados) - len(ruins), len(resultados)))
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
