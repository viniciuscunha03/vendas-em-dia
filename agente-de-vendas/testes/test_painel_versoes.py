#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do trilho de evolução do painel (scripts/painel_versoes.py). Rodam em cópia do projeto: nada aqui muda.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
HOJE = "2026-12-03"
MUDANCA_BOA = ("<p>Este painel é só para leitura. Ele não grava nada e não envia nada.</p>",
               "<p>Este painel é só para leitura. Ele não grava nada e não envia nada.</p>\n<p>Dúvidas sobre o painel: fale com a Lumina.</p>")
MUDANCA_RUIM = ('JS = """\n(function(){\n', 'JS = """\n(function(){\n  fetch(\'registro\');\n')


def sha(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class ComCopiaDoProjeto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="versoes-painel-")
        self.proj = os.path.join(self.tmp, "vendas-em-dia")
        ignorar = shutil.ignore_patterns("__pycache__", "versoes", "config.json", "historico-config.jsonl")
        for pasta in ("scripts", "testes", "referencias", "painel"):
            shutil.copytree(os.path.join(PROJETO, pasta), os.path.join(self.proj, pasta), ignore=ignorar)
        shutil.copy(os.path.join(PROJETO, "CLAUDE.md"), self.proj)
        os.makedirs(os.path.join(self.proj, "saidas"))
        self.painel = os.path.join(self.proj, "scripts", "painel.py")
        self.versoes = os.path.join(self.proj, "painel", "versoes")
        with open(self.painel, "rb") as f:
            self.original = f.read()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rodar(self, *args, espera=0):
        p = subprocess.run([sys.executable, os.path.join(self.proj, "scripts", "painel_versoes.py"), *args], cwd=self.proj,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, espera, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout + p.stderr

    def mudar_painel(self, trecho, troca):
        texto = self.original.decode("utf-8")
        self.assertEqual(texto.count(trecho), 1)
        with open(self.painel, "w", encoding="utf-8") as f:
            f.write(texto.replace(trecho, troca))

    def arquivos_de_versao(self):
        if not os.path.isdir(self.versoes):
            return []
        return sorted(n for n in os.listdir(self.versoes) if n.startswith("painel-"))

    def situacao(self):
        return json.loads(self.rodar("situacao", "--json"))


class TesteGuardarERestaurar(ComCopiaDoProjeto):
    def test_guardar_copia_o_painel_e_abre_a_mudanca(self):
        self.assertIn("Nenhuma mudança em andamento.", self.rodar("situacao"))
        self.assertIn("Nenhuma versão guardada ainda.", self.rodar("listar"))
        tela = self.rodar("guardar", "--descricao", "bloco novo de aniversários")
        self.assertIn('Mudança aberta: "bloco novo de aniversários".', tela)
        versoes = self.arquivos_de_versao()
        self.assertEqual(len(versoes), 1)
        self.assertRegex(versoes[0], r"^painel-\d{8}-\d{6}\.py$")
        with open(os.path.join(self.versoes, versoes[0]), "rb") as f:
            self.assertEqual(f.read(), self.original)
        lista = json.loads(self.rodar("listar", "--json"))
        self.assertEqual(lista[0]["sha256"], hashlib.sha256(self.original).hexdigest())
        self.assertEqual(lista[0]["descricao"], "bloco novo de aniversários")
        s = self.situacao()
        self.assertEqual(s["mudanca_em_andamento"]["versao_anterior"], lista[0]["versao"])
        self.assertFalse(s["codigo_de_agora_conferido"])
        self.assertEqual(set(s["impressao_digital"]), {"testes/test_painel_regras.py", "scripts/painel_versoes.py"})
        # uma mudança por vez
        tela = self.rodar("guardar", "--descricao", "outra", espera=2)
        self.assertIn("Já existe uma mudança do painel em andamento", tela)
        self.assertEqual(len(self.arquivos_de_versao()), 1)

    def test_restaurar_devolve_o_arquivo_byte_a_byte_e_nao_apaga_nada(self):
        self.rodar("guardar", "--descricao", "teste de restauração")
        self.mudar_painel(*MUDANCA_RUIM)
        tentativa = sha(self.painel)
        self.assertNotEqual(tentativa, hashlib.sha256(self.original).hexdigest())
        tela = self.rodar("restaurar")
        self.assertIn("Painel restaurado para a versão", tela)
        with open(self.painel, "rb") as f:
            self.assertEqual(f.read(), self.original)
        # a tentativa ficou guardada, e a versão de antes continua lá
        lista = json.loads(self.rodar("listar", "--json"))
        self.assertEqual([it["tipo"] for it in lista], ["guardada", "tentativa"])
        self.assertEqual(lista[1]["sha256"], tentativa)
        self.assertEqual(len(self.arquivos_de_versao()), 2)
        self.assertIsNone(self.situacao()["mudanca_em_andamento"])
        # restaurar de novo, pelo nome, não cria versão repetida e não apaga
        self.rodar("restaurar", "--versao", lista[1]["versao"])
        self.assertEqual(sha(self.painel), tentativa)
        self.rodar("restaurar", "--versao", lista[0]["versao"])
        with open(self.painel, "rb") as f:
            self.assertEqual(f.read(), self.original)
        self.assertEqual(len(self.arquivos_de_versao()), 2)

    def test_restaurar_recusa_versao_que_nao_existe_ou_foi_mexida(self):
        self.assertIn("Diga qual versão restaurar", self.rodar("restaurar", espera=2))
        self.assertIn('Não achei a versão "20200101-000000"', self.rodar("restaurar", "--versao", "20200101-000000", espera=2))
        self.rodar("guardar", "--descricao", "teste")
        with open(os.path.join(self.versoes, self.arquivos_de_versao()[0]), "a", encoding="utf-8") as f:
            f.write("# mexido\n")
        self.mudar_painel(*MUDANCA_BOA)
        mudado = sha(self.painel)
        self.assertIn("não está igual a quando foi guardado", self.rodar("restaurar", espera=2))
        self.assertEqual(sha(self.painel), mudado)

    def test_o_script_nunca_apaga_versao(self):
        with open(os.path.join(PROJETO, "scripts", "painel_versoes.py"), encoding="utf-8") as f:
            fonte = f.read()
        for proibido in ("os.remove", "os.unlink", "os.rmdir", "send2trash", ".unlink("):
            self.assertNotIn(proibido, fonte)
        self.assertEqual(fonte.count("shutil.rmtree"), 1)   # só a pasta vazia e temporária do conferir
        self.assertIn("shutil.rmtree(vazia", fonte)


class TesteTrilhoCompleto(ComCopiaDoProjeto):
    def test_promover_e_recusado_sem_conferir_aprovado(self):
        tela = self.rodar("promover", espera=2)
        self.assertIn("Não há mudança do painel em andamento", tela)
        self.rodar("guardar", "--descricao", "frase a mais no rodapé")
        tela = self.rodar("promover", espera=2)
        self.assertIn("está igual à versão guardada", tela)
        self.mudar_painel(*MUDANCA_BOA)
        tela = self.rodar("promover", espera=2)
        self.assertIn("Não promovi. O código de agora não passou no conferir", tela)
        tela = self.rodar("previa", "--hoje", HOJE, espera=2)
        self.assertIn("A prévia só é montada com código que passou no conferir", tela)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "saidas", "painel-previa.html")))
        self.assertIn("Não há mudança promovida esperando registro", self.rodar("registrar", "--pedido", "x", "--mudou", "y", espera=2))
        self.assertEqual([it["tipo"] for it in json.loads(self.rodar("listar", "--json"))], ["guardada"])

    def test_mudanca_que_fere_regra_fixa_e_reprovada_e_nao_passa(self):
        self.rodar("guardar", "--descricao", "registrar clique no painel")
        self.mudar_painel(*MUDANCA_RUIM)
        tela = self.rodar("conferir", espera=1)
        self.assertIn("REPROVADO", tela)
        self.assertIn("Regra fixa que falhou: O JavaScript da página não chama a rede, não guarda nada e não abre outra página.", tela)
        self.assertNotIn("Traceback", tela)
        self.assertIn("Não promovi.", self.rodar("promover", espera=2))
        self.assertIn("A prévia só é montada", self.rodar("previa", "--hoje", HOJE, espera=2))
        self.rodar("restaurar")
        with open(self.painel, "rb") as f:
            self.assertEqual(f.read(), self.original)

    def test_trilho_completo_com_mudanca_boa(self):
        # o cliente já ajustou a aparência: o conferir não pode depender disso
        with open(os.path.join(self.proj, "painel", "config.json"), "w", encoding="utf-8") as f:
            json.dump({"cor": "azul", "ordem": ["placar", "prioridades", "agenda", "contatos", "retornos", "para_saber"],
                       "bloco.agenda": False}, f)
        self.rodar("guardar", "--descricao", "frase a mais no rodapé")
        anterior = self.arquivos_de_versao()[0][len("painel-"):-3]
        self.mudar_painel(*MUDANCA_BOA)
        bom = sha(self.painel)
        tela = self.rodar("conferir")
        self.assertIn("APROVADO", tela)
        self.assertTrue(self.situacao()["codigo_de_agora_conferido"])
        # mexeu depois de conferir: não promove nem mostra prévia
        with open(self.painel, "a", encoding="utf-8") as f:
            f.write("\n# linha a mais depois do conferir\n")
        self.assertIn("mudou depois de conferido", self.rodar("promover", espera=2))
        self.assertIn("A prévia só é montada", self.rodar("previa", "--hoje", HOJE, espera=2))
        self.mudar_painel(*MUDANCA_BOA)
        self.assertEqual(sha(self.painel), bom)
        # prévia: lugar fixo, não troca o painel de verdade
        self.assertIn("Não use --saida na prévia", self.rodar("previa", "--hoje", HOJE, "--saida", "x.html", espera=2))
        self.assertIn("Passe para a prévia as mesmas opções", self.rodar("previa", espera=2))
        tela = self.rodar("previa", "--empresa", "Empresa de Teste", "--hoje", HOJE, "--hora", "08:40")
        self.assertIn("Prévia gravada em:", tela)
        self.assertEqual(os.listdir(os.path.join(self.proj, "saidas")), ["painel-previa.html"])
        with open(os.path.join(self.proj, "saidas", "painel-previa.html"), encoding="utf-8") as f:
            previa = f.read()
        self.assertIn("Dúvidas sobre o painel: fale com a Lumina.", previa)
        self.assertIn("--destaque:#1d4f91", previa)     # a prévia usa a configuração do cliente
        # promover e registrar
        tela = self.rodar("promover")
        self.assertIn("Mudança promovida.", tela)
        self.assertEqual(sha(self.painel), bom)
        self.assertIn("ainda não foi registrada", self.rodar("guardar", "--descricao", "outra", espera=2))
        self.assertIn("CPF ou CNPJ", self.rodar("registrar", "--pedido", "cliente 000.000.000-00", "--mudou", "x", espera=2))
        tela = self.rodar("registrar", "--pedido", "queria saber com quem falar | quando o painel confunde",
                          "--mudou", "Frase nova no rodapé com o contato da Lumina.")
        self.assertIn("Mudança registrada", tela)
        with open(os.path.join(self.proj, "painel", "alteracoes.md"), encoding="utf-8") as f:
            linhas = f.read().splitlines()
        self.assertTrue(linhas[0].startswith("# Alterações do painel"))
        ultima = linhas[-1]
        lista = json.loads(self.rodar("listar", "--json"))
        self.assertEqual([it["tipo"] for it in lista], ["guardada", "promovida"])
        self.assertEqual(lista[1]["sha256"], bom)
        self.assertRegex(ultima, r"^\| \d{2}/\d{2}/\d{4} \| queria saber com quem falar / quando o painel confunde \| "
                                 r"Frase nova no rodapé com o contato da Lumina\. \| " + anterior + r" \| " + lista[1]["versao"] + r" \|$")
        with open(os.path.join(self.proj, "painel", "ideias.md"), encoding="utf-8") as f:
            ideias = f.read()
        self.assertIn("Mudança feita neste cliente, para levar ao modelo", ideias.splitlines()[-1])
        s = self.situacao()
        self.assertIsNone(s["mudanca_em_andamento"])
        self.assertIsNone(s["falta_registrar"])
        self.assertEqual(s["versoes_guardadas"], 2)
        # dá para voltar à versão de fábrica depois de promovida
        self.rodar("restaurar", "--versao", anterior)
        with open(self.painel, "rb") as f:
            self.assertEqual(f.read(), self.original)
        self.assertEqual(len(self.arquivos_de_versao()), 2)


class TesteChaveEIdeias(ComCopiaDoProjeto):
    def test_com_a_chave_desligada_na_configuracao_so_da_para_anotar(self):
        with open(os.path.join(self.proj, "painel", "config.json"), "w", encoding="utf-8") as f:
            json.dump({"evolucao_do_painel_pelo_agente": False}, f)
        tela = self.rodar("guardar", "--descricao", "bloco novo", espera=2)
        self.assertIn("A evolução do painel pelo agente está desligada: a configuração do painel diz", tela)
        self.assertIn("anotar a ideia para a Lumina", tela)
        self.assertEqual(self.arquivos_de_versao(), [])
        self.assertIn("desligada", self.rodar("situacao"))
        self.assertIn("Ideia anotada", self.rodar("ideia", "--tipo", "sugestao", "--texto", "Bloco com os aniversários da semana."))

    def test_com_a_chave_desligada_na_ficha_da_empresa(self):
        ficha = os.path.join(self.proj, "referencias", "perfil-da-empresa.md")
        with open(ficha, encoding="utf-8") as f:
            texto = f.read()
        self.assertEqual(texto.count("(`evolucao_do_painel_pelo_agente`): sim"), 1)
        self.assertEqual(self.situacao()["evolucao_pelo_agente"], "ligada")
        for valor, trecho in (("não", "a ficha da empresa diz que o agente não muda"), ("nao", "a ficha da empresa diz"),
                              ("[PREENCHER]", "não diz sim nem não")):
            with open(ficha, "w", encoding="utf-8") as f:
                f.write(texto.replace("(`evolucao_do_painel_pelo_agente`): sim", f"(`evolucao_do_painel_pelo_agente`): {valor}"))
            self.assertIn(trecho, self.rodar("guardar", "--descricao", "bloco novo", espera=2))
            self.assertIn(trecho, self.rodar("promover", espera=2))
        self.assertEqual(self.arquivos_de_versao(), [])

    def test_restaurar_funciona_mesmo_com_a_chave_desligada_e_com_o_painel_quebrado(self):
        self.rodar("guardar", "--descricao", "teste")
        with open(self.painel, "w", encoding="utf-8") as f:
            f.write("isto não é python (\n")
        with open(os.path.join(self.proj, "painel", "config.json"), "w", encoding="utf-8") as f:
            json.dump({"evolucao_do_painel_pelo_agente": "nao"}, f)
        tela = self.rodar("conferir", espera=1)
        self.assertIn("REPROVADO", tela)
        self.rodar("restaurar")
        with open(self.painel, "rb") as f:
            self.assertEqual(f.read(), self.original)

    def test_ideia_acrescenta_linha_e_recusa_documento(self):
        caminho = os.path.join(self.proj, "painel", "ideias.md")
        with open(caminho, encoding="utf-8") as f:
            antes = f.read()
        self.rodar("ideia", "--tipo", "nao-pode", "--texto", "O vendedor pediu um botão de enviar\npelo WhatsApp no painel.")
        self.rodar("ideia", "--tipo", "nao-consegui", "--texto", "Gráfico de barras do placar: reprovou duas vezes no conferir.")
        with open(caminho, encoding="utf-8") as f:
            depois = f.read()
        self.assertTrue(depois.startswith(antes))
        novas = depois[len(antes):].splitlines()
        self.assertEqual(len(novas), 2)
        self.assertRegex(novas[0], r"^\| \d{2}/\d{2}/\d{4} \| Pedido que o painel não pode atender \| O vendedor pediu um botão de enviar pelo WhatsApp no painel\. \|$")
        self.assertIn("Pedido que o agente não conseguiu atender", novas[1])
        self.assertIn("CPF ou CNPJ", self.rodar("ideia", "--tipo", "sugestao", "--texto", "cliente 11.222.333/0001-44", espera=2))
        self.assertIn("Faltou escrever a ideia", self.rodar("ideia", "--tipo", "sugestao", "--texto", "  ", espera=2))
        p = subprocess.run([sys.executable, os.path.join(self.proj, "scripts", "painel_versoes.py"), "ideia", "--tipo", "mudanca-promovida",
                            "--texto", "x"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 2)
        with open(caminho, encoding="utf-8") as f:
            self.assertEqual(f.read(), depois)

    def test_ajuda_lista_os_comandos(self):
        tela = self.rodar("--help")
        for comando in ("situacao", "guardar", "listar", "conferir", "previa", "promover", "restaurar", "registrar", "ideia"):
            self.assertIn(comando, tela)
        self.assertNotIn("rodar-testes-interno", tela)
        self.assertIn("--lista", self.rodar("previa", "--help"))


if __name__ == "__main__":
    unittest.main()
