#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes acrescentados na revisão independente. Dados fictícios.

Cobrem: rascunho de página que sobra na pasta de pedidos, CPF e CNPJ em texto ditado,
cliente marcado como não contatar (por código, por nome e com outras grafias de "sim")
e linha de ficha editada à mão com data que não existe.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)

import openpyxl  # noqa: E402
import conhecimento as kn  # noqa: E402
import criar_base  # noqa: E402
import lista_diaria  # noqa: E402
import pedidos_bling as pb  # noqa: E402
import registrar_contato  # noqa: E402
import resumo_periodo  # noqa: E402
import vendas_core as vc  # noqa: E402

HOJE = date(2026, 12, 3)
CFG = {"janela_historico_dias": 365, "situacoes_validas": ["6", "9", "15"], "situacoes_canceladas": ["12"]}
CNPJ_FALSO = "11.222.333/0001-44"
CPF_FALSO = "000.000.000-00"


def pedido(n, contato, nome, dia, tipo="J"):
    return {"id": 7000 + n, "data": dia, "total": 100.0,
            "contato": {"id": contato, "nome": nome, "numeroDocumento": CNPJ_FALSO, "tipoPessoa": tipo},
            "situacao": {"id": 9, "valor": 1}}


class ComPasta(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="revisao-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.pasta = os.path.join(self.tmp, "dados", "pedidos")
        os.makedirs(self.pasta)

    def pagina(self, itens, nome="completa-p01.json"):
        caminho = os.path.join(self.pasta, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump({"_meta": {"pagina_atual": 1, "has_more": False}, "data": itens}, f, ensure_ascii=False)
        return caminho

    def base(self, contatos=(), clientes=()):
        caminho = os.path.join(self.tmp, "base.xlsx")
        criar_base.criar_base(caminho, modo="simples")   # estes testes exercitam o modo simples (cliente pelo nome)
        wb = openpyxl.load_workbook(caminho)
        for aba, linhas, colunas in ((vc.ABA_CONTATOS, contatos, vc.COLUNAS_CONTATOS),
                                     (vc.ABA_CLIENTES, clientes, vc.COLUNAS_CLIENTES)):
            ws = wb[aba]
            for r, linha in enumerate(linhas, start=2):
                for col, campo in enumerate(colunas, start=1):
                    if linha.get(campo) not in (None, ""):
                        ws.cell(row=r, column=col, value=linha[campo])
        wb.save(caminho)
        return caminho


class TesteRascunhoDaPagina(ComPasta):
    def test_rascunho_esquecido_nao_e_lido_como_pedido(self):
        self.pagina([pedido(1, 501, "Loja Um", "2026-06-01")])
        with open(os.path.join(self.pasta, "_recebido.json"), "w", encoding="utf-8") as f:
            f.write('{"data": [ {"id": 1, "contato": ')  # rascunho cortado no meio
        pedidos, info = vc.ler_pedidos(self.pasta, "6,9,15", "12")
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(info["arquivos"], 1)

    def test_status_nao_conta_o_rascunho(self):
        with open(os.path.join(self.pasta, "_recebido.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        r = pb.status({"ultima_atualizacao": "2026-12-03"}, HOJE, self.pasta)
        self.assertEqual(r["arquivos_de_pedidos"], 0)
        self.assertEqual(r["situacao"], "nunca_atualizado")

    def test_pagina_recusada_apaga_o_rascunho_com_documento(self):
        estado = {}
        pb.plano(estado, HOJE, CFG, self.pasta)
        rascunho = os.path.join(self.pasta, "_recebido.json")
        with open(rascunho, "w", encoding="utf-8") as f:
            f.write('{"data": [ {"id": 1, "contato": {"id": 7, "numeroDocumento": "' + CNPJ_FALSO + '"}, "data": ')
        with self.assertRaises(vc.ErroVendas) as e:
            pb.conferir(estado, self.pasta, rascunho, 1)
        self.assertIn("rascunho recusado foi apagado", str(e.exception))
        self.assertFalse(os.path.exists(rascunho))
        self.assertEqual(estado["coleta_em_andamento"]["paginas"], {})

    def test_fechar_nao_guarda_rascunho_em_anteriores(self):
        estado = {}
        pb.plano(estado, HOJE, CFG, self.pasta)
        rascunho = os.path.join(self.pasta, "_recebido.json")
        with open(rascunho, "w", encoding="utf-8") as f:
            json.dump({"data": [pedido(1, 501, "Loja Um", "2026-06-01")]}, f)
        pb.conferir(estado, self.pasta, rascunho, 1)
        with open(os.path.join(self.pasta, "_sobra.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        r = pb.fechar(estado, self.pasta, CFG)
        self.assertEqual(r["pedidos_guardados"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.pasta, "anteriores", "_sobra.json")))


class TesteDocumentoNuncaEGravado(ComPasta):
    def test_reconhece_cpf_e_cnpj_e_nao_confunde_com_telefone_ou_codigo(self):
        for texto in (CPF_FALSO, CNPJ_FALSO, "11222333000144", "cpf 00000000000", "CNPJ: 11 222 333 0001 44"):
            self.assertTrue(vc.tem_documento(texto), texto)
        for texto in ("(00) 90000-0002", "00900000002", "9000437", "volta em 12/01/2027", "R$ 1.250,00",
                      "não tenho o CPF dele", ""):
            self.assertFalse(vc.tem_documento(texto), texto)

    def test_registro_de_contato_recusa_documento(self):
        base = self.base()
        for campo in ("resposta", "proximo_passo", "cliente", "contato_id"):
            dados = {"contato_id": "501", "cliente": "Loja Um", "motivo": "cliente parado", "respondeu": "sim"}
            dados[campo] = ("O documento é " + CNPJ_FALSO) if campo != "contato_id" else CNPJ_FALSO
            with self.assertRaises(vc.ErroVendas) as e:
                registrar_contato.registrar(base, hoje="2026-12-03", **dados)
            self.assertIn("CPF ou CNPJ", str(e.exception), campo)
        self.assertEqual(vc.ler_base(base)["contatos"], [])

    def test_conhecimento_recusa_documento_mesmo_com_liberacao(self):
        pasta = os.path.join(self.tmp, "conhecimento")
        kn.criar_ficha(pasta, "501", "Loja Um")
        with self.assertRaises(kn.ErroConhecimento) as e:
            kn.anotar(pasta, "501", "", "quem", "O documento dela é " + CPF_FALSO, "cliente", "contado pelo vendedor",
                      liberado=True)
        self.assertIn("CPF ou CNPJ", str(e.exception))
        with self.assertRaises(kn.ErroConhecimento):
            kn.aprender(pasta, "aprendizado", "Cliente passou o CNPJ " + CNPJ_FALSO, "vendedor", "fechamento do dia")
        with self.assertRaises(kn.ErroConhecimento):
            kn.criar_ficha(pasta, CNPJ_FALSO, "Loja Dois")
        texto = kn.ver(pasta, "501", "")["texto"]
        self.assertNotIn(CPF_FALSO, texto)
        self.assertFalse(os.path.exists(os.path.join(pasta, "empresa", "aprendizados.md"))
                         and CNPJ_FALSO in open(os.path.join(pasta, "empresa", "aprendizados.md"), encoding="utf-8").read())


class TesteNaoContatar(ComPasta):
    def test_marcacao_so_pelo_nome_vale_mesmo_com_nome_repetido(self):
        arq = self.pagina([
            pedido(1, 601, "Mercado Bom", "2026-05-01"), pedido(2, 601, "Mercado Bom", "2026-06-01"),
            pedido(3, 602, "Mercado Bom", "2026-05-02"), pedido(4, 602, "Mercado Bom", "2026-06-02"),
            pedido(5, 603, "Loja Livre", "2026-05-03"),
        ])
        pedidos, _ = vc.ler_pedidos([arq], "6,9,15", "12")
        base = vc.ler_base(self.base(clientes=[{"cliente": "mercado bom", "nao_contatar": "sim"}]))
        r = lista_diaria.montar_lista(pedidos, base, HOJE)
        self.assertEqual([i["cliente"] for i in r["lista"]], ["Loja Livre"])
        self.assertEqual(r["resumo"]["nao_entraram"]["nao_contatar"], 2)

    def test_registro_avisa_com_qualquer_grafia_que_a_lista_aceita(self):
        base = self.base(clientes=[{"contato_id": 701, "cliente": "Loja X", "nao_contatar": "x"},
                                   {"contato_id": 702, "cliente": "Loja Y", "nao_contatar": "não"}])
        r = registrar_contato.registrar(base, contato_id="701", motivo="cliente parado", hoje="2026-12-03", simular=True)
        self.assertTrue(any("nao_contatar" in a for a in r["avisos"]))
        r = registrar_contato.registrar(base, contato_id="702", motivo="cliente parado", hoje="2026-12-03", simular=True)
        self.assertEqual(r["avisos"], [])

    def test_resumo_do_dia_nao_traz_retorno_de_quem_nao_quer_contato(self):
        contatos = [
            {"data_contato": date(2026, 11, 20), "contato_id": 801, "cliente": "Loja Proibida", "motivo": "cliente parado",
             "respondeu": "não", "etapa": "Em retomada", "proximo_passo": "Chamar", "data_proximo_contato": HOJE},
            {"data_contato": date(2026, 11, 20), "contato_id": 802, "cliente": "Loja Livre", "motivo": "cliente parado",
             "respondeu": "não", "etapa": "Em retomada", "proximo_passo": "Chamar", "data_proximo_contato": HOJE},
            {"data_contato": date(2026, 11, 21), "cliente": "Loja Só Nome", "motivo": "cliente parado",
             "respondeu": "não", "etapa": "Em retomada", "proximo_passo": "Chamar", "data_proximo_contato": date(2026, 12, 1)},
        ]
        clientes = [{"contato_id": 801, "cliente": "Loja Proibida", "nao_contatar": "sim"},
                    {"cliente": "loja so nome", "nao_contatar": "sim"}]
        r = resumo_periodo.resumir(vc.ler_base(self.base(contatos, clientes)), HOJE, HOJE, HOJE)
        self.assertEqual([i["cliente"] for i in r["retornos_de_hoje"]], ["Loja Livre"])
        self.assertEqual(r["retornos_vencidos"], [])
        self.assertEqual(r["numeros"]["retornos_fora_por_nao_contatar"], 2)
        self.assertIn("retornos_fora_por_nao_contatar", r["definicoes"])


class TesteFichaEditadaAMao(ComPasta):
    def test_linha_com_data_que_nao_existe_e_ignorada(self):
        pasta = os.path.join(self.tmp, "conhecimento")
        ficha = kn.criar_ficha(pasta, "901", "Loja Nove")["arquivo"]
        kn.anotar(pasta, "901", "", "combinados", "Enviar a tabela", "cliente", "reunião de 02/12/2026",
                  data="2026-12-02", prazo="04/12/2026", quem_deve="nos")
        with open(ficha, "a", encoding="utf-8") as f:
            f.write("- 99/99/9999 | c09 | cliente disse | linha digitada errado | quem deve: nós | origem: x\n")
        r = kn.pendencias(pasta, "2026-12-03")
        self.assertEqual(r["total_abertos"], 1)
        self.assertEqual(r["itens"][0]["codigo"], "c01")


class TesteAvisosNoSingular(ComPasta):
    def test_um_pedido_e_um_contato_com_data_futura(self):
        arq = self.pagina([pedido(1, 501, "Loja Um", "2026-06-01"), pedido(2, 501, "Loja Um", "2026-12-20")])
        pedidos, _ = vc.ler_pedidos([arq], "6,9,15", "12")
        base = vc.ler_base(self.base(contatos=[{"data_contato": date(2026, 12, 25), "contato_id": 501,
                                                "cliente": "Loja Um", "motivo": "cliente parado"}]))
        avisos = " ".join(lista_diaria.montar_lista(pedidos, base, HOJE)["avisos"])
        self.assertIn("não entrou na conta", avisos)
        self.assertIn("não foi considerado", avisos)


class TestePlacarDeMesEmCurso(ComPasta):
    def _rodar(self, *extras):
        import subprocess
        self.pagina([pedido(1, 501, "Loja Um", "2026-12-01")])
        saida = os.path.join(self.tmp, "placar.json")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "placar.py"), "--base", self.base(),
                            "--pedidos", self.pasta, "--saida", saida, "--hoje", "2026-12-03", *extras],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(saida, encoding="utf-8") as f:
            return json.load(f)["avisos"]

    def test_mes_que_nao_terminou_sai_com_aviso(self):
        avisos = self._rodar("--mes", "2026-12")
        self.assertTrue(any("ainda não terminou" in a for a in avisos), avisos)

    def test_mes_fechado_nao_leva_esse_aviso(self):
        avisos = self._rodar()  # sem --mes: novembro de 2026
        self.assertFalse(any("ainda não terminou" in a for a in avisos), avisos)


class TesteLeituraMaisNovaVale(ComPasta):
    def test_pedido_cancelado_depois_da_varredura_completa_deixa_de_contar(self):
        self.pagina([pedido(1, 501, "Loja Um", "2026-12-03"), pedido(2, 502, "Loja Dois", "2026-09-01")])
        cancelado = pedido(1, 501, "Loja Um", "2026-12-03")
        cancelado["situacao"] = {"id": 12, "valor": 1}
        self.pagina([pedido(3, 502, "Loja Dois", "2026-12-04"), cancelado], nome="novos-2026-12-03-p01.json")
        pedidos, info = vc.ler_pedidos(self.pasta, "6,9,15", "12")
        self.assertEqual(info["duplicados_removidos"], 1)
        self.assertEqual((info["pedidos"], info["validos"], info["cancelados"]), (3, 2, 1))
        self.assertEqual({p["id"]: p["status"] for p in pedidos}, {"7001": "cancelado", "7002": "valido", "7003": "valido"})


if __name__ == "__main__":
    unittest.main()
