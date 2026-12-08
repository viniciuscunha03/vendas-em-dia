#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes dos scripts do copiloto. Todos os dados são fictícios.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
EXEMPLOS = os.path.join(AQUI, "exemplos")
sys.path.insert(0, SCRIPTS)

import agenda_ics  # noqa: E402
import conhecimento  # noqa: E402
import resumo_periodo  # noqa: E402
import transcricao  # noqa: E402


def ex(nome):
    return os.path.join(EXEMPLOS, nome)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def rodar(modulo, argumentos):
    """Roda o principal() de um script e devolve (código, saída, erro)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            codigo = modulo.principal(argumentos)
        except SystemExit as e:
            codigo = e.code
    return codigo, out.getvalue(), err.getvalue()


class TesteTranscricao(unittest.TestCase):
    def test_vtt_falantes_horarios_e_juncao(self):
        r = transcricao.converter(ex("reuniao-emporio-aurora.vtt"))
        self.assertEqual(r["formato"], "vtt")
        self.assertEqual(r["falantes"], ["Bia Ramos", "Marta Lopes"])
        self.assertTrue(r["tem_horarios"])
        # as duas primeiras falas da Bia viram um trecho só
        self.assertEqual(r["trechos"][0]["inicio"], "00:00:02")
        self.assertIn("Obrigada por abrir", r["trechos"][0]["texto"])
        self.assertIn("Vou gravar a conversa", r["trechos"][0]["texto"])
        self.assertEqual(r["trechos"][1]["falante"], "Marta Lopes")
        self.assertEqual(len(r["trechos"]), 7)
        self.assertNotIn("<v", r["texto"])
        self.assertNotIn("NOTE", r["texto"])
        self.assertNotIn("-->", r["texto"])
        self.assertTrue(r["texto"].startswith("[00:00:02] Bia Ramos: Oi, Marta"))
        self.assertEqual(r["tamanho"]["ultimo_horario"], "00:00:52")

    def test_tamanho_confere_com_o_texto(self):
        r = transcricao.converter(ex("reuniao-emporio-aurora.vtt"))
        self.assertEqual(r["tamanho"]["caracteres"], len(r["texto"]))
        self.assertEqual(r["tamanho"]["palavras"], sum(len(t["texto"].split()) for t in r["trechos"]))
        self.assertEqual(r["tamanho"]["porte"], "curta")

    def test_txt_com_horario_falante_e_continuacao(self):
        r = transcricao.converter(ex("reuniao-bela-casa.txt"))
        self.assertEqual(r["falantes"], ["Caio Prado", "Renata Dias"])
        quebrado = [t for t in r["trechos"] if "frasco quebrado" in t["texto"]][0]
        self.assertEqual(quebrado["inicio"], "00:00:22")
        self.assertIn("semana do evento da loja", quebrado["texto"])  # linha de continuação
        # "Obs:" dentro da fala não vira falante
        self.assertNotIn("Obs", r["falantes"])
        # o título sem falante é mantido como texto
        self.assertIsNone(r["trechos"][0]["falante"])
        self.assertEqual(r["tamanho"]["ultimo_horario"], "00:01:02")

    def test_srt(self):
        r = transcricao.converter(ex("reuniao-mercado-sol.srt"))
        self.assertEqual(r["falantes"], ["Lia", "Paulo"])
        self.assertEqual(len(r["trechos"]), 3)
        self.assertEqual(r["trechos"][1]["inicio"], "00:00:04")
        self.assertEqual(r["trechos"][1]["texto"], "Boa tarde. Quero saber do frete para o interior.")
        for t in r["trechos"]:
            self.assertFalse(t["texto"].strip().isdigit())
            self.assertFalse(t["texto"].endswith(" 2"))

    def test_md_tira_marcacao(self):
        r = transcricao.converter(ex("notas-reuniao.md"))
        self.assertEqual(r["falantes"], ["Ana", "Jorge"])
        self.assertNotIn("**", r["texto"])
        self.assertNotIn("#", r["texto"])
        self.assertFalse(r["tem_horarios"])

    def test_docx_sem_biblioteca(self):
        pasta = tempfile.mkdtemp()
        try:
            caminho = os.path.join(pasta, "reuniao.docx")
            xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                "<w:p><w:r><w:t>Bia: Bom dia, Marta.</w:t></w:r></w:p>"
                '<w:p><w:r><w:t xml:space="preserve">Marta: Bom dia. </w:t></w:r><w:r><w:t>Quero a tabela.</w:t></w:r></w:p>'
                "</w:body></w:document>"
            )
            tipos = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>'
                     '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            with zipfile.ZipFile(caminho, "w") as z:
                z.writestr("[Content_Types].xml", tipos)
                z.writestr("_rels/.rels", rels)
                z.writestr("word/document.xml", xml)
            r = transcricao.converter(caminho)
            self.assertEqual(r["falantes"], ["Bia", "Marta"])
            self.assertEqual(r["trechos"][1]["texto"], "Bom dia. Quero a tabela.")
            # docx estragado: erro claro, com o caminho para converter
            ruim = os.path.join(pasta, "ruim.docx")
            with open(ruim, "w") as f:
                f.write("isto não é um docx")
            with self.assertRaises(transcricao.ErroTranscricao) as ctx:
                transcricao.converter(ruim)
            self.assertIn(".txt", str(ctx.exception))
        finally:
            shutil.rmtree(pasta)

    def test_erros_claros(self):
        with self.assertRaises(transcricao.ErroTranscricao) as ctx:
            transcricao.converter(ex("nao-existe.vtt"))
        self.assertIn("não encontrado", str(ctx.exception))
        pasta = tempfile.mkdtemp()
        try:
            audio = os.path.join(pasta, "reuniao.mp3")
            with open(audio, "w"):
                pass
            with self.assertRaises(transcricao.ErroTranscricao) as ctx:
                transcricao.converter(audio)
            self.assertIn("áudio", str(ctx.exception))
            vazio = os.path.join(pasta, "vazio.txt")
            with open(vazio, "w"):
                pass
            with self.assertRaises(transcricao.ErroTranscricao) as ctx:
                transcricao.converter(vazio)
            self.assertIn("vazio", str(ctx.exception))
        finally:
            shutil.rmtree(pasta)

    def test_porte_longa(self):
        pasta = tempfile.mkdtemp()
        try:
            caminho = os.path.join(pasta, "longa.txt")
            with open(caminho, "w", encoding="utf-8") as f:
                for i in range(700):
                    f.write(f"Ana: esta é a fala número {i} da reunião de teste, com dez palavras.\n")
                    f.write("Beto: certo.\n")
            r = transcricao.converter(caminho)
            self.assertEqual(r["tamanho"]["porte"], "longa")
            self.assertIn("leitor de reuniões", r["tamanho"]["orientacao"])
        finally:
            shutil.rmtree(pasta)

    def test_linha_de_comando_json_saida_e_arquivar(self):
        pasta = tempfile.mkdtemp()
        try:
            entrada = os.path.join(pasta, "entrada")
            os.makedirs(entrada)
            arq = os.path.join(entrada, "aurora.vtt")
            shutil.copy(ex("reuniao-emporio-aurora.vtt"), arq)
            cod, out, _ = rodar(transcricao, [arq, "--json", "--info"])
            self.assertEqual(cod, 0)
            dados = json.loads(out)
            self.assertNotIn("texto", dados)
            self.assertEqual(dados["tamanho"]["trechos"], 7)
            limpo = os.path.join(pasta, "limpo.txt")
            proc = os.path.join(pasta, "processadas")
            cod, out, _ = rodar(transcricao, [arq, "--saida", limpo, "--arquivar", proc])
            self.assertEqual(cod, 0)
            self.assertTrue(os.path.exists(limpo))
            self.assertFalse(os.path.exists(arq))
            self.assertTrue(os.path.exists(os.path.join(proc, "aurora.vtt")))
            # arquivar de novo um arquivo com o mesmo nome não sobrescreve
            shutil.copy(ex("reuniao-emporio-aurora.vtt"), arq)
            rodar(transcricao, [arq, "--info", "--arquivar", proc])
            self.assertTrue(os.path.exists(os.path.join(proc, "aurora-2.vtt")))
            cod, _, err = rodar(transcricao, [os.path.join(pasta, "sumiu.txt")])
            self.assertEqual(cod, 2)
            self.assertTrue(err.startswith("ERRO:"))
        finally:
            shutil.rmtree(pasta)


class TesteAgenda(unittest.TestCase):
    def listar(self, ini, fim=None):
        return agenda_ics.listar(ex("agenda.ics"), ini, fim or ini)

    def test_dia_com_fuso_e_cancelado(self):
        r = self.listar(date(2026, 12, 3))
        titulos = [(e["hora_inicio"], e["titulo"]) for e in r["eventos"]]
        self.assertEqual(titulos, [("10:00", "Reunião Empório Aurora (Marta)"), ("14:30", "Ligação Bela Casa (Renata)")])
        self.assertEqual(r["eventos"][0]["hora_fim"], "11:00")
        self.assertEqual(r["eventos"][0]["inicio"], "2026-12-03T10:00-03:00")
        self.assertEqual(r["eventos"][0]["participantes"], ["Marta Lopes"])
        self.assertEqual(r["eventos"][0]["dia_da_semana"], "quinta-feira")
        # linha dobrada e escapes do .ics
        self.assertEqual(r["eventos"][0]["descricao"],
                         "Falar da tabela nova, do pedido mínimo e do pedido de dezembro.\nLevar a lista de lançamentos.")
        self.assertTrue(any("cancelado" in a for a in r["avisos"]))

    def test_semana_segunda_a_domingo(self):
        ini, fim = agenda_ics.semana_de(date(2026, 12, 3))
        self.assertEqual((ini, fim), (date(2026, 11, 30), date(2026, 12, 6)))
        r = self.listar(ini, fim)
        self.assertEqual(
            [(e["data"], e["titulo"]) for e in r["eventos"]],
            [("2026-11-30", "Reunião semanal de vendas"),
             ("2026-12-03", "Reunião Empório Aurora (Marta)"),
             ("2026-12-03", "Ligação Bela Casa (Renata)"),
             ("2026-12-04", "Feira de presentes")],
        )
        self.assertEqual(r["total"], 4)
        self.assertTrue(r["eventos"][0]["recorrente"])
        self.assertFalse(r["eventos"][1]["recorrente"])

    def test_dia_inteiro_de_dois_dias(self):
        r = self.listar(date(2026, 12, 5))
        self.assertEqual(len(r["eventos"]), 1)
        e = r["eventos"][0]
        self.assertTrue(e["dia_inteiro"])
        self.assertIsNone(e["hora_inicio"])
        self.assertEqual((e["inicio"], e["fim"]), ("2026-12-04", "2026-12-05"))
        self.assertEqual(self.listar(date(2026, 12, 6))["total"], 0)

    def test_recorrente_semanal_com_excecao(self):
        self.assertEqual([e["titulo"] for e in self.listar(date(2026, 12, 7))["eventos"]], ["Reunião semanal de vendas"])
        self.assertEqual(self.listar(date(2026, 12, 14))["total"], 0)   # EXDATE
        self.assertEqual(self.listar(date(2026, 12, 21))["total"], 1)
        self.assertEqual(self.listar(date(2026, 10, 26))["total"], 0)   # antes do começo da série
        self.assertEqual(self.listar(date(2026, 12, 1))["total"], 0)    # terça não tem

    def test_fuso_de_fora_vira_horario_de_brasilia(self):
        r = self.listar(date(2026, 12, 8))
        self.assertEqual([(e["hora_inicio"], e["hora_fim"]) for e in r["eventos"]], [("11:00", "11:30")])

    def _ics(self, corpo):
        pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, pasta)
        caminho = os.path.join(pasta, "a.ics")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("BEGIN:VCALENDAR\nVERSION:2.0\n" + corpo + "END:VCALENDAR\n")
        return caminho

    def test_regras_de_repeticao(self):
        caminho = self._ics(
            "BEGIN:VEVENT\nUID:d\nDTSTART:20261201T120000Z\nDURATION:PT30M\nRRULE:FREQ=DAILY;COUNT=3\nSUMMARY:Diario\nEND:VEVENT\n"
            "BEGIN:VEVENT\nUID:q\nDTSTART;VALUE=DATE:20261102\nRRULE:FREQ=WEEKLY;INTERVAL=2;UNTIL=20261201\nSUMMARY:Quinzenal\nEND:VEVENT\n"
            "BEGIN:VEVENT\nUID:m\nDTSTART;TZID=America/Sao_Paulo:20260131T080000\nRRULE:FREQ=MONTHLY\nSUMMARY:Mensal dia 31\nEND:VEVENT\n"
            "BEGIN:VEVENT\nUID:x\nDTSTART;TZID=America/Sao_Paulo:20261201T080000\nRRULE:FREQ=MONTHLY;BYDAY=2TU\nSUMMARY:Complexo\nEND:VEVENT\n"
            "BEGIN:VEVENT\nUID:s\nDTSTART;TZID=America/Sao_Paulo:20261102T150000\nDTEND;TZID=America/Sao_Paulo:20261102T160000\n"
            "RRULE:FREQ=WEEKLY;BYDAY=MO,WE\nSUMMARY:Serie\nEND:VEVENT\n"
            "BEGIN:VEVENT\nUID:s\nRECURRENCE-ID;TZID=America/Sao_Paulo:20261209T150000\n"
            "DTSTART;TZID=America/Sao_Paulo:20261210T170000\nDTEND;TZID=America/Sao_Paulo:20261210T180000\nSUMMARY:Serie (remarcada)\nEND:VEVENT\n"
        )
        r = agenda_ics.listar(caminho, date(2026, 12, 1), date(2026, 12, 31))
        por_titulo = {}
        for e in r["eventos"]:
            por_titulo.setdefault(e["titulo"], []).append(e)
        # diário com COUNT=3: dias 1, 2 e 3, às 09:00 de Brasília, com 30 minutos
        self.assertEqual([e["data"] for e in por_titulo["Diario"]], ["2026-12-01", "2026-12-02", "2026-12-03"])
        self.assertEqual((por_titulo["Diario"][0]["hora_inicio"], por_titulo["Diario"][0]["hora_fim"]), ("09:00", "09:30"))
        # quinzenal desde 02/11 até 01/12: 02/11, 16/11, 30/11. Em dezembro, nenhuma.
        self.assertNotIn("Quinzenal", por_titulo)
        nov = agenda_ics.listar(caminho, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual([e["data"] for e in nov["eventos"] if e["titulo"] == "Quinzenal"],
                         ["2026-11-02", "2026-11-16", "2026-11-30"])
        # mensal no dia 31: dezembro tem, novembro não tem
        self.assertEqual([e["data"] for e in por_titulo["Mensal dia 31"]], ["2026-12-31"])
        self.assertEqual([e for e in nov["eventos"] if e["titulo"] == "Mensal dia 31"], [])
        # repetição que o script não calcula: mostra a primeira data e avisa
        self.assertEqual([e["data"] for e in por_titulo["Complexo"]], ["2026-12-01"])
        self.assertTrue(any("Complexo" in a for a in r["avisos"]))
        # ocorrência remarcada: some do dia 09 e aparece no dia 10
        datas_serie = [e["data"] for e in por_titulo["Serie"]]
        self.assertNotIn("2026-12-09", datas_serie)
        self.assertIn("2026-12-07", datas_serie)
        self.assertEqual([(e["data"], e["hora_inicio"]) for e in por_titulo["Serie (remarcada)"]], [("2026-12-10", "17:00")])

    def test_linha_de_comando_e_erros(self):
        cod, out, _ = rodar(agenda_ics, [ex("agenda.ics"), "--semana", "03/12/2026"])
        self.assertEqual(cod, 0)
        dados = json.loads(out)
        self.assertEqual(dados["periodo"], {"inicio": "2026-11-30", "fim": "2026-12-06"})
        self.assertEqual(dados["total"], 4)
        cod, out, _ = rodar(agenda_ics, [ex("agenda.ics"), "--dia", "2026-12-03"])
        self.assertEqual(json.loads(out)["total"], 2)
        cod, _, err = rodar(agenda_ics, [ex("agenda.ics"), "--dia", "31/02/2026"])
        self.assertEqual(cod, 2)
        self.assertIn("não existe", err)
        cod, _, err = rodar(agenda_ics, [ex("nao-tem.ics"), "--hoje"])
        self.assertEqual(cod, 2)
        self.assertIn("não encontrado", err)
        cod, _, err = rodar(agenda_ics, [ex("reuniao-bela-casa.txt"), "--hoje"])
        self.assertEqual(cod, 2)
        self.assertIn(".ics", err)

    def test_ajuda_roda_como_programa(self):
        for nome in ("agenda_ics.py", "transcricao.py", "conhecimento.py", "resumo_periodo.py"):
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, nome), "--help"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, nome)
            self.assertIn("Exemplos", p.stdout)


class TesteConhecimento(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        self.pasta = os.path.join(self.raiz, "conhecimento")
        self.addCleanup(shutil.rmtree, self.raiz)

    def ficha(self):
        return conhecimento.criar_ficha(self.pasta, "1501", "Empório Aurora")

    def test_criar_ficha_nao_sobrescreve(self):
        r = self.ficha()
        self.assertTrue(r["criada"])
        self.assertTrue(r["arquivo"].endswith(os.path.join("clientes", "1501-emporio-aurora.md")))
        conhecimento.anotar(self.pasta, "1501", "", "quem", "Compra para duas lojas", "cliente", "reunião de 02/12/2026", "02/12/2026")
        antes = ler(r["arquivo"])
        r2 = conhecimento.criar_ficha(self.pasta, "1501", "Empório Aurora Ltda")
        self.assertFalse(r2["criada"])
        self.assertEqual(ler(r["arquivo"]), antes)

    def test_anotar_tem_data_codigo_quem_disse_e_origem(self):
        self.ficha()
        r = conhecimento.anotar(self.pasta, "1501", "", "compra", "Fecha as compras do mês na segunda", "cliente",
                                "reunião de 02/12/2026, arquivo aurora.vtt", "2026-12-02")
        self.assertEqual(r["linha"],
                         "- 02/12/2026 | h01 | cliente disse | Fecha as compras do mês na segunda | origem: reunião de 02/12/2026, arquivo aurora.vtt")
        texto = ler(r["arquivo"])
        secao = texto.split("## O que compra e como decide")[1].split("## ")[0]
        self.assertIn(r["linha"], secao)
        r2 = conhecimento.anotar(self.pasta, "", "aurora", "compra", "Prefere caixas fechadas", "vendedor", "contado pelo vendedor", "03/12/2026")
        self.assertEqual(r2["codigo"], "h02")

    def test_sem_origem_ou_fonte_invalida_nao_grava(self):
        r = self.ficha()
        antes = ler(r["arquivo"])
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.anotar(self.pasta, "1501", "", "quem", "Texto", "cliente", "   ")
        with self.assertRaises(conhecimento.ErroConhecimento) as ctx:
            conhecimento.anotar(self.pasta, "1501", "", "quem", "Acho que vai comprar", "agente", "palpite")
        self.assertIn("agente", str(ctx.exception))
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.anotar(self.pasta, "1501", "", "quem", "Texto", "cliente", "reunião", "32/13/2026")
        self.assertEqual(ler(r["arquivo"]), antes)
        # pela linha de comando, "agente" nem é aceito como opção
        cod, _, err = rodar(conhecimento, ["anotar", "--pasta", self.pasta, "--contato-id", "1501", "--secao", "quem",
                                           "--texto", "x", "--quem-disse", "agente", "--origem", "y"])
        self.assertEqual(cod, 2)

    def test_dado_sensivel_e_barrado(self):
        r = self.ficha()
        antes = ler(r["arquivo"])
        for texto in ("Está em tratamento médico e volta em janeiro", "É evangélica", "Vota no partido X",
                      "Está com dívida pessoal", "Tem depressão"):
            with self.assertRaises(conhecimento.ErroConhecimento, msg=texto) as ctx:
                conhecimento.anotar(self.pasta, "1501", "", "quem", texto, "cliente", "reunião de 02/12/2026")
            self.assertIn("sensível", str(ctx.exception))
        self.assertEqual(ler(r["arquivo"]), antes)
        # assunto de negócio com palavra parecida não é barrado
        for texto in ("A transportadora atrasou a entrega", "Pediu a política de troca", "Quer presentes para o Natal",
                      "Vende produtos de saúde e bem-estar"):
            conhecimento.anotar(self.pasta, "1501", "", "quem", texto, "cliente", "reunião de 02/12/2026")
        # com a confirmação do vendedor, passa
        conhecimento.aprender(self.pasta, "pergunta", "O sabonete serve para quem tem alergia? Citou diagnóstico de dermatite",
                              "cliente", "reunião", liberado=True)

    def test_nunca_apaga_linha(self):
        r = self.ficha()
        linhas_vistas = []
        chamadas = [
            ("quem", "Dona da loja é a Marta", {}),
            ("combinados", "Enviar a tabela nova", {"quem_deve": "nos", "prazo": "04/12/2026"}),
            ("reunioes", "Reunião sobre pedido de dezembro", {}),
            ("quem", "Tem duas lojas", {}),
            ("contato", "Prefere mensagem de manhã", {}),
            ("combinados", "Confirmar o pedido", {"quem_deve": "cliente", "prazo": "07/12/2026"}),
            ("quem", "Correção: tem três lojas", {"corrige": "f02"}),
        ]
        for secao, texto, extra in chamadas:
            res = conhecimento.anotar(self.pasta, "1501", "", secao, texto, "cliente", "reunião de 02/12/2026", "02/12/2026", **extra)
            linhas_vistas.append(res["linha"])
            atual = ler(r["arquivo"]).split("\n")
            for l in linhas_vistas:
                self.assertIn(l, atual)
        conhecimento.resolver(self.pasta, "1501", "", "c01", "Tabela enviada", "vendedor", "contado pelo vendedor", "04/12/2026")
        atual = ler(r["arquivo"]).split("\n")
        for l in linhas_vistas:
            self.assertIn(l, atual)
        self.assertEqual(sum(1 for l in atual if conhecimento.interpretar(l)), len(chamadas) + 1)
        # cada linha fica dentro da sua seção
        texto = "\n".join(atual)
        quem = texto.split("## Quem é")[1].split("## ")[0]
        self.assertEqual(quem.count("\n- "), 3)
        self.assertIn("corrige: f02", quem)

    def test_pendencias_com_contas_de_data(self):
        self.ficha()
        conhecimento.criar_ficha(self.pasta, "1777", "Bela Casa")
        a = dict(fonte="cliente", origem="reunião de 02/12/2026", data="02/12/2026")
        conhecimento.anotar(self.pasta, "1501", "", "combinados", "Enviar a tabela nova", quem_deve="nos", prazo="04/12/2026", **a)
        conhecimento.anotar(self.pasta, "1501", "", "combinados", "Confirmar o pedido", quem_deve="cliente", prazo="07/12/2026", **a)
        conhecimento.anotar(self.pasta, "1777", "", "combinados", "Dar retorno sobre os frascos quebrados", quem_deve="nos", prazo="2026-12-09", **a)
        conhecimento.anotar(self.pasta, "1777", "", "combinados", "Mandar fotos da vitrine", quem_deve="cliente", **a)
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.anotar(self.pasta, "1777", "", "combinados", "Sem dono", **a)
        p = conhecimento.pendencias(self.pasta, "07/12/2026")
        self.assertEqual((p["total_abertos"], p["vencidos"], p["vencem_hoje"]), (4, 1, 1))
        self.assertEqual(p["nossos_vencidos_ou_de_hoje"], 1)
        primeiro = p["itens"][0]
        self.assertEqual((primeiro["codigo"], primeiro["situacao"], primeiro["dias_de_atraso"]), ("c01", "vencido", 3))
        self.assertEqual(p["itens"][1]["situacao"], "vence hoje")
        self.assertEqual((p["itens"][2]["situacao"], p["itens"][2]["dias_ate_o_prazo"]), ("no prazo", 2))
        self.assertEqual(p["itens"][3]["situacao"], "sem data")
        conhecimento.resolver(self.pasta, "1501", "", "c01", "Tabela enviada", "vendedor", "contado pelo vendedor em 07/12/2026", "07/12/2026")
        p = conhecimento.pendencias(self.pasta, "07/12/2026")
        self.assertEqual((p["total_abertos"], p["vencidos"]), (3, 0))
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.resolver(self.pasta, "1501", "", "c01", "De novo", "vendedor", "x")
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.resolver(self.pasta, "1501", "", "c99", "Não existe", "vendedor", "x")
        self.assertEqual(conhecimento.pendencias(self.pasta, "07/12/2026", "1777")["total_abertos"], 2)

    def test_aprender_listar_e_buscar(self):
        self.ficha()
        r = conhecimento.aprender(self.pasta, "objecao", "O pedido mínimo ficou alto", "cliente",
                                  "reunião de 02/12/2026, Empório Aurora", resposta="Sugerir combinação de itens que feche o mínimo",
                                  contato_id="1501", data="02/12/2026")
        self.assertTrue(r["arquivo"].endswith(os.path.join("empresa", "objecoes.md")))
        self.assertEqual(r["linha"],
                         "- 02/12/2026 | ob01 | cliente disse | O pedido mínimo ficou alto | resposta que funcionou: Sugerir combinação de itens que feche o mínimo"
                         " | contato: 1501 | origem: reunião de 02/12/2026, Empório Aurora")
        conhecimento.aprender(self.pasta, "concorrente", "Outro fornecedor entrega em três dias", "cliente", "reunião de 02/12/2026", data="02/12/2026")
        conhecimento.aprender(self.pasta, "pergunta", "Qual o frete para o interior?", "cliente", "reunião de 01/12/2026", data="01/12/2026")
        conhecimento.anotar(self.pasta, "1501", "", "objecoes", "Achou o frete caro | disse duas vezes", "cliente", "reunião de 02/12/2026", "02/12/2026")
        l = conhecimento.listar(self.pasta)
        self.assertEqual(len(l["clientes"]), 1)
        self.assertEqual(l["clientes"][0]["cliente"], "Empório Aurora")
        self.assertEqual({a["tipo"]: a["linhas"] for a in l["aprendizados"]},
                         {"objecao": 1, "pergunta": 1, "concorrente": 1, "aprendizado": 0})
        b = conhecimento.buscar(self.pasta, "FRETE")
        self.assertEqual(b["total"], 2)
        self.assertEqual(b["achados"][0]["data"], "2026-12-02")       # mais recente primeiro
        self.assertEqual(b["achados"][0]["texto"], "Achou o frete caro / disse duas vezes")  # barra vertical trocada
        self.assertEqual(conhecimento.buscar(self.pasta, "minimo")["total"], 1)  # sem acento também acha
        self.assertEqual(conhecimento.buscar(self.pasta, "xyzxyz")["total"], 0)
        with self.assertRaises(conhecimento.ErroConhecimento):
            conhecimento.achar_ficha(self.pasta, "9999")

    def test_para_saber_hoje(self):
        ap = lambda tipo, texto, data, cid="": conhecimento.aprender(  # noqa: E731
            self.pasta, tipo, texto, "cliente", "reunião de " + data, contato_id=cid, data=data)
        ap("objecao", "Pedido mínimo alto", "20/11/2026", "1501")
        ap("pergunta", "Frete para o interior", "01/12/2026")
        ap("concorrente", "Outro fornecedor entrega em três dias", "02/12/2026")
        ap("aprendizado", "Coisa do futuro", "20/12/2026")
        # sem agenda: o mais recente primeiro, sem nada do futuro
        r = conhecimento.para_saber(self.pasta, "03/12/2026")
        self.assertEqual([c["chave"] for c in r["candidatos"]],
                         ["concorrentes.md#cc01", "perguntas-frequentes.md#pf01", "objecoes.md#ob01"])
        # com o cliente 1501 na agenda do dia: o ligado à agenda vem primeiro, mesmo sendo mais antigo
        r = conhecimento.para_saber(self.pasta, "03/12/2026", ["1501"])
        self.assertEqual(r["candidatos"][0]["chave"], "objecoes.md#ob01")
        self.assertTrue(r["candidatos"][0]["ligado_a_agenda_de_hoje"])
        self.assertEqual(r["candidatos"][0]["dias_desde_o_registro"], 13)
        # mostrado no dia 03: no dia 04 não repete, mesmo com o cliente de novo na agenda
        conhecimento.marcar_para_saber(self.pasta, "objecoes.md#ob01", "03/12/2026", "pedido mínimo")
        r = conhecimento.para_saber(self.pasta, "04/12/2026", ["1501"])
        self.assertNotIn("objecoes.md#ob01", [c["chave"] for c in r["candidatos"]])
        self.assertEqual(r["candidatos"][0]["chave"], "concorrentes.md#cc01")
        conhecimento.marcar_para_saber(self.pasta, "concorrentes.md#cc01", "04/12/2026")
        # no dia 05: o da véspera (cc01) fica de fora; o de dois dias atrás volta, mas no fim da fila
        r = conhecimento.para_saber(self.pasta, "05/12/2026")
        self.assertEqual([c["chave"] for c in r["candidatos"]], ["perguntas-frequentes.md#pf01", "objecoes.md#ob01"])
        self.assertTrue(r["candidatos"][1]["mostrado_nos_ultimos_7_dias"])
        # "véspera" é o último dia de uso: depois de um fim de semana, vale o da sexta
        r = conhecimento.para_saber(self.pasta, "07/12/2026")
        self.assertNotIn("concorrentes.md#cc01", [c["chave"] for c in r["candidatos"]])
        # o registro do que foi mostrado só cresce
        log = ler(os.path.join(self.pasta, "para-saber-hoje.md"))
        self.assertEqual(log.count("| mostrado:"), 2)
        # linha corrigida não é candidata
        conhecimento.aprender(self.pasta, "pergunta", "Frete para o interior: combinar caso a caso", "vendedor",
                              "conferido com o dono", data="05/12/2026", corrige="pf01")
        r = conhecimento.para_saber(self.pasta, "08/12/2026", quantos=10)
        chaves = [c["chave"] for c in r["candidatos"]]
        self.assertNotIn("perguntas-frequentes.md#pf01", chaves)
        self.assertIn("perguntas-frequentes.md#pf02", chaves)

    def test_para_saber_vazio(self):
        r = conhecimento.para_saber(self.pasta, "03/12/2026")
        self.assertEqual(r["candidatos"], [])
        self.assertIn("perfil", r["observacao"])

    def test_linha_de_comando(self):
        base = ["--pasta", self.pasta]
        cod, out, _ = rodar(conhecimento, ["criar-ficha", *base, "--contato-id", "1501.0", "--nome", "Empório Aurora"])
        self.assertEqual(cod, 0)
        self.assertIn("1501-emporio-aurora.md", out)
        cod, out, _ = rodar(conhecimento, ["anotar", *base, "--contato-id", "1501", "--secao", "combinados", "--quem-disse", "cliente",
                                           "--texto", "Enviar a tabela nova", "--quem-deve", "nos", "--prazo", "04/12/2026",
                                           "--origem", "reunião de 02/12/2026", "--data", "02/12/2026"])
        self.assertEqual(cod, 0)
        self.assertIn("c01", out)
        cod, out, _ = rodar(conhecimento, ["pendencias", *base, "--data", "05/12/2026", "--json"])
        dados = json.loads(out)
        self.assertEqual((dados["vencidos"], dados["itens"][0]["dias_de_atraso"]), (1, 1))
        cod, out, _ = rodar(conhecimento, ["ver", *base, "--cliente", "aurora"])
        self.assertIn("Enviar a tabela nova", out)
        cod, out, _ = rodar(conhecimento, ["listar", *base, "clientes"])
        self.assertIn("Empório Aurora", out)
        cod, out, _ = rodar(conhecimento, ["buscar", *base, "tabela"])
        self.assertIn("1 linha", out)
        cod, _, err = rodar(conhecimento, ["ver", *base, "--contato-id", "42"])
        self.assertEqual(cod, 2)
        self.assertIn("Não há ficha", err)
        cod, _, err = rodar(conhecimento, ["anotar", *base, "--contato-id", "1501", "--secao", "quem", "--quem-disse", "cliente",
                                           "--texto", "É espírita", "--origem", "reunião"])
        self.assertEqual(cod, 2)
        self.assertIn("Nada foi gravado", err)


class TesteResumoPeriodo(unittest.TestCase):
    """Testa as contas com uma base montada em memória, no formato do vendas_core.ler_base."""

    def contato(self, linha, data, cid, cliente, motivo="cliente parado", respondeu=False, etapa="Em retomada",
                passo="", prox=None):
        return {"linha": linha, "data_contato": data, "contato_id": cid, "cliente": cliente, "motivo": motivo,
                "respondeu": respondeu, "etapa": etapa, "proximo_passo": passo, "data_proximo_contato": prox}

    def base(self):
        d = date
        return {"config": {"etapas_fora_da_lista": ["Encerrado"]}, "avisos": [], "contatos": [
            self.contato(2, d(2026, 11, 20), "1", "Loja Um", prox=d(2026, 12, 1), passo="Chamar de novo"),
            self.contato(3, d(2026, 11, 30), "2", "Loja Dois", respondeu=True),
            self.contato(4, d(2026, 12, 1), "3", "Loja Três", motivo="retorno combinado", respondeu=True, prox=d(2026, 12, 3)),
            self.contato(5, d(2026, 12, 2), "4", "Loja Quatro", etapa="Encerrado"),
            self.contato(6, d(2026, 12, 3), "5", "Loja Cinco", prox=d(2026, 12, 5)),
            self.contato(7, d(2026, 12, 3), "2", "Loja Dois", motivo="retorno combinado", respondeu=True, passo="Aguardar pedido"),
            self.contato(8, d(2026, 10, 1), "6", "Loja Seis"),
        ]}

    def test_dia(self):
        r = resumo_periodo.resumir(self.base(), date(2026, 12, 3), date(2026, 12, 3), date(2026, 12, 3))
        n = r["numeros"]
        self.assertEqual((n["contatos_registrados"], n["clientes_contatados"], n["contatos_com_resposta"]), (2, 2, 1))
        self.assertEqual(r["contatos_por_motivo"], {"cliente parado": 1, "retorno combinado": 1})
        self.assertEqual([(i["cliente"], i["dias_de_atraso"]) for i in r["retornos_vencidos"]], [("Loja Um", 2)])
        self.assertEqual([i["cliente"] for i in r["retornos_de_hoje"]], ["Loja Três"])
        # Loja Dois tem próximo passo escrito; Loja Quatro está encerrada; Loja Seis é antiga demais
        self.assertEqual(r["clientes_sem_proximo_passo"], [])
        self.assertEqual(set(r["numeros"]), set(r["definicoes"]))

    def test_semana(self):
        r = resumo_periodo.resumir(self.base(), date(2026, 11, 30), date(2026, 12, 6), date(2026, 12, 3))
        n = r["numeros"]
        self.assertEqual((n["contatos_registrados"], n["clientes_contatados"], n["dias_com_registro"]), (5, 4, 4))
        self.assertEqual((n["contatos_com_resposta"], n["contatos_sem_resposta_registrada"]), (3, 2))
        self.assertEqual([(i["cliente"], i["dias_ate_la"]) for i in r["retornos_ate_o_fim_do_periodo"]], [("Loja Cinco", 2)])
        self.assertEqual(r["periodo"]["dias"], 7)

    def test_sem_proximo_passo(self):
        b = self.base()
        b["contatos"].append(self.contato(9, date(2026, 11, 25), "7", "Loja Sete", respondeu=True))
        r = resumo_periodo.resumir(b, date(2026, 12, 3), date(2026, 12, 3), date(2026, 12, 3))
        self.assertEqual([(i["cliente"], i["dias_desde_o_contato"]) for i in r["clientes_sem_proximo_passo"]], [("Loja Sete", 8)])

    def test_resumo_de_um_cliente(self):
        from decimal import Decimal
        b = self.base()
        b["config"]["janela_historico_dias"] = 365
        b["clientes"] = [{"contato_id": "2", "cliente": "Loja Dois", "nao_contatar": False, "observacoes": "Atende de manhã"}]
        for c in b["contatos"]:
            c.setdefault("canal", "WhatsApp")
            c.setdefault("resposta", "")
        pedidos = [
            {"contato_id": "2", "cliente": "Loja Dois", "data": date(2025, 11, 1), "total": Decimal("500.00"), "status": "valido"},
            {"contato_id": "2", "cliente": "Loja Dois", "data": date(2026, 9, 10), "total": Decimal("1200.50"), "status": "valido"},
            {"contato_id": "2", "cliente": "Loja Dois", "data": date(2026, 10, 4), "total": Decimal("800.00"), "status": "valido"},
            {"contato_id": "2", "cliente": "Loja Dois", "data": date(2026, 11, 20), "total": Decimal("999.00"), "status": "cancelado"},
            {"contato_id": "9", "cliente": "Outra", "data": date(2026, 11, 1), "total": Decimal("10"), "status": "valido"},
        ]
        r = resumo_periodo.resumo_cliente(b, pedidos, "2", date(2026, 12, 3))
        self.assertTrue(r["encontrado"])
        self.assertEqual((r["cliente"], r["contatos_registrados"], r["dias_desde_o_ultimo_contato"]), ("Loja Dois", 2, 0))
        self.assertEqual([c["data_contato"] for c in r["ultimos_contatos"]], ["2026-12-03", "2026-11-30"])
        ped = r["pedidos"]
        self.assertEqual((ped["ultimo_pedido_data"], ped["dias_sem_pedido"], ped["ultimo_pedido_valor"]), ("2026-10-04", 60, 800.0))
        self.assertEqual((ped["pedidos_na_janela"], ped["valor_na_janela"]), (2, 2000.5))
        # pelo nome, sem acento e sem pedidos
        r = resumo_periodo.resumo_cliente(b, None, "loja tres", date(2026, 12, 3))
        self.assertEqual((r["contato_id"], r["pedidos"]), ("3", None))
        # nome que bate com vários: devolve as opções, não escolhe
        r = resumo_periodo.resumo_cliente(b, None, "loja", date(2026, 12, 3))
        self.assertFalse(r["encontrado"])
        self.assertGreater(len(r["opcoes"]), 1)
        self.assertFalse(resumo_periodo.resumo_cliente(b, None, "999", date(2026, 12, 3))["encontrado"])

    def test_agora_e_erros(self):
        cod, out, _ = rodar(resumo_periodo, ["--agora"])
        self.assertEqual(cod, 0)
        dados = json.loads(out)
        self.assertEqual(dados["fuso"], "America/Sao_Paulo")
        self.assertIn(dados["dia_da_semana"], resumo_periodo.DIAS_SEMANA)
        self.assertEqual(resumo_periodo._proximo_dia_util(date(2026, 12, 4)), date(2026, 12, 7))  # sexta -> segunda
        cod, _, err = rodar(resumo_periodo, [])
        self.assertEqual(cod, 2)
        self.assertIn("--base", err)
        cod, out, _ = rodar(resumo_periodo, ["--calendario", "02/12/2026"])
        dias = json.loads(out)["dias"]
        self.assertEqual(len(dias), 21)
        self.assertEqual((dias[0]["data"], dias[0]["dia_da_semana"]), ("2026-12-02", "quarta-feira"))
        sextas = [d["data"] for d in dias if d["dia_da_semana"] == "sexta-feira"]
        self.assertEqual(sextas[0], "2026-12-04")
        cod, _, err = rodar(resumo_periodo, ["--calendario", "amanha"])
        self.assertEqual(cod, 2)

    def test_com_a_base_de_verdade_se_existir(self):
        """Integração com o vendas_core.py e a base sintética do outro agente, quando estiverem na máquina."""
        nucleo = os.environ.get("VENDAS_SCRIPTS", "/home/claude/vendas-em-dia/scripts")
        base = os.environ.get("VENDAS_BASE_TESTE", "/home/claude/build/testes/sinteticos/dados/base-sintetica.xlsx")
        if not (os.path.isfile(os.path.join(nucleo, "vendas_core.py")) and os.path.isfile(base)):
            self.skipTest("vendas_core.py ou base sintética não encontrados")
        pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, pasta)
        for nome in ("vendas_core.py",):
            shutil.copy(os.path.join(nucleo, nome), pasta)
        shutil.copy(os.path.join(SCRIPTS, "resumo_periodo.py"), pasta)
        p = subprocess.run([sys.executable, os.path.join(pasta, "resumo_periodo.py"), "--base", base,
                            "--semana", "2026-12-03", "--hoje", "2026-12-03"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        dados = json.loads(p.stdout)
        self.assertEqual(dados["periodo"], {"inicio": "2026-11-30", "fim": "2026-12-06", "dias": 7})
        self.assertEqual(dados["numeros"]["contatos_registrados"], len(dados["contatos_do_periodo"]))
        pedidos = "/home/claude/build/testes/sinteticos/dados/pedidos_json"
        if os.path.isdir(pedidos) and dados["contatos_do_periodo"]:
            alvo = dados["contatos_do_periodo"][0]["contato_id"] or dados["contatos_do_periodo"][0]["cliente"]
            p = subprocess.run([sys.executable, os.path.join(pasta, "resumo_periodo.py"), "--base", base, "--cliente", alvo,
                                "--pedidos", pedidos, "--hoje", "2026-12-03"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            um = json.loads(p.stdout)
            self.assertTrue(um["encontrado"], um)
            self.assertIsNotNone(um["pedidos"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
