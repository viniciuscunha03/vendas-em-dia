#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes das credenciais do Bling (scripts/conectar_bling.py) e da pasta privado/ (scripts/privado.py).

O fluxo de autorização é testado com o servidor falso e um "navegador" simulado. Nada chama o Bling.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import conectar_bling as cb  # noqa: E402
import privado  # noqa: E402
import servidor_bling_falso as sbf  # noqa: E402
import vendas_core as vc  # noqa: E402
from fontes import bling_api  # noqa: E402


def navegador(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read().decode("utf-8")


class TesteConectar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="credenciais-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_sem_terminal_o_script_recusa(self):
        for script in ("conectar_bling.py", "conectar_bling.py --testar", "conectar_bling.py --desconectar"):
            partes = script.split()
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, partes[0]), *partes[1:], "--projeto", self.tmp],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 2, script)
            self.assertIn("só pode ser rodado pela própria pessoa", p.stderr)
            self.assertNotIn("Traceback", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "privado")))

    def test_receptor_confere_o_state(self):
        r = cb.ReceptorDeCodigo("estado-certo", porta=0)
        threading.Thread(target=navegador, args=(f"http://127.0.0.1:{r.porta}/bling?code=x&state=estado-errado",), daemon=True).start()
        with self.assertRaises(vc.ErroVendas) as erro:
            r.esperar(10)
        self.assertIn("não confere", str(erro.exception))

    def test_receptor_recusa_quando_a_pessoa_nao_autoriza(self):
        r = cb.ReceptorDeCodigo("e1", porta=0)
        threading.Thread(target=navegador, args=(f"http://127.0.0.1:{r.porta}/bling?error=access_denied&state=e1",), daemon=True).start()
        with self.assertRaises(vc.ErroVendas):
            r.esperar(10)

    def test_fluxo_completo_com_servidor_falso(self):
        with sbf.ServidorFalso(os.path.join(self.tmp, "certs")) as srv:
            r = cb.ReceptorDeCodigo("e2", porta=0)
            pagina = {}
            fio = threading.Thread(target=lambda: pagina.setdefault(
                "html", navegador(f"http://127.0.0.1:{r.porta}/bling?code={sbf.CODIGO_BOM}&state=e2")), daemon=True)
            fio.start()
            codigo = r.esperar(10)
            fio.join(5)
            self.assertIn("Pronto", pagina["html"])
            ctx = bling_api.contexto_ssl()
            ctx.load_verify_locations(srv.ca)
            cred = cb.trocar_e_guardar(self.tmp, sbf.CLIENT_ID, sbf.CLIENT_SECRET, codigo, contexto=ctx,
                                       token_url=srv.url_token, api_url=srv.url_api)
            self.assertTrue(cred["access_token"].startswith("acesso-"))
        arquivo = os.path.join(self.tmp, "privado", "bling-credenciais.json")
        with open(arquivo, encoding="utf-8") as f:
            guardado = json.load(f)
        self.assertEqual(guardado["refresh_token"], cred["refresh_token"])
        self.assertEqual(guardado["client_secret"], sbf.CLIENT_SECRET)
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.stat(arquivo).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(arquivo)).st_mode), 0o700)
        self.assertEqual(privado.situacao(self.tmp)["bling_conectado"], True)
        self.assertEqual(privado.situacao(self.tmp)["arquivos_com_permissao_aberta"], 0)

    def test_codigo_errado_nao_grava_nada(self):
        with sbf.ServidorFalso(os.path.join(self.tmp, "certs")) as srv:
            ctx = bling_api.contexto_ssl()
            ctx.load_verify_locations(srv.ca)
            with self.assertRaises(bling_api.ErroBling):
                cb.trocar_e_guardar(self.tmp, sbf.CLIENT_ID, sbf.CLIENT_SECRET, "codigo-velho", contexto=ctx,
                                    token_url=srv.url_token, api_url=srv.url_api)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "privado", "bling-credenciais.json")))

    def test_endereco_colado(self):
        self.assertEqual(cb.codigo_da_url_colada("http://localhost:8765/bling?code=abc&state=s1", "s1"), "abc")
        with self.assertRaises(vc.ErroVendas):
            cb.codigo_da_url_colada("http://localhost:8765/bling?code=abc&state=outro", "s1")
        with self.assertRaises(vc.ErroVendas):
            cb.codigo_da_url_colada("http://localhost:8765/bling", "s1")

    def test_sem_credenciais_a_mensagem_diz_quem_roda(self):
        with self.assertRaises(bling_api.ErroBling) as erro:
            cb.ler_credenciais(self.tmp)
        self.assertIn("conectar_bling.py", str(erro.exception))

    def test_situacao_da_pasta_privado_sem_dado_pessoal(self):
        dados = privado.pessoas_vazias()
        privado.pessoa_nova_manual(dados, "Nome Que Nao Pode Sair", telefone="(00) 91234-0000")
        privado.gravar_pessoas(dados, self.tmp)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "privado.py"), "situacao", "--projeto", self.tmp],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Clientes guardados: 1.", p.stdout)
        self.assertNotIn("Nome Que Nao Pode Sair", p.stdout)
        self.assertNotIn("91234", p.stdout)


if __name__ == "__main__":
    unittest.main()
