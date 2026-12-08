#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do arquivo de permissões do projeto (.claude/settings.json), que é parte do produto entregue.

Confere que o arquivo é JSON válido no formato do Claude Code e que traz as negações que protegem a pasta
privado, os testes de regras fixas e os scripts protegidos, e as liberações dos scripts da rotina.
"""
import json
import os
import re
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
ARQUIVO = os.path.join(PROJETO, ".claude", "settings.json")

NEGACOES_OBRIGATORIAS = [
    "Read(/privado/**)", "Edit(/privado/**)", "Read(**/privado/**)", "Edit(**/privado/**)",
    "Edit(/testes/test_painel_regras.py)", "Edit(/testes/test_painel_mutacao.py)", "Edit(/scripts/painel_versoes.py)",
    "Edit(/testes/test_meu_dia_regras.py)", "Edit(/testes/test_meu_dia_mutacao.py)", "Edit(/scripts/meu_dia.py)",
    "Edit(/scripts/meu_dia_modelo.html)",
    "Edit(/scripts/privado.py)", "Edit(/scripts/painel_senha.py)", "Edit(/scripts/painel_protegido.py)",
    "Edit(/scripts/conectar_bling.py)", "Edit(/scripts/apagar_dados.py)", "Edit(/scripts/fontes/**)",
    "Edit(/.claude/settings.json)",
    "Bash(python3 scripts/conectar_bling.py *)", "Bash(python3 scripts/painel_senha.py *)", "Bash(python3 scripts/apagar_dados.py *)",
    "Bash(python3 -c *)",
]
SO_DA_PESSOA = {"conectar_bling.py", "painel_senha.py", "apagar_dados.py"}
FORA_DA_ROTINA = {"criar_base.py"}   # só a Lumina usa, na implantação


def ler(*partes):
    with open(os.path.join(PROJETO, *partes), encoding="utf-8") as f:
        return f.read()


class TestePermissoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ARQUIVO, encoding="utf-8") as f:
            cls.texto = f.read()
        cls.cfg = json.loads(cls.texto)
        cls.allow = cls.cfg["permissions"]["allow"]
        cls.deny = cls.cfg["permissions"]["deny"]

    def test_json_valido_no_formato_do_claude_code(self):
        self.assertEqual(set(self.cfg), {"$schema", "permissions"})
        self.assertEqual(set(self.cfg["permissions"]), {"allow", "deny"})
        regra = re.compile(r"^(Bash|Read|Edit)\([^()]+\)$")
        for r in self.allow + self.deny:
            self.assertRegex(r, regra, r)
        self.assertNotIn("//", self.texto.replace("https://", ""))   # sem comentário: o arquivo é JSON estrito

    def test_negacoes_esperadas(self):
        for r in NEGACOES_OBRIGATORIAS:
            self.assertIn(r, self.deny, r)

    def test_nada_liberado_na_pasta_privado_nem_nos_scripts_da_pessoa(self):
        for r in self.allow:
            self.assertNotIn("privado/", r, r)
            for s in SO_DA_PESSOA:
                self.assertNotIn(s, r, r)
        self.assertFalse([r for r in self.allow if r.startswith("Read(")], "a leitura já é livre dentro do projeto")
        self.assertNotIn("Bash", self.allow)
        self.assertFalse([r for r in self.allow if r in ("Bash(*)", "Edit", "Edit(*)") or r.startswith("Bash(python3 *")])

    def test_scripts_da_rotina_liberados_e_existentes(self):
        liberados = {m.group(1) for r in self.allow for m in [re.match(r"Bash\(python3 scripts/([a-z_]+\.py) \*\)$", r)] if m}
        for nome in liberados:
            self.assertTrue(os.path.isfile(os.path.join(PROJETO, "scripts", nome)), nome)
        # todo script citado nas skills, no CLAUDE.md e nos subagentes roda sem pedido técnico de aprovação
        docs = [("CLAUDE.md",)] + [(".claude", "skills", s, "SKILL.md") for s in os.listdir(os.path.join(PROJETO, ".claude", "skills"))]
        docs += [(".claude", "agents", a) for a in os.listdir(os.path.join(PROJETO, ".claude", "agents"))]
        for partes in docs:
            for nome in set(re.findall(r"python3 scripts/([a-z_]+\.py)", ler(*partes))):
                if nome in SO_DA_PESSOA | FORA_DA_ROTINA:
                    continue
                self.assertIn(nome, liberados, f"{'/'.join(partes)}: {nome} não está liberado no .claude/settings.json")
        for s in SO_DA_PESSOA:
            self.assertIn(f"Bash(python3 scripts/{s} *)", self.deny)

    def test_edicao_liberada_so_onde_o_agente_trabalha(self):
        edits = [r for r in self.allow if r.startswith("Edit(")]
        self.assertEqual(sorted(edits), sorted(["Edit(/saidas/**)", "Edit(/dados/pedidos/_recebido.json)", "Edit(/scripts/painel.py)"]))

    def test_guia_cita_a_documentacao_e_o_trecho_do_conector(self):
        guia = ler("implantacao", "guia-do-bling.md")
        self.assertIn("code.claude.com/docs/en/permissions", guia)
        self.assertIn("mcp__NOME_DO_SERVIDOR_DO_BLING__*", guia)
        self.assertIn("mcp__NOME_DO_SERVIDOR_DO_BLING__*", ler("implantacao", "checklist-de-implantacao.md"))


if __name__ == "__main__":
    unittest.main()
