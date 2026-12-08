#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes da leitura direta da API do Bling (scripts/fontes/bling_api.py) contra um servidor falso local.

Nenhum teste chama o Bling de verdade. O servidor falso roda em 127.0.0.1, com HTTPS e um certificado
de uma autoridade de teste criada na hora. Dados fictícios.
"""
import json
import os
import shutil
import socket
import ssl
import sys
import tempfile
import unittest
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import fontes  # noqa: E402
import servidor_bling_falso as sbf  # noqa: E402
from fontes import bling_api  # noqa: E402

HOJE = date(2026, 12, 3)


def pedidos_falsos(n, inicio=HOJE):
    saida = []
    for i in range(n):
        saida.append({"id": 90000 + i, "numero": i + 1, "data": (inicio - timedelta(days=i % 300)).isoformat(),
                      "total": 100 + i, "situacao": {"id": 9, "valor": 1}, "loja": {"id": 0},
                      "contato": {"id": 500 + i % 37, "nome": f"Cliente Falso {i % 37:02d}", "tipoPessoa": "J",
                                  "numeroDocumento": "00.000.000/0001-91"}})
    return saida


class SemEspera:
    def __init__(self):
        self.esperas = []

    def __call__(self, s):
        self.esperas.append(s)


class ComServidor(unittest.TestCase):
    pedidos = 250

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bling-api-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        contatos = {"500": {"id": 500, "nome": "Cliente Falso 00", "celular": "(00) 90000-0500", "email": "c500@exemplo.invalid",
                            "numeroDocumento": "00.000.000/0001-91", "endereco": {"geral": {"municipio": "Cidade Falsa"}}}}
        self.srv = sbf.ServidorFalso(os.path.join(self.tmp, "certs"), pedidos_falsos(self.pedidos), contatos)
        self.srv.__enter__()
        self.addCleanup(self.srv.__exit__)
        self.espera = SemEspera()
        self.renovados = []

    def cliente(self, cred=None, ca=True, **kw):
        ctx = bling_api.contexto_ssl()
        if ca:
            ctx.load_verify_locations(self.srv.ca)
        kw.setdefault("intervalo", 0)
        kw.setdefault("dormir", self.espera)
        return bling_api.ClienteBling(cred or self.srv.credenciais(), ao_renovar=self.renovados.append, contexto=ctx, **kw)


class TestePaginacao(ComServidor):
    def test_le_todas_as_paginas_e_para_na_pagina_menor(self):
        c = self.cliente()
        tamanhos, pagina = [], 1
        while True:
            itens = c.pagina_de_pedidos("2025-12-03", "2026-12-03", pagina, 100)
            tamanhos.append(len(itens))
            if len(itens) < 100:
                break
            pagina += 1
        self.assertEqual(tamanhos, [100, 100, 50])
        consultas = [r for r in self.srv.estado.requisicoes if r[1].endswith("/pedidos/vendas")]
        self.assertEqual([r[2]["pagina"] for r in consultas], ["1", "2", "3"])
        self.assertTrue(all(r[2]["dataInicial"] == "2025-12-03" and r[2]["limite"] == "100" for r in consultas))

    def test_registros_sem_documento(self):
        c = self.cliente()
        regs = bling_api.registros(c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1, 10))
        texto = json.dumps(regs, ensure_ascii=False)
        self.assertNotIn("00.000.000/0001-91", texto)
        self.assertNotIn("numeroDocumento", texto)
        self.assertEqual(regs[0]["cliente"]["nome"], "Cliente Falso 00")

    def test_contato_traz_telefone_email_e_cidade_sem_documento(self):
        dados = self.cliente().contato(500)
        self.assertEqual(dados, {"telefone": "(00) 90000-0500", "email": "c500@exemplo.invalid", "cidade": "Cidade Falsa"})
        self.assertEqual(self.cliente().contato(999), {"telefone": "", "email": "", "cidade": ""})

    def test_limite_por_pagina_acima_de_100_e_recusado(self):
        with self.assertRaises(bling_api.ErroBling):
            self.cliente().pagina_de_pedidos("2025-12-03", "2026-12-03", 1, 101)


class TestePaginaCheiaSeguidaDeVazia(ComServidor):
    pedidos = 200

    def test_pagina_vazia_encerra(self):
        c = self.cliente()
        tamanhos = [len(c.pagina_de_pedidos("2025-12-03", "2026-12-03", p, 100)) for p in (1, 2, 3)]
        self.assertEqual(tamanhos, [100, 100, 0])


class TesteToken(ComServidor):
    pedidos = 5

    def test_token_vencido_e_renovado_antes_da_consulta(self):
        c = self.cliente(self.srv.credenciais(valido=False))
        self.assertEqual(len(c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)), 5)
        self.assertEqual(len(self.renovados), 1)
        self.assertNotEqual(self.renovados[0]["refresh_token"], "renovar-1")   # o refresh token novo é guardado
        tipos = [r[2].get("grant_type") for r in self.srv.estado.requisicoes if r[0] == "POST"]
        self.assertEqual(tipos, ["refresh_token"])

    def test_401_renova_uma_vez_e_repete(self):
        c = self.cliente()
        self.srv.estado.invalidar_acessos()
        self.assertEqual(len(c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)), 5)
        self.assertEqual(len(self.renovados), 1)

    def test_renovacao_recusada_pede_para_conectar_de_novo(self):
        cred = self.srv.credenciais(valido=False)
        cred["refresh_token"] = "renovar-que-nao-existe"
        with self.assertRaises(bling_api.ErroBling) as erro:
            self.cliente(cred).pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(erro.exception.tipo, "reconectar")
        self.assertIn("conectar_bling.py", str(erro.exception))
        self.assertEqual(self.renovados, [])

    def test_segredo_vai_no_cabecalho_e_nao_no_corpo(self):
        c = self.cliente(self.srv.credenciais(valido=False))
        c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        # o servidor falso recusa com 401 quando o segredo vem no corpo: chegar aqui prova o Basic no cabeçalho
        self.assertEqual(len(self.renovados), 1)


class TesteLimiteDeRequisicoes(ComServidor):
    pedidos = 3

    def test_429_espera_e_tenta_de_novo(self):
        self.srv.estado.responder_429 = 2
        self.srv.estado.retry_after = "2"
        c = self.cliente()
        self.assertEqual(len(c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)), 3)
        self.assertEqual(self.espera.esperas, [2.0, 2.0])

    def test_429_sem_parar_desiste_com_mensagem_clara(self):
        self.srv.estado.sempre_429 = True
        c = self.cliente(tentativas=3)
        with self.assertRaises(bling_api.ErroBling) as erro:
            c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(erro.exception.tipo, "limite")
        self.assertEqual(len(self.srv.estado.requisicoes), 3)   # não insiste em laço

    def test_ritmo_entre_requisicoes(self):
        relogio = [100.0]
        c = self.cliente(intervalo=0.4, relogio=lambda: relogio[0])
        c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(self.espera.esperas, [0.4])

    def test_erro_do_servidor_tenta_de_novo(self):
        self.srv.estado.erro_500 = 1
        self.assertEqual(len(self.cliente().pagina_de_pedidos("2025-12-03", "2026-12-03", 1)), 3)


class TesteRedeECertificado(ComServidor):
    pedidos = 3

    def test_erro_de_rede_vira_mensagem_simples(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
        s.close()   # porta sem ninguém escutando
        cred = self.srv.credenciais()
        cred["api_url"] = f"https://127.0.0.1:{porta}/Api/v3"
        c = self.cliente(cred, tentativas=3)
        with self.assertRaises(bling_api.ErroBling) as erro:
            c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(erro.exception.tipo, "rede")
        self.assertEqual(c.requisicoes, 3)
        self.assertNotIn("Traceback", str(erro.exception))

    def test_certificado_de_autoridade_desconhecida_e_recusado(self):
        c = self.cliente(ca=False, tentativas=3)
        with self.assertRaises(bling_api.ErroBling) as erro:
            c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(erro.exception.tipo, "certificado")
        self.assertEqual(c.requisicoes, 1)                    # não tenta de novo
        self.assertEqual(self.srv.estado.requisicoes, [])      # nada chegou ao servidor

    def test_certificado_com_nome_errado_e_recusado(self):
        outro = sbf.ServidorFalso(os.path.join(self.tmp, "certs-outro"), pedidos_falsos(2), nomes=("outro.exemplo.invalid",), ips=())
        outro.__enter__()
        self.addCleanup(outro.__exit__)
        ctx = bling_api.contexto_ssl()
        ctx.load_verify_locations(outro.ca)
        c = bling_api.ClienteBling(outro.credenciais(), contexto=ctx, intervalo=0, dormir=self.espera)
        with self.assertRaises(bling_api.ErroBling) as erro:
            c.pagina_de_pedidos("2025-12-03", "2026-12-03", 1)
        self.assertEqual(erro.exception.tipo, "certificado")
        self.assertEqual(outro.estado.requisicoes, [])

    def test_endereco_sem_https_e_recusado(self):
        cred = self.srv.credenciais()
        cred["api_url"] = cred["api_url"].replace("https://", "http://")
        with self.assertRaises(bling_api.ErroBling):
            self.cliente(cred)

    def test_contexto_padrao_verifica_sempre(self):
        ctx = bling_api.contexto_ssl()
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        with open(bling_api.__file__, encoding="utf-8") as f:
            codigo = f.read()
        for proibido in ("CERT_NONE", "_create_unverified_context", "check_hostname = False", "verify=False"):
            self.assertNotIn(proibido, codigo)

    def test_endereco_de_autorizacao(self):
        url = bling_api.endereco_de_autorizacao("abc", "xyz")
        self.assertTrue(url.startswith("https://"))
        self.assertIn("response_type=code", url)
        self.assertIn("state=xyz", url)


if __name__ == "__main__":
    unittest.main()
