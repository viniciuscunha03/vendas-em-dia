#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Testes automatizados do Vendas em Dia.

Como rodar:
  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(AQUI), "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import openpyxl  # noqa: E402
import criar_base  # noqa: E402
import gerar_sinteticos  # noqa: E402
import lista_diaria  # noqa: E402
import placar  # noqa: E402
import registrar_contato  # noqa: E402
import vendas_core as vc  # noqa: E402

HOJE = date(2026, 12, 3)
VALIDAS = "6,9,15"
CANCELADAS = "12"


def dias_atras(n, ref=HOJE):
    return ref - timedelta(days=n)


class ComPastaTemporaria(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="vendas-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self._n = 0

    # ---- montagem de arquivos de teste --------------------------------
    def pagina(self, pedidos, nome="pagina_1.json", pagina=1, has_more=False, pasta=None):
        """pedidos: lista de (id, contato_id, nome, data, total, situacao[, tipo])."""
        data = []
        for p in pedidos:
            contato = {"id": p[1], "tipoPessoa": p[6] if len(p) > 6 else "J", "numeroDocumento": "11.222.333/0001-44"}
            if p[2]:
                contato["nome"] = p[2]
            d = p[3].isoformat() if isinstance(p[3], date) else p[3]
            data.append({"contato": contato, "data": d, "id": p[0], "numero": p[0] % 10000,
                         "situacao": {"id": p[5], "valor": 1}, "total": p[4]})
        pasta = pasta or self.tmp
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, nome)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump({"_meta": {"has_more": has_more, "pagina_atual": pagina,
                                 "proxima_pagina": pagina + 1 if has_more else None}, "data": data}, f)
        return caminho

    def base(self, contatos=(), clientes=(), config=None):
        """contatos: dicts com as colunas da aba Contatos. clientes: dicts da aba Clientes."""
        self._n += 1
        caminho = os.path.join(self.tmp, f"base{self._n}.xlsx")
        criar_base.criar_base(caminho, modo="simples")   # estes testes exercitam o modo simples (cliente pelo nome)
        wb = openpyxl.load_workbook(caminho)
        ws = wb[vc.ABA_CONTATOS]
        for r, c in enumerate(contatos, start=2):
            for col, campo in enumerate(vc.COLUNAS_CONTATOS, start=1):
                if c.get(campo) not in (None, ""):
                    ws.cell(row=r, column=col, value=c[campo])
        ws = wb[vc.ABA_CLIENTES]
        for r, c in enumerate(clientes, start=2):
            for col, campo in enumerate(vc.COLUNAS_CLIENTES, start=1):
                if c.get(campo) not in (None, ""):
                    ws.cell(row=r, column=col, value=c[campo])
        if config:
            ws = wb[vc.ABA_CONFIG]
            for r in range(2, ws.max_row + 1):
                chave = ws.cell(row=r, column=1).value
                if chave in config:
                    ws.cell(row=r, column=2, value=config[chave])
        wb.save(caminho)
        return caminho

    def lista(self, pedidos, hoje=HOJE, contatos=(), clientes=(), config=None, **kw):
        arq = self.pagina(pedidos)
        peds, _ = vc.ler_pedidos([arq], VALIDAS, CANCELADAS)
        base = vc.ler_base(self.base(contatos, clientes, config))
        return lista_diaria.montar_lista(peds, base, hoje, **kw)

    def placar(self, pedidos, mes="2026-11", contatos=(), config=None, roteiro="ambos"):
        base = vc.ler_base(self.base(contatos, config=config))
        peds = None
        if pedidos is not None:
            peds, _ = vc.ler_pedidos([self.pagina(pedidos)], VALIDAS, CANCELADAS)
        ini, fim = vc.ler_mes(mes)
        return placar.calcular_placar(peds, base, ini, fim, roteiro)

    @staticmethod
    def nomes(r):
        return [i["cliente"] for i in r["lista"]]


# =========================================================================== #
class TesteLeituraDePedidos(ComPastaTemporaria):
    def test_deduplicacao_entre_paginas(self):
        pasta = os.path.join(self.tmp, "paginas")
        self.pagina([(1, 10, "Cliente 001", "2026-11-01", 100.0, 9),
                     (2, 11, "Cliente 002", "2026-11-02", 200.0, 9)], "pagina_1.json", 1, True, pasta)
        self.pagina([(2, 11, "Cliente 002", "2026-11-02", 200.0, 9),      # repetido
                     (3, 12, "Cliente 003", "2026-11-03", 300.0, 9)], "pagina_2.json", 2, False, pasta)
        pedidos, info = vc.ler_pedidos([pasta], VALIDAS, CANCELADAS)
        self.assertEqual([p["id"] for p in pedidos], ["1", "2", "3"])
        self.assertEqual(info["duplicados_removidos"], 1)
        self.assertEqual(info["arquivos"], 2)
        self.assertEqual(sum(p["total"] for p in pedidos), Decimal("600.0"))
        self.assertEqual(info["avisos"], [])

    def test_mesma_pagina_informada_duas_vezes(self):
        a = self.pagina([(1, 10, "Cliente 001", "2026-11-01", 100.0, 9)])
        pedidos, info = vc.ler_pedidos([a, a], VALIDAS, CANCELADAS)
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(info["duplicados_removidos"], 1)

    def test_paginas_em_ordem_natural_e_aviso_de_pagina_faltando(self):
        pasta = os.path.join(self.tmp, "p")
        self.pagina([(1, 10, "Cliente 001", "2026-11-01", 1.0, 9)], "pagina_1.json", 1, True, pasta)
        self.pagina([(3, 10, "Cliente 001", "2026-11-03", 1.0, 9)], "pagina_3.json", 3, True, pasta)
        _, info = vc.ler_pedidos([pasta], VALIDAS, CANCELADAS)
        texto = " ".join(info["avisos"])
        self.assertIn("faltando: 2", texto)
        self.assertIn("ainda há mais páginas", texto)

    def test_campos_nome_e_documento_podem_faltar(self):
        caminho = os.path.join(self.tmp, "p.json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump({"_meta": {"has_more": False, "pagina_atual": 1, "proxima_pagina": None},
                       "data": [{"contato": {"id": 9000437, "tipoPessoa": "F"}, "data": "2026-12-02",
                                 "id": 5000437, "numero": 1437, "situacao": {"id": 9, "valor": 1},
                                 "total": 73.21}]}, f)
        pedidos, _ = vc.ler_pedidos([caminho], VALIDAS, CANCELADAS)
        self.assertEqual(pedidos[0]["contato_id"], "9000437")
        self.assertEqual(pedidos[0]["total"], Decimal("73.21"))
        self.assertEqual(pedidos[0]["cliente"], "")
        self.assertNotIn("numeroDocumento", pedidos[0])

    def test_situacoes_valida_cancelada_e_desconhecida(self):
        a = self.pagina([(1, 10, "A", "2026-11-01", 1.0, 9), (2, 10, "A", "2026-11-01", 1.0, 12),
                         (3, 10, "A", "2026-11-01", 1.0, 21)])
        pedidos, info = vc.ler_pedidos([a], VALIDAS, CANCELADAS)
        self.assertEqual([p["status"] for p in pedidos], ["valido", "cancelado", "ignorado"])
        self.assertEqual(info["ignorados_por_situacao"], {"21": 1})
        self.assertTrue(any('"21"' in av for av in info["avisos"]))

    def test_csv_com_data_brasileira_e_virgula_decimal(self):
        caminho = os.path.join(self.tmp, "pedidos.csv")
        with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Pedido", "Emitido em", "Loja", "Vlr", "Status"])
            w.writerow(["101", "20/09/2026", "Cliente 001", "1.092,00", "Atendido"])
            w.writerow(["102", "05/01/2026", "Cliente 001", "R$ 73,21", "Atendido"])
            w.writerow(["103", "2026-10-01", "Cliente 002", "250.5", "Cancelado"])
            w.writerow(["103", "2026-10-01", "Cliente 002", "250.5", "Cancelado"])  # repetido
        mapa = {"id": "Pedido", "data": "Emitido em", "cliente": "Loja", "total": "Vlr", "situacao": "Status"}
        pedidos, info = vc.ler_pedidos([caminho], "Atendido", "Cancelado", mapa)
        self.assertEqual(len(pedidos), 3)
        self.assertEqual(info["duplicados_removidos"], 1)
        self.assertEqual(pedidos[0]["data"], date(2026, 9, 20))
        self.assertEqual(pedidos[0]["total"], Decimal("1092.00"))
        self.assertEqual(pedidos[1]["data"], date(2026, 1, 5))
        self.assertEqual(pedidos[1]["total"], Decimal("73.21"))
        self.assertEqual(pedidos[2]["total"], Decimal("250.5"))
        self.assertEqual([p["status"] for p in pedidos], ["valido", "valido", "cancelado"])
        # sem código, o cliente é identificado pelo nome
        self.assertEqual(pedidos[0]["chave"], pedidos[1]["chave"])
        r = lista_diaria.montar_lista(pedidos, vc.ler_base(self.base()), HOJE)
        self.assertEqual(self.nomes(r), ["Cliente 001"])
        self.assertEqual(r["lista"][0]["frase"],
                         "sem pedido há 74 dias, último pedido em 20/09/2026 de R$ 1.092,00, comprou 2 vezes em 12 meses")

    def test_csv_colunas_com_nomes_comuns_sao_achadas_sozinhas(self):
        caminho = os.path.join(self.tmp, "p.csv")
        with open(caminho, "w", encoding="cp1252", newline="") as f:
            f.write("Número,Data,Cliente,Valor total,Situação\n")
            f.write('7,03/11/2026,Cliente 009,"2.500,10",Atendido\n')
        pedidos, _ = vc.ler_pedidos([caminho], "atendido", "cancelado")
        self.assertEqual(pedidos[0]["total"], Decimal("2500.10"))
        self.assertEqual(pedidos[0]["status"], "valido")

    def test_erros_compreensiveis(self):
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_pedidos([os.path.join(self.tmp, "nao-existe.json")])
        self.assertIn("não encontrado", str(e.exception))

        ruim = os.path.join(self.tmp, "ruim.json")
        with open(ruim, "w") as f:
            f.write("{isso nao e json")
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_pedidos([ruim])
        self.assertIn("não é um JSON válido", str(e.exception))

        sem_coluna = os.path.join(self.tmp, "x.csv")
        with open(sem_coluna, "w", encoding="utf-8") as f:
            f.write("cliente;quando;total\nCliente 001;01/01/2026;10,00\n")
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_pedidos([sem_coluna])
        self.assertIn("--col-data", str(e.exception))
        self.assertIn("quando", str(e.exception))
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_pedidos([sem_coluna], mapa_csv={"data": "Data da venda"})
        self.assertIn('"Data da venda" não encontrada', str(e.exception))

        data_ruim = os.path.join(self.tmp, "d.csv")
        with open(data_ruim, "w", encoding="utf-8") as f:
            f.write("cliente;data;total\nCliente 001;31/02/2026;10,00\n")
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_pedidos([data_ruim])
        self.assertIn("Data inválida", str(e.exception))
        self.assertIn("linha 2", str(e.exception))

        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_base(os.path.join(self.tmp, "sem-base.xlsx"))
        self.assertIn("não encontrada", str(e.exception))

    def test_numeros_e_datas(self):
        self.assertEqual(vc.ler_numero("1.092,00"), Decimal("1092.00"))
        self.assertEqual(vc.ler_numero("1092.5"), Decimal("1092.5"))
        self.assertEqual(vc.ler_numero("12.345.678,90"), Decimal("12345678.90"))
        self.assertEqual(vc.ler_numero(73.21), Decimal("73.21"))
        self.assertEqual(vc.fmt_moeda(Decimal("1092")), "R$ 1.092,00")
        self.assertEqual(vc.fmt_moeda(Decimal("1234567.891")), "R$ 1.234.567,89")
        self.assertEqual(vc.ler_data("03/12/2026"), date(2026, 12, 3))
        self.assertEqual(vc.ler_data("2026-12-03"), date(2026, 12, 3))
        self.assertEqual(vc.ler_mes("11/2026"), (date(2026, 11, 1), date(2026, 11, 30)))
        self.assertEqual(vc.ler_mes("2028-02")[1], date(2028, 2, 29))
        with self.assertRaises(vc.ErroVendas):
            vc.ler_data("3 de dezembro")
        with self.assertRaises(vc.ErroVendas):
            vc.ler_numero("mil reais")


# =========================================================================== #
class TesteListaDiaria(ComPastaTemporaria):
    def test_limite_exato_de_dias_59_60_61(self):
        r = self.lista([(1, 59, "Cliente 059", dias_atras(59), 100.0, 9),
                        (2, 60, "Cliente 060", dias_atras(60), 100.0, 9),
                        (3, 61, "Cliente 061", dias_atras(61), 100.0, 9)])
        self.assertEqual(sorted(self.nomes(r)), ["Cliente 060", "Cliente 061"])
        por_nome = {i["cliente"]: i for i in r["lista"]}
        self.assertEqual(por_nome["Cliente 060"]["dias_sem_pedido"], 60)
        self.assertTrue(por_nome["Cliente 061"]["frase"].startswith("sem pedido há 61 dias"))

    def test_janela_de_historico(self):
        r = self.lista([(1, 1, "Cliente 364", dias_atras(364), 100.0, 9),
                        (2, 2, "Cliente 365", dias_atras(365), 100.0, 9)])
        self.assertEqual(self.nomes(r), ["Cliente 364"])

    def test_pedido_cancelado_nao_conta(self):
        r = self.lista([
            (1, 1, "Cliente 001", dias_atras(100), 500.0, 9),
            (2, 1, "Cliente 001", dias_atras(5), 900.0, 12),     # cancelado recente não "desparalisa"
            (3, 2, "Cliente 002", dias_atras(100), 700.0, 12),   # só cancelado: não é cliente
        ])
        self.assertEqual(self.nomes(r), ["Cliente 001"])
        item = r["lista"][0]
        self.assertEqual(item["dias_sem_pedido"], 100)
        self.assertEqual(item["valor_na_janela"], 500.0)
        self.assertEqual(item["pedidos_na_janela"], 1)

    def test_ordem_por_valor_comprado_na_janela(self):
        r = self.lista([
            (1, 1, "Cliente 001", dias_atras(70), 300.0, 9),
            (2, 2, "Cliente 002", dias_atras(200), 500.0, 9), (3, 2, "Cliente 002", dias_atras(90), 400.0, 9),
            (4, 3, "Cliente 003", dias_atras(80), 600.0, 9),
            (5, 3, "Cliente 003", dias_atras(400), 5000.0, 9),   # fora da janela: não soma
        ])
        self.assertEqual(self.nomes(r), ["Cliente 002", "Cliente 003", "Cliente 001"])
        self.assertEqual([i["valor_na_janela"] for i in r["lista"]], [900.0, 600.0, 300.0])
        self.assertEqual([i["ordem"] for i in r["lista"]], [1, 2, 3])

    def test_intervalo_minimo_de_contato(self):
        pedidos = [(1, 1, "Cliente 014", dias_atras(100), 100.0, 9),
                   (2, 2, "Cliente 015", dias_atras(100), 100.0, 9)]
        contatos = [
            {"data_contato": dias_atras(14), "contato_id": 1, "cliente": "Cliente 014", "motivo": "cliente parado"},
            {"data_contato": dias_atras(15), "contato_id": 2, "cliente": "Cliente 015", "motivo": "cliente parado"},
        ]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual(self.nomes(r), ["Cliente 015"])
        self.assertEqual(r["resumo"]["nao_entraram"]["intervalo_minimo"], 1)

    def test_retorno_combinado_tem_prioridade_e_ignora_intervalo(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 9000.0, 9),
                   (2, 2, "Cliente 002", dias_atras(100), 100.0, 9),
                   (3, 3, "Cliente 003", dias_atras(100), 100.0, 9),
                   (4, 4, "Cliente 004", dias_atras(100), 100.0, 9)]
        contatos = [
            # retorno para hoje, contato há 3 dias (dentro do intervalo mínimo): entra assim mesmo
            {"data_contato": dias_atras(3), "contato_id": 2, "cliente": "Cliente 002", "motivo": "cliente parado",
             "respondeu": "sim", "proximo_passo": "Ligar na quinta", "data_proximo_contato": HOJE},
            # retorno vencido há 2 dias: vem antes do de hoje
            {"data_contato": dias_atras(20), "contato_id": 3, "cliente": "Cliente 003", "motivo": "cliente parado",
             "data_proximo_contato": dias_atras(2)},
            # retorno para amanhã: não entra hoje, nem como parado
            {"data_contato": dias_atras(40), "contato_id": 4, "cliente": "Cliente 004", "motivo": "cliente parado",
             "data_proximo_contato": HOJE + timedelta(days=1)},
        ]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual(self.nomes(r), ["Cliente 003", "Cliente 002", "Cliente 001"])
        self.assertEqual([i["prioridade"] for i in r["lista"]], [1, 1, 2])
        self.assertEqual([i["motivo"] for i in r["lista"]], ["retorno combinado", "retorno combinado", "cliente parado"])
        self.assertIn("vencido há 2 dias", r["lista"][0]["frase"])
        self.assertIn("retorno combinado para hoje", r["lista"][1]["frase"])
        self.assertIn('combinado: "Ligar na quinta"', r["lista"][1]["frase"])
        self.assertEqual(r["resumo"]["nao_entraram"]["retorno_em_data_futura"], 1)

    def test_retorno_ja_atendido_por_contato_mais_novo_sai_da_prioridade_1(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9)]
        contatos = [
            {"data_contato": dias_atras(30), "contato_id": 1, "cliente": "Cliente 001", "motivo": "cliente parado",
             "data_proximo_contato": dias_atras(20)},
            {"data_contato": dias_atras(20), "contato_id": 1, "cliente": "Cliente 001", "motivo": "retorno combinado"},
        ]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual([i["motivo"] for i in r["lista"]], ["cliente parado"])

    def test_nao_contatar(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9),
                   (2, 2, "Cliente 002", dias_atras(100), 100.0, 9),
                   (3, 3, "Cliente 003", dias_atras(100), 100.0, 9)]
        clientes = [{"contato_id": 1, "cliente": "Cliente 001", "nao_contatar": "sim"},
                    {"contato_id": 2, "cliente": "Cliente 002", "nao_contatar": "não", "telefone": "(00) 90000-0002",
                     "cidade": "Cidade A"},
                    {"contato_id": 3, "cliente": "Cliente 003", "nao_contatar": "sim"}]
        # nem retorno combinado fura o nao_contatar
        contatos = [{"data_contato": dias_atras(20), "contato_id": 3, "cliente": "Cliente 003",
                     "motivo": "cliente parado", "data_proximo_contato": HOJE}]
        r = self.lista(pedidos, contatos=contatos, clientes=clientes)
        self.assertEqual(self.nomes(r), ["Cliente 002"])
        self.assertEqual(r["resumo"]["nao_entraram"]["nao_contatar"], 2)
        self.assertEqual(r["lista"][0]["telefone"], "(00) 90000-0002")
        self.assertEqual(r["lista"][0]["cidade"], "Cidade A")

    def test_etapa_encerrado_fica_fora(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9)]
        contatos = [{"data_contato": dias_atras(50), "contato_id": 1, "cliente": "Cliente 001",
                     "motivo": "cliente parado", "etapa": "Encerrado"}]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual(r["lista"], [])
        self.assertEqual(r["resumo"]["nao_entraram"]["etapa_encerrada"], 1)

    def test_corte_em_max_contatos_dia(self):
        pedidos = [(i, i, f"Cliente {i:03d}", dias_atras(100), 1000.0 - i, 9) for i in range(1, 21)]
        r = self.lista(pedidos)
        self.assertEqual(len(r["lista"]), 15)
        self.assertEqual(r["resumo"]["ficaram_de_fora_pelo_limite"], 5)
        self.assertEqual(self.nomes(r)[0], "Cliente 001")
        self.assertEqual(self.nomes(r)[-1], "Cliente 015")
        r = self.lista(pedidos, config={"max_contatos_dia": 3})
        self.assertEqual(len(r["lista"]), 3)
        self.assertEqual(r["resumo"]["ficaram_de_fora_pelo_limite"], 17)
        self.assertEqual(r["resumo"]["ficaram_de_fora_pelo_limite_por_motivo"]["cliente parado"], 17)
        self.assertIn("Ficaram de fora pelo limite de 3 por dia: 17", lista_diaria.texto_resumo(r))

    def test_filtro_por_tipo_de_pessoa(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F"),
                   (2, 2, "Cliente 002", dias_atras(100), 200.0, 9, "J")]
        sem_recorte = {"recorte_min_pedidos": 1}
        self.assertEqual(self.nomes(self.lista(pedidos, tipo_pessoa="J", config=sem_recorte)), ["Cliente 002"])
        self.assertEqual(self.nomes(self.lista(pedidos, tipo_pessoa="F", config=sem_recorte)), ["Cliente 001"])
        self.assertEqual(len(self.lista(pedidos, config=sem_recorte)["lista"]), 2)

    def test_propostas_em_aberto_entram_entre_retorno_e_parado(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 9000.0, 9),
                   (2, 2, "Cliente 002", dias_atras(100), 100.0, 9),
                   (3, 3, "Cliente 003", dias_atras(20), 100.0, 9),     # ativo, pediu antes da proposta
                   (4, 4, "Cliente 004", dias_atras(100), 100.0, 9),
                   (5, 5, "Cliente 005", dias_atras(2), 100.0, 9)]      # já pediu depois da proposta
        contatos = [{"data_contato": dias_atras(20), "contato_id": 2, "cliente": "Cliente 002",
                     "motivo": "cliente parado", "data_proximo_contato": HOJE}]
        arq = self.pagina(pedidos)
        peds, _ = vc.ler_pedidos([arq], VALIDAS, CANCELADAS)
        prop_arq = self.pagina([(91, 3, "Cliente 003", dias_atras(8), 1500.0, 1),    # 8 dias > 7: entra
                                (92, 4, "Cliente 004", dias_atras(7), 800.0, 1),     # 7 dias: ainda não
                                (93, 5, "Cliente 005", dias_atras(10), 700.0, 1)],   # virou pedido
                               nome="propostas.json")
        props, _ = vc.ler_pedidos([prop_arq])
        base = vc.ler_base(self.base(contatos))
        r = lista_diaria.montar_lista(peds, base, HOJE, propostas=props)
        self.assertEqual(self.nomes(r), ["Cliente 002", "Cliente 003", "Cliente 001", "Cliente 004"])
        self.assertEqual([i["prioridade"] for i in r["lista"]], [1, 1.5, 2, 2])
        self.assertTrue(r["lista"][1]["frase"].startswith("proposta de R$ 1.500,00 em aberto há 8 dias"))

    def test_saida_nao_tem_cpf_nem_cnpj(self):
        r = self.lista([(1, 1, "Cliente 001", dias_atras(100), 100.0, 9)])
        texto = json.dumps(r, ensure_ascii=False) + lista_diaria.texto_resumo(r)
        self.assertNotIn("11.222.333", texto)
        self.assertNotIn("numeroDocumento", texto)

    def test_linha_ruim_na_base_vira_aviso(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9)]
        contatos = [{"data_contato": "semana passada", "contato_id": 1, "cliente": "Cliente 001",
                     "motivo": "cliente parado"}]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual(self.nomes(r), ["Cliente 001"])
        self.assertTrue(any("linha 2" in a and "Data inválida" in a for a in r["avisos"]))

    def test_config_invalida_da_erro_claro(self):
        caminho = self.base(config={"dias_parado": "sessenta"})
        with self.assertRaises(vc.ErroVendas) as e:
            vc.ler_base(caminho)
        self.assertIn("dias_parado", str(e.exception))
        self.assertIn("número inteiro", str(e.exception))

    def test_config_muda_a_regra(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(45), 100.0, 9)]
        self.assertEqual(self.lista(pedidos)["lista"], [])
        self.assertEqual(len(self.lista(pedidos, config={"dias_parado": 45})["lista"]), 1)


    # ---- recorte de cliente parado (recorte_min_pedidos e recorte_incluir_pj) ----
    def test_recorte_um_pedido_pessoa_fisica_fica_fora(self):
        r = self.lista([(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F")])
        self.assertEqual(r["lista"], [])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 1)
        self.assertIn("Ficaram de fora pelo recorte de clientes parados: 1", lista_diaria.texto_resumo(r))

    def test_recorte_um_pedido_pessoa_juridica_entra(self):
        r = self.lista([(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "J")])
        self.assertEqual(self.nomes(r), ["Cliente 001"])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 0)
        # com recorte_incluir_pj = não, a pessoa jurídica de um pedido só também fica fora
        r = self.lista([(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "J")], config={"recorte_incluir_pj": "não"})
        self.assertEqual(r["lista"], [])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 1)

    def test_recorte_dois_pedidos_pessoa_fisica_entra(self):
        r = self.lista([(1, 1, "Cliente 001", dias_atras(200), 100.0, 9, "F"),
                        (2, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F")])
        self.assertEqual(self.nomes(r), ["Cliente 001"])
        # dois pedidos, mas um fora da janela e outro cancelado: só um válido na janela, fica fora
        r = self.lista([(1, 1, "Cliente 001", dias_atras(400), 100.0, 9, "F"),
                        (2, 1, "Cliente 001", dias_atras(150), 100.0, 12, "F"),
                        (3, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F")])
        self.assertEqual(r["lista"], [])

    def test_recorte_desligado_com_minimo_1_volta_ao_comportamento_antigo(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F"),
                   (2, 2, "Cliente 002", dias_atras(100), 200.0, 9, "J"),
                   (3, 3, "Cliente 003", dias_atras(100), 300.0, 9, "E")]
        r = self.lista(pedidos, config={"recorte_min_pedidos": 1})
        self.assertEqual(self.nomes(r), ["Cliente 003", "Cliente 002", "Cliente 001"])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 0)
        self.assertNotIn("recorte de clientes parados", lista_diaria.texto_resumo(r))
        # com o recorte padrão: só a pessoa jurídica entra, e o resumo conta os dois que ficaram fora
        r = self.lista(pedidos)
        self.assertEqual(self.nomes(r), ["Cliente 002"])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 2)

    def test_recorte_sem_tipo_de_pessoa_vale_so_a_regra_de_pedidos(self):
        csv_1 = os.path.join(self.tmp, "p.csv")
        with open(csv_1, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Número", "Data", "Cliente", "Valor total"])
            w.writerow([1, dias_atras(100).strftime("%d/%m/%Y"), "Loja Um Pedido", "100,00"])
            w.writerow([2, dias_atras(200).strftime("%d/%m/%Y"), "Loja Dois Pedidos", "100,00"])
            w.writerow([3, dias_atras(100).strftime("%d/%m/%Y"), "Loja Dois Pedidos", "100,00"])
        peds, _ = vc.ler_pedidos([csv_1])
        r = lista_diaria.montar_lista(peds, vc.ler_base(self.base()), HOJE)
        self.assertEqual(self.nomes(r), ["Loja Dois Pedidos"])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 1)

    def test_recorte_nao_tira_retorno_combinado(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(100), 100.0, 9, "F")]
        contatos = [{"data_contato": dias_atras(20), "contato_id": 1, "cliente": "Cliente 001", "motivo": "cliente parado",
                     "respondeu": "sim", "data_proximo_contato": HOJE}]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual([i["motivo"] for i in r["lista"]], ["retorno combinado"])
        self.assertEqual(r["resumo"]["nao_entraram"]["recorte"], 0)

    def test_nome_vem_do_contato_do_pedido_e_documento_nunca_sai(self):
        arq = self.pagina([(1, 77, "Empório Fictício Ltda", dias_atras(100), 100.0, 9, "J")])
        peds, _ = vc.ler_pedidos([arq], VALIDAS, CANCELADAS)
        r = lista_diaria.montar_lista(peds, vc.ler_base(self.base()), HOJE)
        self.assertEqual(r["lista"][0]["cliente"], "Empório Fictício Ltda")
        texto = json.dumps(r, ensure_ascii=False) + lista_diaria.texto_resumo(r)
        self.assertNotIn("11.222.333", texto)
        self.assertNotIn("numeroDocumento", texto)

    def test_limite_de_tentativas_sem_resposta_vira_aviso_na_frase(self):
        pedidos = [(1, 1, "Cliente 001", dias_atras(200), 100.0, 9)]
        contatos = [{"data_contato": dias_atras(n), "contato_id": 1, "cliente": "Cliente 001",
                     "motivo": "cliente parado", "respondeu": "não"} for n in (90, 60, 30)]
        r = self.lista(pedidos, contatos=contatos)
        self.assertEqual(r["lista"][0]["contatos_seguidos_sem_resposta"], 3)
        self.assertTrue(r["lista"][0]["atingiu_limite_sem_resposta"])
        self.assertIn("3 contatos seguidos sem resposta", r["lista"][0]["frase"])
        r = self.lista(pedidos, contatos=contatos, config={"tentativas_sem_resposta": 4})
        self.assertFalse(r["lista"][0]["atingiu_limite_sem_resposta"])


# =========================================================================== #
class TestePlacar(ComPastaTemporaria):
    def test_conferencia_a_mao(self):
        """Oito pedidos escritos aqui; os valores esperados foram calculados à mão.

        Mês de referência: 11/2026 (01/11 a 30/11). 12 meses: 01/12/2025 a 30/11/2026.
        Cliente A: 10/01, 10/06, 05/11   Cliente B: 01/07, 20/11   Cliente C: 15/09
        Cliente D: 01/03                 Cliente E: 12/11 cancelado
        """
        pedidos = [
            (1, 1, "Cliente A", "2026-01-10", 100.0, 9),
            (2, 1, "Cliente A", "2026-06-10", 200.0, 9),
            (3, 1, "Cliente A", "2026-11-05", 300.0, 9),
            (4, 2, "Cliente B", "2026-07-01", 150.0, 9),
            (5, 2, "Cliente B", "2026-11-20", 250.0, 9),
            (6, 3, "Cliente C", "2026-09-15", 400.0, 9),
            (7, 4, "Cliente D", "2026-03-01", 500.0, 9),
            (8, 5, "Cliente E", "2026-11-12", 999.0, 12),
        ]
        contatos = [
            {"data_contato": date(2026, 11, 2), "contato_id": 4, "cliente": "Cliente D", "motivo": "cliente parado", "respondeu": "não"},
            {"data_contato": date(2026, 11, 3), "contato_id": 3, "cliente": "Cliente C", "motivo": "cliente parado", "respondeu": "não"},
            {"data_contato": date(2026, 11, 10), "contato_id": 2, "cliente": "Cliente B", "motivo": "cliente parado", "respondeu": "sim"},
            {"data_contato": date(2026, 11, 15), "cliente": "Contato novo 01", "motivo": "novo contato", "respondeu": "sim"},
            {"data_contato": date(2026, 10, 30), "contato_id": 1, "cliente": "Cliente A", "motivo": "cliente parado", "respondeu": "sim"},  # outubro
        ]
        r = self.placar(pedidos, "2026-11", contatos)
        v = {k: i["valor"] for k, i in r["indicadores"].items()}
        # Ativos (pedido nos últimos 60 dias, de 02/10 a 30/11): A (05/11) e B (20/11).
        # C (15/09) está a 76 dias e D a 274 dias: não são ativos. E é cancelado.
        self.assertEqual(v["clientes_ativos"], 2)
        # Compraram em novembro: A e B.
        self.assertEqual(v["clientes_que_compraram_no_mes"], 2)
        # Pedidos em 12 meses dos ativos: A 3 + B 2 = 5; 5 / 2 = 2,5.
        self.assertEqual(v["frequencia_media_pedidos_12m"], 2.5)
        # Intervalos: A 151 e 148 dias; B 142 dias. Mediana de (142, 148, 151) = 148.
        self.assertEqual(v["intervalo_mediano_entre_pedidos_dias"], 148.0)
        # Reativados: B (parado há 132 dias no contato de 10/11, pediu 10 dias depois) e
        # A (contato em 30/10, parado há 142 dias, pediu em 05/11, 6 dias depois: conta em novembro,
        # que é o mês do pedido). C não estava parado (49 dias). D estava parado (246 dias) mas não pediu.
        self.assertEqual(v["clientes_reativados_no_mes"], 2)
        self.assertEqual([d["cliente"] for d in r["detalhes"]["clientes_reativados"]], ["Cliente A", "Cliente B"])
        # Contatos de novembro: 4. Responderam: B e o contato novo. 2 / 4 = 50%.
        self.assertEqual(v["contatos_feitos_no_mes"], 4)
        self.assertEqual(v["taxa_de_resposta"], 50.0)
        # Consumidor: 1 contato novo, respondeu: 100%.
        self.assertEqual(v["contatos_novos_no_mes"], 1)
        self.assertEqual(v["taxa_de_resposta_contatos_novos"], 100.0)
        # Recompra: com pedido em 12 meses A, B, C, D = 4; com 2 ou mais: A, B = 2. 2 / 4 = 50%.
        self.assertEqual(v["recompra"], 50.0)
        # Tempo de resposta: a base não tem horário.
        self.assertIsNone(v["tempo_de_resposta_minutos"])
        self.assertEqual(r["indicadores"]["tempo_de_resposta_minutos"]["situacao"], "não medido")
        # Nenhum número sem definição.
        for chave, ind in r["indicadores"].items():
            self.assertTrue(len(ind["definicao"]) > 20, chave)
        resumo = placar.texto_resumo(r)
        self.assertEqual(resumo.count("Como se conta:"), len(r["indicadores"]))
        self.assertIn("Tempo de resposta: não medido", resumo)

    def _reativacao(self, dias_ate_pedido, dias_parado_no_contato=100):
        contato = date(2026, 10, 20)
        pedidos = [(1, 1, "Cliente 001", contato - timedelta(days=dias_parado_no_contato), 100.0, 9),
                   (2, 1, "Cliente 001", contato + timedelta(days=dias_ate_pedido), 100.0, 9)]
        contatos = [{"data_contato": contato, "contato_id": 1, "cliente": "Cliente 001",
                     "motivo": "cliente parado", "respondeu": "sim"}]
        return self.placar(pedidos, "2026-11", contatos)["indicadores"]["clientes_reativados_no_mes"]["valor"]

    def test_reativacao_dentro_e_fora_dos_30_dias(self):
        self.assertEqual(self._reativacao(30), 1)   # 19/11: exatamente 30 dias depois
        self.assertEqual(self._reativacao(31), 0)   # 20/11: 31 dias depois
        self.assertEqual(self._reativacao(13), 1)   # 02/11

    def test_reativacao_exige_estar_parado_no_contato(self):
        self.assertEqual(self._reativacao(15, dias_parado_no_contato=60), 1)
        self.assertEqual(self._reativacao(15, dias_parado_no_contato=59), 0)

    def test_reativacao_conta_no_mes_do_pedido_e_uma_vez_por_cliente(self):
        contato = date(2026, 10, 20)
        pedidos = [(1, 1, "Cliente 001", "2026-06-01", 100.0, 9),
                   (2, 1, "Cliente 001", "2026-10-25", 100.0, 9),    # reativou em outubro
                   (3, 1, "Cliente 001", "2026-11-10", 100.0, 9)]    # 21 dias depois do contato, mas não é o primeiro
        contatos = [{"data_contato": contato, "contato_id": 1, "cliente": "Cliente 001", "motivo": "cliente parado"}]
        nov = self.placar(pedidos, "2026-11", contatos)["indicadores"]["clientes_reativados_no_mes"]["valor"]
        out = self.placar(pedidos, "2026-10", contatos)["indicadores"]["clientes_reativados_no_mes"]["valor"]
        self.assertEqual((out, nov), (1, 0))

    def test_reativacao_pedido_cancelado_nao_conta(self):
        contato = date(2026, 11, 5)
        pedidos = [(1, 1, "Cliente 001", "2026-06-01", 100.0, 9),
                   (2, 1, "Cliente 001", "2026-11-10", 100.0, 12)]
        contatos = [{"data_contato": contato, "contato_id": 1, "cliente": "Cliente 001", "motivo": "cliente parado"}]
        r = self.placar(pedidos, "2026-11", contatos)
        self.assertEqual(r["indicadores"]["clientes_reativados_no_mes"]["valor"], 0)
        self.assertEqual(r["indicadores"]["clientes_que_compraram_no_mes"]["valor"], 0)

    def test_mes_sem_pedidos(self):
        pedidos = [(1, 1, "Cliente 001", "2026-03-10", 100.0, 9)]
        r = self.placar(pedidos, "2026-11")
        ind = r["indicadores"]
        self.assertEqual(ind["clientes_ativos"]["valor"], 0)
        self.assertEqual(ind["clientes_que_compraram_no_mes"]["valor"], 0)
        self.assertIsNone(ind["frequencia_media_pedidos_12m"]["valor"])
        self.assertIsNone(ind["intervalo_mediano_entre_pedidos_dias"]["valor"])
        self.assertEqual(ind["clientes_reativados_no_mes"]["valor"], 0)
        self.assertEqual(ind["contatos_feitos_no_mes"]["valor"], 0)
        self.assertIsNone(ind["taxa_de_resposta"]["valor"])
        self.assertEqual(ind["taxa_de_resposta"]["situacao"], "não medido")
        self.assertEqual(ind["recompra"]["valor"], 0.0)
        self.assertTrue(any("Não há pedido válido" in a for a in r["avisos"]))
        placar.texto_resumo(r)  # não pode quebrar

    def test_sem_nenhum_pedido(self):
        r = self.placar([], "2026-11")
        self.assertEqual(r["indicadores"]["clientes_ativos"]["valor"], 0)
        self.assertIsNone(r["indicadores"]["recompra"]["valor"])

    def test_limite_de_cliente_ativo(self):
        fim = date(2026, 11, 30)
        pedidos = [(1, 59, "Cliente 059", fim - timedelta(days=59), 10.0, 9),
                   (2, 60, "Cliente 060", fim - timedelta(days=60), 10.0, 9),
                   (3, 99, "Cliente 099", date(2026, 12, 1), 10.0, 9)]   # depois do mês: não conta
        r = self.placar(pedidos, "2026-11")
        self.assertEqual(r["indicadores"]["clientes_ativos"]["valor"], 1)
        # a régua antiga de 90 dias continua possível, se a empresa mudar a Config
        r90 = self.placar(pedidos, "2026-11", config={"dias_cliente_ativo": 90})
        self.assertEqual(r90["indicadores"]["clientes_ativos"]["valor"], 2)

    def test_so_com_a_base_numeros_de_pedido_ficam_nao_medidos(self):
        contatos = [{"data_contato": date(2026, 11, 3), "cliente": "Contato novo 01", "motivo": "novo contato", "respondeu": "sim"},
                    {"data_contato": date(2026, 11, 4), "cliente": "Contato novo 02", "motivo": "novo contato", "respondeu": "não"},
                    {"data_contato": date(2026, 11, 4), "cliente": "Contato novo 03", "motivo": "novo contato"}]
        r = self.placar(None, "2026-11", contatos, roteiro="consumidor")
        ind = r["indicadores"]
        self.assertEqual(ind["contatos_novos_no_mes"]["valor"], 3)
        self.assertEqual(ind["taxa_de_resposta_contatos_novos"]["valor"], 33.3)
        self.assertIsNone(ind["recompra"]["valor"])
        self.assertIsNone(ind["clientes_reativados_no_mes"]["valor"])
        self.assertNotIn("clientes_ativos", ind)

    def test_tempo_de_resposta_so_com_horario_na_base(self):
        caminho = self.base([{"data_contato": date(2026, 11, 3), "cliente": "Contato novo 01", "motivo": "novo contato", "respondeu": "sim"},
                             {"data_contato": date(2026, 11, 4), "cliente": "Contato novo 02", "motivo": "novo contato", "respondeu": "sim"},
                             {"data_contato": date(2026, 11, 5), "cliente": "Contato novo 03", "motivo": "novo contato"}])
        wb = openpyxl.load_workbook(caminho)
        ws = wb[vc.ABA_CONTATOS]
        ws.cell(row=1, column=13, value="recebido_em")
        ws.cell(row=1, column=14, value="respondido_em")
        ws.cell(row=2, column=13, value="03/11/2026 09:00")
        ws.cell(row=2, column=14, value="03/11/2026 09:20")
        ws.cell(row=3, column=13, value="04/11/2026 10:00")
        ws.cell(row=3, column=14, value="04/11/2026 11:00")
        wb.save(caminho)
        ini, fim = vc.ler_mes("2026-11")
        r = placar.calcular_placar(None, vc.ler_base(caminho), ini, fim, "consumidor")
        ind = r["indicadores"]["tempo_de_resposta_minutos"]
        self.assertEqual(ind["valor"], 40.0)   # mediana de 20 e 60 minutos
        self.assertEqual(ind["contatos_considerados"], 2)

    def test_comparacao_com_medicao_de_partida(self):
        pedidos = [(1, 1, "Cliente 001", "2026-11-10", 100.0, 9), (2, 2, "Cliente 002", "2026-11-11", 100.0, 9)]
        r = self.placar(pedidos, "2026-11")
        partida = os.path.join(self.tmp, "partida.json")
        with open(partida, "w", encoding="utf-8") as f:
            json.dump({"data_da_medicao": "2026-09-30", "clientes_ativos": 5,
                       "clientes_que_compraram_no_mes": {"valor": 1}, "recompra": 12.5}, f)
        placar.aplicar_comparacao(r, placar._ler_medicao(partida, "medição de partida"), "partida")
        ind = r["indicadores"]
        self.assertEqual(ind["clientes_ativos"]["partida"], {"antes": 5, "depois": 2, "diferenca": -3})
        self.assertEqual(ind["clientes_que_compraram_no_mes"]["partida"]["diferenca"], 1)
        self.assertEqual(ind["recompra"]["partida"]["diferenca"], -12.5)
        self.assertIsNone(ind["contatos_feitos_no_mes"]["partida"]["diferenca"])
        self.assertIn("antes 5 clientes, depois 2 clientes, diferença -3", placar.texto_resumo(r))
        # a saída do próprio placar serve como medição de partida
        saida = os.path.join(self.tmp, "placar.json")
        vc.gravar_json(saida, r)
        self.assertEqual(placar._ler_medicao(saida, "x")["valores"]["clientes_ativos"], 2)


# =========================================================================== #
class TesteBaseERegistro(ComPastaTemporaria):
    def test_planilha_modelo(self):
        caminho = self.base()
        wb = openpyxl.load_workbook(caminho)
        self.assertEqual(wb.sheetnames, ["Contatos", "Clientes", "Config", "Leia-me"])
        ws = wb["Contatos"]
        self.assertEqual([c.value for c in ws[1]], vc.COLUNAS_CONTATOS)
        self.assertEqual(ws.freeze_panes, "A2")
        regras = {str(dv.sqref): dv for dv in ws.data_validations.dataValidation}
        self.assertEqual(regras["I2:I5000"].formula1, "=Config!$E$2:$E$40")       # etapa vem da Config
        self.assertEqual(regras["D2:D5000"].formula1,
                         '"cliente parado,proposta em aberto,retorno combinado,novo contato"')
        self.assertEqual(regras["G2:G5000"].formula1, '"sim,não"')
        self.assertEqual([c.value for c in wb["Clientes"][1]], vc.COLUNAS_CLIENTES)
        self.assertFalse(caminho.endswith(".xlsm"))
        cfg = vc.ler_config(caminho)
        self.assertEqual((cfg["dias_parado"], cfg["intervalo_minimo_contato_dias"], cfg["max_contatos_dia"],
                          cfg["janela_historico_dias"], cfg["dias_cliente_ativo"]), (60, 15, 15, 365, 60))
        self.assertEqual(cfg["dias_cliente_ativo"], cfg["dias_parado"])   # uma definição só de ativo e parado
        self.assertEqual((cfg["tentativas_sem_resposta"], cfg["recorte_min_pedidos"], cfg["recorte_incluir_pj"]), (3, 2, True))
        self.assertIn("Reunião", cfg["canais"])
        self.assertEqual(cfg["situacoes_validas"], ["6", "9", "15"])
        self.assertEqual(cfg["situacoes_canceladas"], ["12"])
        self.assertIn("Em retomada", cfg["etapas"])

    def test_criar_base_nao_sobrescreve_sem_forcar(self):
        caminho = self.base()
        with self.assertRaises(vc.ErroVendas):
            criar_base.criar_base(caminho)
        criar_base.criar_base(caminho, forcar=True)

    def test_registrar_contato_preserva_formatacao_e_validacoes(self):
        caminho = self.base([{"data_contato": date(2026, 11, 1), "contato_id": 7, "cliente": "Cliente 007",
                              "motivo": "cliente parado"}],
                            clientes=[{"contato_id": 8, "cliente": "Cliente 008", "nao_contatar": "não"}])
        antes = openpyxl.load_workbook(caminho)
        n_regras = len(antes["Contatos"].data_validations.dataValidation)
        r = registrar_contato.registrar(
            caminho, data_contato="02/12/2026", contato_id="8", motivo="Cliente Parado", canal="whatsapp",
            mensagem="L1", respondeu="SIM", resposta="Volta em janeiro", etapa="em retomada",
            proximo_passo="Chamar de novo", data_proximo_contato="2027-01-12", responsavel="Responsável Teste")
        self.assertEqual(r["linha"], 3)
        self.assertEqual(r["registro"]["cliente"], "Cliente 008")      # nome veio da aba Clientes
        r2 = registrar_contato.registrar(caminho, data_contato="2026-12-03", cliente="Contato novo 01",
                                         motivo="novo contato")
        self.assertEqual(r2["linha"], 4)
        wb = openpyxl.load_workbook(caminho)
        ws = wb["Contatos"]
        self.assertEqual(len(ws.data_validations.dataValidation), n_regras)
        self.assertEqual({str(dv.sqref) for dv in ws.data_validations.dataValidation},
                         {str(dv.sqref) for dv in antes["Contatos"].data_validations.dataValidation})
        self.assertEqual(ws.freeze_panes, "A2")
        self.assertEqual(ws.column_dimensions["C"].width, antes["Contatos"].column_dimensions["C"].width)
        self.assertTrue(ws["A1"].font.bold)
        self.assertEqual(ws["A2"].value.date(), date(2026, 11, 1))      # linha antiga intacta
        self.assertEqual(ws["A3"].value.date(), date(2026, 12, 2))
        self.assertEqual(ws["A3"].number_format, "DD/MM/YYYY")
        self.assertEqual([ws.cell(row=3, column=c).value for c in range(2, 11)],
                         [8, "Cliente 008", "cliente parado", "WhatsApp", "L1", "sim", "Volta em janeiro",
                          "Em retomada", "Chamar de novo"])
        self.assertEqual(ws["K3"].value.date(), date(2027, 1, 12))
        self.assertEqual(wb.sheetnames, ["Contatos", "Clientes", "Config", "Leia-me"])
        self.assertEqual(wb["Config"]["B2"].value, 60)
        # e a base continua legível pelos outros scripts
        base = vc.ler_base(caminho)
        self.assertEqual(len(base["contatos"]), 3)
        self.assertEqual(base["contatos"][1]["data_proximo_contato"], date(2027, 1, 12))
        self.assertTrue(base["contatos"][1]["respondeu"])

    def test_registrar_contato_valida_valores(self):
        caminho = self.base()
        casos = [
            (dict(cliente="Cliente 001", motivo="visita"), "motivo"),
            (dict(cliente="Cliente 001", motivo="cliente parado", etapa="Quase lá"), "etapa"),
            (dict(cliente="Cliente 001", motivo="cliente parado", canal="Pombo"), "canal"),
            (dict(cliente="Cliente 001", motivo="cliente parado", respondeu="talvez"), "respondeu"),
            (dict(cliente="Cliente 001", motivo="cliente parado", data_contato="32/01/2026"), "Data inválida"),
            (dict(motivo="cliente parado"), "Informe quem foi contatado"),
            (dict(cliente="Cliente 001", motivo="cliente parado", data_contato="2026-12-01",
                  data_proximo_contato="2026-11-01"), "anterior"),
            (dict(cliente="Cliente 001", motivo="cliente parado", respondeu="não", resposta="Disse oi"), "resposta"),
        ]
        for kw, trecho in casos:
            with self.assertRaises(vc.ErroVendas, msg=str(kw)) as e:
                registrar_contato.registrar(caminho, **kw)
            self.assertIn(trecho, str(e.exception))
        self.assertEqual(vc.ler_base(caminho)["contatos"], [])          # nada foi gravado

    def test_registrar_com_hoje_informado_nao_depende_do_relogio(self):
        caminho = self.base()
        amanha = date.today() + timedelta(days=1)
        # sem --hoje, uma data depois do relógio do computador é recusada
        with self.assertRaises(vc.ErroVendas):
            registrar_contato.registrar(caminho, data_contato=amanha, cliente="Cliente 001", motivo="cliente parado")
        # com o hoje informado (data de Brasília), o mesmo contato é aceito
        r = registrar_contato.registrar(caminho, data_contato=amanha, cliente="Cliente 001",
                                        motivo="cliente parado", hoje=amanha)
        self.assertTrue(r["gravado"])
        # sem data do contato, vale o hoje informado
        r = registrar_contato.registrar(caminho, cliente="Cliente 002", motivo="cliente parado",
                                        hoje="2026-12-03", simular=True)
        self.assertEqual(r["registro"]["data_contato"], "2026-12-03")
        # data depois do hoje informado continua recusada
        with self.assertRaises(vc.ErroVendas) as e:
            registrar_contato.registrar(caminho, data_contato="04/12/2026", cliente="Cliente 001",
                                        motivo="cliente parado", hoje="03/12/2026")
        self.assertIn("depois de hoje", str(e.exception))

    def test_canal_reuniao_e_aceito(self):
        r = registrar_contato.registrar(self.base(), cliente="Cliente 001", motivo="retorno combinado",
                                        canal="reunião", hoje="2026-12-03", simular=True)
        self.assertEqual(r["registro"]["canal"], "Reunião")

    def test_registrar_simular_nao_grava(self):
        caminho = self.base()
        r = registrar_contato.registrar(caminho, cliente="Cliente 001", motivo="cliente parado",
                                        data_contato="2026-12-01", simular=True)
        self.assertFalse(r["gravado"])
        self.assertEqual(vc.ler_base(caminho)["contatos"], [])

    def test_etapas_trocadas_na_config_valem_no_registro(self):
        caminho = self.base()
        wb = openpyxl.load_workbook(caminho)
        ws = wb["Config"]
        for r in range(2, 41):
            ws.cell(row=r, column=5).value = None
        ws["E2"], ws["E3"] = "Prospecto", "Cliente da casa"
        wb.save(caminho)
        registrar_contato.registrar(caminho, cliente="Cliente 001", motivo="cliente parado",
                                    data_contato="2026-12-01", etapa="cliente da casa")
        with self.assertRaises(vc.ErroVendas):
            registrar_contato.registrar(caminho, cliente="Cliente 001", motivo="cliente parado",
                                        data_contato="2026-12-01", etapa="Em retomada")
        self.assertEqual(vc.ler_base(caminho)["contatos"][0]["etapa"], "Cliente da casa")


# =========================================================================== #
class TesteDadosSinteticosPontaAPonta(unittest.TestCase):
    """Roda os scripts pela linha de comando com os dados sintéticos (semente fixa)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="vendas-sint-")
        cls.info = gerar_sinteticos.gerar(os.path.join(cls.tmp, "dados"))
        cls.dados = cls.info["pasta"]
        cls.base = os.path.join(cls.dados, "base-sintetica.xlsx")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def rodar(self, script, *args):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args],
                              capture_output=True, text=True, encoding="utf-8", cwd=self.tmp)

    def test_gerador_tem_semente_fixa(self):
        outra = gerar_sinteticos.gerar(os.path.join(self.tmp, "dados2"))
        for nome in ("pedidos.csv", "propostas.csv", os.path.join("pedidos_json", "pagina_03.json")):
            with open(os.path.join(self.dados, nome), "rb") as a, open(os.path.join(outra["pasta"], nome), "rb") as b:
                self.assertEqual(a.read(), b.read(), nome)
        self.assertEqual(self.info["clientes"], 120)
        self.assertGreater(self.info["cancelados"], 10)

    def test_ajuda_de_todos_os_scripts(self):
        for script in ("criar_base.py", "lista_diaria.py", "placar.py", "registrar_contato.py", "pedidos_bling.py"):
            p = self.rodar(script, "--help")
            self.assertEqual(p.returncode, 0, script + p.stderr)
            self.assertIn("Exemplo", p.stdout, script)

    def test_lista_diaria_json_e_csv_dao_a_mesma_lista(self):
        s1 = os.path.join(self.tmp, "lista-json.json")
        s2 = os.path.join(self.tmp, "lista-csv.json")
        p1 = self.rodar("lista_diaria.py", "--pedidos", os.path.join(self.dados, "pedidos_json"),
                        "--base", self.base, "--hoje", "2026-12-03", "--saida", s1)
        self.assertEqual(p1.returncode, 0, p1.stderr)
        p2 = self.rodar("lista_diaria.py", "--pedidos", os.path.join(self.dados, "pedidos.csv"),
                        "--base", self.base, "--hoje", "03/12/2026", "--saida", s2,
                        "--situacoes-validas", "Atendido,Em aberto,Em andamento", "--situacoes-canceladas", "Cancelado")
        self.assertEqual(p2.returncode, 0, p2.stderr)
        with open(s1, encoding="utf-8") as f:
            a = json.load(f)
        with open(s2, encoding="utf-8") as f:
            b = json.load(f)
        self.assertEqual(a["leitura_dos_pedidos"]["duplicados_removidos"], 4)
        self.assertEqual(a["leitura_dos_pedidos"]["pedidos"], self.info["pedidos"])
        self.assertEqual(a["leitura_dos_pedidos"]["cancelados"], self.info["cancelados"])
        self.assertEqual(len(a["lista"]), 15)

        def essencial(r):
            return [(i["ordem"], i["contato_id"], i["motivo"], i["dias_sem_pedido"], i["valor_na_janela"]) for i in r["lista"]]
        self.assertEqual(essencial(a), essencial(b))
        self.assertEqual(a["resumo"]["nao_entraram"], b["resumo"]["nao_entraram"])
        # regras conferidas nos dados sintéticos
        self.assertEqual([i["cliente"] for i in a["lista"][:2]], ["Cliente 093", "Cliente 094"])
        ids = {i["contato_id"] for i in a["lista"]}
        for proibido in (97, 98, 47, 95, 96, 90, 91, 92):   # não contatar, retorno futuro, encerrado, contato recente
            self.assertNotIn(str(9000000 + proibido), ids)
        for item in a["lista"]:
            if item["motivo"] == "cliente parado":
                self.assertGreaterEqual(item["dias_sem_pedido"], 60)
                self.assertLess(item["dias_sem_pedido"], 365)
        valores = [i["valor_na_janela"] for i in a["lista"] if i["motivo"] == "cliente parado"]
        self.assertEqual(valores, sorted(valores, reverse=True))
        with open(s1, encoding="utf-8") as f:
            bruto = f.read() + p1.stdout
        self.assertNotIn("/0001-00", bruto)
        self.assertNotIn("numeroDocumento", bruto)
        self.assertIn("LISTA DO DIA 03/12/2026", p1.stdout)

    def test_lista_diaria_com_propostas_e_filtro(self):
        s = os.path.join(self.tmp, "lista-prop.json")
        p = self.rodar("lista_diaria.py", "--pedidos", os.path.join(self.dados, "pedidos_json"), "--base", self.base,
                       "--hoje", "2026-12-03", "--saida", s, "--propostas", os.path.join(self.dados, "propostas.csv"),
                       "--situacoes-proposta-aberta", "Pendente", "--tipo-pessoa", "J", "--max-contatos", "8")
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(s, encoding="utf-8") as f:
            r = json.load(f)
        self.assertEqual(len(r["lista"]), 8)
        self.assertTrue(all(i["tipo_pessoa"] in ("J", "") for i in r["lista"]))
        prioridades = [i["prioridade"] for i in r["lista"]]
        self.assertEqual(prioridades, sorted(prioridades))
        self.assertIn(1.5, prioridades)

    def test_placar_ponta_a_ponta(self):
        s = os.path.join(self.tmp, "placar.json")
        p = self.rodar("placar.py", "--pedidos", os.path.join(self.dados, "pedidos_json"), "--base", self.base,
                       "--mes", "2026-11", "--partida", os.path.join(self.dados, "partida.json"), "--saida", s)
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(s, encoding="utf-8") as f:
            r = json.load(f)
        ind = r["indicadores"]
        self.assertEqual(ind["clientes_reativados_no_mes"]["valor"], 6)        # clientes 081 a 086
        self.assertEqual([d["cliente"] for d in r["detalhes"]["clientes_reativados"]],
                         [f"Cliente {i:03d}" for i in range(81, 87)])
        self.assertEqual(ind["contatos_feitos_no_mes"]["valor"], 17)
        self.assertEqual(ind["contatos_novos_no_mes"]["valor"], 5)
        self.assertEqual(ind["taxa_de_resposta_contatos_novos"]["valor"], 60.0)
        self.assertEqual(ind["clientes_ativos"]["partida"]["antes"], 70)
        self.assertEqual(ind["clientes_ativos"]["partida"]["diferenca"], ind["clientes_ativos"]["valor"] - 70)
        self.assertLessEqual(ind["clientes_que_compraram_no_mes"]["valor"], ind["clientes_ativos"]["valor"])
        for chave, i in ind.items():
            self.assertTrue(i["definicao"], chave)
        self.assertIn("PLACAR DE NOVEMBRO DE 2026", p.stdout)
        # o mesmo placar a partir do CSV
        s2 = os.path.join(self.tmp, "placar-csv.json")
        p2 = self.rodar("placar.py", "--pedidos", os.path.join(self.dados, "pedidos.csv"), "--base", self.base,
                        "--mes", "11/2026", "--saida", s2,
                        "--situacoes-validas", "Atendido,Em aberto,Em andamento", "--situacoes-canceladas", "Cancelado")
        self.assertEqual(p2.returncode, 0, p2.stderr)
        with open(s2, encoding="utf-8") as f:
            r2 = json.load(f)
        self.assertEqual({k: v["valor"] for k, v in ind.items()}, {k: v["valor"] for k, v in r2["indicadores"].items()})

    def test_registrar_contato_pela_linha_de_comando(self):
        copia = os.path.join(self.tmp, "base-copia.xlsx")
        shutil.copy(self.base, copia)
        n = len(vc.ler_base(copia)["contatos"])
        p = self.rodar("registrar_contato.py", "--base", copia, "--data", "02/12/2026", "--contato-id", "9000100",
                       "--motivo", "cliente parado", "--canal", "WhatsApp", "--mensagem", "L1", "--respondeu", "não",
                       "--etapa", "Em retomada", "--responsavel", "Responsável Teste")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Contato registrado na linha", p.stdout)
        base = vc.ler_base(copia)
        self.assertEqual(len(base["contatos"]), n + 1)
        self.assertEqual(base["contatos"][-1]["cliente"], "Cliente 100")
        # contatado ontem: sai da lista de hoje pelo intervalo mínimo
        s = os.path.join(self.tmp, "lista-depois.json")
        self.rodar("lista_diaria.py", "--pedidos", os.path.join(self.dados, "pedidos_json"), "--base", copia,
                   "--hoje", "2026-12-03", "--saida", s)
        with open(s, encoding="utf-8") as f:
            self.assertNotIn("9000100", {i["contato_id"] for i in json.load(f)["lista"]})

    def test_erros_pela_linha_de_comando(self):
        p = self.rodar("lista_diaria.py", "--pedidos", "nao-existe", "--base", self.base)
        self.assertEqual(p.returncode, 2)
        self.assertTrue(p.stderr.startswith("ERRO: "))
        self.assertNotIn("Traceback", p.stderr)
        p = self.rodar("lista_diaria.py", "--pedidos", os.path.join(self.dados, "pedidos_json"),
                       "--base", self.base, "--hoje", "ontem")
        self.assertEqual(p.returncode, 2)
        self.assertIn("Data inválida", p.stderr)
        p = self.rodar("placar.py", "--base", os.path.join(self.dados, "pedidos.csv"), "--mes", "2026-11")
        self.assertEqual(p.returncode, 2)
        self.assertIn("não é uma planilha .xlsx válida", p.stderr)
        p = self.rodar("placar.py", "--base", self.base, "--mes", "novembro")
        self.assertEqual(p.returncode, 2)
        self.assertIn("Mês inválido", p.stderr)
        p = self.rodar("registrar_contato.py", "--base", self.base, "--cliente", "Cliente 001", "--motivo", "passeio")
        self.assertEqual(p.returncode, 2)
        self.assertIn("Opções", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
