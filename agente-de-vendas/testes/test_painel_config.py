#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes da configuração do painel (painel/config.json) e do scripts/painel_config.py. Dados fictícios.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import painel  # noqa: E402
import painel_config  # noqa: E402
from test_painel import ComPainel, ENTRADAS, HOJE, TRES, texto_visivel  # noqa: E402

REFERENCIA = os.path.join(AQUI, "referencia", "painel_antes_da_configuracao.py")
BLOCOS = ("prioridades", "agenda", "contatos", "retornos", "para_saber", "placar")


def luminancia(cor: str) -> float:
    cor = cor.lstrip("#")
    if len(cor) == 3:
        cor = "".join(c * 2 for c in cor)
    canais = [int(cor[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class ComConfig(ComPainel):
    def gerar_com(self, config=None, sem=(), bruto=None, extra=()):
        """Gera o painel com uma configuração. config=None: sem arquivo de configuração."""
        saida = os.path.join(self.tmp, "painel-config.html")
        arq_config = os.path.join(self.tmp, "config-teste.json")
        if os.path.exists(arq_config):
            os.remove(arq_config)
        if bruto is not None:
            with open(arq_config, "w", encoding="utf-8") as f:
                f.write(bruto)
        elif config is not None:
            with open(arq_config, "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False)
        args = ["--empresa", "Serra Clara", "--hoje", HOJE, "--hora", "08:40", "--numeros", TRES, "--saida", saida, "--config", arq_config]
        for n in ENTRADAS:
            if n not in sem:
                args += ["--" + n, self.arq[n]]
        tela = io.StringIO()
        with redirect_stdout(tela), redirect_stderr(io.StringIO()):
            codigo = painel.principal(args + list(extra))
        self.assertEqual(codigo, 0)
        with open(saida, encoding="utf-8") as f:
            return f.read(), tela.getvalue()


class TesteIgualAoPainelDeAntes(ComConfig):
    """Sem config.json, o HTML tem de ser idêntico, byte a byte, ao do painel.py de antes da configuração."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        spec = importlib.util.spec_from_file_location("painel_de_referencia", REFERENCIA)
        cls.antigo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.antigo)

    def setUp(self):
        if os.path.isfile(os.path.join(PROJETO, "painel", "versoes", "indice.jsonl")):
            self.skipTest("o código do painel desta pasta já passou pelo trilho de evolução: a comparação com o de fábrica não se aplica")

    def comparar(self, args, config_args=()):
        a, b = os.path.join(self.tmp, "ref-antigo.html"), os.path.join(self.tmp, "ref-novo.html")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(self.antigo.principal(args + ["--saida", a]), 0)
            self.assertEqual(painel.principal(args + ["--saida", b] + list(config_args)), 0)
        with open(a, "rb") as f, open(b, "rb") as g:
            antigo, novo = f.read(), g.read()
        self.assertGreater(len(antigo), 5000)
        self.assertEqual(antigo, novo)

    def cenarios(self):
        comum = ["--empresa", "Serra Clara <&>", "--hoje", HOJE, "--hora", "08:40"]
        todas = [x for n in ENTRADAS for x in ("--" + n, self.arq[n])]
        yield comum + todas + ["--numeros", TRES]
        yield comum + todas
        yield comum + todas + ["--numeros", "clientes_ativos,nao_existe", "--mostrar", "3"]
        yield ["--hoje", HOJE, "--hora", "23:59"]
        for falta in ENTRADAS:
            yield comum + [x for n in ENTRADAS if n != falta for x in ("--" + n, self.arq[n])] + ["--numeros", TRES]
        quebrado = os.path.join(self.tmp, "ref-quebrado.json")
        with open(quebrado, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        yield comum + ["--lista", quebrado, "--placar", os.path.join(self.tmp, "ref-nao-existe.json"), "--agenda", self.arq["agenda"]]

    def test_sem_arquivo_de_configuracao_o_html_e_identico(self):
        ausente = ["--config", os.path.join(self.tmp, "nao-existe", "config.json")]
        for args in self.cenarios():
            with self.subTest(args=" ".join(os.path.basename(a) for a in args)):
                self.comparar(args, ausente)

    def test_configuracao_vazia_ou_igual_ao_padrao_tambem_e_identica(self):
        for conteudo in ({}, painel.config_padrao(), {"cor": "petroleo", "letra": "normal", "ordem": list(BLOCOS)}):
            arq = os.path.join(self.tmp, "ref-config.json")
            with open(arq, "w", encoding="utf-8") as f:
                json.dump(conteudo, f)
            for args in list(self.cenarios())[:2]:
                self.comparar(args, ["--config", arq])

    def test_pela_linha_de_comando_na_pasta_sem_config(self):
        pasta = tempfile.mkdtemp(prefix="painel-ref-")
        try:
            args = ["--empresa", "Serra Clara", "--hoje", HOJE, "--hora", "08:40", "--lista", self.arq["lista"], "--placar", self.arq["placar"]]
            antigo = ("import runpy, sys; sys.path.insert(0, sys.argv[1]); alvo = sys.argv[2]; sys.argv = [alvo] + sys.argv[3:]; "
                      "runpy.run_path(alvo, run_name='__main__')")
            for comando, saida in (([sys.executable, "-c", antigo, SCRIPTS, REFERENCIA], "a.html"),
                                   ([sys.executable, os.path.join(SCRIPTS, "painel.py")], "b.html")):
                p = subprocess.run([*comando, *args, "--saida", saida], capture_output=True, text=True, encoding="utf-8", cwd=pasta)
                self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(pasta, "a.html"), "rb") as f, open(os.path.join(pasta, "b.html"), "rb") as g:
                self.assertEqual(f.read(), g.read())
            self.assertEqual(sorted(os.listdir(pasta)), ["a.html", "b.html"])
        finally:
            shutil.rmtree(pasta, ignore_errors=True)


class TesteOpcoesDaConfiguracao(ComConfig):
    def test_cores_sao_lista_fechada_com_contraste_conferido(self):
        self.assertTrue(6 <= len(painel.CORES) <= 8)
        self.assertIn(painel.COR_PADRAO, painel.CORES)
        self.assertEqual(painel.CORES[painel.COR_PADRAO], ("#0a5c66", "#e2eff0", "#7ed0d8", "#173238"))
        claro = {"fundo": "#f3f6f5", "folha": "#ffffff", "tinta": "#14201e", "tinta2": "#475653", "sobre": "#ffffff"}
        escuro = {"fundo": "#0f1615", "folha": "#18211f", "tinta": "#e9efed", "tinta2": "#aebbb8", "sobre": "#0f1615"}
        css = painel.CSS
        for tema in (claro, escuro):   # as cores de base usadas na conta são as do CSS do painel
            for nome, cor in tema.items():
                self.assertIn(f"--{nome}:{cor}", css, nome)
        for nome, (dest, suave, dest_e, suave_e) in painel.CORES.items():
            for cor in (dest, suave, dest_e, suave_e):
                self.assertRegex(cor, r"^#[0-9a-f]{6}$")
            pares = [(dest, claro["fundo"]), (dest, claro["folha"]), (claro["sobre"], dest), (claro["tinta"], suave),
                     (claro["tinta2"], suave), (dest, suave),
                     (dest_e, escuro["fundo"]), (dest_e, escuro["folha"]), (escuro["sobre"], dest_e), (escuro["tinta"], suave_e),
                     (escuro["tinta2"], suave_e), (dest_e, suave_e)]
            for a, b in pares:
                self.assertGreaterEqual(contraste(a, b), 4.5, f"cor {nome}: {a} sobre {b}")

    def test_cor_e_letra_mudam_so_o_estilo_da_tela(self):
        padrao, _ = self.gerar_com()
        pagina, _ = self.gerar_com({"cor": "vinho", "letra": "grande"})
        self.assertIn("@media screen{:root{--destaque:#8a2846;--suave:#f6e4ea}}", pagina)
        self.assertIn("@media screen and (prefers-color-scheme:dark){:root{--destaque:#f0a0b8;--suave:#401a27}}", pagina)
        self.assertIn("@media screen{html{font-size:121%}}", pagina)
        corpo = lambda p: p.split("</style>", 1)[1]   # noqa: E731
        self.assertEqual(corpo(pagina), corpo(padrao))
        self.assertNotIn("avisos do sistema: Configuração", texto_visivel(pagina))

    def test_bloco_desligado_sai_da_pagina_e_os_avisos_ficam(self):
        padrao, _ = self.gerar_com()
        for bloco, classe in (("agenda", "agenda"), ("placar", "placar"), ("para_saber", "para-saber"), ("retornos", "retornos"),
                              ("prioridades", "prioridades"), ("contatos", "contatos")):
            with self.subTest(bloco=bloco):
                pagina, _ = self.gerar_com({"bloco." + bloco: False})
                self.assertNotIn(f'<section class="{classe}"', pagina)
                self.assertEqual(pagina.count("<section"), padrao.count("<section") - 1)
                visivel = texto_visivel(pagina)
                self.assertIn("Blocos desligados neste painel, a pedido: " + painel.NOMES_DOS_BLOCOS[bloco] + ".", visivel)
                for aviso in self.lista["avisos"] + self.placar["avisos"]:
                    self.assertIn(aviso, visivel)
        pagina, _ = self.gerar_com({"bloco." + b: False for b in BLOCOS})
        self.assertEqual(pagina.count("<section"), 1)   # só os avisos
        self.assertIn('id="avisos"', pagina)
        self.assertIn("Protótipo em teste", pagina)

    def test_ordem_dos_blocos(self):
        pagina, _ = self.gerar_com({"ordem": "placar"})
        titulos = ["Placar de novembro", "Hoje em três prioridades", "Agenda de hoje", "Quem contatar hoje", "Retornos e pendências",
                   "Para saber hoje", "Atenção: avisos do sistema"]
        posicoes = [pagina.index(t) for t in titulos]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertIn('<div class="colunas">', pagina)        # o grupo de colunas ficou como era
        self.assertNotIn("colunas livre", pagina)
        pagina, _ = self.gerar_com({"ordem": ["contatos", "para_saber", "placar", "agenda"], "bloco.retornos": False})
        ordem = ["Quem contatar hoje", "Para saber hoje", "Placar de novembro", "Agenda de hoje", "Hoje em três prioridades", "Atenção"]
        posicoes = [pagina.index(">" + t) for t in ordem]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertIn('<div class="colunas livre l1">', pagina)
        self.assertIn(".colunas.livre>.contatos{grid-column:1;grid-row:1/-1}", pagina)
        self.assertEqual(pagina.count('<div class="colunas'), 1)
        for marca in ("section", "div", "ol", "ul", "li"):
            corpo = re.sub(r"<(style|script)>.*?</\1>", "", pagina, flags=re.S)
            self.assertEqual(len(re.findall(rf"<{marca}[ >]", corpo)), corpo.count(f"</{marca}>"), marca)

    def test_telefone_e_cidade(self):
        lista = json.loads(json.dumps(self.lista))
        lista["lista"][0].update({"telefone": "(11) 98765-4321", "cidade": "Cidade Exemplo"})
        arq = self.gravar("lista-com-meta", lista)
        guardado, self.arq["lista"] = self.arq["lista"], arq
        try:
            pagina, _ = self.gerar_com()
            self.assertIn('<p class="meta">(11) 98765-4321, Cidade Exemplo</p>', pagina)
            pagina, _ = self.gerar_com({"mostrar_telefone": False})
            self.assertNotIn("98765-4321", pagina)
            self.assertIn('<p class="meta">Cidade Exemplo</p>', pagina)
            pagina, _ = self.gerar_com({"mostrar_telefone": False, "mostrar_cidade": "nao"})
            self.assertNotIn("98765-4321", pagina)
            self.assertNotIn("Cidade Exemplo", pagina)
        finally:
            self.arq["lista"] = guardado

    def test_cartoes_abertos_e_numeros_do_placar(self):
        pagina, _ = self.gerar_com({"cartoes_abertos": 3})
        self.assertEqual(pagina.split("<details")[0].count('<li class="cartao"'), 3)
        pagina, _ = self.gerar_com({"cartoes_abertos": 3}, extra=["--mostrar", "5"])   # a opção do comando vale mais
        self.assertEqual(pagina.split("<details")[0].count('<li class="cartao"'), 5)
        outros = [c for c in self.placar["indicadores"] if c not in TRES.split(",")][:2]
        pagina, _ = self.gerar_com({"numeros_do_placar": outros})
        self.assertEqual(re.findall(r'data-indicador="([^"]+)"', pagina), outros)
        pagina, _ = self.gerar_com({"numeros_do_placar": []})
        self.assertEqual(re.findall(r'data-indicador="([^"]+)"', pagina), TRES.split(","))

    def test_impressao(self):
        pagina, _ = self.gerar_com({"imprimir.placar": False, "imprimir.agenda": "nao", "imprimir.mensagens": True})
        self.assertIn("@media print{section.agenda,section.placar{display:none}}", pagina)
        self.assertIn("@media print{.mensagem{display:block", pagina)
        self.assertNotIn("section.avisos", pagina)
        self.assertNotIn("imprimir.avisos", painel.chaves_da_config())
        self.assertNotIn("bloco.avisos", painel.chaves_da_config())

    def test_titulos_curtos_e_com_escape(self):
        pagina, _ = self.gerar_com({"titulo." + b: f"Meu <b>{b}</b> & cia" for b in BLOCOS})
        for b in BLOCOS:
            self.assertIn(f">Meu &lt;b&gt;{b}&lt;/b&gt; &amp; cia</h2>", pagina)
        self.assertNotIn("<b>", pagina)
        self.assertIn("Atenção: avisos do sistema", pagina)
        longo = "x" * (painel.TITULO_MAX + 1)
        pagina, tela = self.gerar_com({"titulo.agenda": longo, "titulo.placar": "Linha\nquebrada"})
        self.assertIn("Agenda de hoje", pagina)
        self.assertIn(">Linha quebrada</h2>", pagina)
        self.assertIn(f"o título pode ter até {painel.TITULO_MAX} letras", texto_visivel(pagina))
        self.assertIn("a configuração do painel tem valor que não vale", tela)

    def test_valor_invalido_vira_aviso_visivel_e_volta_ao_padrao(self):
        padrao, _ = self.gerar_com()
        ruim = {"cor": "rosa-choque", "letra": "enorme", "ordem": ["placar", "outro"], "cartoes_abertos": 0, "bloco.agenda": "talvez",
                "mostrar_telefone": 3, "numeros_do_placar": ["a", "b", "c", "d"], "imprimir.mensagens": None,
                "titulo.agenda": 5, "opcao_inventada": True, "evolucao_do_painel_pelo_agente": "quem sabe"}
        pagina, tela = self.gerar_com(ruim)
        visivel = texto_visivel(pagina)
        for chave in ruim:
            self.assertIn(f'A opção "{chave}" veio com o valor', visivel, chave)
        self.assertEqual(visivel.count("O painel usou o padrão."), len(ruim))
        self.assertIn("Configuração do painel:", visivel)
        self.assertIn("essa opção não existe no painel", visivel)
        self.assertIn("as cores que existem são: petroleo, azul", visivel)
        # tirando os avisos, a página é a de fábrica
        sem_avisos = lambda p: re.sub(r'<section class="avisos".*?</section>', "", p, flags=re.S)   # noqa: E731
        self.assertEqual(sem_avisos(pagina), sem_avisos(padrao))
        for bruto in ("{quebrado", "", "[1, 2]", '"texto"', "null"):
            pagina, tela = self.gerar_com(bruto=bruto)
            self.assertIn("O painel usou a aparência de fábrica.", texto_visivel(pagina), bruto)
            self.assertEqual(sem_avisos(pagina), sem_avisos(padrao))
            self.assertIn("Atenção: a configuração do painel", tela)

    def test_validar_chave_aceita_as_formas_comuns(self):
        v = painel.validar_chave
        self.assertIs(v("bloco.agenda", "não"), False)
        self.assertIs(v("bloco.agenda", "Sim"), True)
        self.assertEqual(v("ordem", "placar, para-saber"), ["placar", "para_saber", "prioridades", "agenda", "contatos", "retornos"])
        self.assertEqual(v("cor", " Azul "), "azul")
        self.assertEqual(v("cor", "petróleo"), "petroleo")
        self.assertEqual(v("cartoes_abertos", "12"), 12)
        self.assertEqual(v("numeros_do_placar", "clientes_ativos, taxa_de_resposta"), ["clientes_ativos", "taxa_de_resposta"])
        self.assertEqual(v("titulo.agenda", "  Meus   compromissos "), "Meus compromissos")
        for chave, valor in (("ordem", "placar,placar"), ("cartoes_abertos", "51"), ("cartoes_abertos", True), ("cor", ""),
                             ("titulo.agenda", "CPF 000.000.000-00"), ("titulo.agenda", "fone 11987654321"),
                             ("numeros_do_placar", "a b; drop"), ("nada", "x")):
            with self.assertRaises(ValueError, msg=f"{chave}={valor}"):
                v(chave, valor)
        self.assertEqual(set(painel.config_padrao()), set(painel.chaves_da_config()))


class TestePainelConfig(unittest.TestCase):
    """O script painel_config.py: ver, mudar, desfazer e padrao."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="painel-config-")
        self.config = os.path.join(self.pasta, "painel", "config.json")
        self.historico = os.path.join(self.pasta, "painel", "historico-config.jsonl")

    def tearDown(self):
        shutil.rmtree(self.pasta, ignore_errors=True)

    def rodar(self, *args, espera=0):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel_config.py"), *args], cwd=self.pasta,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, espera, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout + p.stderr

    def ler(self):
        with open(self.config, encoding="utf-8") as f:
            return json.load(f)

    def bytes_da_config(self):
        with open(self.config, "rb") as f:
            return f.read()

    def test_ver_sem_arquivo_nao_cria_nada(self):
        tela = self.rodar("ver")
        self.assertIn("O painel está com a aparência de fábrica.", tela)
        for chave in painel.chaves_da_config():
            self.assertIn(chave, tela)
        self.assertEqual(os.listdir(self.pasta), [])
        dados = json.loads(self.rodar("ver", "--json"))
        self.assertEqual(dados["configuracao"], painel.config_padrao())
        self.assertFalse(dados["existe"])

    def test_mudar_grava_so_o_que_mudou_e_anota_no_historico(self):
        tela = self.rodar("mudar", "mostrar_telefone", "nao")
        self.assertIn('Mudei a opção "mostrar_telefone": de sim para nao.', tela)
        self.assertEqual(self.ler(), {"mostrar_telefone": False})
        self.rodar("mudar", "ordem", "placar")
        self.rodar("mudar", "letra", "grande")
        self.rodar("mudar", "cor", "azul")
        self.rodar("mudar", "titulo.contatos", "Clientes de hoje")
        self.assertEqual(self.ler(), {"mostrar_telefone": False, "letra": "grande", "cor": "azul", "titulo.contatos": "Clientes de hoje",
                                      "ordem": ["placar", "prioridades", "agenda", "contatos", "retornos", "para_saber"]})
        with open(self.historico, encoding="utf-8") as f:
            linhas = [json.loads(li) for li in f]
        self.assertEqual([li["chave"] for li in linhas], ["mostrar_telefone", "ordem", "letra", "cor", "titulo.contatos"])
        self.assertEqual(linhas[0]["antes"], {})
        self.assertEqual(linhas[1]["antes"], {"mostrar_telefone": False})
        self.assertRegex(linhas[0]["quando"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
        self.assertIn("já está com o valor azul", self.rodar("mudar", "cor", "azul"))
        self.assertIn("cor: azul (de fábrica: petroleo)", self.rodar("ver"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.pasta, "painel"))), ["config.json", "historico-config.jsonl"])

    def test_valor_invalido_e_recusado_com_mensagem_clara_e_nada_muda(self):
        self.rodar("mudar", "cor", "verde")
        antes = self.bytes_da_config()
        with open(self.historico, "rb") as f:
            historico = f.read()
        for chave, valor, trecho in (("cor", "rosa", "as cores que existem são"), ("letra", "gigante", "normal ou grande"),
                                     ("cartoes_abertos", "zero", "número inteiro de 1 a 50"), ("ordem", "placar,rodape", 'não existe bloco chamado "rodape"'),
                                     ("bloco.agenda", "talvez", "sim ou nao"), ("titulo.agenda", "x" * 41, "até 40 letras"),
                                     ("bloco.avisos", "nao", "não existe no painel"), ("faixa", "nao", "não existe no painel")):
            tela = self.rodar("mudar", chave, valor, espera=2)
            self.assertIn("ERRO:", tela)
            self.assertIn(trecho, tela)
            self.assertIn("Nada foi mudado.", tela)
        self.assertEqual(self.bytes_da_config(), antes)
        with open(self.historico, "rb") as f:
            self.assertEqual(f.read(), historico)

    def test_desfazer_devolve_a_configuracao_anterior(self):
        self.rodar("mudar", "cor", "azul")
        self.rodar("mudar", "letra", "grande")
        depois_de_duas = self.bytes_da_config()
        self.rodar("mudar", "mostrar_cidade", "nao")
        self.assertIn('Desfiz a mudança da opção "mostrar_cidade"', self.rodar("desfazer"))
        self.assertEqual(self.bytes_da_config(), depois_de_duas)
        self.rodar("desfazer")
        self.assertEqual(self.ler(), {"cor": "azul"})
        self.rodar("desfazer")
        self.assertEqual(self.ler(), {})
        self.assertIn("Não há mudança para desfazer", self.rodar("desfazer"))
        self.assertEqual(self.ler(), {})
        # depois de desfazer, mudar de novo e desfazer volta ao ponto certo
        self.rodar("mudar", "cor", "terra")
        self.rodar("mudar", "cor", "roxo")
        self.rodar("desfazer")
        self.assertEqual(self.ler(), {"cor": "terra"})

    def test_padrao_volta_a_fabrica_e_da_para_desfazer(self):
        self.rodar("mudar", "cor", "grafite")
        self.rodar("mudar", "bloco.placar", "nao")
        antes = self.bytes_da_config()
        self.assertIn("voltou à aparência de fábrica", self.rodar("padrao"))
        self.assertEqual(self.ler(), {})
        self.assertIn("já está com a aparência de fábrica", self.rodar("padrao"))
        self.assertIn("Desfiz a volta à aparência de fábrica", self.rodar("desfazer"))
        self.assertEqual(self.bytes_da_config(), antes)

    def test_chave_de_evolucao_so_a_lumina_liga_de_novo(self):
        self.rodar("mudar", "evolucao_do_painel_pelo_agente", "nao")
        self.assertEqual(self.ler(), {"evolucao_do_painel_pelo_agente": False})
        tela = self.rodar("mudar", "evolucao_do_painel_pelo_agente", "sim", espera=2)
        self.assertIn("Quem liga de novo a evolução do painel pelo agente é a Lumina", tela)
        self.rodar("desfazer")      # desfazer não religa
        self.assertEqual(self.ler(), {"evolucao_do_painel_pelo_agente": False})
        self.rodar("mudar", "cor", "azul")
        self.rodar("padrao")        # voltar ao padrão não religa
        self.assertEqual(self.ler(), {"evolucao_do_painel_pelo_agente": False})
        self.rodar("mudar", "evolucao_do_painel_pelo_agente", "sim", "--pela-lumina")
        self.assertEqual(self.ler(), {})

    def test_arquivo_estragado_a_mao_nao_trava_o_script(self):
        os.makedirs(os.path.dirname(self.config))
        with open(self.config, "w", encoding="utf-8") as f:
            f.write('{"cor": "azul", "letra": "enorme", "inventada": 1')
        self.assertIn("Não consegui ler o arquivo de configuração", self.rodar("ver"))
        self.rodar("mudar", "cor", "verde")
        self.assertEqual(self.ler(), {"cor": "verde"})

    def test_o_painel_le_a_configuracao_gravada_pelo_script(self):
        self.rodar("mudar", "cor", "roxo")
        self.rodar("mudar", "bloco.para_saber", "nao")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel.py"), "--hoje", HOJE, "--hora", "08:40"], cwd=self.pasta,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(self.pasta, "saidas", "painel.html"), encoding="utf-8") as f:
            pagina = f.read()
        self.assertIn("--destaque:#5b3f98", pagina)
        self.assertNotIn('class="para-saber"', pagina)
        self.assertNotIn("avisos do sistema", pagina)

    def test_ajuda_e_comando_vazio(self):
        tela = self.rodar("--help")
        for trecho in ("ver", "mudar", "desfazer", "padrao", "Exemplos:"):
            self.assertIn(trecho, tela)
        self.rodar(espera=2)
        self.assertEqual(painel_config.NOME_DO_HISTORICO, "historico-config.jsonl")


if __name__ == "__main__":
    unittest.main()
