#!/usr/bin/env python3
"""Junta web/js/*.js em web/app.js (o que o servidor serve) e confere as regras da interface:
nada de innerHTML, eval ou endereço externo."""
import glob
import os
import re

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROIBIDO = re.compile(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|https?://(?!www\.w3\.org/2000/svg|wa\.me)")


def montar():
    partes = []
    for c in sorted(glob.glob(os.path.join(RAIZ, "web", "js", "*.js"))):
        with open(c, encoding="utf-8") as f:
            texto = f.read()
        m = PROIBIDO.search(texto)
        if m:
            raise SystemExit("Proibido em %s: %s" % (os.path.basename(c), m.group(0)))
        partes.append("/* ---- %s ---- */\n%s" % (os.path.basename(c), texto))
    saida = "\n".join(partes)
    destino = os.path.join(RAIZ, "web", "app.js")
    novo = "%s.%d.novo" % (destino, os.getpid())
    with open(novo, "w", encoding="utf-8") as f:  # troca de uma vez só, como a demonstração
        f.write(saida)
    os.replace(novo, destino)
    return saida


if __name__ == "__main__":
    s = montar()
    print("web/app.js:", len(s), "bytes")
