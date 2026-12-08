#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do painel cifrado do modo protegido (scripts/painel_protegido.py e scripts/painel_senha.py).

1. As REGRAS FIXAS do painel (testes/test_painel_regras.py, sem nenhuma mudança) rodam de novo sobre o conteúdo
   decifrado do painel protegido, pelo programa de teste painel_protegido_sob_regras.py.
2. Criptografia: ida e volta, senha errada, arquivo sem texto claro, nenhuma cópia temporária.
3. A tela de senha: sem recurso externo, sem rede, com política de segurança de conteúdo.
4. No Chromium sem interface (se o playwright estiver instalado): senha certa abre, errada não, Copiar funciona.
Dados fictícios.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import painel_protegido  # noqa: E402
import painel_senha  # noqa: E402
import privado  # noqa: E402
import test_painel_regras as tpr  # noqa: E402
import vendas_core as vc  # noqa: E402

ADAPTADOR = os.path.join(AQUI, "painel_protegido_sob_regras.py")
SENHA = "uma frase de teste longa"
NOME = "Zebulom Canarinho Quatrocentos"
TELEFONE = "(00) 97531-0864"


# ---------------------------------------------------------------------------
# 1. Regras fixas sobre o conteúdo decifrado
# ---------------------------------------------------------------------------

class _NoModoProtegido:
    @classmethod
    def setUpClass(cls):
        cls._alvo_original = tpr.ALVO
        tpr.ALVO = ADAPTADOR
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        tpr.ALVO = cls._alvo_original
        super().tearDownClass()


class RegrasDaPaginaNoModoProtegido(_NoModoProtegido, tpr.RegrasDaPagina):
    """As regras da página, sobre o painel protegido depois de decifrado."""


class RegrasDosDadosNoModoProtegido(_NoModoProtegido, tpr.RegrasDosDados):
    """Escape, nada de dado em script ou estilo, nenhum CPF ou CNPJ, sobre o painel protegido decifrado."""


class RegrasDeEntradaRuimNoModoProtegido(_NoModoProtegido, tpr.RegrasDeEntradaRuim):
    """Entrada ausente, quebrada ou com formato errado não derruba o painel protegido."""


# ---------------------------------------------------------------------------
# 2 e 3. Criptografia e tela de senha
# ---------------------------------------------------------------------------

def montar_projeto(pasta, iteracoes=painel_senha.ITERACOES):
    os.makedirs(os.path.join(pasta, "saidas"), exist_ok=True)
    dados = privado.pessoas_vazias()
    c1 = privado.pessoa_nova_manual(dados, NOME, telefone=TELEFONE, cidade="Vila Canarinho")
    c2 = privado.pessoa_nova_manual(dados, 'Loja <b>"Aspas"</b> & Cia')
    privado.gravar_pessoas(dados, pasta)
    painel_senha.gravar_chave(pasta, painel_senha.nova_chave(SENHA, iteracoes=iteracoes))
    lista = {"data_referencia": "2026-12-03", "resumo": {"na_lista": 2, "na_lista_por_motivo": {"cliente parado": 2}},
             "lista": [{"ordem": 1, "contato_id": c1, "cliente": c1, "motivo": "cliente parado", "frase": "sem pedido há 91 dias"},
                       {"ordem": 2, "contato_id": c2, "cliente": c2, "motivo": "cliente parado", "frase": "sem pedido há 70 dias"}],
             "avisos": []}
    mensagens = {"mensagens": [{"contato_id": c1, "cliente": c1, "texto": "Oi, {nome}, tudo bem? Faz um tempo que não conversamos.",
                                "modelo": "L1", "variacao": "A"}]}
    para_saber = {"prioridades": [{"texto": f"Retorno de {c1}", "porque": "estava combinado", "fonte": "base"}]}
    for nome, obj in (("lista", lista), ("mensagens", mensagens), ("para-saber", para_saber)):
        with open(os.path.join(pasta, "saidas", nome + ".json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
    return {"empresa": "Empresa de Teste", "hoje": "2026-12-03", "hora": "08:40", "lista": os.path.join(pasta, "saidas", "lista.json"),
            "mensagens": os.path.join(pasta, "saidas", "mensagens.json"), "para_saber": os.path.join(pasta, "saidas", "para-saber.json"),
            "saida": os.path.join(pasta, "saidas", "painel.html")}


def pacote_do_arquivo(caminho):
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()
    m = re.search(r'<script type="application/json" id="dados-cifrados">(.*?)</script>', texto, re.S)
    return texto, json.loads(m.group(1))


class TesteCifra(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="painel-cifrado-")
        cls.opcoes = montar_projeto(cls.tmp)
        cls.antes = set(os.listdir(os.path.join(cls.tmp, "saidas")))
        cls.r = painel_protegido.gerar(cls.opcoes, cls.tmp)
        cls.texto, cls.pacote = pacote_do_arquivo(cls.opcoes["saida"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_ida_e_volta(self):
        claro = painel_senha.decifrar(self.pacote, SENHA)
        self.assertTrue(claro.startswith("<!DOCTYPE html>"))
        self.assertIn(NOME + " (C0001)", claro)
        self.assertIn(TELEFONE, claro)
        self.assertIn(f"Oi, {NOME}, tudo bem?", claro)
        self.assertIn("&lt;b&gt;", claro)                   # nome com marca vira texto, não marca
        self.assertNotIn("{nome}", claro)
        self.assertEqual(self.r["clientes_com_nome"], 2)

    def test_senha_errada_nao_abre(self):
        for errada in ("uma frase de teste longA", "", SENHA + " "):
            with self.assertRaises(vc.ErroVendas):
                painel_senha.decifrar(self.pacote, errada)

    def test_conteudo_alterado_nao_abre(self):
        mexido = dict(self.pacote)
        bruto = bytearray(painel_senha.de_b64(mexido["cifrado"]))
        bruto[10] ^= 1
        mexido["cifrado"] = painel_senha.b64(bytes(bruto))
        with self.assertRaises(vc.ErroVendas):
            painel_senha.decifrar(mexido, SENHA)

    def test_arquivo_sem_texto_claro(self):
        claro = painel_senha.decifrar(self.pacote, SENHA)
        for trecho in (NOME, "Zebulom", "97531", "Vila Canarinho", "Aspas", "Faz um tempo", "sem pedido há 91 dias",
                       "Quem contatar hoje", "C0001"):
            self.assertNotIn(trecho, self.texto, trecho)
        self.assertGreater(len(claro), 5000)
        self.assertEqual(self.pacote["iteracoes"], painel_senha.ITERACOES)
        self.assertGreaterEqual(painel_senha.ITERACOES, 600_000)
        self.assertEqual(len(painel_senha.de_b64(self.pacote["sal"])), 16)
        self.assertEqual(len(painel_senha.de_b64(self.pacote["nonce"])), 12)
        self.assertNotIn("chave_conteudo", self.texto)       # a chave de conteúdo nunca vai para o arquivo

    def test_nenhuma_copia_temporaria(self):
        self.assertEqual(set(os.listdir(os.path.join(self.tmp, "saidas"))), self.antes | {"painel.html"})
        for raiz, _, nomes in os.walk(self.tmp):
            if os.path.join(self.tmp, "privado") in raiz:
                continue
            for n in nomes:
                with open(os.path.join(raiz, n), "rb") as f:
                    self.assertNotIn(NOME.encode(), f.read(), n)

    def test_nonce_novo_a_cada_painel(self):
        painel_protegido.gerar(self.opcoes, self.tmp)
        _, outro = pacote_do_arquivo(self.opcoes["saida"])
        self.assertNotEqual(outro["nonce"], self.pacote["nonce"])
        self.assertEqual(painel_senha.decifrar(outro, SENHA), painel_senha.decifrar(self.pacote, SENHA))

    def test_tela_de_senha_sem_rede_nem_recurso_externo(self):
        tela = self.texto.lower()
        self.assertIn("content-security-policy", tela)
        self.assertIn("default-src 'none'", tela)
        self.assertNotIn("http://", tela)
        self.assertNotIn("https://", tela)
        for proibido in ("fetch(", "xmlhttprequest", "websocket", "eventsource", "sendbeacon", "import(", "localstorage",
                         "sessionstorage", "indexeddb", "document.cookie", "serviceworker", "window.open", "location",
                         "<img", "<link", "<iframe", "src=", "eval(", "new function"):
            self.assertNotIn(proibido, tela, proibido)
        self.assertEqual(tela.count("<form"), 1)
        self.assertEqual(tela.count("<input"), 1)
        self.assertIn('type="password"', tela)
        self.assertIn("protótipo em teste", tela)


class TesteSemCondicoes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="painel-cifrado-sem-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.opcoes = montar_projeto(self.tmp, iteracoes=1000)

    def argumentos(self):
        args = []
        for k in ("empresa", "hoje", "hora", "lista", "mensagens", "saida"):
            args += ["--" + k, self.opcoes[k]]
        return args + ["--projeto", self.tmp]

    def test_sem_senha_definida_nao_gera_nada(self):
        os.remove(os.path.join(self.tmp, "privado", "painel-chave.json"))
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel_protegido.py"), *self.argumentos()],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 2)
        self.assertIn("painel_senha.py", p.stderr)
        self.assertFalse(os.path.exists(self.opcoes["saida"]))

    def test_sem_a_biblioteca_explica_e_nao_gera_painel(self):
        codigo = ("import sys; sys.modules['cryptography'] = None; sys.path.insert(0, %r); sys.argv = ['painel_protegido.py'] + %r; "
                  "import painel_protegido, vendas_core as vc; vc.executar(painel_protegido.principal)") % (SCRIPTS, self.argumentos())
        p = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("pip install cryptography", p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        self.assertFalse(os.path.exists(self.opcoes["saida"]))

    def test_saida_no_terminal_sem_dado_pessoal(self):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel_protegido.py"), *self.argumentos()],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Painel protegido gravado", p.stdout)
        for trecho in (NOME, "97531", "Vila Canarinho", "Aspas"):
            self.assertNotIn(trecho, p.stdout + p.stderr)

    def test_senha_so_pela_pessoa_no_terminal(self):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel_senha.py"), "--projeto", self.tmp],
                           capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 2)
        self.assertIn("só pode ser rodado pela própria pessoa", p.stderr)

    def test_senha_curta_recusada(self):
        with self.assertRaises(vc.ErroVendas):
            painel_senha.nova_chave("curta")


class TestePreviaProtegida(unittest.TestCase):
    """No modo protegido, a prévia da evolução do painel também sai cifrada."""

    def test_previa_cifrada(self):
        import criar_base
        tmp = tempfile.mkdtemp(prefix="previa-protegida-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        proj = os.path.join(tmp, "vendas-em-dia")
        ignorar = shutil.ignore_patterns("__pycache__", "versoes", "config.json", "historico-config.jsonl")
        for pasta in ("scripts", "testes", "referencias", "painel"):
            shutil.copytree(os.path.join(PROJETO, pasta), os.path.join(proj, pasta), ignore=ignorar)
        shutil.copy(os.path.join(PROJETO, "CLAUDE.md"), proj)
        os.makedirs(os.path.join(proj, "base"))
        criar_base.criar_base(os.path.join(proj, "base", "base-de-acompanhamento.xlsx"))
        opcoes = montar_projeto(proj, iteracoes=1000)

        def rodar(*args):
            p = subprocess.run([sys.executable, os.path.join(proj, "scripts", "painel_versoes.py"), *args], cwd=proj,
                               capture_output=True, text=True, encoding="utf-8")
            return p
        self.assertEqual(rodar("guardar", "--descricao", "teste da prévia protegida").returncode, 0)
        p = rodar("conferir")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        p = rodar("previa", "--empresa", "Empresa de Teste", "--hoje", "2026-12-03", "--hora", "08:40",
                  "--lista", opcoes["lista"], "--mensagens", opcoes["mensagens"])
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        texto, pacote = pacote_do_arquivo(os.path.join(proj, "saidas", "painel-previa.html"))
        self.assertNotIn("Zebulom", texto)
        self.assertIn(NOME, painel_senha.decifrar(pacote, SENHA))
        self.assertNotIn("Zebulom", p.stdout + p.stderr)
        rodar("restaurar")


# ---------------------------------------------------------------------------
# 4. No navegador
# ---------------------------------------------------------------------------

def _chromium_disponivel():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


@unittest.skipUnless(_chromium_disponivel(), "playwright com Chromium não está instalado: teste no navegador não rodou")
class TesteNoNavegador(unittest.TestCase):
    """Abre o arquivo por file:// no Chromium sem interface. Safari, Firefox e celular NÃO são testados aqui."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="painel-navegador-")
        cls.opcoes = montar_projeto(cls.tmp)
        painel_protegido.gerar(cls.opcoes, cls.tmp)
        cls.url = "file://" + os.path.abspath(cls.opcoes["saida"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @staticmethod
    def esperar(condicao, tempo=40):
        fim = time.time() + tempo
        while time.time() < fim:
            try:
                if condicao():
                    return True
            except Exception:
                pass
            time.sleep(0.2)
        return False

    def test_senha_certa_abre_errada_nao_e_copiar_funciona(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            navegador = p.chromium.launch()
            try:
                ctx = navegador.new_context(permissions=["clipboard-read", "clipboard-write"])
                pg = ctx.new_page()
                erros, pedidos = [], []
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.on("request", lambda r: pedidos.append(r.url))
                pg.goto(self.url)
                pg.fill("#senha", "senha errada de proposito")
                pg.click("button[type=submit]")
                self.assertTrue(self.esperar(lambda: "Senha errada" in pg.inner_text("#retorno")))
                self.assertNotIn("Zebulom", pg.content())
                pg.fill("#senha", SENHA)
                pg.click("button[type=submit]")
                self.assertTrue(self.esperar(lambda: "Zebulom" in pg.inner_text("body")))
                corpo = pg.inner_text("body")
                self.assertIn(NOME + " (C0001)", corpo)
                self.assertIn(TELEFONE, corpo)
                self.assertIn('Loja <b>"Aspas"</b> & Cia', corpo)   # aparece como texto, sem virar marca
                pg.click("button.copiar")
                self.assertTrue(self.esperar(lambda: "copiada" in pg.inner_text(".retorno").lower(), 10))
                self.assertEqual(erros, [])
                self.assertEqual(pedidos, [self.url])            # nenhuma requisição além do próprio arquivo
                # o texto copiado, lido numa aba sem a política de conteúdo (só para o teste conseguir ler)
                ctx2 = navegador.new_context(permissions=["clipboard-read", "clipboard-write"], bypass_csp=True)
                pg2 = ctx2.new_page()
                pg2.goto(self.url)
                pg2.fill("#senha", SENHA)
                pg2.click("button[type=submit]")
                self.assertTrue(self.esperar(lambda: "Zebulom" in pg2.inner_text("body")))
                pg2.click("button.copiar")
                time.sleep(0.5)
                self.assertEqual(pg2.evaluate("navigator.clipboard.readText()"),
                                 f"Oi, {NOME}, tudo bem? Faz um tempo que não conversamos.")
            finally:
                navegador.close()


if __name__ == "__main__":
    unittest.main()
