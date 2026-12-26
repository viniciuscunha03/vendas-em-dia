"""Registro próprio, associações, Desfazer, pós-reunião, adaptadores e dados hostis."""
import json
import os
import re
import shutil
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
import conectores
import sugestoes
from conectores._base import AindaNaoConectado, Desligado


def conta(p, tabela):
    return p.reg.db.execute("SELECT COUNT(*) FROM %s" % tabela).fetchone()[0]


def fotografia(p):
    return {t: conta(p, t) for t in ("atividades", "associacoes", "negocios", "contatos", "conversas", "mensagens", "eventos")}


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_carga_dos_dados_ficticios(self):
        self.assertEqual(conta(self.p, "contatos"), 30)  # 25 do registro + 5 novos da base (tarefa 15)
        self.assertEqual(conta(self.p, "negocios"), 8)
        self.assertEqual(conta(self.p, "conversas"), 12)
        self.assertEqual(len(self.p.eventos_do_dia("2026-12-07")), 2)
        meses = {r[0][:7] for r in self.p.reg.db.execute("SELECT data FROM pedidos")}
        self.assertGreaterEqual(len(meses), 12)

    def test_campos_de_identificador_externo(self):
        cols = lambda t: {r[1] for r in self.p.reg.db.execute("PRAGMA table_info(%s)" % t)}
        self.assertTrue({"bling_id", "hubspot_id"} <= cols("contatos"))
        self.assertTrue({"bling_id", "hubspot_id"} <= cols("empresas"))
        self.assertIn("hubspot_id", cols("negocios"))
        self.assertTrue({"hubspot_id", "gmail_thread_id", "google_event_id", "whatsapp_id"} <= cols("atividades"))
        self.assertIn("google_event_id", cols("eventos"))
        self.assertIn("gmail_thread_id", cols("conversas"))
        self.assertIn("bling_id", cols("pedidos"))

    def test_criacao_e_associacao(self):
        p = self.p
        st, r = chamar(p, "POST", "/api/clientes/1/registrar", {"tipo": "ligacao", "texto": "Conversamos", "resultado": "respondeu",
                                                                 "proximo_passo": "Mandar tabela", "proximo_data": "2026-12-10"})
        self.assertEqual(st, 200, r)
        aid = p.reg.db.execute("SELECT MAX(id) FROM atividades").fetchone()[0]
        self.assertEqual(p.reg.associados("atividade", aid, "contato"), [1])
        self.assertEqual(p.reg.associados("atividade", aid, "empresa"), [1])
        self.assertEqual(p.reg.associados("atividade", aid, "negocio"), [1])
        self.assertIn(aid, p.reg.associados("contato", 1, "atividade"))  # nos dois sentidos
        self.assertEqual(p.reg.um("contatos", 1)["proximo_data"], "2026-12-10")
        ficha = chamar(p, "GET", "/api/clientes/1")[1]
        # usuária de teste (26/12): a linha do tempo diz o resultado da ligação
        self.assertEqual(ficha["linha"][0]["titulo"], "Ligação, respondeu")
        self.assertTrue(ficha["pedidos"]["lista"])
        self.assertEqual(ficha["empresa"]["nome"], "Empório Aurora")

    def test_pedidos_ligados_pelo_bling_id(self):
        ficha = chamar(self.p, "GET", "/api/clientes/5")[1]  # Mercado Sol
        self.assertGreaterEqual(ficha["pedidos"]["quantidade"], 10)
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/3")[1]["pedidos"]["ultimo"], None)  # Bistrô nunca comprou

    def test_conversas_e_eventos_ligados_ao_cliente(self):
        cx = chamar(self.p, "GET", "/api/caixa")[1]
        precisa = cx["grupos"][0]["conversas"]
        self.assertEqual(len(precisa), 6)
        self.assertEqual(len(cx["grupos"][1]["conversas"]), 3)
        self.assertEqual(len(cx["grupos"][2]["conversas"]), 3)
        sem = [c for c in precisa if not c["cliente"]]
        self.assertEqual(len(sem), 1)
        ag = chamar(self.p, "GET", "/api/agenda", consulta={"inicio": "2026-12-07", "dias": "5"})[1]
        clientes = [e for d in ag["dias"] for e in d["eventos"] if e["cliente"]]
        self.assertEqual(len(clientes), 2)
        self.assertEqual([e["registrar"] for e in clientes], [True, False])

    def test_desfazer_volta_tudo(self):
        p = self.p
        antes = fotografia(p)
        chamar(p, "POST", "/api/negocios/1/etapa", {"etapa": "Proposta enviada"})
        self.assertEqual(p.reg.um("negocios", 1)["etapa"], "Proposta enviada")
        st, r = chamar(p, "POST", "/api/desfazer")
        self.assertTrue(r["ok"])
        self.assertEqual(p.reg.um("negocios", 1)["etapa"], "Em conversa")
        self.assertEqual(fotografia(p), antes)
        self.assertFalse(chamar(p, "POST", "/api/desfazer")[1]["ok"])

    def test_desfazer_envio_de_email_e_evento(self):
        p = self.p
        enviados = p.con["email"].enviados
        chamar(p, "POST", "/api/caixa/1/enviar", {"corpo": "Pode sim."})
        self.assertEqual(len(enviados), 1)
        self.assertEqual(p.reg.um("conversas", 1)["estado"], "aguardando")
        chamar(p, "POST", "/api/desfazer")
        self.assertEqual(len(enviados), 0)
        self.assertEqual(p.reg.um("conversas", 1)["estado"], "precisa")
        st, r = chamar(p, "POST", "/api/agenda", {"titulo": "Visita", "data": "2026-12-08", "inicio": "14:00", "fim": "14:30", "contato_id": 2})
        self.assertEqual(st, 200, r)
        self.assertEqual(len(p.con["agenda"]._eventos), 7)
        chamar(p, "POST", "/api/desfazer")
        self.assertEqual(len(p.con["agenda"]._eventos), 6)

    def test_remarcar_evento(self):
        p = self.p
        st, r = chamar(p, "POST", "/api/agenda/3", {"data": "2026-12-09", "inicio": "11:00", "fim": "11:45"})
        self.assertEqual(st, 200, r)
        self.assertEqual(p.reg.um("eventos", 3)["inicio"], "2026-12-09T11:00")
        self.assertEqual(p.con["agenda"]._eventos["e-belacasa"]["inicio"], "2026-12-09T11:00")
        self.assertEqual(chamar(p, "POST", "/api/agenda/3", {"data": "2026-12-09", "inicio": "11:00", "fim": "10:00"})[0], 400)

    def test_cpf_e_cnpj_recusados(self):
        for texto in ("CPF 123.456.789-09", "cnpj 12.345.678/0001-90", "12345678909"):
            st, r = chamar(self.p, "POST", "/api/clientes/1/registrar", {"tipo": "anotacao", "texto": texto})
            self.assertEqual(st, 400, texto)
            self.assertIn("CPF", r["erro"])

    def test_nenhum_documento_nas_respostas(self):
        doc = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")
        for rota in ("/api/hoje", "/api/caixa", "/api/clientes", "/api/clientes/1", "/api/funil", "/api/numeros", "/api/pos/1"):
            self.assertIsNone(doc.search(json.dumps(chamar(self.p, "GET", rota)[1], ensure_ascii=False)), rota)


class TestPosReuniao(unittest.TestCase):
    """A sugestão do pós-reunião chega depois de trazer a transcrição e tocar em Analisar."""
    def setUp(self):
        self.p = apoio.painel()
        self.assertIsNone(chamar(self.p, "GET", "/api/pos/1")[1]["sugestao"])  # sem transcrição, sem sugestão
        chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
        chamar(self.p, "POST", "/api/reunioes/1/analisar")

    def test_ver_sugestao_nao_grava_nada(self):
        antes = fotografia(self.p)
        r = chamar(self.p, "GET", "/api/pos/1")[1]
        self.assertEqual(r["sugestao"]["fontes"][0][:23], "Transcrição da reunião ")
        self.assertEqual(r["sugestao"]["hora"], "10:40")  # a hora do pedido de análise
        self.assertEqual(fotografia(self.p), antes)
        self.assertEqual(self.p.reg.um("negocios", 1)["etapa"], "Em conversa")

    def test_descartar_nao_grava_no_registro(self):
        antes = fotografia(self.p)
        chamar(self.p, "POST", "/api/pos/1/descartar")
        self.assertEqual(fotografia(self.p), antes)
        self.assertIsNone(chamar(self.p, "GET", "/api/pos/1")[1]["sugestao"])

    def test_confirmar_campo_a_campo(self):
        p = self.p
        s = chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["conteudo"]
        self.assertEqual(s["etapa"], "Em conversa")  # descoberta de 16/12, defeito 8: nenhuma proposta saiu ainda
        st, r = chamar(p, "POST", "/api/pos/1/confirmar", {"campos": {"etapa": "Proposta enviada"}, "quais": ["etapa"]})
        self.assertEqual(st, 200, r)
        self.assertEqual(p.reg.um("negocios", 1)["etapa"], "Proposta enviada")
        self.assertFalse(p.reg.um("eventos", 1)["registrado"])
        self.assertEqual(chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["gravados"], ["etapa"])
        # repetir não grava de novo
        n = conta(p, "atividades")
        chamar(p, "POST", "/api/pos/1/confirmar", {"campos": {"etapa": "Ativo"}, "quais": ["etapa"]})
        self.assertEqual(conta(p, "atividades"), n)

    def test_confirmar_tudo_com_edicao(self):
        p = self.p
        s = chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["conteudo"]
        s["resumo"] = "Resumo editado pela Bia."
        st, r = chamar(p, "POST", "/api/pos/1/confirmar", {"campos": s, "quais": ["resumo", "quer", "objecoes", "combinados", "etapa", "tarefa", "email"], "encerrar": True})
        self.assertEqual(st, 200, r)
        self.assertTrue(p.reg.um("eventos", 1)["registrado"])
        ficha = chamar(p, "GET", "/api/clientes/1")[1]
        self.assertIn("Resumo editado pela Bia.", [a["corpo"] for a in ficha["linha"]])
        # descoberta de 16/12, defeito 6: as 50 caixas que faltaram não saem da ficha sozinhas
        self.assertEqual(ficha["proximo_passo"], "Dar retorno sobre a entrega atrasada do pedido 1011 e as 50 caixas que faltaram")
        self.assertEqual(r["cumprir"], {"passo": True, "texto": ficha["proximo_passo"],
                                        "depois": {"passo": "Enviar tabela e sugestão de pedido", "data": "2026-12-09"}})
        self.assertEqual(len(ficha["tarefas"]), 2)  # próxima tarefa e a que já existia; as dos combinados ficam em Combinados
        self.assertEqual(len(ficha["combinados"]["nos"]["abertos"]) + len(ficha["combinados"]["cliente"]["abertos"]), 5)  # 4 da reunião e 1 dos dados fictícios (27/11)
        conv = [c for c in chamar(p, "GET", "/api/caixa")[1]["grupos"][0]["conversas"] if c["cliente"] and c["cliente"]["id"] == 1]
        self.assertTrue(conv and conv[0]["rascunho"])  # rascunho, não envio
        self.assertEqual(p.con["email"].enviados, [])
        chamar(p, "POST", "/api/desfazer")
        self.assertFalse(p.reg.um("eventos", 1)["registrado"])
        self.assertEqual(p.reg.um("negocios", 1)["etapa"], "Em conversa")

    def test_campo_invalido_nao_grava_nada(self):
        p = self.p
        antes = fotografia(p)
        st, _ = chamar(p, "POST", "/api/pos/1/confirmar", {"campos": {"resumo": "ok", "tarefa": {"titulo": "", "data": ""}}, "quais": ["resumo", "tarefa"]})
        self.assertEqual(st, 400)
        self.assertEqual(fotografia(p), antes)


class TestHoje(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_plano_do_dia(self):
        h = chamar(self.p, "GET", "/api/hoje")[1]
        ids = [b["id"] for b in h["blocos"]]
        for b in ("ev-1", "pos-1", "b-emails", "b-atrasados", "b-parados-1", "b-fechar"):
            self.assertIn(b, ids)
        itens = {i["id"]: i for b in h["blocos"] for i in b["itens"]}
        # desde 11/12 a base de clientes usa o dia de exemplo (07/12): Casa Pimenta, 01/12 na base, 6 dias de atraso
        self.assertEqual(itens["c-4"]["selo"], "6 dias de atraso")
        self.assertEqual(itens["ev-1"]["estado"], "feito")  # reunião das 09:00 já passou
        clientes = [i["acao"].get("contato_id") for i in itens.values() if i["acao"]["tipo"] in ("contato", "email") and i["acao"].get("contato_id")]
        self.assertEqual(len(clientes), len(set(clientes)))  # cliente não aparece duas vezes
        self.assertNotIn("c-20", itens)  # Feira Fina pediu para não ser chamada

    def test_resultado_vira_registro(self):
        p = self.p
        n = conta(p, "atividades")
        st, r = chamar(p, "POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta"})
        self.assertEqual(st, 200, r)
        self.assertEqual(conta(p, "atividades"), n + 1)
        itens = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertEqual(itens["c-4"]["estado"], "sem_resposta")
        self.assertEqual(chamar(p, "POST", "/api/hoje", {"estados": {"inventado": "feito"}})[0], 400)

    def test_email_respondido_da_baixa_no_hoje(self):
        p = self.p
        chamar(p, "POST", "/api/caixa/1/enviar", {"corpo": "Pode sim."})
        itens = {i["id"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertEqual(itens["m-1"]["estado"], "feito")


class TestAdaptadores(unittest.TestCase):
    def test_troca_por_configuracao(self):
        p = apoio.painel(apoio.config(agenda="desligado", email="desligado"))
        self.assertIsInstance(p.con["agenda"], Desligado)
        self.assertEqual(chamar(p, "GET", "/api/caixa")[1]["grupos"][0]["conversas"], [])
        h = chamar(p, "GET", "/api/hoje")[1]
        self.assertIn("Sem acesso à agenda", [a["titulo"] for a in h["avisos"]])
        estados = {s["chave"]: s["estado"] for s in chamar(p, "GET", "/api/conexoes")[1]["sistemas"]}
        self.assertEqual(estados["agenda"], "desligado")
        self.assertEqual(estados["pedidos"], "simulado")

    def test_adaptador_real_ainda_nao_conectado(self):
        with self.assertRaises(AindaNaoConectado):
            apoio.painel(apoio.config(pedidos="bling_api"))
        c = apoio.config()
        a = conectores.carregar(dict(c, crm_externo="hubspot"), apoio.RAIZ, {})
        self.assertEqual(a["crm_externo"].estado, "desligado")

    def test_nome_desconhecido_e_recusado(self):
        with self.assertRaises(ValueError):
            conectores.carregar(apoio.config(email="gmail_de_outra_pessoa"), apoio.RAIZ, {})
        with self.assertRaises(ValueError):
            sugestoes.carregar(apoio.config(sugestoes="api_de_ia"), apoio.RAIZ, {})

    def test_reais_tem_mesma_assinatura(self):
        import importlib
        import inspect
        for tipo, (interface, nomes) in conectores.TIPOS.items():
            for nome in nomes:
                cls = importlib.import_module("conectores." + nome).Adaptador
                self.assertTrue(issubclass(cls, interface), nome)
                for metodo, f in inspect.getmembers(interface, inspect.isfunction):
                    self.assertTrue(callable(getattr(cls, metodo)), (nome, metodo))

    def test_sugestoes_por_arquivo(self):
        pasta = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(pasta, "sugestoes", "entrada"))
            boa = {"tipo": "resposta_email", "alvo": {"tipo": "conversa", "gmail_thread_id": "g-rita"}, "origem": "Agente do Claude Code",
                   "fontes": ["Conversa"], "criado_em": "2026-12-07T09:00", "conteudo": {"corpo": "Segue a tabela."}}
            with open(os.path.join(pasta, "sugestoes", "entrada", "a.json"), "w") as f:
                json.dump(boa, f)
            with open(os.path.join(pasta, "sugestoes", "entrada", "b.json"), "w") as f:
                json.dump(dict(boa, conteudo={"corpo": "CPF 123.456.789-09"}), f)
            with open(os.path.join(pasta, "sugestoes", "entrada", "c.json"), "w") as f:
                f.write("{quebrado")
            fonte = sugestoes.carregar({"sugestoes": "arquivo"}, pasta)
            lidas = fonte.listar()
            self.assertEqual(len(lidas), 1)
            self.assertEqual(len(fonte.ignorados), 2)
            p = apoio.painel(apoio.config(sugestoes="arquivo"))
            p.sug = fonte
            p.sincronizar()
            conv = chamar(p, "GET", "/api/caixa/2")[1]
            self.assertEqual(conv["sugestao"]["origem"], "Agente do Claude Code")
        finally:
            shutil.rmtree(pasta)


class TestDadosHostis(unittest.TestCase):
    def test_dado_hostil_volta_como_texto(self):
        p = apoio.painel()
        hostil = '<img src=x onerror="alert(1)"><script>alert(2)</script>'
        st, r = chamar(p, "POST", "/api/clientes/1/registrar", {"tipo": "anotacao", "texto": hostil})
        self.assertEqual(st, 200, r)
        self.assertEqual(chamar(p, "GET", "/api/clientes/1")[1]["linha"][0]["corpo"], hostil)  # a tela põe por textContent

    def test_interface_nao_monta_html_de_texto(self):
        import sys
        sys.path.insert(0, os.path.join(apoio.RAIZ, "ferramentas"))
        import montar_web
        montar_web.montar()  # falha se houver innerHTML, eval ou endereço externo
        with open(os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), encoding="utf-8") as f:
            demo = f.read()
        self.assertIsNone(montar_web.PROIBIDO.search(demo))
        for proibido in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "EventSource", "importScripts"):
            self.assertNotIn(proibido, demo)

    def test_sql_nao_aceita_tabela_estranha(self):
        p = apoio.painel()
        with self.assertRaises(ValueError):
            p.reg.todos("usuario")
        st, _ = chamar(p, "GET", "/api/clientes", consulta={"q": "'; DROP TABLE contatos; --"})
        self.assertEqual(st, 200)
        self.assertEqual(conta(p, "contatos"), 30)


if __name__ == "__main__":
    unittest.main()
