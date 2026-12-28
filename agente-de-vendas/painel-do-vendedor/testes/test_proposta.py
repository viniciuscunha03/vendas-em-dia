"""Tarefa 18, etapa 1 (primeira parte): as contas da proposta, sem tela e sem gravar nada.

Decisões do Vini em 17/12: a proposta é montada no painel; desconto só até um teto do dono (sem valor ainda: sem desconto).
Regras da descoberta de 16/12: preço só da tabela, item sem preço trava, abaixo do pedido mínimo avisa, contas em centavos."""
import shutil
import unittest

from servidor import proposta as prop
from servidor import util as u
from servidor.util import Erro
from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

TABELA = {"em": "2026-12-01", "itens": [{"codigo": "SC-02", "produto": "Sacola de papel com alça", "unidade": "un", "preco_centavos": 240},
                                         {"codigo": "SC-03", "produto": "Caixa para presente", "unidade": "un", "preco_centavos": 480},
                                         {"codigo": "SC-04", "produto": "Papel de seda", "unidade": "un", "preco_centavos": 35}]}


class TestContas(unittest.TestCase):
    def test_soma_em_centavos(self):
        c = prop.calcular([{"codigo": "SC-04", "quantidade": 3}, {"codigo": "SC-03", "quantidade": "100"}], "25,90", TABELA)
        # 3 x 0,35 = 1,05 (em ponto flutuante daria 1.0499999999999998); 100 x 4,80 = 480,00; frete 25,90
        self.assertEqual((c["subtotal"], c["frete"], c["total"]), (48105, 2590, 50695))
        self.assertEqual((c["total_rotulo"], c["itens"][0]["valor_rotulo"], c["tabela_em"]), ("R$ 506,95", "R$ 1,05", "2026-12-01"))
        self.assertEqual((c["trava"], c["avisos"]), ([], []))

    def test_preco_vem_da_tabela_nunca_de_quem_pede(self):
        c = prop.calcular([{"codigo": "SC-03", "quantidade": 10, "preco": 1, "preco_centavos": 1, "valor": 1}], 0, TABELA)
        self.assertEqual((c["itens"][0]["preco"], c["total"]), (480, 4800))

    def test_item_sem_preco_trava(self):
        c = prop.calcular([{"codigo": "SC-99", "produto": "Caixa redonda", "quantidade": 5}, {"codigo": "SC-03", "quantidade": 1}], 0, TABELA)
        self.assertEqual(len(c["trava"]), 1)
        self.assertIn("Caixa redonda não tem preço na tabela", c["trava"][0])
        self.assertIsNone(c["itens"][0]["valor"])
        self.assertEqual(c["total"], 480)  # o total mostra só o que tem preço, e a proposta não sai enquanto travada
        self.assertEqual(prop.calcular([], 0, TABELA)["trava"], ["A proposta não tem nenhum item."])

    def test_abaixo_do_minimo_avisa_sem_travar(self):
        c = prop.calcular([{"codigo": "SC-02", "quantidade": 100}], 0, TABELA, pedido_minimo_centavos=30000)
        self.assertEqual(c["trava"], [])
        self.assertEqual(c["avisos"], ["Abaixo do pedido mínimo da empresa (R$ 300,00): faltam R$ 60,00."])
        self.assertEqual(prop.calcular([{"codigo": "SC-02", "quantidade": 125}], 0, TABELA, 30000)["avisos"], [])

    def test_entrada_estranha_e_recusada(self):
        for itens in ([{"codigo": "SC-03", "quantidade": 0}], [{"codigo": "SC-03", "quantidade": 2.5}], [{"codigo": "SC-03", "quantidade": True}],
                      [{"codigo": "SC-03", "quantidade": 1}, {"codigo": "SC-03", "quantidade": 2}], [{"quantidade": 1}], ["SC-03"],
                      [{"codigo": "SC-03", "quantidade": 2_000_000}], "SC-03", [{"codigo": "SC-03", "quantidade": 1}] * 31):
            with self.assertRaises(Erro, msg=repr(itens)[:60]):
                prop.calcular(itens, 0, TABELA)
        for frete in ("-1", "abc", "1,234", "NaN", "Infinity", True, "200000,00", -40, -0.5, "1e999999", 1e300, "1_000"):
            with self.assertRaises(Erro, msg=repr(frete)):
                prop.calcular([{"codigo": "SC-03", "quantidade": 1}], frete, TABELA)
        self.assertEqual([prop.centavos(x) for x in ("1.234,56", "1234.56", 25, "R$ 0,10", "0")], [123456, 123456, 2500, 10, 0])

    def test_rotulo_nao_aceita_negativo(self):
        self.assertEqual(prop.rotulo(123456), "R$ 1.234,56")
        with self.assertRaises(Erro):
            prop.rotulo(-4050)

    def test_itens_que_o_cliente_compra(self):
        # usuária de teste (19/12): só o último pedido do ano; o produto de pedido mais antigo (SC-04) ela acrescenta se quiser
        pedidos = [{"data": "2025-11-01", "itens": [{"codigo": "SC-09", "produto": "Saco", "quantidade": 9}]},  # mais de um ano: fica fora
                   {"data": "2026-10-01", "itens": [{"codigo": "SC-03", "produto": "Caixa", "quantidade": 50}, {"codigo": "SC-04", "produto": "Fita", "quantidade": 3}]},
                   {"data": "2026-11-20", "itens": [{"codigo": "SC-03", "produto": "Caixa", "quantidade": 100.0}, {"codigo": "", "produto": "Antigo"},
                                                    {"codigo": "SC-99", "produto": "Caixa redonda", "quantidade": 3}]}]
        itens = prop.itens_sugeridos(pedidos, TABELA, "2026-12-07", u.dias_entre)
        self.assertEqual(itens, [{"codigo": "SC-03", "produto": "Caixa para presente", "quantidade": 100, "sem_preco": False},
                                 {"codigo": "SC-99", "produto": "Caixa redonda", "quantidade": 3, "sem_preco": True}])
        self.assertEqual(prop.itens_sugeridos(pedidos[:1], TABELA, "2026-12-07", u.dias_entre), [])

    def test_pedido_antigo_ou_em_texto_nao_quebra(self):
        """Revisor (19/12): item só com o nome e quantidade "1.000,5" derrubavam a conta; "1.000" era lido como 1."""
        import json as _json
        p = apoio.painel()
        ped = p.pedidos_de(1)[-1]
        with p.reg.sem_diario():
            p.reg.atualizar("pedidos", ped["id"], {"itens": _json.dumps(["Caixa antiga", {"codigo": "SC-03", "produto": "Caixa para presente", "quantidade": "1.000"},
                                                                         {"codigo": "SC-02", "produto": "Sacola de papel com alça", "quantidade": "1.000,5"}])})
        r = chamar(p, "GET", "/api/clientes/1/proposta")
        self.assertEqual(r[0], 200, r)
        self.assertIn(("SC-03", 1000), [(i["codigo"], i["quantidade"]) for i in r[1]["itens"]])
        c = chamar(p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 500}]})[1]
        self.assertNotIn("SC-03", c["giro"])  # já comprou 1.000 de uma vez
        if shutil.which("node"):
            import os
            import subprocess
            from servidor import giro
            casos = [{"itens": ["Caixa antiga", {"codigo": "SC-03", "quantidade": "1.000"}, {"codigo": "SC-02", "quantidade": "1.000,5"},
                                {"codigo": "SC-04", "quantidade": None}, {"codigo": "", "quantidade": 9}]}, {"itens": "estranho"},
                     {"itens": [{"codigo": "SC-03", "quantidade": 300.0}]}]
            js = "var path=require('path');global.window={DADOS_FICTICIOS:require(path.join(process.argv[1],'dados','ficticios.json')),DESCRICOES_CONEXOES:require(path.join(process.argv[1],'conectores','descricoes.json')),console:console,ATRASO_ANALISE:0};" \
                 "require(path.join(process.argv[1],'web','demo','backend-demo.js'));process.stdout.write(JSON.stringify(window.BackendDemo.maiorPorCodigo(JSON.parse(require('fs').readFileSync(0,'utf8')))))"
            saida = subprocess.run(["node", "-e", js, apoio.RAIZ], input=_json.dumps(casos), capture_output=True, text=True, check=True).stdout
            self.assertEqual(_json.loads(saida), {k: v for k, v in giro.maior_por_codigo(casos).items()})
            self.assertEqual(giro.maior_por_codigo(casos), {"SC-03": 1000, "SC-02": 1000.5})

    def test_rita_comeca_pelo_ultimo_pedido_sem_aviso_de_giro(self):
        """Usuária de teste (19/12, duas vezes): a Rita só pediu a tabela e a proposta vinha com 10 produtos, R$ 6.798,75, e
        aviso de giro em quase todos. Ela compra a cada 6 semanas: o que já comprou de uma vez não avisa; 1.000 da Aurora avisa."""
        p = apoio.painel()
        r = chamar(p, "GET", "/api/clientes/7/proposta")[1]
        self.assertEqual(([(i["codigo"], i["quantidade"]) for i in r["itens"]], r["conta"]["giro"]), ([("SC-05", 185), ("SC-02", 343)], {}))
        c = chamar(p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1000}]})[1]
        self.assertIn("SC-03", c["giro"])
        if shutil.which("node"):
            passos = [["GET", "/api/clientes/7/proposta"], ["GET", "/api/clientes/12/proposta"],
                      ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1000}]}]]
            p = apoio.painel()
            self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


COMPLETA = {"itens": [{"codigo": "SC-03", "quantidade": 1000}, {"codigo": "SC-04", "quantidade": 1000}], "frete": "60,00",
            "chegada": "2026-12-15", "pagamento": "Boleto em 28 dias", "validade": "2026-12-14"}


class TestCondicoes(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_texto_so_com_tudo_preenchido(self):
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento=""))
        r = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual((r["falta"], r["texto"]), (["Falta a forma de pagamento."], ""))
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", COMPLETA)
        r = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual(r["falta"], [])
        self.assertEqual(r["texto"], "Oi, Marta! Tudo bem?\n\nSegue a proposta da Serra Clara:\n- Caixa para presente: 1.000 unidades a R$ 4,80, R$ 4.800,00\n"
                         "- Papel de seda: 1.000 unidades a R$ 0,35, R$ 350,00\nFrete: R$ 60,00\nTotal: R$ 5.210,00\n\nChegada: até 15/12/2026.\n"
                         "Pagamento: Boleto em 28 dias.\nProposta válida até 14/12/2026.\n\nBia, Serra Clara")

    def test_datas_e_pagamento_conferidos(self):
        for troca in ({"chegada": "2026-12-01"}, {"validade": "2026-12-06"}, {"validade": "2027-02-06"}, {"chegada": "2026-02-30"}, {"pagamento": "x" * 121},
                      {"pagamento": "Pix na chave 123.456.789-00"}, {"pagamento": "Pix para bia@serraclara.example"}, {"pagamento": "Pix (00) 90000-0001"},
                      {"pagamento": "Boleto, CNPJ 12.345.678/0001-90"}, {"pagamento": "Pix 123,456,789,09"},
                      {"pagamento": "Pix 7d9f8b6a-3c2e"}, {"pagamento": "Pix 123e4567-e89b-12d3-a456-426614174000"}, {"pagamento": "Pix a1b2c3d4e5"},
                      {"pagamento": "Pix 9f8e7d6c"}, {"pagamento": "Pix ab12cd34"},  # revisor (18/12): pedaço com poucas trocas
                      {"pagamento": "Pix abcdef12-3456"}, {"pagamento": "Pix 7d9f8b6a 3c2e"}, {"pagamento": "Pix 7d9f 8b6a 3c2e 4f5a"},
                      {"pagamento": "Pix 7d9f 1234 3c2e"}, {"pagamento": "Pix 12ab 34cd 56ef"},
                      {"pagamento": "Pix 7d9f abcd 8b6a"}, {"pagamento": "Pix 1a2b cafe 3c4d"}):  # sobra de 19/12: grupo só de letras no meio  # revisor (19/12)  # sobra de 18/12 (idade 2)
            st, r = chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, **troca))
            self.assertEqual(st, 400, troca)
        # usuária de teste (28/12): a data impossível diz qual campo
        for troca, frase in (({"chegada": "2026-02-30"}, "Chega até: data inválida."), ({"validade": "2026-13-01"}, "Vale até: data inválida.")):
            self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, **troca))[1]["erro"], frase)
        self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, validade="2027-02-05"))[0], 200)  # 60 dias
        for ok in ("Boleto em 15/01/2027", "Boleto em 2027-01-15", "30/60/90 dias", "3 vezes de R$ 1.620,00", "Boleto 28DDL", "Cartão em 10x sem juros", "Pix à vista",
                   "Boleto 30-60-90DDL", "1x-2x-3x no cartão", "Com NF-e123456", "Boleto 30 60 90 dias", "Cartão em 2 x de 10",
                   "Boleto 30dd 60dd 90dd", "30DD 60DD 90DD", "Boleto 7dd 14dd 21dd", "30d 60d 90d", "entrada 30% + 30dd 60dd",
                   "Boleto 30 60 90 1a parcela", "Boleto 1a 30 2a 60 3a 90", "Boleto 30 60 90 2a via",
                   "Boleto 15d cafe 30d", "Boleto 30 dias, face a face", "3 boletos de 1500 cada", "Boleto 2x 1620 cada",
                   "Pix 2000 cada parcela", "Cartão 3x 1000 cada"):  # revisor (20/12)  # sobra de 19/12: palavra de a a f sozinha não é chave  # revisor (19/12)  # revisor (18/12): prazo escrito junto não é chave  # revisor (18/12): data não é chave Pix
            self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento=ok))[0], 200, ok)

    def test_rascunho_vencido_nao_fica_pronto(self):
        """Revisor (18/12): guardado válido, cinco dias depois aparecia pronto, com a validade vencida no texto."""
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, chegada="2026-12-08", validade="2026-12-09"))
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/1/proposta")[1]["falta"], [])
        chamar(self.p, "POST", "/api/relogio", {"dias": 5})
        r = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual((r["texto"], r["falta"]), ("", ["A data de chegada já passou: reveja.", "A proposta venceu em 09/12/2026: reveja os preços e a validade."]))

    def test_levar_para_o_email_sem_enviar(self):
        self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/email", {})[0], 400)  # sem rascunho pronto
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", COMPLETA)
        texto = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]["texto"]
        enviados = len(self.p.reg.todos("mensagens"))
        st, r = chamar(self.p, "POST", "/api/clientes/1/proposta/email", {})
        self.assertEqual(st, 200, r)
        cv = chamar(self.p, "GET", "/api/caixa/%d" % r["conversa_id"])[1]
        self.assertEqual((cv["cliente"]["id"], cv["rascunho_texto"], cv["rascunho_reuniao"], cv["rascunho_origem"], cv["assunto"]),
                         (1, texto, "", "proposta", "Proposta Serra Clara"))  # conversa nova, com o assunto dela (revisor, 18/12)
        self.assertEqual(len(self.p.reg.todos("mensagens")), enviados)  # nada saiu
        # revisor (18/12): mudou a proposta e levou de novo: o texto da mesma conversa é trocado, nada fica preso
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, frete="70,00"))
        st, r2 = chamar(self.p, "POST", "/api/clientes/1/proposta/email", {})
        self.assertEqual((st, r2["conversa_id"]), (200, r["conversa_id"]))
        self.assertIn("Frete: R$ 70,00", chamar(self.p, "GET", "/api/caixa/%d" % cv["id"])[1]["rascunho_texto"])
        chamar(self.p, "POST", "/api/desfazer", {})  # volta o texto anterior
        self.assertIn("Frete: R$ 60,00", chamar(self.p, "GET", "/api/caixa/%d" % cv["id"])[1]["rascunho_texto"])
        chamar(self.p, "POST", "/api/desfazer", {})  # o Desfazer tira a conversa da Caixa
        self.assertEqual(chamar(self.p, "GET", "/api/caixa/%d" % cv["id"])[0], 404)

    def test_enviou_o_painel_sabe(self):
        """Tarefa 18, etapa 2: o e-mail da proposta saiu; o negócio vai para Proposta enviada com o valor, e a ficha diz."""
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", COMPLETA)
        cvid = chamar(self.p, "POST", "/api/clientes/1/proposta/email", {})[1]["conversa_id"]
        texto = chamar(self.p, "GET", "/api/caixa/%d" % cvid)[1]["rascunho_texto"]
        # revisor (18/12): guardou outro rascunho depois de levar e antes de enviar; vale o total do e-mail que saiu
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, frete="500,00"))
        antes = chamar(self.p, "GET", "/api/clientes/1")[1]
        self.assertEqual((antes["proposta"], antes["negocios"][0]["etapa"]), ({"rascunho": "07/12", "enviada": "", "valor_rotulo": "", "encerrada": "", "resultado": ""}, "Em conversa"))
        st, r = chamar(self.p, "POST", "/api/caixa/%d/enviar" % cvid, {"corpo": texto})
        self.assertEqual(st, 200, r)
        self.assertNotIn("cumprir", r)  # a proposta não resolve o atraso da entrega (usuária de teste, 18/12)
        f = chamar(self.p, "GET", "/api/clientes/1")[1]
        # sobra de 18/12 (19/12): o frete de R$ 500,00 guardado depois de levar não saiu; segue como proposta nova
        self.assertEqual(f["proposta"], {"rascunho": "07/12", "enviada": "07/12", "valor_rotulo": "R$ 5.210,00", "encerrada": "", "resultado": ""})
        self.assertEqual([(n["etapa"], n["valor"]) for n in f["negocios"]], [("Proposta enviada", 5210.0)])
        chamar(self.p, "POST", "/api/desfazer", {})  # o Desfazer do e-mail volta o negócio junto
        f = chamar(self.p, "GET", "/api/clientes/1")[1]
        self.assertEqual(([(n["etapa"], n["valor"]) for n in f["negocios"]], f["proposta"]["enviada"]), ([("Em conversa", 4800.0)], ""))

    def test_sem_negocio_aberto_nasce_um(self):
        c = [x for x in self.p.reg.todos("contatos") if x["email"] and not self.p.nao_chamar(x)
             and not self.p.reg.associados("contato", x["id"], "negocio") and self.p.pedidos_de(x["id"])][0]
        corpo = dict(COMPLETA, itens=[{"codigo": "SC-03", "quantidade": 100}])
        chamar(self.p, "POST", "/api/clientes/%d/proposta/rascunho" % c["id"], corpo)
        cvid = chamar(self.p, "POST", "/api/clientes/%d/proposta/email" % c["id"], {})[1]["conversa_id"]
        chamar(self.p, "POST", "/api/caixa/%d/enviar" % cvid, {"corpo": chamar(self.p, "GET", "/api/caixa/%d" % cvid)[1]["rascunho_texto"]})
        ns = chamar(self.p, "GET", "/api/clientes/%d" % c["id"])[1]["negocios"]
        self.assertEqual([(n["titulo"], n["etapa"], n["valor"]) for n in ns], [("Proposta de 07/12", "Oferta enviada" if c["roteiro"] == "consumidor" else "Proposta enviada", 540.0)])

    def test_item_sem_preco_nao_tem_texto(self):
        chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, itens=[{"codigo": "SC-99", "produto": "Caixa redonda", "quantidade": 3}]))
        r = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual(r["texto"], "")
        self.assertIn("Caixa redonda não tem preço", r["falta"][0])


class TestNoPainel(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_ponto_de_partida_da_aurora(self):
        st, r = chamar(self.p, "GET", "/api/clientes/1/proposta")
        self.assertEqual(st, 200, r)
        self.assertEqual([i["codigo"] for i in r["itens"]], ["SC-02", "SC-03", "SC-09"])  # o que a Marta compra todo mês
        self.assertEqual([i["quantidade"] for i in r["itens"]], [300, 100, 500])
        self.assertEqual((r["conta"]["total_rotulo"], r["conta"]["trava"], r["tabela_em_rotulo"]), ("R$ 1.425,00", [], "01/12/2026"))
        self.assertEqual(len(r["produtos"]), 10)

    def test_giro_so_avisa(self):
        """Etapa 5: a Aurora gira 100 caixas por mês; 1.000 avisa, 300 não, e a quantidade nunca muda."""
        c = chamar(self.p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1000}, {"codigo": "SC-02", "quantidade": 300}]})[1]
        self.assertEqual(c["giro"], {"SC-03": "1.000 é 10 vezes o que o cliente gira: 100 por mês. Se fizer sentido, ofereça menos ou entrega dividida."})
        self.assertEqual([x["quantidade"] for x in c["itens"]], [1000, 300])
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/1/proposta")[1]["conta"]["giro"], {})
        c = chamar(self.p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 350}]})[1]
        self.assertTrue(c["giro"]["SC-03"].startswith("350 é 3,5 vezes"), c["giro"])  # revisor (18/12): não arredonda para 3

    def test_calcular_nao_grava_nada(self):
        antes = chamar(self.p, "GET", "/api/clientes/1")[1]
        st, c = chamar(self.p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1000}], "frete": "80,00"})
        self.assertEqual((st, c["total_rotulo"]), (200, "R$ 4.880,00"))
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/1")[1], antes)
        self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": -1}]})[0], 400)
        for frete in ("1e999999", -40):  # revisor (18/12): a rota responde 400, não quebra nem desconta
            self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1}], "frete": frete})[0], 400)

    def test_quem_pediu_para_nao_ser_chamado_nao_recebe_proposta(self):
        nao = [c for c in self.p.reg.todos("contatos") if self.p.nao_chamar(c)]
        self.assertTrue(nao)
        for rota in ("/api/clientes/%d/proposta", "/api/clientes/%d/proposta/calcular"):
            st, r = chamar(self.p, "GET" if rota.endswith("proposta") else "POST", rota % nao[0]["id"], {"itens": []})
            self.assertEqual(st, 409, r)

    def test_rascunho_guardado_volta_e_sai(self):
        corpo = {"itens": [{"codigo": "SC-03", "quantidade": 250}, {"codigo": "SC-99", "produto": "Caixa redonda", "quantidade": 3}], "frete": "45,50"}
        st, r = chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", corpo)
        self.assertEqual((st, r["desfazer"], r["conta"]["frete"]), (200, False, 4550))
        self.assertIn("Nada foi enviado", r["mensagem"])
        p = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual([(i["codigo"], i["quantidade"]) for i in p["itens"]], [("SC-03", 250), ("SC-99", 3)])
        self.assertEqual((p["conta"]["frete_rotulo"], p["conta"]["total_rotulo"], len(p["conta"]["trava"])), ("R$ 45,50", "R$ 1.245,50", 1))
        self.assertTrue(p["rascunho"]["salvo_em_rotulo"])
        self.assertEqual(chamar(self.p, "POST", "/api/clientes/1/proposta/rascunho", dict(corpo, frete="-1"))[0], 400)  # recusado, o guardado fica
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/1/proposta")[1]["conta"]["frete"], 4550)
        chamar(self.p, "POST", "/api/clientes/1/proposta/descartar", {})
        p = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertEqual((p["rascunho"], [i["codigo"] for i in p["itens"]]), (None, ["SC-02", "SC-03", "SC-09"]))

    def test_sem_tabela_tudo_trava(self):
        self.p.con["pedidos"]._tabela = {"em": "", "itens": []}
        r = chamar(self.p, "GET", "/api/clientes/1/proposta")[1]
        self.assertTrue(all(i["sem_preco"] for i in r["itens"]) and len(r["conta"]["trava"]) == 3, r["conta"])


class TestIgualNaDemonstracao(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_mesmas_respostas(self):
        passos = [["GET", "/api/clientes/1/proposta"], ["GET", "/api/clientes/2/proposta"],
                  ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-04", "quantidade": 3}, {"codigo": "SC-99", "produto": "X", "quantidade": "7"}], "frete": "25,9"}],
                  ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-02", "quantidade": 100}], "frete": 0}],
                  ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-03", "quantidade": 1000}, {"codigo": "SC-09", "quantidade": 5000}]}],
                  ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-02", "quantidade": "1_000"}]}],
                  ["POST", "/api/clientes/1/proposta/calcular", {"itens": [{"codigo": "SC-02", "quantidade": 1}], "frete": "1e999999"}],
                  ["POST", "/api/clientes/1/proposta/rascunho", {"itens": [{"codigo": "SC-03", "quantidade": 250}], "frete": "1.045,50"}],
                  ["GET", "/api/clientes/1/proposta"], ["POST", "/api/clientes/1/proposta/descartar", {}], ["GET", "/api/clientes/1/proposta"],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, validade="2027-03-01")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, chegada="2026-12-01")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, chegada="2026-02-30")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, validade="2026-13-01")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 123.456.789-00")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto em 15/01/2027")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 00 900000001")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 7d9f8b6a-3c2e")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto 30-60-90DDL")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix ab12cd34")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix abcdef12-3456")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 7d9f 8b6a 3c2e")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto 30 60 90 dias")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto 30dd 60dd 90dd")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 7d9f 1234 3c2e")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 7d9f abcd 8b6a")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto 15d cafe 30d")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Pix 2000 cada parcela")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="Boleto 1a 30 2a 60 3a 90")],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, pagamento="  Boleto   em 28 dias. ")], ["GET", "/api/clientes/1/proposta"],
                  ["POST", "/api/clientes/1/proposta/rascunho", dict(COMPLETA, itens=[{"codigo": "SC-03", "quantidade": 1}])], ["GET", "/api/clientes/1/proposta"],
                  ["POST", "/api/clientes/1/proposta/email", {}],
                  ["POST", "/api/clientes/1/proposta/rascunho", COMPLETA], ["POST", "/api/clientes/1/proposta/email", {}], ["POST", "/api/clientes/1/proposta/email", {}],
                  ["GET", "/api/caixa"], ["GET", "/api/clientes/1"], ["POST", "/api/caixa/13/enviar", {"corpo": "Oi, Marta! Segue a proposta."}],
                  ["GET", "/api/clientes/1"], ["GET", "/api/funil"],
                  ["POST", "/api/relogio", {"dias": 10}], ["GET", "/api/clientes/1/proposta"]]
        p = apoio.painel()
        py = [chamar(p, *x)[1] for x in passos]
        for x, a, b in zip(passos, py, js_passos(passos)):
            self.assertEqual(a, b, x)


if __name__ == "__main__":
    unittest.main()
