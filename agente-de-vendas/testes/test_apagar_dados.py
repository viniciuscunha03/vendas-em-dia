#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do apagar_dados.py: exclusão de um cliente e encerramento de contrato, sempre com confirmação. Dados fictícios."""
import json
import os
import subprocess
import sys
import unittest
import warnings
from datetime import timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import apagar_dados  # noqa: E402
import conhecimento  # noqa: E402
import privado  # noqa: E402
import registrar_contato  # noqa: E402
import vendas_core as vc  # noqa: E402
from test_modo_protegido import HOJE, ProjetoProtegido  # noqa: E402

try:
    import pty
except ImportError:   # Windows
    pty = None


class ComDadosDeUso(ProjetoProtegido):
    def setUp(self):
        super().setUp()
        self.ler()
        registrar_contato.registrar(self.base, data_contato="2026-12-02", contato_id="C0003", motivo="cliente parado",
                                    canal="WhatsApp", respondeu="não", hoje="2026-12-03")
        registrar_contato.registrar(self.base, data_contato="2026-12-02", contato_id="C0004", motivo="cliente parado",
                                    canal="WhatsApp", respondeu="não", hoje="2026-12-03")
        pasta = os.path.join(self.proj, "conhecimento")
        conhecimento.criar_ficha(pasta, "C0003", "")
        conhecimento.aprender(pasta, "objecao", "Achou o pedido mínimo alto", "cliente", "contado pelo vendedor", contato_id="C0003")
        conhecimento.aprender(pasta, "objecao", "Prazo de entrega longo", "cliente", "contado pelo vendedor", contato_id="C0004")
        with open(os.path.join(self.proj, "saidas", "lista-do-dia-2026-12-03.json"), "w", encoding="utf-8") as f:
            json.dump({"lista": [{"contato_id": "C0003"}]}, f)
        with open(os.path.join(self.proj, "saidas", "placar-2026-11.json"), "w", encoding="utf-8") as f:
            json.dump({"indicadores": {}}, f)


class TesteApagarCliente(ComDadosDeUso):
    def test_apaga_o_cliente_em_todo_lugar_e_ele_nao_volta(self):
        nome = privado.ler_pessoas(self.proj)["pessoas"]["C0003"]["nome"]
        pedidos_antes = len(vc.ler_pedidos(self.pasta)[0])
        r = apagar_dados.apagar_cliente(self.proj, "C0003")
        self.assertTrue(r["dados_da_pessoa_apagados"])
        self.assertGreater(r["pedidos_apagados"], 0)
        self.assertEqual(r["linhas_da_base_apagadas"]["Contatos"], 1)
        self.assertEqual((r["fichas_apagadas"], r["linhas_de_aprendizado_apagadas"]), (1, 1))
        self.assertEqual(r["saidas_apagadas"], 1)
        self.assertNotIn("C0003", privado.ler_pessoas(self.proj)["pessoas"])
        self.assertEqual(len(vc.ler_pedidos(self.pasta)[0]), pedidos_antes - r["pedidos_apagados"])
        self.assertNotIn('"C0003"', self.texto_de("dados"))
        self.assertNotIn("C0003", self.texto_de("conhecimento"))
        self.assertIn("C0004", self.texto_de("conhecimento"))           # os outros ficam
        self.assertEqual([c["contato_id"] for c in vc.ler_base(self.base)["contatos"]], ["C0004"])
        self.assertTrue(os.path.exists(os.path.join(self.proj, "saidas", "placar-2026-11.json")))
        self.assertNotIn(nome, json.dumps(privado.ler_excluidos(self.proj)))
        # a próxima leitura completa não traz o cliente de volta
        r2 = self.ler(hoje=HOJE + timedelta(days=1), completa=True)
        self.assertGreater(r2["pedidos_de_clientes_excluidos"], 0)
        nomes = [p.get("nome") for p in privado.ler_pessoas(self.proj)["pessoas"].values()]
        self.assertNotIn(nome, nomes)

    def test_codigo_que_nao_existe(self):
        with self.assertRaises(vc.ErroVendas):
            apagar_dados.apagar_cliente(self.proj, "C9999")

    def test_encerrar_apaga_tudo_que_e_pessoal(self):
        r = apagar_dados.encerrar(self.proj)
        self.assertGreater(r["pasta_privado"], 0)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "privado")))
        self.assertEqual(os.listdir(self.pasta), [])
        base = vc.ler_base(self.base)
        self.assertEqual((base["contatos"], base["clientes"]), ([], []))
        self.assertEqual(os.listdir(os.path.join(self.proj, "saidas")), [])
        self.assertEqual(os.listdir(os.path.join(self.proj, "conhecimento", "clientes")), [])
        self.assertTrue(os.path.isfile(self.base))   # a base vazia fica, com a Config

    def test_sem_terminal_recusa(self):
        for args in (("cliente", "--codigo", "C0003"), ("encerrar",)):
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "apagar_dados.py"), *args, "--projeto", self.proj],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(p.returncode, 2)
            self.assertIn("só pode ser rodado pela própria pessoa", p.stderr)
        self.assertIn("C0003", privado.ler_pessoas(self.proj)["pessoas"])

    @unittest.skipIf(pty is None or os.name == "nt", "terminal simulado só no Linux e no Mac")
    def test_confirmacao_digitada_no_terminal(self):
        self.srv.__exit__()          # o servidor falso não é preciso aqui; sem a linha dele, o fork fica limpo
        self.srv._fio.join(5)

        def no_terminal(args, resposta):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                pid, fd = pty.fork()
            if pid == 0:
                os.execv(sys.executable, [sys.executable, os.path.join(SCRIPTS, "apagar_dados.py"), *args, "--projeto", self.proj])
            saida = b""
            enviado = False
            while True:
                try:
                    pedaco = os.read(fd, 1024)
                except OSError:
                    break
                if not pedaco:
                    break
                saida += pedaco
                if not enviado and b"Enter" in saida:
                    os.write(fd, resposta.encode() + b"\n")
                    enviado = True
            os.waitpid(pid, 0)
            return saida.decode("utf-8", "replace")
        tela = no_terminal(["cliente", "--codigo", "C0003"], "C0004")
        self.assertIn("Nada foi apagado", tela)
        self.assertIn("C0003", privado.ler_pessoas(self.proj)["pessoas"])
        tela = no_terminal(["cliente", "--codigo", "C0003"], "C0003")
        self.assertIn("RELATÓRIO DA EXCLUSÃO", tela)
        self.assertIn("NÃO alcança", tela)
        self.assertNotIn("C0003", privado.ler_pessoas(self.proj)["pessoas"])
        tela = no_terminal(["encerrar"], "apagar tudo")
        self.assertIn("Nada foi apagado", tela)
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "privado")))


if __name__ == "__main__":
    unittest.main()
