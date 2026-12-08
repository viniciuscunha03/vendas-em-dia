#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes da camada de fontes (scripts/fontes/): os adaptadores entregam o mesmo formato interno.

Os mesmos pedidos sintéticos são escritos como página do conector do Bling, como CSV e como o
arquivo do adaptador-modelo. Os três têm de virar exatamente os mesmos pedidos no formato interno,
e a lista do dia e o placar têm de sair iguais, venha o pedido de onde vier. Dados fictícios.
"""
import csv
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

import criar_base  # noqa: E402
import fontes  # noqa: E402
import lista_diaria  # noqa: E402
import placar  # noqa: E402
import vendas_core as vc  # noqa: E402
from fontes import arquivo_csv, bling_api, bling_conector, modelo  # noqa: E402

HOJE = date(2026, 12, 3)
VALIDAS, CANCELADAS = "6,9,15", "12"


def pedidos_sinteticos():
    """Lista de pedidos fictícios: (id, id_cliente, nome, tipo, dias atrás, total, situação)."""
    saida = []
    n = 0
    for c in range(1, 13):
        tipo = "J" if c % 3 else "F"
        for k in range(c % 4 + 1):
            n += 1
            dias = 20 + c * 9 + k * 31
            situ = 12 if (c == 5 and k == 0) else (6 if k % 2 else 9)
            saida.append((7000 + n, 300 + c, f"Loja Teste {c:02d}", tipo, dias, round(150.5 + c * 10 + k * 3.25, 2), situ))
    return saida


def como_pagina_do_conector(peds):
    data = []
    for (pid, cid, nome, tipo, dias, total, situ) in peds:
        data.append({"id": pid, "numero": pid % 1000, "data": (HOJE - timedelta(days=dias)).isoformat(), "total": total,
                     "contato": {"id": cid, "nome": nome, "tipoPessoa": tipo, "numeroDocumento": "11.222.333/0001-44"},
                     "situacao": {"id": situ, "valor": 1}})
    return {"_meta": {"pagina_atual": 1, "has_more": False}, "data": data}


def como_csv(peds, caminho):
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Número do pedido", "Data", "Valor total", "Situação", "Código do cliente", "Nome do cliente",
                    "Tipo pessoa", "CPF/CNPJ"])
        for (pid, cid, nome, tipo, dias, total, situ) in peds:
            w.writerow([pid, (HOJE - timedelta(days=dias)).strftime("%d/%m/%Y"), f"{total:.2f}".replace(".", ","),
                        situ, cid, nome, tipo, "11.222.333/0001-44"])


def como_arquivo_do_modelo(peds):
    vendas = []
    for (pid, cid, nome, tipo, dias, total, situ) in peds:
        vendas.append({"codigo": pid, "emitida_em": (HOJE - timedelta(days=dias)).strftime("%d/%m/%Y"),
                       "valor": f"{total:.2f}".replace(".", ","), "status": situ,
                       "comprador": {"ref": cid, "razao": nome, "pf_pj": "PJ" if tipo == "J" else "PF",
                                     "cnpj": "11.222.333/0001-44"}})
    return {"vendas": vendas}


class TesteAdaptadores(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fontes-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.peds = pedidos_sinteticos()

    def gravar(self, nome, obj):
        caminho = os.path.join(self.tmp, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        return caminho

    def internos(self):
        pag = como_pagina_do_conector(self.peds)
        do_conector = [fontes.normalizado(fontes.pedido_simples(r)) for r in bling_conector.registros(pag, "pagina.json")]
        arq_csv = os.path.join(self.tmp, "pedidos.csv")
        como_csv(self.peds, arq_csv)
        do_csv = [fontes.normalizado(fontes.pedido_simples(r)) for r in arquivo_csv.registros(arq_csv, {}, [])]
        arq_modelo = self.gravar("modelo.json", como_arquivo_do_modelo(self.peds))
        do_modelo = [fontes.normalizado(fontes.pedido_simples(r)) for r in modelo.registros(arq_modelo)]
        return do_conector, do_csv, do_modelo

    def test_tres_adaptadores_dao_o_mesmo_formato_interno(self):
        a, b, c = self.internos()
        self.assertEqual(len(a), len(self.peds))
        self.assertEqual(a, b)
        self.assertEqual(a, c)
        self.assertEqual(set(a[0]), set(fontes.CAMPOS_DO_PEDIDO))

    def test_bling_api_csv_e_conector_dao_o_mesmo_formato(self):
        """Os três adaptadores do pacote (API do Bling, conector do Bling, CSV): mesmos pedidos, mesmo formato interno."""
        a, b, _ = self.internos()
        pag = como_pagina_do_conector(self.peds)
        da_api = [fontes.normalizado(fontes.pedido_simples(r)) for r in bling_api.registros(pag["data"])]
        self.assertEqual(da_api, a)
        self.assertEqual(da_api, b)

    def test_documento_nao_tem_lugar_no_registro(self):
        pag = como_pagina_do_conector(self.peds)
        texto = json.dumps(bling_conector.registros(pag, "p.json"), ensure_ascii=False)
        self.assertNotIn("11.222.333", texto)
        self.assertNotIn("numeroDocumento", texto)
        r = fontes.registro("1", "2026-11-01", 10, 9, "5", nome="Loja 529.982.247-25 Centro", telefone="CPF 52998224725")
        self.assertEqual(r["cliente"]["nome"], "Loja Centro")
        self.assertNotIn("52998224725", json.dumps(r))
        self.assertNotIn("documento", json.dumps(r))

    def test_pagina_interna_ida_e_volta(self):
        a, _, _ = self.internos()
        pag = fontes.pagina_interna(a, "csv", "simples", pagina_atual=1, has_more=False)
        self.assertTrue(fontes.e_pagina_interna(pag))
        caminho = self.gravar("interna-p01.json", pag)
        lidos, info = vc.ler_pedidos([caminho], VALIDAS, CANCELADAS)
        self.assertEqual(info["pedidos"], len(a))
        self.assertEqual([fontes.normalizado(p) for p in lidos], [dict(x) for x in a])

    def test_versao_desconhecida_e_recusada(self):
        pag = fontes.pagina_interna([], "csv", "simples")
        pag["_meta"]["versao"] = 99
        caminho = self.gravar("velha.json", pag)
        with self.assertRaises(vc.ErroVendas) as erro:
            vc.ler_pedidos([caminho], VALIDAS, CANCELADAS)
        self.assertIn("versão", str(erro.exception))

    def test_fonte_desconhecida_explica_o_guia(self):
        with self.assertRaises(vc.ErroVendas) as erro:
            fontes.carregar("sistema-que-nao-existe")
        self.assertIn("como-ligar-uma-fonte-nova.md", str(erro.exception))
        self.assertIs(fontes.carregar("csv"), arquivo_csv)

    def test_lista_e_placar_iguais_venha_de_onde_vier(self):
        base_arq = os.path.join(self.tmp, "base.xlsx")
        criar_base.criar_base(base_arq, modo="simples")
        base = vc.ler_base(base_arq)
        do_conector = self.gravar("conector.json", como_pagina_do_conector(self.peds))
        a, _, _ = self.internos()
        interna = self.gravar("interna.json", fontes.pagina_interna(a, "bling_api", "simples"))
        arq_csv = os.path.join(self.tmp, "pedidos.csv")
        como_csv(self.peds, arq_csv)
        resultados = []
        for entrada in (do_conector, interna, arq_csv):
            peds, _ = vc.ler_pedidos([entrada], VALIDAS, CANCELADAS)
            lista = lista_diaria.montar_lista(peds, base, HOJE)
            ini, fim = vc.ler_mes("2026-11")
            pl = placar.calcular_placar(peds, base, ini, fim, "ambos")
            resultados.append(([(i["ordem"], i["contato_id"], i["cliente"], i["motivo"], i["frase"]) for i in lista["lista"]],
                               {k: v["valor"] for k, v in pl["indicadores"].items()}))
        self.assertTrue(resultados[0][0])
        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(resultados[0], resultados[2])


if __name__ == "__main__":
    unittest.main()
