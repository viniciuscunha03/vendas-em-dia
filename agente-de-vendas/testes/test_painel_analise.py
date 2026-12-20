#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tarefa 1, etapa 5: o agente responde ao pedido de análise do painel, e a resposta é conferida antes de gravar.

Pedido e conversa fictícios, no formato de painel-do-vendedor/sugestoes/LEIA-ME.md, já com as marcas do modo protegido.
O teste de ponta a ponta, com o painel de verdade gerando o pedido e lendo a resposta, está em
painel-do-vendedor/testes/test_protegido.py (test_o_agente_responde_pelo_programa_de_conferencia).
"""
import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "scripts"))

import painel_analise as pa  # noqa: E402

CODIGO = "R1-20261207T1040"
PEDIDO = {"formato": "vendas-em-dia/pedido-analise@1", "tipo": "analise_reuniao", "codigo": CODIGO, "pedido_em": "2026-12-07T10:40",
          "reuniao": {"evento_id": 1, "google_event_id": "", "titulo": "Reunião {cliente}", "inicio": "2026-12-07T09:00", "fim": "2026-12-07T09:45",
                      "cliente": {"codigo": "C0001", "nome": "{cliente}", "pessoa": "{nome_completo}"},
                      "negocio": {"titulo": "Pedido de dezembro", "etapa": "Em conversa", "etapas": ["Novo contato", "Em conversa", "Proposta enviada"]}},
          "hoje": "2026-12-07", "responder_em": "sugestoes/entrada/%s.json" % CODIGO}
CONVERSA = ("f1 [00:00:04] Bia: Oi, {nome}! Tudo bem?\n"
            "f2 [00:00:12] {nome_completo}: Tudo. Meu número novo é {numero_1}.\n"
            "f3 [00:01:02] Bia: Mando a tabela até quarta, dia 9.\n"
            "f4 [00:01:30] {nome_completo}: Combinado. Eu mando a lista do estoque na terça.\n")


def resposta(**troca):
    c = {"resumo": "{nome} pediu a tabela nova.", "quer": "Tabela nova.", "objecoes": "",
         "quer_itens": [{"texto": "Tabela nova até quarta", "trecho": {"fala": "f3"}}],
         "combinados": [{"quem": "Nós", "tipo": "tarefa", "texto": "Mandar a tabela", "data": "2026-12-09", "trecho": {"fala": "f3"}},
                        {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a lista do estoque", "data": "2026-12-08", "trecho": {"falas": ["f4"]}}],
         "etapa": "Em conversa", "tarefa": {"titulo": "Mandar a tabela para {cliente}", "data": "2026-12-09", "trecho": {"inicio": "00:01:00", "fim": "00:01:10"}},
         "email": {"assunto": "Tabela nova", "corpo": "Oi, {nome}! Segue a tabela."}}
    c.update(troca)
    return {"tipo": "pos_reuniao", "pedido": CODIGO, "alvo": {"tipo": "evento"}, "origem": "Agente do Claude Code",
            "fontes": ["Transcrição da reunião"], "criado_em": "2026-12-07T10:44", "conteudo": c}


class TestConferir(unittest.TestCase):
    def problemas(self, r):
        return pa.conferir(PEDIDO, CONVERSA, r)

    def test_resposta_certa_passa(self):
        self.assertEqual(self.problemas(resposta()), [])

    def test_marca_inventada_e_recusada(self):
        p = self.problemas(resposta(resumo="{nome} passou o {numero_2} e o {email_1}."))
        self.assertTrue(any("{numero_2}" in x and "{email_1}" in x for x in p), p)
        self.assertEqual(self.problemas(resposta(resumo="O número é {numero_1}, do {cliente}.")), [])

    def test_trecho_que_nao_existe_e_recusado(self):
        p = self.problemas(resposta(quer_itens=[{"texto": "Tabela", "trecho": {"fala": "f99"}}],
                                    tarefa={"titulo": "Tabela", "data": "2026-12-09", "trecho": {"inicio": "00:02:00", "fim": "00:01:00"}}))
        self.assertTrue(any("f99" in x for x in p) and any("início antes do fim" in x for x in p), p)

    def test_data_errada_e_recusada(self):
        for data in ("2026-02-30", "09/12/2026", "2026-12-01", "2028-01-10"):
            p = self.problemas(resposta(combinados=[{"quem": "Nós", "tipo": "tarefa", "texto": "Tabela", "data": data}]))
            self.assertEqual(len(p), 1, (data, p))
        self.assertEqual(self.problemas(resposta(combinados=[{"quem": "Nós", "tipo": "tarefa", "texto": "Tabela"}])), [])  # sem data dita, sem data

    def test_dado_por_extenso_e_recusado(self):
        for texto in ("O telefone é (11) 98888-7777.", "Escreva para marta@aurora.example.", "Veja www.aurora.com.br", "CPF 123.456.789-09", "Ligue 988.887.777", "zap 11 98888,7777"):
            self.assertTrue(self.problemas(resposta(resumo=texto)), texto)
        self.assertEqual(self.problemas(resposta(resumo="Pedido de 1.000 caixas a R$ 4.800,00 em 07/12/2026.")), [])

    def test_formato(self):
        self.assertTrue(self.problemas({"tipo": "outro"}))
        r = resposta(); r["pedido"] = "R2-20261207T1040"
        self.assertTrue(self.problemas(r))
        self.assertTrue(self.problemas(resposta(etapa="Fechado", extra="x")))
        self.assertTrue(self.problemas(resposta(combinados=[{"quem": "Cliente", "tipo": "tarefa", "texto": "x"}])))
        self.assertTrue(self.problemas(resposta(combinados=[{"quem": "Nós", "tipo": "reuniao", "texto": "Reunião", "data": "2026-12-14"}])))
        self.assertTrue(self.problemas(resposta(resumo="x" * 70000)))


class TestGravar(unittest.TestCase):
    def setUp(self):
        self.painel = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.painel)
        for pasta in ("sugestoes/pedidos", "reunioes/analise"):
            os.makedirs(os.path.join(self.painel, pasta))
        with open(os.path.join(self.painel, "sugestoes", "pedidos", CODIGO + ".json"), "w", encoding="utf-8") as f:
            json.dump(PEDIDO, f)
        with open(os.path.join(self.painel, "reunioes", "analise", CODIGO + ".txt"), "w", encoding="utf-8") as f:
            f.write(CONVERSA)
        self.destino = os.path.join(self.painel, "sugestoes", "entrada", CODIGO + ".json")

    def test_com_problema_nada_e_gravado(self):
        self.assertTrue(pa.gravar(self.painel, CODIGO, resposta(resumo="{numero_5}")))
        self.assertFalse(os.path.exists(self.destino))

    def test_certo_grava_so_para_quem_usa(self):
        self.assertEqual(pa.pendentes(self.painel), [{"codigo": CODIGO, "reuniao": "2026-12-07", "falas": 4, "respondido": False}])
        self.assertEqual(pa.gravar(self.painel, CODIGO, resposta()), [])
        with open(self.destino, encoding="utf-8") as f:
            self.assertEqual(json.load(f), resposta())
        self.assertEqual(stat.S_IMODE(os.stat(self.destino).st_mode), 0o600)
        self.assertEqual(os.listdir(os.path.dirname(self.destino)), [CODIGO + ".json"])  # sem arquivo pela metade
        self.assertTrue(pa.pendentes(self.painel)[0]["respondido"])

    def test_codigo_e_atalho(self):
        with self.assertRaises(pa.ErroPedido):
            pa.gravar(self.painel, "../../etc/x", resposta())
        os.makedirs(os.path.dirname(self.destino))
        os.symlink(os.path.join(self.painel, "fora.json"), self.destino)
        self.assertTrue(pa.gravar(self.painel, CODIGO, resposta()))
        self.assertFalse(os.path.exists(os.path.join(self.painel, "fora.json")))

    def test_temporario_e_pasta_nao_seguem_atalho(self):
        """Revisor (18/12): um atalho no lugar do arquivo temporário fazia o programa escrever por cima de outro arquivo."""
        fora = os.path.join(self.painel, "da-usuaria.txt")
        with open(fora, "w", encoding="utf-8") as f:
            f.write("intacto")
        entrada = os.path.dirname(self.destino)
        os.makedirs(entrada)
        for nome in (CODIGO + ".json.tmp", "." + CODIGO + ".tmp"):
            os.symlink(fora, os.path.join(entrada, nome))
        self.assertEqual(pa.gravar(self.painel, CODIGO, resposta()), [])
        with open(fora, encoding="utf-8") as f:
            self.assertEqual(f.read(), "intacto")
        shutil.rmtree(entrada)
        os.symlink(os.path.join(self.painel, "outra"), entrada)
        os.makedirs(os.path.join(self.painel, "outra"))
        self.assertTrue(pa.gravar(self.painel, CODIGO, resposta()))
        self.assertEqual(os.listdir(os.path.join(self.painel, "outra")), [])

    def test_erro_de_disco_vira_frase(self):
        from unittest import mock
        with mock.patch.object(pa.os, "replace", side_effect=OSError(28, "sem espaço")):
            p = pa.gravar(self.painel, CODIGO, resposta())
        self.assertTrue(p and "Nada foi gravado" in p[0], p)
        self.assertEqual(os.listdir(os.path.dirname(self.destino)), [])  # o temporário também sai

    def test_sobrenome_so_se_veio(self):
        pedido = dict(PEDIDO, reuniao=dict(PEDIDO["reuniao"], titulo="Reunião", cliente={"codigo": "C0002", "nome": "{cliente}", "pessoa": "{nome}"}))
        conversa = CONVERSA.replace("{nome_completo}", "{nome}")
        self.assertTrue(pa.conferir(pedido, conversa, resposta(resumo="{nome_completo} pediu.")))
        self.assertEqual(pa.conferir(pedido, conversa, resposta(resumo="{nome} pediu, do {cliente}.")), [])

    def test_linha_de_comando_nao_mostra_a_conversa(self):
        arq = os.path.join(self.painel, "r.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(resposta(resumo="{numero_5} e (11) 98888-7777"), f)
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(pa.main(["gravar", CODIGO, arq, "--painel", self.painel]), 1)
            self.assertEqual(pa.main(["pendentes", "--painel", self.painel]), 0)
        for nao in ("98888", "estoque", "tabela até quarta"):
            self.assertNotIn(nao, saida.getvalue())
        self.assertIn("Não está pronto", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
