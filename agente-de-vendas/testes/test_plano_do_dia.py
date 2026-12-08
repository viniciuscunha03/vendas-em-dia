#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do plano do dia (scripts/plano_do_dia.py): regras de encaixe, prioridades e a tradução do resumo da tela.

Casos de encaixe pedidos: dia sem agenda, dia lotado, reunião no meio de um bloco, almoço, retorno vencido e horário de
trabalho customizado. Em todos, um conferidor independente garante que nenhuma sugestão cruza compromisso fixo,
almoço ou outra sugestão, nem começa antes da hora do plano. Dados fictícios.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)

import plano_do_dia as pd  # noqa: E402
import vendas_core as vc  # noqa: E402

HOJE = "2026-12-03"


def m(h):
    return pd.minutos(h)


def parado(n, dias=91, cid=None):
    cid = cid or f"C{1000 + n:04d}"
    return {"ordem": n, "motivo": "cliente parado", "contato_id": cid, "cliente": cid, "dias_sem_pedido": dias,
            "frase": f"sem pedido há {dias} dias, último pedido em 03/09/2026 de R$ 917,06, comprou 8 vezes em 12 meses"}


def lista_com(itens):
    return {"parametros": {"max_contatos_dia": 15}, "resumo": {"na_lista": len(itens)}, "lista": itens, "avisos": []}


def evento(ini, fim, titulo="Reunião Loja Teste", local="Loja"):
    return {"hora_inicio": ini, "hora_fim": fim, "titulo": titulo, "local": local, "dia_inteiro": False}


class Projeto:
    """Pasta temporária com os arquivos de entrada, como a skill grava em saidas/."""

    def __init__(self):
        self.pasta = tempfile.mkdtemp(prefix="plano-do-dia-")

    def arquivo(self, nome, dados):
        caminho = os.path.join(self.pasta, nome + ".json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False)
        return caminho

    def fechar(self):
        shutil.rmtree(self.pasta, ignore_errors=True)


def acoes(plano):
    for b in plano["blocos"]:
        for it in (b.get("itens") or [b]):
            yield b, it


def conferir_encaixe(plano):
    """Conferidor independente: devolve a lista de problemas do encaixe inicial."""
    j_ini, j_fim = m(plano["jornada"]["inicio"]), m(plano["jornada"]["fim"])
    base = max(j_ini, -(-m(plano["gerado_em"]) // 5) * 5)
    muros = [(m(b["inicio"]), m(b["fim"]), b["titulo"]) for b in plano["blocos"] if b["tipo"] == "fixo"]
    alm = plano["jornada"].get("almoco")
    if alm:
        muros.append((m(alm["inicio"]), m(alm["fim"]), "Almoço"))
    sugestoes = []
    problemas = []
    for b in plano["blocos"]:
        if b["tipo"] == "fixo":
            continue
        dur = pd.duracao_do_bloco(b)
        ini = m(b["inicio"])
        if ini % 5:
            problemas.append(f"{b['titulo']} fora do passo de 5 min")
        if dur == 0 or ini == j_fim:   # resolvido, ou não coube (a tela mostra em "Não coube hoje")
            continue
        sugestoes.append((ini, ini + dur, b["titulo"]))
    for i, (a, z, t) in enumerate(sugestoes):
        if a < base or z > j_fim:
            problemas.append(f"{t} fora da jornada ou antes da hora do plano ({pd.hh(a)})")
        for ma, mz, mt in muros:
            if a < mz and z > ma:
                problemas.append(f"{t} sobre {mt}")
        for oa, oz, ot in sugestoes[i + 1:]:
            if a < oz and z > oa:
                problemas.append(f"{t} sobre {ot}")
    ns = [it["n"] for _, it in acoes(plano)]
    if sorted(ns) != list(range(1, len(ns) + 1)):
        problemas.append(f"números de ação repetidos ou com buraco: {ns}")
    return problemas


class TesteEncaixe(unittest.TestCase):
    def setUp(self):
        self.p = Projeto()
        self.addCleanup(self.p.fechar)

    def plano(self, **kw):
        opcoes = {"hoje": HOJE, "hora": "08:40", "empresa": "Empresa Teste", "vendedor": "Bia", "jornada": "08:00-18:00",
                  "almoco": "12:00-13:00", "config": os.path.join(self.p.pasta, "sem-config.json")}
        for nome in ("lista", "resumo", "agenda", "pendencias", "mensagens", "para_saber", "placar"):
            if nome in kw:
                kw[nome] = self.p.arquivo(nome, kw[nome])
        opcoes.update(kw)
        plano = pd.montar_plano(opcoes)
        self.assertEqual(conferir_encaixe(plano), [])
        return plano

    def bloco(self, plano, bid):
        return next(b for b in plano["blocos"] if b["id"] == bid)

    def test_dia_sem_agenda(self):
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 8)]))
        self.assertFalse([b for b in plano["blocos"] if b["tipo"] == "fixo"])
        self.assertFalse([b for b in plano["blocos"] if b["categoria"] in ("preparar_reuniao", "pos_reuniao")])
        self.assertIn("Sem acesso à agenda", [a["titulo"] for a in plano["avisos"]])
        self.assertEqual(self.bloco(plano, "b-parados-1")["inicio"], "08:40")
        self.assertEqual([i["prioridade"] for i in self.bloco(plano, "b-parados-2")["itens"]], ["se_der_tempo"] * 2)
        # agenda lida e vazia: sem o aviso de falta de acesso
        plano = self.plano(lista=lista_com([parado(1)]), agenda={"eventos": []})
        self.assertNotIn("Sem acesso à agenda", [a["titulo"] for a in plano.get("avisos", [])])
        # módulo de agenda desligado: aviso, mesmo com arquivo
        plano = self.plano(lista=lista_com([parado(1)]), agenda={"eventos": [evento("10:00", "11:00")]}, sem_agenda=True)
        self.assertFalse([b for b in plano["blocos"] if b["tipo"] == "fixo"])
        self.assertIn("Sem acesso à agenda", [a["titulo"] for a in plano["avisos"]])

    def test_dia_lotado(self):
        eventos = [evento("08:00", "09:05", "Reunião A"), evento("09:30", "11:30", "Reunião B"), evento("13:00", "16:00", "Reunião C"),
                   evento("16:10", "17:00", "Reunião D")]
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 16)]), agenda={"eventos": eventos})
        p1 = self.bloco(plano, "b-parados-1")
        self.assertIn(len(p1["itens"]), (1, 2, 3, 4), "o primeiro bloco de parados encolhe para o que cabe")
        self.assertTrue(all(i["prioridade"] == "hoje" for i in p1["itens"]))
        outros = [i for b in plano["blocos"] if b["id"].startswith("b-parados-") and b is not p1 for i in b["itens"]]
        self.assertEqual(len(p1["itens"]) + len(outros), 15, "nenhum contato some: o que não cabe entra mesmo assim")
        self.assertTrue(all(i["prioridade"] == "se_der_tempo" for i in outros))
        fora = [b for b in plano["blocos"] if b["tipo"] != "fixo" and b["inicio"] == "18:00"]
        self.assertTrue(fora, "o que não cabe fica no fim da jornada, para a tela mostrar em Não coube hoje")
        self.assertTrue([a for a in plano["avisos"] if "não coube" in a["titulo"] or "não couberam" in a["titulo"]])
        # dia tomado inteiro: nenhum contato cabe, todos entram como "se der tempo", no fim
        eventos[1], eventos[3] = evento("09:30", "11:55", "Reunião B"), evento("16:10", "17:25", "Reunião D")
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 16)]), agenda={"eventos": eventos})
        self.assertFalse([b for b in plano["blocos"] if b["id"] == "b-parados-1"])
        contatos = [i for b in plano["blocos"] if b["categoria"] == "cliente_parado" for i in b["itens"]]
        self.assertEqual(len(contatos), 15)
        self.assertTrue(all(i["prioridade"] == "se_der_tempo" for i in contatos))
        self.assertTrue(all(b["inicio"] == "18:00" for b in plano["blocos"] if b["categoria"] == "cliente_parado"))

    def test_reuniao_no_meio_de_um_bloco(self):
        # das 08:40 às 09:10 cabem 30 min, mas a reunião das 09:00 corta o meio: o bloco não é dividido
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 6)]), agenda={"eventos": [evento("09:00", "09:30")]})
        p1 = self.bloco(plano, "b-parados-1")
        self.assertEqual(len(p1["itens"]), 5)
        self.assertGreaterEqual(m(p1["inicio"]), m("09:40"))
        prep = self.bloco(plano, "b-prep-1")
        self.assertLessEqual(m(prep["inicio"]) + 15, m("09:00"), "preparar termina antes da reunião")
        self.assertEqual(prep["ate"], "09:00")
        pos = self.bloco(plano, "b-pos-1")
        self.assertEqual(pos["inicio"], "09:30", "registrar a reunião começa no fim dela")
        fixo = self.bloco(plano, "f-1")
        self.assertEqual((fixo["inicio"], fixo["fim"], fixo["tipo"], fixo["categoria"]), ("09:00", "09:30", "fixo", "reuniao"))
        # ligação: preparar de 10 min, sem bloco de registrar
        plano = self.plano(agenda={"eventos": [evento("14:30", "15:00", "Ligação Loja Teste", "")]})
        self.assertEqual(self.bloco(plano, "f-1")["categoria"], "ligacao")
        self.assertEqual(self.bloco(plano, "b-prep-1")["duracao_min"], 10)
        self.assertFalse([b for b in plano["blocos"] if b["categoria"] == "pos_reuniao"])

    def test_almoco(self):
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 6)]), hora="11:45")
        p1 = self.bloco(plano, "b-parados-1")
        self.assertEqual(p1["inicio"], "13:00", "bloco de 30 min às 11:45 cruzaria o almoço: vai para depois dele")
        self.assertEqual(plano["jornada"]["almoco"], {"inicio": "12:00", "fim": "13:00"})
        plano = self.plano(lista=lista_com([parado(1)]), hora="11:45")
        self.assertEqual(self.bloco(plano, "b-parados-1")["inicio"], "11:45", "bloco de 10 min cabe antes do almoço")

    def test_retorno_vencido(self):
        resumo = {"retornos_vencidos": [{"contato_id": "C0093", "cliente": "C0093", "data_proximo_contato": "2026-12-01",
                                         "proximo_passo": "Chamar no começo de dezembro", "dias_de_atraso": 2}],
                  "retornos_de_hoje": [{"contato_id": "C0094", "cliente": "C0094", "data_proximo_contato": HOJE,
                                        "proximo_passo": "Mandar a tabela nova"}]}
        lista = lista_com([{"ordem": 1, "motivo": "retorno combinado", "contato_id": "C0093", "cliente": "C0093",
                            "frase": "retorno combinado para 01/12/2026, vencido há 2 dias; sem pedido há 170 dias, comprou 5 vezes em 12 meses",
                            "dias_de_atraso_do_retorno": 2}, parado(2)])
        mensagens = {"mensagens": [{"contato_id": "C0093", "cliente": "C0093", "texto": "Oi, {nome}, tudo bem?"}]}
        plano = self.plano(lista=lista, resumo=resumo, mensagens=mensagens)
        venc = self.bloco(plano, "b-atrasados")
        it = venc["itens"][0]
        self.assertEqual((it["n"], it["prioridade"], it["selo"], it["motivo"]), (1, "urgente", "2 dias de atraso", "Retorno combinado para 01/12"))
        self.assertEqual(venc["inicio"], "08:40", "o retorno vencido vem primeiro, na hora do plano")
        self.assertEqual(it["detalhe"]["combinado"], "Chamar no começo de dezembro")
        self.assertEqual(it["detalhe"]["historico"], "Sem pedido há 170 dias, comprou 5 vezes em 12 meses.")
        self.assertEqual(it["mensagem"]["texto"], "Oi, {nome}, tudo bem?", "o marcador fica: o nome entra só na tela")
        self.assertEqual(len(venc["itens"]), 1, "o mesmo cliente não aparece duas vezes")
        hoje = self.bloco(plano, "b-retorno-hoje")["itens"][0]
        self.assertEqual((hoje["prioridade"], hoje["motivo"]), ("hoje", "Mandar a tabela nova"))
        self.assertLess(m(venc["inicio"]), m(self.bloco(plano, "b-retorno-hoje")["inicio"]))
        # combinado nosso vencido, das fichas
        pend = {"itens": [{"contato_id": "C0200", "cliente": "C0200", "codigo": "c01", "texto": "Enviar a tabela nova", "quem_deve": "nós",
                           "prazo": "2026-12-01", "situacao": "vencido", "dias_de_atraso": 2},
                          {"contato_id": "C0201", "cliente": "C0201", "codigo": "c02", "texto": "Ligar", "quem_deve": "cliente",
                           "prazo": "2026-12-01", "situacao": "vencido", "dias_de_atraso": 2}]}
        plano = self.plano(pendencias=pend)
        comb = self.bloco(plano, "b-combinados-atrasados")["itens"]
        self.assertEqual([(c["id"], c["prioridade"], c["selo"]) for c in comb], [("kc01-C0200", "urgente", "2 dias de atraso")])

    def test_horario_de_trabalho_customizado(self):
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 6)]), jornada="09:30-15:00", almoco="sem", hora="08:00")
        self.assertEqual(plano["jornada"], {"inicio": "09:30", "fim": "15:00"})
        self.assertEqual(self.bloco(plano, "b-parados-1")["inicio"], "09:30", "nada antes do começo da jornada")
        self.assertEqual(self.bloco(plano, "b-fechar")["inicio"], "14:30", "fechar o dia 30 min antes do fim")
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 6)]), jornada="08:30 às 17:30", almoco="11:30-12:00", hora="11:20")
        self.assertEqual(plano["jornada"]["almoco"], {"inicio": "11:30", "fim": "12:00"})
        self.assertEqual(self.bloco(plano, "b-parados-1")["inicio"], "12:00")
        self.assertEqual(self.bloco(plano, "b-fechar")["inicio"], "17:00")
        # sem horário da ficha: o padrão, com aviso
        p = Projeto()
        self.addCleanup(p.fechar)
        plano = pd.montar_plano({"hoje": HOJE, "hora": "08:40", "config": os.path.join(p.pasta, "x.json")})
        self.assertEqual(plano["jornada"], {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}})
        self.assertIn("Horário de trabalho padrão", [a["titulo"] for a in plano["avisos"]])
        with self.assertRaises(vc.ErroVendas):
            pd.montar_plano({"hoje": HOJE, "hora": "08:40", "jornada": "18:00-08:00"})

    def test_plano_de_novo_no_meio_do_dia_marca_o_que_ja_foi_registrado(self):
        resumo = {"contatos_do_periodo": [{"contato_id": "C1001", "cliente": "C1001", "data_contato": HOJE, "respondeu": "sim"},
                                          {"contato_id": "C1002", "cliente": "C1002", "data_contato": HOJE, "respondeu": "não"}]}
        plano = self.plano(lista=lista_com([parado(i) for i in range(1, 4)]), resumo=resumo, hora="14:00")
        estados = {it["id"]: it.get("estado", "pendente") for _, it in acoes(plano)}
        self.assertEqual((estados["c-C1001"], estados["c-C1002"], estados["c-C1003"]), ("feito", "sem_resposta", "pendente"))

    def test_sem_documento_e_numeros_do_mes_como_vieram(self):
        lista = lista_com([dict(parado(1), cliente="Loja 11.222.333/0001-44", numeroDocumento="11.222.333/0001-44")])
        placar = {"periodo": {"inicio": "2026-11-01", "fim": "2026-11-30"}, "comparacoes": {"partida": {"referencia": "2026-09-30"}},
                  "indicadores": {"clientes_ativos": {"rotulo": "Clientes ativos", "valor": 137, "unidade": "clientes", "definicao": "Def.",
                                                      "partida": {"antes": 118, "depois": 137, "diferenca": 19}},
                                  "taxa": {"rotulo": "Taxa", "valor": 76.5, "unidade": "%"}}}
        plano = self.plano(lista=lista, placar=placar, numeros="clientes_ativos,taxa")
        texto = json.dumps(plano, ensure_ascii=False)
        self.assertNotIn("11.222.333/0001-44", texto)
        self.assertNotIn("numeroDocumento", texto)
        self.assertIn("Documento omitido", [a["titulo"] for a in plano["avisos"]])
        nm = plano["numeros_do_mes"]
        self.assertEqual(nm["titulo"], "Números de novembro")
        self.assertEqual([(n["valor"], n["comparacao"]) for n in nm["numeros"]],
                         [("137", "Partida em 30/09/2026: 118. Diferença: +19."), ("76,5%", "A medição de partida ainda não foi guardada.")])

    def test_entrada_quebrada_vira_aviso(self):
        caminho = os.path.join(self.p.pasta, "quebrada.json")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        plano = pd.montar_plano({"hoje": HOJE, "hora": "08:40", "lista": caminho, "agenda": os.path.join(self.p.pasta, "nao-existe.json")})
        titulos = [a["titulo"] for a in plano["avisos"]]
        self.assertIn("Arquivo de lista do dia com problema", titulos)
        self.assertIn("Faltou o arquivo de agenda", titulos)
        self.assertEqual(conferir_encaixe(plano), [])


class TesteTraduzir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Projeto()
        resumo = {"retornos_vencidos": [{"contato_id": "C0093", "cliente": "C0093", "data_proximo_contato": "2026-12-01", "dias_de_atraso": 2}]}
        lista = lista_com([parado(1), {"ordem": 2, "motivo": "proposta em aberto", "contato_id": "C0117", "cliente": "C0117",
                                        "proposta_dias_em_aberto": 28, "frase": "proposta de R$ 4.100,00 em aberto há 28 dias"}])
        cls.plano = pd.montar_plano({"hoje": HOJE, "hora": "08:40", "vendedor": "Bia", "jornada": "08:00-18:00",
                                     "lista": cls.p.arquivo("lista", lista), "resumo": cls.p.arquivo("resumo", resumo),
                                     "agenda": cls.p.arquivo("agenda", {"eventos": [evento("10:00", "11:00")]})})
        cls.por_id = {it["id"]: it["n"] for _, it in acoes(cls.plano)}

    @classmethod
    def tearDownClass(cls):
        cls.p.fechar()

    def test_resumo_completo(self):
        n = self.por_id
        texto = (f"Resumo do meu dia, 03/12, plano das 08:40, Bia.\nFeitos: {n['c-C0093']}, {n['f-1']}.\n"
                 f"Sem resposta: {n['c-C1001']}.\nAdiados para amanhã: {n['c-C0117']}.\nAinda pendentes: {n['b-fechar']}.")
        r = pd.traduzir(self.plano, texto)
        self.assertTrue(r["confere"], r["observacoes"])
        por_n = {a["n"]: a for a in r["acoes"]}
        a = por_n[n["c-C0093"]]
        self.assertEqual((a["contato_id"], a["motivo_do_registro"], a["resultado"], a["tipo"]), ("C0093", "retorno combinado", "feito", "contato"))
        self.assertIn("a confirmar", a["respondeu"])
        s = por_n[n["c-C1001"]]
        self.assertEqual((s["contato_id"], s["motivo_do_registro"], s["respondeu"]), ("C1001", "cliente parado", "não"))
        am = por_n[n["c-C0117"]]
        self.assertEqual((am["motivo_do_registro"], am["resultado"]), ("proposta em aberto", "amanha"))
        self.assertIn("04/12/2026", am["o_que_fazer"])
        self.assertEqual(por_n[n["f-1"]]["tipo"], "acao")
        self.assertEqual(r["proximo_dia_util"], "2026-12-04")

    def test_formato_curto_sem_cabecalho(self):
        r = pd.traduzir(self.plano, "Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2.")
        self.assertTrue(r["confere"])
        self.assertEqual([(a["n"], a["resultado"]) for a in r["acoes"]], [(1, "feito"), (2, "amanha"), (3, "feito"), (4, "sem_resposta")])
        self.assertIn("sem a primeira linha", r["observacoes"][0])

    def test_plano_de_outra_hora_nao_confere(self):
        r = pd.traduzir(self.plano, "Resumo do meu dia, 03/12, plano das 09:15, Bia.\nFeitos: 1.")
        self.assertFalse(r["confere"])
        self.assertIn("Peça um resumo novo", r["observacoes"][0])
        r = pd.traduzir(self.plano, "Feitos: 1, 99.")
        self.assertFalse(r["confere"])
        self.assertEqual(r["numeros_desconhecidos"], [99])
        self.assertFalse(pd.traduzir(self.plano, "nada aqui")["confere"])

    def test_linha_de_comando(self):
        caminho = self.p.arquivo("plano", self.plano)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "plano_do_dia.py"), "traduzir", "--plano", caminho, "--texto", "Feitos: 1."],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["acoes"][0]["n"], 1)
        saida = os.path.join(self.p.pasta, "plano-cli.json")
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "plano_do_dia.py"), "montar", "--hoje", HOJE, "--hora", "08:40",
                            "--jornada", "08:00-18:00", "--lista", os.path.join(self.p.pasta, "lista.json"), "--saida", saida],
                           capture_output=True, text=True, encoding="utf-8", cwd=self.p.pasta)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Agora: ação 1", p.stdout)
        with open(saida, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["versao"], 1)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "plano_do_dia.py"), "montar", "--hoje", "ontem", "--hora", "8"],
                           capture_output=True, text=True, encoding="utf-8", cwd=self.p.pasta)
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
