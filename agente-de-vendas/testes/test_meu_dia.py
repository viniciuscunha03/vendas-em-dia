#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do gerador da tela Meu dia (scripts/meu_dia.py): cifra, nomes só na memória, modo pela base, saída do terminal.

As regras fixas da tela estão em test_meu_dia_regras.py. Dados fictícios.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import criar_base  # noqa: E402
import meu_dia  # noqa: E402
import painel_senha  # noqa: E402
import test_meu_dia_regras as regras  # noqa: E402
import vendas_core as vc  # noqa: E402


class TesteMeuDia(unittest.TestCase):
    def setUp(self):
        self.pasta, self.plano = regras.preparar_pasta("protegido", regras.plano_bom("protegido"))
        self.addCleanup(shutil.rmtree, self.pasta, ignore_errors=True)
        self.saida = os.path.join(self.pasta, "saidas", "meu-dia.html")

    def rodar(self, *extra):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, "meu_dia.py"), "--plano", self.plano, "--saida", self.saida,
                               "--projeto", self.pasta, *extra], capture_output=True, text=True, encoding="utf-8", cwd=self.pasta)

    def claro(self):
        with open(self.saida, encoding="utf-8") as f:
            texto = f.read()
        pacote = json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', texto, re.S).group(1))
        return texto, painel_senha.decifrar(pacote, regras.SENHA)

    def test_protegido_nomes_so_depois_de_decifrar(self):
        p = self.rodar("--modo", "protegido")
        self.assertEqual(p.returncode, 0, p.stderr)
        for c in regras.canarios():
            self.assertNotIn(c, p.stdout + p.stderr)
        texto, claro = self.claro()
        self.assertIn("<title>Meu dia protegido</title>", texto)
        self.assertIn("Abrir o meu dia", texto)
        plano = regras.plano_embutido(claro)
        it = plano["blocos"][0]["itens"][0]
        self.assertEqual(it["titulo"], "Zebulom Canarinho Quatrocentos (C7101)")
        self.assertEqual(it["detalhe"]["telefone"], "(00) 97531-0864")
        self.assertEqual(it["detalhe"]["cidade"], "Canaropolis do Norte")
        self.assertEqual(it["mensagem"]["texto"], "Oi, Zebulom Canarinho Quatrocentos, tudo bem? Faz um tempo que não conversamos.")
        self.assertEqual(it["id"], "c-C7101", "o id não muda: é por ele que o estado guardado funciona")
        for c in regras.canarios():
            self.assertNotIn(c, texto)
        with self.assertRaises(vc.ErroVendas):
            painel_senha.decifrar(json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', texto, re.S).group(1)), "outra senha")

    def test_aparencia_sem_telefone_vale_no_meu_dia(self):
        config = os.path.join(self.pasta, "config.json")
        with open(config, "w", encoding="utf-8") as f:
            json.dump({"mostrar_telefone": False}, f)
        self.assertEqual(self.rodar("--modo", "protegido", "--config", config).returncode, 0)
        it = regras.plano_embutido(self.claro()[1])["blocos"][0]["itens"][0]
        self.assertNotIn("telefone", it["detalhe"])
        self.assertEqual(it["detalhe"]["cidade"], "Canaropolis do Norte")

    def test_modo_vem_da_base(self):
        os.makedirs(os.path.join(self.pasta, "base"))
        criar_base.criar_base(os.path.join(self.pasta, "base", "base-de-acompanhamento.xlsx"))
        p = self.rodar()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("só abre com a senha", p.stdout)
        self.assertIn("dados-cifrados", self.claro()[0])

    def test_sem_senha_nao_gera_nada(self):
        os.remove(os.path.join(self.pasta, "privado", "painel-chave.json"))
        p = self.rodar("--modo", "protegido")
        self.assertEqual(p.returncode, 2)
        self.assertIn("painel_senha.py", p.stderr)
        self.assertFalse(os.path.exists(self.saida))

    def test_modo_simples_sem_senha_e_marcador_preenchido(self):
        p = self.rodar("--modo", "simples")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("abre sem senha", p.stdout)
        with open(self.saida, encoding="utf-8") as f:
            pagina = f.read()
        it = regras.plano_embutido(pagina)["blocos"][0]["itens"][0]
        self.assertEqual(it["mensagem"]["texto"], "Oi, C7101, tudo bem? Faz um tempo que não conversamos.")

    def test_plano_que_falta_ou_quebrado(self):
        os.remove(self.plano)
        p = self.rodar("--modo", "simples")
        self.assertEqual(p.returncode, 2)
        self.assertIn("plano_do_dia.py montar", p.stderr)
        with open(self.plano, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        self.assertEqual(self.rodar("--modo", "simples").returncode, 2)
        with self.assertRaises(vc.ErroVendas):
            meu_dia.conferir_plano({"blocos": "x"})


if __name__ == "__main__":
    unittest.main()
