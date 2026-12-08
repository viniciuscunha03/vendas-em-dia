#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do modo protegido: leitura local, separação dos dados pessoais, códigos estáveis e travas dos scripts.

O Bling é imitado pelo servidor falso local (testes/servidor_bling_falso.py). Dados fictícios.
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

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import atualizar_pedidos as ap  # noqa: E402
import conectar_bling as cb  # noqa: E402
import criar_base  # noqa: E402
import privado  # noqa: E402
import servidor_bling_falso as sbf  # noqa: E402
import vendas_core as vc  # noqa: E402
from fontes import bling_api  # noqa: E402

HOJE = date(2026, 12, 3)


def pedidos_do_bling(n=130):
    saida = []
    for i in range(n):
        c = i % 23
        saida.append({"id": 81000 + i, "numero": i + 1, "data": (HOJE - timedelta(days=(i * 7) % 340)).isoformat(),
                      "total": 200 + i, "situacao": {"id": 12 if i % 17 == 0 else 9, "valor": 1},
                      "contato": {"id": 4000 + c, "nome": f"Pessoa Protegida {c:02d}", "tipoPessoa": "F" if c % 2 else "J",
                                  "numeroDocumento": "529.982.247-25"}})
    return saida


def contatos_do_bling():
    return {str(4000 + c): {"id": 4000 + c, "nome": f"Pessoa Protegida {c:02d}", "celular": f"(00) 98888-{c:04d}",
                            "email": f"pessoa{c}@exemplo.invalid", "numeroDocumento": "529.982.247-25",
                            "endereco": {"geral": {"municipio": "Cidade Protegida"}}} for c in range(23)}


class ProjetoProtegido(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="protegido-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.proj = os.path.join(self.tmp, "vendas-em-dia")
        for p in ("base", "dados/pedidos", "saidas", "conhecimento/clientes"):
            os.makedirs(os.path.join(self.proj, p))
        self.base = os.path.join(self.proj, "base", "base-de-acompanhamento.xlsx")
        criar_base.criar_base(self.base)
        self.pasta = os.path.join(self.proj, "dados", "pedidos")
        self.estado = os.path.join(self.proj, "dados", "estado.json")
        self.srv = sbf.ServidorFalso(os.path.join(self.tmp, "certs"), pedidos_do_bling(), contatos_do_bling())
        self.srv.__enter__()
        self.addCleanup(self.srv.__exit__)
        cb.gravar_credenciais(self.proj, self.srv.credenciais())

    def cliente(self):
        ctx = bling_api.contexto_ssl()
        ctx.load_verify_locations(self.srv.ca)
        cred = cb.ler_credenciais(self.proj)
        return bling_api.ClienteBling(cred, ao_renovar=lambda c: cb.gravar_credenciais(self.proj, c), contexto=ctx,
                                      intervalo=0, dormir=lambda s: None)

    def ler(self, hoje=HOJE, **kw):
        return ap.ler(self.base, self.pasta, self.estado, hoje, cliente=self.cliente(), projeto=self.proj, **kw)

    def texto_de(self, *partes):
        saida = []
        for raiz, _, nomes in os.walk(os.path.join(self.proj, *partes)):
            for n in nomes:
                with open(os.path.join(raiz, n), "rb") as f:
                    saida.append(f.read().decode("utf-8", errors="replace"))
        return "\n".join(saida)


class TesteLeituraProtegida(ProjetoProtegido):
    def test_primeira_leitura_separa_os_dados(self):
        r = self.ler(limite=50)
        self.assertEqual(r["modo"], "completa")
        self.assertEqual(r["paginas_lidas"], 3)            # 50 + 50 + 30
        self.assertEqual(r["pedidos_guardados"], 130)
        self.assertEqual(r["clientes_guardados"], 23)
        self.assertEqual(r["contatos_lidos"], 23)
        dados = self.texto_de("dados")
        self.assertNotIn("Pessoa Protegida", dados)
        self.assertNotIn("98888", dados)
        self.assertNotIn("529.982.247-25", dados)
        self.assertIn('"C0001"', dados)
        pessoas = privado.ler_pessoas(self.proj)
        self.assertEqual(pessoas["pessoas"]["C0001"]["nome"], "Pessoa Protegida 00")
        self.assertEqual(pessoas["pessoas"]["C0001"]["cidade"], "Cidade Protegida")
        self.assertNotIn("529.982.247-25", json.dumps(pessoas, ensure_ascii=False))
        self.assertNotIn("Pessoa Protegida", json.dumps(r, ensure_ascii=False))

    def test_codigos_estaveis_entre_leituras(self):
        self.ler()
        antes = privado.ler_pessoas(self.proj)["por_origem"]
        self.srv.estado.pedidos.append({"id": 99999, "data": HOJE.isoformat(), "total": 10, "situacao": {"id": 9},
                                        "contato": {"id": 4999, "nome": "Pessoa Nova", "tipoPessoa": "J"}})
        r = self.ler(hoje=HOJE + timedelta(days=1))
        self.assertEqual(r["modo"], "incremental")
        depois = privado.ler_pessoas(self.proj)["por_origem"]
        for chave, codigo in antes.items():
            self.assertEqual(depois[chave], codigo)
        self.assertEqual(depois["bling_api:4999"], "C0024")
        r = self.ler(hoje=HOJE + timedelta(days=2), completa=True)
        self.assertEqual(privado.ler_pessoas(self.proj)["por_origem"], depois)

    def test_cliente_excluido_nao_volta(self):
        excl = privado.ler_excluidos(self.proj)
        privado.marcar_excluido(excl, "bling_api:4003")
        privado.gravar_excluidos(excl, self.proj)
        r = self.ler()
        self.assertGreater(r["pedidos_de_clientes_excluidos"], 0)
        self.assertNotIn("bling_api:4003", privado.ler_pessoas(self.proj)["por_origem"])
        marcas = json.dumps(privado.ler_excluidos(self.proj))
        self.assertNotIn("bling_api:4003", marcas)           # a marca é um HMAC, sem o código nem o nome
        self.assertNotIn("Pessoa Protegida 03", marcas)

    def test_lista_e_placar_iguais_nos_dois_modos_salvo_o_nome(self):
        import lista_diaria
        import placar
        self.ler()
        peds_p, _ = vc.ler_pedidos(self.pasta, "6,9,15", "12")
        # os mesmos pedidos, como página do conector (modo simples)
        pagina = os.path.join(self.tmp, "conector.json")
        with open(pagina, "w", encoding="utf-8") as f:
            json.dump({"_meta": {"pagina_atual": 1}, "data": pedidos_do_bling()}, f)
        peds_s, _ = vc.ler_pedidos([pagina], "6,9,15", "12")
        base_s = os.path.join(self.tmp, "base-simples.xlsx")
        criar_base.criar_base(base_s, modo="simples")
        pessoas = privado.ler_pessoas(self.proj)
        codigo_de = {p["id_origem"]: c for c, p in pessoas["pessoas"].items()}
        lp = lista_diaria.montar_lista(peds_p, vc.ler_base(self.base), HOJE)
        ls = lista_diaria.montar_lista(peds_s, vc.ler_base(base_s), HOJE)
        self.assertTrue(lp["lista"])

        def essencial(item, trocar):
            cid = codigo_de[item["contato_id"]] if trocar else item["contato_id"]
            return (item["ordem"], cid, item["motivo"], item["dias_sem_pedido"], item["valor_na_janela"])
        self.assertEqual([essencial(i, False) for i in lp["lista"]], [essencial(i, True) for i in ls["lista"]])
        self.assertTrue(all(i["cliente"] == i["contato_id"] for i in lp["lista"]))
        self.assertEqual([pessoas["pessoas"][i["cliente"]]["nome"] for i in lp["lista"]], [i["cliente"] for i in ls["lista"]])
        ini, fim = vc.ler_mes("2026-11")
        a = placar.calcular_placar(peds_p, vc.ler_base(self.base), ini, fim, "ambos")
        b = placar.calcular_placar(peds_s, vc.ler_base(base_s), ini, fim, "ambos")
        self.assertEqual({k: v["valor"] for k, v in a["indicadores"].items()}, {k: v["valor"] for k, v in b["indicadores"].items()})

    def test_paginas_do_modo_simples_vao_para_privado(self):
        antiga = os.path.join(self.pasta, "completa-p01.json")
        with open(antiga, "w", encoding="utf-8") as f:
            json.dump({"_meta": {"pagina_atual": 1}, "data": pedidos_do_bling(3)}, f)
        r = self.ler()
        self.assertNotIn("Pessoa Protegida", self.texto_de("dados"))
        self.assertTrue(any("modo simples" in a for a in r["avisos"]))
        guardadas = os.listdir(os.path.join(self.proj, "privado", "do-modo-simples"))
        self.assertEqual(len(guardadas), 1)

    def test_importar_csv_protegido(self):
        pasta_imp = privado.garantir_pasta(self.proj, privado.PASTA_IMPORTAR)
        with open(os.path.join(pasta_imp, "exportacao.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Pedido", "Data", "Total", "Situação", "Código do cliente", "Cliente", "Telefone", "CPF"])
            w.writerow([1, "01/11/2026", "100,00", "9", "77", "Cliente Do Arquivo", "(00) 97777-0000", "529.982.247-25"])
            w.writerow([2, "02/11/2026", "50,00", "12", "78", "Outra Do Arquivo", "", ""])
        r = ap.importar_csv(self.base, self.pasta, self.estado, HOJE, [], {}, projeto=self.proj)
        self.assertEqual((r["pedidos_guardados"], r["validos"], r["cancelados"], r["clientes_novos"]), (2, 1, 1, 2))
        dados = self.texto_de("dados")
        self.assertNotIn("Do Arquivo", dados)
        self.assertNotIn("97777", dados)
        self.assertEqual(privado.ler_pessoas(self.proj)["pessoas"]["C0001"]["telefone"], "(00) 97777-0000")


class TesteTravasDoModoProtegido(ProjetoProtegido):
    def rodar(self, *args):
        return subprocess.run([sys.executable, *args], cwd=self.proj, capture_output=True, text=True, encoding="utf-8",
                              stdin=subprocess.DEVNULL)

    def test_conector_recusado_no_modo_protegido(self):
        p = self.rodar(os.path.join(SCRIPTS, "pedidos_bling.py"), "plano", "--base", self.base)
        self.assertEqual(p.returncode, 2)
        self.assertIn("modo protegido", p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_registro_so_pelo_codigo(self):
        import registrar_contato
        with self.assertRaises(vc.ErroVendas):
            registrar_contato.registrar(self.base, data_contato="2026-12-02", contato_id="", cliente="Pessoa Protegida 01",
                                        motivo="cliente parado", hoje="2026-12-03", simular=True)
        with self.assertRaises(vc.ErroVendas):
            registrar_contato.registrar(self.base, data_contato="2026-12-02", contato_id="C0002", cliente="Pessoa Protegida 01",
                                        motivo="cliente parado", hoje="2026-12-03", simular=True)
        p = self.rodar(os.path.join(SCRIPTS, "registrar_contato.py"), "--base", self.base, "--hoje", "2026-12-03",
                       "--contato-id", "C0002", "--motivo", "cliente parado", "--canal", "WhatsApp", "--mensagem", "L1",
                       "--respondeu", "não")
        self.assertEqual(p.returncode, 0, p.stderr)
        base = vc.ler_base(self.base)
        self.assertEqual((base["contatos"][-1]["contato_id"], base["contatos"][-1]["cliente"]), ("C0002", "C0002"))

    def test_ficha_so_pelo_codigo(self):
        pasta = os.path.join(self.proj, "conhecimento")
        p = self.rodar(os.path.join(SCRIPTS, "conhecimento.py"), "criar-ficha", "--contato-id", "C0003", "--nome", "Pessoa Protegida 02")
        self.assertEqual(p.returncode, 2)
        p = self.rodar(os.path.join(SCRIPTS, "conhecimento.py"), "criar-ficha", "--contato-id", "C0003")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(os.listdir(os.path.join(pasta, "clientes")), ["C0003-cliente.md"])

    def test_leitura_pela_linha_de_comando_so_mostra_contagens(self):
        env = dict(os.environ, SSL_CERT_FILE=self.srv.ca)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "atualizar_pedidos.py"), "ler", "--base", self.base,
                            "--hoje", "2026-12-03"], cwd=self.proj, capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Pedidos guardados: 130", p.stdout)
        self.assertNotIn("Pessoa Protegida", p.stdout + p.stderr)
        self.assertNotIn("98888", p.stdout + p.stderr)

    def test_modo_simples_nao_usa_a_leitura_local(self):
        base_s = os.path.join(self.tmp, "simples.xlsx")
        criar_base.criar_base(base_s, modo="simples")
        with self.assertRaises(vc.ErroVendas) as erro:
            ap.ler(base_s, self.pasta, self.estado, HOJE, cliente=self.cliente(), projeto=self.proj)
        self.assertIn("modo simples", str(erro.exception))


class TesteBuscarCliente(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="busca-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        dados = privado.pessoas_vazias()
        privado.pessoa_nova_manual(dados, "Empório Áurea Centro", telefone="(00) 91111-2222", cidade="Cidade Busca")
        privado.pessoa_nova_manual(dados, "Emporio Aurea Bairro", telefone="(00) 93333-4444")
        privado.gravar_pessoas(dados, self.tmp)

    def rodar(self, *args):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, "buscar_cliente.py"), *args, "--projeto", self.tmp],
                              capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)

    def test_saida_so_com_codigo(self):
        p = self.rodar("procurar", "--nome", "aurea")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("2 clientes encontrados: C0001, C0002", p.stdout)
        for proibido in ("Empório", "Emporio", "Centro", "91111", "Cidade Busca"):
            self.assertNotIn(proibido, p.stdout)
        p = self.rodar("procurar", "--telefone", "3333")
        self.assertIn("1 cliente encontrado: C0002.", p.stdout)

    def test_nomes_so_para_a_pessoa_no_terminal(self):
        p = self.rodar("procurar", "--nome", "aurea", "--mostrar-nomes")
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("Empório", p.stdout + p.stderr)

    def test_novo_cliente_devolve_codigo(self):
        p = self.rodar("novo", "--nome", "Loja Recem Chegada", "--telefone", "(00) 95555-0000")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("C0003", p.stdout)
        self.assertNotIn("Recem", p.stdout)
        self.assertEqual(privado.ler_pessoas(self.tmp)["pessoas"]["C0003"]["nome"], "Loja Recem Chegada")
        p = self.rodar("novo", "--nome", "Loja 529.982.247-25")
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
