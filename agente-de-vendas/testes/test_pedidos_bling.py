#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes da leitura econômica dos pedidos do Bling (pedidos_bling.py). Dados fictícios.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)

import lista_diaria  # noqa: E402
import pedidos_bling as pb  # noqa: E402
import criar_base  # noqa: E402
import vendas_core as vc  # noqa: E402

HOJE = date(2026, 12, 3)
CFG = {"janela_historico_dias": 365, "situacoes_validas": ["6", "9", "15"], "situacoes_canceladas": ["12"]}


def pedido(n, contato, dia, situacao=9, tipo="J"):
    return {"id": 5000 + n, "data": dia.isoformat(), "total": 100.0 + n,
            "contato": {"id": contato, "nome": f"Cliente {contato:03d}", "numeroDocumento": "11.222.333/0001-44",
                        "tipoPessoa": tipo},
            "situacao": {"id": situacao, "valor": 1}}


class TestePedidosBling(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pedidos-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.pasta = os.path.join(self.tmp, "dados", "pedidos")
        os.makedirs(self.pasta)
        self.estado = {}

    def salvar(self, itens, has_more=True, nota=True, nome="_recebido.json"):
        caminho = os.path.join(self.pasta, nome)
        texto = json.dumps({"_meta": {"has_more": has_more, "pagina_atual": 1}, "data": itens}, ensure_ascii=False)
        if nota:
            texto += "\n---\nNota: texto livre que o conector escreve depois do JSON."
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(texto)
        return caminho

    def coleta(self, paginas, hoje=HOJE, **kw):
        """Faz plano, conferir de cada página e fechar. Devolve (plano, resultado do fechar)."""
        pl = pb.plano(self.estado, hoje, CFG, self.pasta, **kw)
        for n, itens in enumerate(paginas, start=1):
            r = pb.conferir(self.estado, self.pasta, self.salvar(itens), n)
            self.assertEqual(r["continuar"], len(itens) == pl["parametros"]["limite"])
        return pl, pb.fechar(self.estado, self.pasta, CFG)

    # ---- plano ------------------------------------------------------------
    def test_primeira_vez_e_varredura_completa_de_12_meses(self):
        self.assertEqual(pb.status(self.estado, HOJE, self.pasta)["situacao"], "nunca_atualizado")
        pl = pb.plano(self.estado, HOJE, CFG, self.pasta)
        self.assertEqual(pl["modo"], "completa")
        self.assertEqual(pl["parametros"]["dataInicial"], "2025-12-03")
        self.assertEqual(pl["parametros"]["dataFinal"], "2026-12-03")
        self.assertEqual(pl["parametros"]["limite"], 100)
        self.assertEqual(pl["parametros"]["pagina"], 1)
        self.assertEqual(pl["parametros"]["fields"], ["id", "data", "total", "contato", "situacao"])
        self.assertNotIn("idsSituacoes", pl["parametros"])
        self.assertNotIn("idVendedor", pl["parametros"])
        self.assertEqual(pl["situacoes_validas"], ["6", "9", "15"])

    def test_janela_nunca_passa_de_365_dias(self):
        pl = pb.plano(self.estado, HOJE, dict(CFG, janela_historico_dias=500), self.pasta)
        self.assertEqual(pl["parametros"]["dataInicial"], "2025-12-03")
        self.assertTrue(pl["avisos"])

    def test_depois_so_o_que_e_novo_desde_a_ultima_data(self):
        self.coleta([[pedido(1, 1, HOJE - timedelta(days=100))]])
        self.assertEqual(self.estado["ultima_atualizacao"], "2026-12-03")
        self.assertTrue(pb.status(self.estado, HOJE, self.pasta)["atualizado"])
        depois = HOJE + timedelta(days=4)
        st = pb.status(self.estado, depois, self.pasta)
        self.assertEqual((st["situacao"], st["dias_desde_a_ultima_atualizacao"]), ("desatualizado", 4))
        pl, r = self.coleta([[pedido(2, 2, HOJE + timedelta(days=1)), pedido(1, 1, HOJE - timedelta(days=100))]], hoje=depois)
        self.assertEqual(pl["modo"], "incremental")
        self.assertEqual(pl["parametros"]["dataInicial"], "2026-12-03")
        self.assertEqual(pl["parametros"]["dataFinal"], "2026-12-07")
        self.assertEqual(r["pedidos_guardados"], 2)          # o repetido não conta duas vezes
        self.assertEqual(r["repetidos_removidos"], 1)
        self.assertEqual(self.estado["ultima_atualizacao"], "2026-12-07")
        self.assertEqual(self.estado["ultima_varredura_completa"], "2026-12-03")
        self.assertEqual(sorted(os.listdir(self.pasta)), ["completa-p01.json", "novos-2026-12-03-p01.json"])

    def test_varredura_completa_e_refeita_depois_de_30_dias_ou_a_pedido(self):
        self.coleta([[pedido(1, 1, HOJE - timedelta(days=10))]])
        self.assertEqual(pb.plano(dict(self.estado), HOJE + timedelta(days=29), CFG, self.pasta)["modo"], "incremental")
        self.assertEqual(pb.plano(dict(self.estado), HOJE + timedelta(days=30), CFG, self.pasta)["modo"], "completa")
        self.assertEqual(pb.plano(dict(self.estado), HOJE + timedelta(days=1), CFG, self.pasta, forcar_completa=True)["modo"], "completa")

    def test_filtro_de_vendedor_e_loja_entra_na_consulta_e_mudanca_refaz_tudo(self):
        pl, _ = self.coleta([[pedido(1, 1, HOJE - timedelta(days=10))]], id_vendedor="77", id_loja=88)
        self.assertEqual((pl["parametros"]["idVendedor"], pl["parametros"]["idLoja"]), (77, 88))
        self.assertEqual(self.estado["filtros"], {"idVendedor": 77, "idLoja": 88})
        amanha = HOJE + timedelta(days=1)
        self.assertEqual(pb.plano(dict(self.estado), amanha, CFG, self.pasta, id_vendedor=77, id_loja=88)["modo"], "incremental")
        self.assertEqual(pb.plano(dict(self.estado), amanha, CFG, self.pasta)["modo"], "completa")
        with self.assertRaises(vc.ErroVendas):
            pb.plano({}, HOJE, CFG, self.pasta, id_loja="0")   # idLoja 0 é ignorado pelo Bling: não aceito

    # ---- conferir ----------------------------------------------------------
    def test_conferir_tira_documento_corta_nota_e_apaga_rascunho(self):
        pb.plano(self.estado, HOJE, CFG, self.pasta)
        rascunho = self.salvar([pedido(1, 1, HOJE - timedelta(days=5))])
        r = pb.conferir(self.estado, self.pasta, rascunho, 1)
        self.assertEqual((r["registros"], r["continuar"]), (1, False))
        self.assertFalse(os.path.exists(rascunho))
        with open(os.path.join(self.pasta, "completa-p01.json"), encoding="utf-8") as f:
            texto = f.read()
        self.assertNotIn("numeroDocumento", texto)
        self.assertNotIn("11.222.333", texto)
        salvo = json.loads(texto)
        self.assertEqual(salvo["data"][0]["contato"]["nome"], "Cliente 001")
        self.assertEqual(salvo["_meta"]["pagina_atual"], 1)
        self.assertFalse(salvo["_meta"]["has_more"])

    def test_pagina_cheia_manda_continuar_e_fechar_recusa_parar_antes(self):
        pb.plano(self.estado, HOJE, CFG, self.pasta, limite=3)
        cheia = [pedido(n, n, HOJE - timedelta(days=n)) for n in (1, 2, 3)]
        r = pb.conferir(self.estado, self.pasta, self.salvar(cheia, has_more=False), 1)
        self.assertTrue(r["continuar"])                       # has_more do conector é ignorado
        with self.assertRaises(vc.ErroVendas) as e:
            pb.fechar(self.estado, self.pasta, CFG)
        self.assertIn("página 2", str(e.exception))
        with self.assertRaises(vc.ErroVendas):
            pb.conferir(self.estado, self.pasta, self.salvar(cheia), 3)   # pulou a página 2
        r = pb.conferir(self.estado, self.pasta, self.salvar([], has_more=True), 2)   # página vazia encerra
        self.assertEqual((r["registros"], r["continuar"]), (0, False))
        f = pb.fechar(self.estado, self.pasta, CFG)
        self.assertEqual((f["paginas_lidas"], f["registros_lidos_agora"], f["pedidos_guardados"]), (2, 3, 3))
        self.assertEqual(f["avisos"], [])                      # sem falso aviso de página faltando

    def test_conferir_recusa_arquivo_ruim(self):
        pb.plano(self.estado, HOJE, CFG, self.pasta, limite=2)
        casos = {
            "vazio": "", "não é JSON": "isto não é json", "sem lista": '{"erro": "x"}',
            "parcial": json.dumps({"_meta": {"busca_completa": False}, "data": []}),
            "demais": json.dumps({"data": [pedido(n, n, HOJE) for n in (1, 2, 3)]}),
            "sem contato": json.dumps({"data": [{"id": 1, "data": "2026-12-01", "total": 1}]}),
            "sem data": json.dumps({"data": [{"id": 1, "total": 1, "contato": {"id": 1}}]}),
        }
        for nome, texto in casos.items():
            caminho = os.path.join(self.pasta, "_recebido.json")
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            with self.assertRaises(vc.ErroVendas, msg=nome):
                pb.conferir(self.estado, self.pasta, caminho, 1)
        with self.assertRaises(vc.ErroVendas):
            pb.conferir(self.estado, self.pasta, os.path.join(self.pasta, "nao-existe.json"), 1)
        with self.assertRaises(vc.ErroVendas):
            pb.conferir({}, self.pasta, caminho, 1)             # sem plano

    def test_pedido_fora_do_periodo_vira_aviso(self):
        pb.plano(self.estado, HOJE, CFG, self.pasta)
        r = pb.conferir(self.estado, self.pasta, self.salvar([pedido(1, 1, HOJE - timedelta(days=500))]), 1)
        self.assertIn("fora do período", r["avisos"][0])

    # ---- fechar -------------------------------------------------------------
    def test_nova_varredura_completa_guarda_os_arquivos_antigos(self):
        self.coleta([[pedido(1, 1, HOJE - timedelta(days=100))]])
        self.coleta([[pedido(2, 2, HOJE)]], hoje=HOJE + timedelta(days=1))
        _, r = self.coleta([[pedido(3, 3, HOJE)]], hoje=HOJE + timedelta(days=2), forcar_completa=True)
        self.assertEqual(sorted(n for n in os.listdir(self.pasta) if n.endswith(".json")), ["completa-p01.json"])
        self.assertEqual(os.listdir(os.path.join(self.pasta, "anteriores")), ["novos-2026-12-03-p01.json"])
        self.assertEqual((r["pedidos_guardados"], r["arquivos_antigos_guardados_em_anteriores"]), (1, 1))

    def test_coleta_interrompida_aparece_no_status(self):
        self.coleta([[pedido(1, 1, HOJE - timedelta(days=100))]])
        pb.plano(self.estado, HOJE + timedelta(days=1), CFG, self.pasta)
        self.assertEqual(pb.status(self.estado, HOJE + timedelta(days=1), self.pasta)["situacao"], "coleta_incompleta")

    # ---- ponta a ponta pela linha de comando, até a lista do dia --------------
    def cli(self, argumentos):
        with contextlib.redirect_stdout(io.StringIO()):
            return pb.principal(argumentos)

    def test_linha_de_comando_ate_a_lista_do_dia(self):
        base = os.path.join(self.tmp, "base.xlsx")
        criar_base.criar_base(base, modo="simples")   # o fluxo pelo conector é o modo simples
        estado = os.path.join(self.tmp, "dados", "estado.json")
        comum = ["--pasta", self.pasta, "--estado", estado, "--json"]
        self.assertFalse(os.path.exists(estado))
        self.assertEqual(self.cli(["plano", "--base", base, "--hoje", "03/12/2026"] + comum), 0)
        self.assertTrue(os.path.exists(estado))                # criado no primeiro uso
        self.salvar([pedido(1, 1, HOJE - timedelta(days=100)), pedido(2, 2, HOJE - timedelta(days=100), tipo="F"),
                     pedido(3, 3, HOJE - timedelta(days=90), situacao=12), pedido(4, 4, HOJE - timedelta(days=5))])
        self.assertEqual(self.cli(["conferir", "--pagina", "1"] + comum), 0)
        self.assertEqual(self.cli(["fechar", "--base", base] + comum), 0)
        self.assertEqual(self.cli(["status", "--hoje", "2026-12-03"] + comum), 0)
        with open(estado, encoding="utf-8") as f:
            est = json.load(f)
        self.assertEqual((est["ultima_atualizacao"], est["pedidos_guardados"]), ("2026-12-03", 4))
        self.assertNotIn("coleta_em_andamento", est)
        peds, info = vc.ler_pedidos(self.pasta, "6,9,15", "12")
        self.assertEqual((info["validos"], info["cancelados"], info["avisos"]), (3, 1, []))
        r = lista_diaria.montar_lista(peds, vc.ler_base(base), HOJE)
        self.assertEqual([i["cliente"] for i in r["lista"]], ["Cliente 001"])   # PJ entra; PF de um pedido fica no recorte
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 1)


if __name__ == "__main__":
    unittest.main()
