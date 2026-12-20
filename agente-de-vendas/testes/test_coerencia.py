#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes de coerência do pacote: skills, subagentes, referências e scripts falam a mesma língua.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import os
import re
import subprocess
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SKILLS = ["bom-dia", "lista-do-dia", "mensagem", "registrar", "atualizar-pedidos", "placar",
          "preparar-reuniao", "pos-reuniao", "fechar-o-dia", "semana", "ajuda", "painel", "ajustar-painel", "evoluir-painel",
          "meu-dia"]
AGENTES = ["analista-de-carteira", "leitor-de-reunioes"]
PASTAS = ["referencias", "scripts", "base", "dados/pedidos", "saidas", "agenda", "reunioes/entrada",
          "reunioes/processadas", "conhecimento/clientes", "implantacao", "testes", "painel", "painel/versoes"]
EXT_TEXTO = (".md", ".py", ".txt", ".json", ".vtt", ".srt", ".ics", ".csv")
# Scripts acrescentados com o modo protegido (versão 0.2).
# Scripts acrescentados com a tela Meu dia (versão 0.3).
SCRIPTS_DO_MEU_DIA = ["meu_dia.py", "plano_do_dia.py"]
SCRIPTS_DO_MODO_PROTEGIDO = ["apagar_dados.py", "atualizar_pedidos.py", "buscar_cliente.py", "conectar_bling.py", "painel_protegido.py", "painel_senha.py", "privado.py"]
PREFIXOS_DE_ESCRITA = ("create", "patch", "update", "manage", "authorize", "generate")


def ler(*partes):
    with open(os.path.join(PROJETO, *partes), encoding="utf-8") as f:
        return f.read()


# Os testes do painel do vendedor (dentro do agente desde 20/12) escrevem travessão e documento falso de propósito,
# para provar que a tela os recusa. O resto do painel continua conferido aqui.
TESTES_DO_PAINEL = os.path.join(PROJETO, "painel-do-vendedor", "testes")


def arquivos_de_texto():
    for raiz, pastas, nomes in os.walk(PROJETO):
        pastas[:] = [p for p in pastas if p not in ("__pycache__", ".git") and os.path.join(raiz, p) != TESTES_DO_PAINEL]
        for n in nomes:
            if n.lower().endswith(EXT_TEXTO):
                yield os.path.join(raiz, n)


def documentos_do_agente():
    """Arquivos que o agente lê como instrução."""
    docs = [("CLAUDE.md",)]
    docs += [(".claude", "skills", s, "SKILL.md") for s in SKILLS]
    docs += [(".claude", "agents", a + ".md") for a in AGENTES]
    docs += [("referencias", n) for n in sorted(os.listdir(os.path.join(PROJETO, "referencias"))) if n.endswith(".md")]
    docs += [("implantacao", n) for n in sorted(os.listdir(os.path.join(PROJETO, "implantacao"))) if n.endswith(".md")]
    docs += [("LEIA-ME.md",)]
    return docs


def frontmatter(texto):
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    if not m:
        return None
    campos = {}
    for linha in m.group(1).splitlines():
        chave, sep, valor = linha.partition(":")
        if not sep or not re.fullmatch(r"[a-z-]+", chave):
            return None  # linha que não é "chave: valor" simples
        campos[chave] = valor.strip()
    return campos


class TesteEstrutura(unittest.TestCase):
    def test_pastas_e_arquivos_principais_existem(self):
        for p in PASTAS:
            self.assertTrue(os.path.isdir(os.path.join(PROJETO, p)), p)
        for a in ("CLAUDE.md", "LEIA-ME.md", "base/base-de-acompanhamento.xlsx",
                  "implantacao/checklist-de-implantacao.md", "implantacao/guia-do-bling.md", "implantacao/pendencias.md",
                  "implantacao/evolucao-do-painel.md", "painel/ideias.md", "painel/alteracoes.md",
                  "scripts/painel_config.py", "scripts/painel_versoes.py", "testes/test_painel_regras.py",
                  "testes/referencia/painel_antes_da_configuracao.py"):
            self.assertTrue(os.path.isfile(os.path.join(PROJETO, a)), a)
        self.assertFalse(os.path.exists(os.path.join(PROJETO, "references")))
        self.assertFalse(os.path.exists(os.path.join(PROJETO, "dados", "estado.json")), "estado.json nasce no primeiro uso")

    def test_pastas_vazias_tem_gitkeep_e_nao_ha_dado_de_empresa(self):
        for p in ("dados/pedidos", "saidas", "agenda", "reunioes/entrada", "reunioes/processadas", "conhecimento/clientes",
                  "painel/versoes"):
            self.assertEqual(os.listdir(os.path.join(PROJETO, p)), [".gitkeep"], p)
        # o modelo sai sem configuração de painel, sem versão guardada e sem ideia anotada
        self.assertEqual(sorted(os.listdir(os.path.join(PROJETO, "painel"))), ["alteracoes.md", "ideias.md", "versoes"])
        for nome in ("alteracoes.md", "ideias.md"):
            linhas = ler("painel", nome).strip().splitlines()
            self.assertTrue(linhas[-1].startswith("|---"), f"painel/{nome} deve sair só com o cabeçalho")

    def test_claude_md_curto_e_com_os_limites(self):
        texto = ler("CLAUDE.md")
        # 140 até a versão 0.1; 170 a partir da 0.2, com a seção do modo protegido e o limite das credenciais
        self.assertLessEqual(len(texto.splitlines()), 170)
        for trecho in ("Modo protegido", "privado/", "{nome}", "conectar_bling.py", "painel_senha.py", "apagar_dados.py",
                       "buscar_cliente.py", "painel_protegido.py", "atualizar_pedidos.py", "nunca pede, lê, mostra"):
            self.assertIn(trecho, texto, trecho)
        for trecho in ("não envia mensagem", "não roda sozinho", 'sem o "sim"', "só leitura", "script Python",
                       "não inventa", "não promete aumento de vendas", "CPF ou CNPJ", "consentimento",
                       "Única exceção", "referencias/interacao.md", "base/base-de-acompanhamento.xlsx"):
            self.assertIn(trecho, texto, trecho)
        for prefixo in PREFIXOS_DE_ESCRITA:
            self.assertIn(prefixo, texto, prefixo)

    def test_frontmatter_das_skills_e_dos_subagentes(self):
        for s in SKILLS:
            fm = frontmatter(ler(".claude", "skills", s, "SKILL.md"))
            self.assertIsNotNone(fm, s)
            self.assertEqual(fm.get("name"), s)
            self.assertGreater(len(fm.get("description", "")), 80, s)
            self.assertLessEqual(len(fm["description"]), 1024, s)
        self.assertEqual(sorted(os.listdir(os.path.join(PROJETO, ".claude", "skills"))), sorted(SKILLS))
        for a in AGENTES:
            fm = frontmatter(ler(".claude", "agents", a + ".md"))
            self.assertIsNotNone(fm, a)
            self.assertEqual(fm.get("name"), a)
            self.assertTrue(fm.get("description"), a)
            self.assertTrue(fm.get("tools"), a)
            self.assertNotIn("Write", fm["tools"])   # subagente não grava


class TesteTexto(unittest.TestCase):
    def test_sem_travessao_em_arquivo_de_texto(self):
        for caminho in arquivos_de_texto():
            with open(caminho, encoding="utf-8") as f:
                texto = f.read()
            for sinal in (chr(0x2014), chr(0x2013)):
                self.assertNotIn(sinal, texto, os.path.relpath(caminho, PROJETO))

    def test_sem_pasta_antiga_nem_documento_real(self):
        cnpj = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}")
        cpf = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")
        for caminho in arquivos_de_texto():
            rel = os.path.relpath(caminho, PROJETO)
            with open(caminho, encoding="utf-8-sig") as f:
                texto = f.read()
            if not rel.startswith("testes"):
                self.assertNotIn("references/", texto, rel)
                self.assertNotIn("assets/", texto, rel)
                self.assertIsNone(cnpj.search(texto), rel)
                self.assertIsNone(cpf.search(texto), rel)
            else:
                # nos testes só existem documentos de mentira
                for achado in cnpj.findall(texto):
                    self.assertTrue(achado.startswith("00.000.") or achado == "11.222.333/0001-44", (rel, achado))

    def test_todas_as_skills_seguem_o_guia_de_interacao_e_sao_citadas(self):
        claude, ajuda = ler("CLAUDE.md"), ler(".claude", "skills", "ajuda", "SKILL.md")
        for s in SKILLS:
            texto = ler(".claude", "skills", s, "SKILL.md")
            self.assertIn(s, claude, s)
            if s != "ajuda":
                self.assertIn("referencias/interacao.md", texto, s)
                self.assertIn("/" + s, ajuda, s)

    def test_decisoes_de_integracao(self):
        perfil = ler("referencias", "perfil-da-empresa.md")
        self.assertIn("dias_proposta_aberta", perfil)
        self.assertNotIn("3 dias úteis", perfil)
        for campo in ("Agenda usada", "Origem das transcrições", "Horário de trabalho", "Filtro por vendedor", "Filtro por loja"):
            self.assertIn(campo, perfil, campo)
        modelos = ler("referencias", "modelos-de-mensagem.md")
        self.assertIn("### L6. Acompanhamento depois de reunião", modelos)
        self.assertIn("### C5. Acompanhamento depois de reunião", modelos)
        self.assertIn('canal "Reunião"', ler(".claude", "skills", "pos-reuniao", "SKILL.md"))
        atualizar = ler(".claude", "skills", "atualizar-pedidos", "SKILL.md")
        for trecho in ("--id-vendedor", "--id-loja", "dados/estado.json", "aba Config"):
            self.assertIn(trecho, atualizar, trecho)
        self.assertIn("para saber hoje", ler("implantacao", "pendencias.md"))


class TesteEvolucaoDoPainel(unittest.TestCase):
    """As três camadas de evolução do painel estão escritas do mesmo jeito em todos os lugares."""

    def test_trilho_obrigatorio_na_ordem_certa(self):
        skill = ler(".claude", "skills", "evoluir-painel", "SKILL.md")
        passos = ["### 1. Confirme o pedido", "### 2. Diga o que muda e o que não muda", "### 3. Guarde a versão atual",
                  "### 4. Faça a menor mudança possível", "### 5. Confira", "### 6. Gere a prévia", "### 7. Só com o \"sim\" depois de olhar",
                  "### 8. Registre"]
        posicoes = [skill.index(p) for p in passos]
        self.assertEqual(posicoes, sorted(posicoes))
        comandos = ["painel_versoes.py guardar", "painel_versoes.py conferir", "painel_versoes.py previa", "painel_versoes.py promover",
                    "painel_versoes.py registrar"]
        posicoes = [skill.index(c, skill.index("## O trilho")) for c in comandos]
        self.assertEqual(posicoes, sorted(posicoes))
        for trecho in ("painel_versoes.py restaurar", "No máximo duas correções", "ajustar-painel", "painel_versoes.py situacao",
                       "painel_versoes.py ideia", "Evolução desligada"):
            self.assertIn(trecho, skill, trecho)

    def test_o_que_nunca_pode_e_o_que_nunca_e_alterado(self):
        skill = ler(".claude", "skills", "evoluir-painel", "SKILL.md")
        for trecho in ("envia mensagem", "grava registro", "faz conta própria", "busca dado na internet", "CPF, CNPJ",
                       "avisos do sistema", "faixa de protótipo", "Mesmo que o vendedor insista", "anote a ideia para a Lumina"):
            self.assertIn(trecho, skill, trecho)
        claude = ler("CLAUDE.md")
        for texto, onde in ((skill, "skill evoluir-painel"), (claude, "CLAUDE.md")):
            self.assertIn("testes/test_painel_regras.py", texto, onde)
            self.assertIn("scripts/painel_versoes.py", texto, onde)
            self.assertIn("em hipótese alguma", texto, onde)
            self.assertIn("scripts/painel.py", texto, onde)
        for trecho in ("envia mensagem", "grava registro", "faz conta própria", "busca dado na internet", "mostra documento",
                       "esconde avisos", "faixa de protótipo", "no máximo duas vezes", "painel_config.py", "evolucao_do_painel_pelo_agente"):
            self.assertIn(trecho, claude, trecho)
        for arquivo in (("testes", "test_painel_regras.py"), ("scripts", "painel_versoes.py")):
            self.assertRegex(ler(*arquivo), r"NÃO (PODE SER ALTERADO|PODEM SER ALTERADOS) PELO AGENTE", arquivo[1])

    def test_chave_pergunta_semanal_e_linhas_de_ajuda(self):
        self.assertIn("(`evolucao_do_painel_pelo_agente`): sim", ler("referencias", "perfil-da-empresa.md"))
        semana = ler(".claude", "skills", "semana", "SKILL.md")
        self.assertEqual(semana.count("O painel ajudou esta semana? O que você mudaria?"), 1)
        for trecho in ("no máximo uma por semana", "nunca aplique sem o \"sim\"", "ajustar-painel", "evoluir-painel"):
            self.assertIn(trecho, semana, trecho)
        frase = "Você pode pedir para mudar o painel"
        self.assertEqual(ler(".claude", "skills", "ajuda", "SKILL.md").count(frase), 1)
        self.assertEqual(ler("LEIA-ME.md").count(frase), 1)
        ajustar = ler(".claude", "skills", "ajustar-painel", "SKILL.md")
        for trecho in ("painel_config.py desfazer", "painel_config.py padrao", "espere o \"sim\"", "Ficou bom?", "Nunca edite o arquivo de configuração à mão",
                       "evoluir-painel"):
            self.assertIn(trecho, ajustar, trecho)
        guia = ler("implantacao", "evolucao-do-painel.md")
        for trecho in ("alteracoes.md", "ideias.md", "Como restaurar uma versão", "Como levar uma melhoria para o modelo",
                       "Como desligar a evolução pelo agente", "--pela-lumina"):
            self.assertIn(trecho, guia, trecho)
        ensaio = ler("implantacao", "ensaio.md")
        for trecho in ("painel_config.py mudar", "painel_config.py desfazer", "painel_versoes.py guardar", "painel_versoes.py conferir",
                       "painel_versoes.py previa", "painel_versoes.py restaurar"):
            self.assertIn(trecho, ensaio, trecho)

    def test_skill_cita_as_cores_e_os_blocos_que_o_painel_tem(self):
        sys.path.insert(0, os.path.join(PROJETO, "scripts"))
        import painel
        ajustar = ler(".claude", "skills", "ajustar-painel", "SKILL.md")
        for cor in painel.CORES:
            self.assertIn(cor, ajustar, cor)
        for bloco in painel.BLOCOS:
            self.assertIn(bloco, ajustar, bloco)
        # toda opção citada na skill existe no painel
        for chave in re.findall(r"painel_config\.py mudar ([a-z_.]+)", ajustar):
            self.assertIn(chave, painel.chaves_da_config(), chave)


class TesteComandosCitados(unittest.TestCase):
    """Toda opção de script citada em skill, subagente, referência ou guia existe no --help do script."""

    @classmethod
    def setUpClass(cls):
        cls.ajuda = {}
        pasta = os.path.join(PROJETO, "scripts")
        for nome in sorted(os.listdir(pasta)):
            if not nome.endswith(".py") or nome == "vendas_core.py":
                continue
            texto = cls._help(nome)
            comandos = set()
            m = re.search(r"\n  comando\n(.*?)\n\n", texto, re.S)
            if m:
                comandos = {linha.split()[0] for linha in m.group(1).splitlines() if re.match(r"    \S", linha)}
            por_comando = {c: cls._help(nome, c) for c in comandos}
            cls.ajuda[nome] = (texto, por_comando)

    @staticmethod
    def _help(nome, *sub):
        p = subprocess.run([sys.executable, os.path.join(PROJETO, "scripts", nome), *sub, "--help"],
                           capture_output=True, text=True, encoding="utf-8")
        assert p.returncode == 0, (nome, sub, p.stderr)
        return p.stdout

    def test_todos_os_scripts_tem_ajuda(self):
        self.assertEqual(sorted(self.ajuda), sorted(["agenda_ics.py", "conhecimento.py", "criar_base.py", "lista_diaria.py",
                                              "painel.py", "painel_config.py", "painel_versoes.py", "pedidos_bling.py", "placar.py",
                                              "registrar_contato.py", "resumo_periodo.py", "transcricao.py", "painel_analise.py"] + SCRIPTS_DO_MODO_PROTEGIDO
                                             + SCRIPTS_DO_MEU_DIA))

    def test_opcoes_e_scripts_citados_existem(self):
        citou = 0
        for partes in documentos_do_agente():
            texto = ler(*partes)
            rel = "/".join(partes)
            for nome in set(re.findall(r"\b([a-z_]+\.py)\b", texto)):
                self.assertTrue(os.path.isfile(os.path.join(PROJETO, "scripts", nome)) or
                                os.path.isfile(os.path.join(PROJETO, "scripts", "fontes", nome)) or
                                os.path.isfile(os.path.join(PROJETO, "testes", nome)), f"{rel}: script {nome} não existe")
            # comandos escritos por extenso: python3 scripts/x.py [subcomando] --opções
            for m in re.finditer(r"python3 scripts/([a-z_]+\.py)([^`\n]*)", texto):
                nome, resto = m.group(1), m.group(2)
                geral, por_comando = self.ajuda[nome]
                palavras = resto.split()
                alvo = geral
                if por_comando:
                    sub = next((p for p in palavras if p in por_comando), None)
                    if palavras and not palavras[0].startswith("-") and not palavras[0].startswith("<") and sub is None \
                            and palavras[0] not in ("...",):
                        self.fail(f"{rel}: subcomando desconhecido em: {m.group(0)}")
                    alvo = por_comando.get(sub, geral)
                for opcao in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", resto):
                    citou += 1
                    self.assertRegex(alvo, re.escape(opcao) + r"(?![a-z-])", f"{rel}: {opcao} não existe em {m.group(0)[:80]}")
            # opções citadas soltas, entre crases, na mesma linha de um script
            for linha in texto.splitlines():
                nomes = [n for n in re.findall(r"\b([a-z_]+\.py)\b", linha) if n in self.ajuda]
                if len(nomes) != 1:
                    continue
                geral, por_comando = self.ajuda[nomes[0]]
                tudo = geral + "".join(por_comando.values())
                for opcao in re.findall(r"`(--[a-z][a-z-]*)", linha):
                    citou += 1
                    self.assertRegex(tudo, re.escape(opcao) + r"(?![a-z-])", f"{rel}: {opcao} não existe em {nomes[0]}")
        self.assertGreater(citou, 80)

    def test_caminhos_citados_existem(self):
        permitidos_ausentes = {
            "dados/estado.json", "dados/medicao-de-partida.json", "agenda/agenda.ics",
            "dados/pedidos/_recebido.json", "dados/pedidos/anteriores/", "conhecimento/empresa/",
            "conhecimento/para-saber-hoje.md", "saidas/reuniao-limpa.txt", "saidas/painel.html", "saidas/painel-previa.html",
            "saidas/meu-dia.html",
        }
        raizes = ("referencias/", "scripts/", "base/", "dados/", "saidas/", "agenda/", "reunioes/", "conhecimento/",
                  "implantacao/", "testes/", ".claude/")
        for partes in documentos_do_agente():
            texto = ler(*partes)
            rel = "/".join(partes)
            for caminho in set(re.findall(r"`([^`\s]+)`", texto)):
                if not caminho.startswith(raizes) or "<" in caminho or "*" in caminho or re.search(r"[A-Z]{4}", caminho):
                    continue
                if caminho in permitidos_ausentes or caminho.startswith("conhecimento/empresa/"):
                    continue
                self.assertTrue(os.path.exists(os.path.join(PROJETO, caminho)), f"{rel}: caminho {caminho} não existe")


if __name__ == "__main__":
    unittest.main()
