"""Com os conectores simulados, o backend não faz nenhuma conexão de rede para fora do computador."""
import os
import re
import socket
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

from testes import apoio
from testes.roteiro import ROTEIRO, com_consulta

TENTATIVAS = []
_connect = socket.socket.connect


def vigia(self, endereco):
    host = endereco[0] if isinstance(endereco, tuple) else str(endereco)
    if host not in ("127.0.0.1", "::1", "localhost"):
        TENTATIVAS.append(endereco)
        raise AssertionError("Conexão para fora: %r" % (endereco,))
    return _connect(self, endereco)


def resolver(*a, **k):
    TENTATIVAS.append(("dns", a[0] if a else ""))
    raise AssertionError("Consulta de nome: %r" % (a[:1],))


class TestSemRede(unittest.TestCase):
    def test_dia_inteiro_sem_rede(self):
        del TENTATIVAS[:]
        with mock.patch.object(socket.socket, "connect", vigia), mock.patch("socket.getaddrinfo", resolver), \
                mock.patch("socket.create_connection", side_effect=AssertionError("create_connection")):
            p = apoio.painel()
            p.sincronizar()
            for passo in ROTEIRO:
                u = urlsplit(com_consulta(passo))
                apoio.chamar(p, passo[0], u.path, passo[2] if len(passo) > 2 else None, dict(parse_qsl(u.query)))
        self.assertEqual(TENTATIVAS, [])

    def test_codigo_simulado_nao_importa_rede(self):
        rede = re.compile(r"^\s*(import|from)\s+(urllib(?!\.parse)|http\.client|socket|ssl|requests)\b", re.M)
        pastas = ["conectores", "sugestoes", "servidor"]
        for pasta in pastas:
            for nome in os.listdir(os.path.join(apoio.RAIZ, pasta)):
                if not nome.endswith(".py") or nome in ("http_local.py",):
                    continue
                with open(os.path.join(apoio.RAIZ, pasta, nome), encoding="utf-8") as f:
                    texto = f.read()
                if nome.startswith("simulado") or pasta != "conectores":
                    m = rede.search(texto)
                    if m:
                        self.fail("%s/%s importa rede: %s" % (pasta, nome, m.group(0)))


if __name__ == "__main__":
    unittest.main()
