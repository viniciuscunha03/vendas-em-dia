"""Reuniões e combinados: leitura dos arquivos de transcrição, consentimento, apagar de vez, adaptador por arquivo,
combinados que viram tarefa, agenda e cobrança só na confirmação, cumprido em todas as vistas, Desfazer e texto hostil."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime

from testes import apoio
from testes.apoio import chamar
from servidor import transcricao as tr
from servidor.util import Erro

EXEMPLOS = os.path.join(apoio.RAIZ, "testes", "exemplos")


def ler(nome):
    with open(os.path.join(EXEMPLOS, nome), "rb") as f:
        return f.read()


def conta(p, tabela):
    return p.reg.db.execute("SELECT COUNT(*) FROM %s" % tabela).fetchone()[0]


def com_transcricao(p, eid=1, nome="aurora-2026-12-07.vtt"):
    st, r = chamar(p, "POST", "/api/reunioes/%d/transcricao" % eid, {"origem": "pasta", "nome": nome, "consentimento": True})
    assert st == 200, r


def sugestao_pronta(p, eid=1, nome="aurora-2026-12-07.vtt"):
    com_transcricao(p, eid, nome)
    st, r = chamar(p, "POST", "/api/reunioes/%d/analisar" % eid)
    assert st == 200, r
    return chamar(p, "GET", "/api/pos/%d" % eid)[1]


class TestLeituraDeArquivos(unittest.TestCase):
    ESPERADO = [("Bia", "Bom dia, Renata! Posso gravar a conversa?"), ("Renata Prado", "Pode, sim.")]

    def confere(self, nome, com_hora):
        formato, falas = tr.converter_arquivo(nome, ler(nome))
        self.assertEqual(formato, nome.rsplit(".", 1)[1])
        com_falante = [f for f in falas if f["falante"]]
        self.assertEqual([(f["falante"], f["texto"]) for f in com_falante[:2]], self.ESPERADO, nome)
        self.assertTrue(com_falante[2]["texto"].startswith("Mando o catálogo da linha de presentes até"), nome)
        self.assertEqual([f["id"] for f in falas], ["f%d" % (i + 1) for i in range(len(falas))])
        if com_hora:
            self.assertEqual([f["inicio"] for f in falas], ["00:00:02", "00:00:06", "00:00:09"])

    def test_vtt(self):
        self.confere("exemplo.vtt", True)

    def test_srt(self):
        self.confere("exemplo.srt", True)

    def test_txt(self):
        self.confere("exemplo.txt", True)

    def test_md(self):
        self.confere("exemplo.md", False)
        falas = tr.converter_arquivo("exemplo.md", ler("exemplo.md"))[1]
        self.assertNotIn("*", json.dumps(falas, ensure_ascii=False))

    def test_docx_sem_biblioteca(self):
        self.confere("exemplo.docx", False)
        self.assertIn("sexta & sábado", tr.converter_arquivo("exemplo.docx", ler("exemplo.docx"))[1][-1]["texto"])

    def test_arquivos_recusados(self):
        for nome, dados in (("reuniao.mp3", b"ID3"), ("reuniao.pdf", b"%PDF"), ("vazio.txt", b"  "), ("quebrado.docx", b"PK nada")):
            with self.assertRaises(Erro, msg=nome):
                tr.converter_arquivo(nome, dados)
        with self.assertRaises(Erro):
            tr.converter_arquivo("grande.txt", b"a" * (tr.LIMITE_BYTES + 1))

    def test_documento_dito_na_reuniao_nao_e_guardado(self):
        falas = tr.converter_texto_bruto("Bia: anota o CPF 123.456.789-09 dela", "txt")
        self.assertNotIn("123.456", falas[0]["texto"])
        self.assertIn("[documento omitido]", falas[0]["texto"])

    def test_trecho_por_fala_e_por_horario(self):
        falas = tr.converter_arquivo("exemplo.vtt", ler("exemplo.vtt"))[1]
        self.assertEqual(tr.resolver_trecho(falas, {"fala": "f2"}), ["f2"])
        self.assertEqual(tr.resolver_trecho(falas, {"fala": "f99"}), [])
        self.assertEqual(tr.resolver_trecho(falas, {"inicio": "00:00:10", "fim": "00:00:12"}), ["f3"])
        self.assertEqual(tr.resolver_trecho(falas, {"inicio": "00:00:05", "fim": "00:00:07"}), ["f1", "f2"])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_mesma_leitura_no_javascript(self):
        """A demonstração lê os arquivos do mesmo jeito (inclusive o .docx, descompactado no próprio navegador)."""
        with open(os.path.join(apoio.RAIZ, "dados", "ficticios.json"), encoding="utf-8") as f:
            fic = json.load(f)
        casos = [(n, base64.b64encode(ler(n)).decode()) for n in sorted(os.listdir(EXEMPLOS))]
        casos += [(a["nome"], base64.b64encode(a["conteudo"].encode()).decode()) for a in fic["reunioes_entrada"]]
        codigo = """
var fs = require("fs"), path = require("path"), raiz = process.argv[1];
global.window = { DADOS_FICTICIOS: JSON.parse(fs.readFileSync(path.join(raiz, "dados", "ficticios.json"), "utf8")),
  DESCRICOES_CONEXOES: JSON.parse(fs.readFileSync(path.join(raiz, "conectores", "descricoes.json"), "utf8")), console: console };
require(path.join(raiz, "web", "demo", "backend-demo.js"));
var TR = window.BackendDemo.transcricao, casos = JSON.parse(fs.readFileSync(0, "utf8"));
Promise.all(casos.map(function (c) {
  var b = TR.deBase64(c[1]);
  var antes = /docx$/.test(c[0]) ? TR.lerDocx(b) : Promise.resolve(undefined);
  return antes.then(function (t) { return TR.arquivo(c[0], b, t); });
})).then(function (r) { process.stdout.write(JSON.stringify(r)); }, function (e) { console.error(e); process.exit(1); });
"""
        saida = subprocess.run(["node", "-e", codigo, apoio.RAIZ], input=json.dumps(casos), capture_output=True, text=True, timeout=60)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        js = json.loads(saida.stdout)
        for (nome, b64), j in zip(casos, js):
            self.assertEqual(list(tr.converter_arquivo(nome, base64.b64decode(b64))), j, nome)


class TestTranscricao(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_sem_consentimento_nao_guarda(self):
        antes = conta(self.p, "transcricoes")
        for c in ({}, {"consentimento": False}, {"consentimento": "sim"}):
            st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", dict({"origem": "colado", "texto": "Bia: oi"}, **c))
            self.assertEqual(st, 400)
            self.assertIn("concordaram com a gravação", r["erro"])
        self.assertEqual(conta(self.p, "transcricoes"), antes)
        self.assertEqual(len(chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]), 2)  # nada saiu da pasta

    def test_tres_caminhos_e_estados(self):
        p = self.p
        self.assertEqual(chamar(p, "GET", "/api/reunioes/1")[1]["estado"], "sem")
        st, r = chamar(p, "POST", "/api/reunioes/1/transcricao", {"origem": "arquivo", "nome": "exemplo.docx",
                                                                  "conteudo": base64.b64encode(ler("exemplo.docx")).decode(), "consentimento": True})
        self.assertEqual(st, 200, r)
        r = chamar(p, "GET", "/api/reunioes/1")[1]
        self.assertEqual((r["estado"], r["estado_rotulo"]), ("recebida", "Transcrição recebida"))
        self.assertIn("Os participantes concordaram com a gravação", r["transcricao"]["consentimento"])
        st, _ = chamar(p, "POST", "/api/reunioes/6/transcricao", {"origem": "colado", "texto": "Bia: oi\nSérgio Alves: oi", "consentimento": True})
        self.assertEqual(st, 200)
        self.assertEqual(chamar(p, "GET", "/api/reunioes/6/transcricao")[1]["falantes"][0], {"nome": "Bia", "cor": 0, "lado": "nos"})
        self.assertEqual(chamar(p, "POST", "/api/reunioes/3/transcricao", {"origem": "colado", "texto": "x", "consentimento": True})[0], 400)  # ainda não aconteceu
        chamar(p, "POST", "/api/reunioes/1/analisar")
        self.assertEqual(chamar(p, "GET", "/api/reunioes/1")[1]["estado"], "sugestao")

    def test_analisando_mostra_privacidade(self):
        p = apoio.painel(apoio.config(atraso_analise=3600))
        com_transcricao(p)
        chamar(p, "POST", "/api/reunioes/1/analisar")
        r = chamar(p, "GET", "/api/reunioes/1")[1]
        self.assertEqual(r["estado"], "analisando")
        self.assertIn("lido pelo assistente de IA", r["privacidade"])
        self.assertIn("o painel tira o nome, o telefone e o e-mail do cliente que reconhecer. Apelido, endereço e outros nomes da conversa passam por ele", r["privacidade"])  # tarefa 1 (17/12): modo protegido
        ia = {s["chave"]: s["ia"] for s in chamar(p, "GET", "/api/conexoes")[1]["sistemas"]}["sugestoes"]
        self.assertIn("transcrição", ia)

    def test_apagar_apaga_mesmo(self):
        pasta = tempfile.mkdtemp()
        db = os.path.join(pasta, "painel.db")
        try:
            from servidor.montar import montar
            p = montar(config=apoio.config(pasta_reunioes=os.path.join(pasta, "reunioes"), atraso_analise=0), caminho_db=db, relogio=apoio.RELOGIO)
            marca = "Fala-secreta-QWZ-%d" % os.getpid()
            chamar(p, "POST", "/api/reunioes/6/transcricao", {"origem": "colado", "texto": "Bia: %s\nSérgio Alves: ok" % marca, "consentimento": True})
            com_transcricao(p, 1)
            chamar(p, "POST", "/api/reunioes/1/analisar")
            processada = os.listdir(os.path.join(pasta, "reunioes", "processadas"))
            self.assertEqual(len(processada), 1)
            for eid in (6, 1):
                st, r = chamar(p, "POST", "/api/reunioes/%d/transcricao/apagar" % eid)
                self.assertEqual((st, r["desfazer"]), (200, False))
            self.assertEqual(conta(p, "transcricoes"), 0)
            self.assertIsNone(chamar(p, "GET", "/api/pos/1")[1]["sugestao"])  # a sugestão tirada da conversa sai junto
            self.assertEqual(os.listdir(os.path.join(pasta, "reunioes", "processadas")), [])
            # o Desfazer não traz de volta e o diário não guarda cópia
            chamar(p, "POST", "/api/desfazer")
            self.assertEqual(conta(p, "transcricoes"), 0)
            self.assertEqual(p.reg.db.execute("SELECT COUNT(*) FROM diario WHERE antes LIKE ?", ("%" + marca + "%",)).fetchone()[0], 0)
            p.reg.db.close()
            with open(db, "rb") as f:
                self.assertNotIn(marca.encode(), f.read())  # nem nas páginas livres do arquivo
        finally:
            shutil.rmtree(pasta)

    def test_desfazer_adicionar_devolve_o_arquivo(self):
        com_transcricao(self.p)
        self.assertEqual(len(chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]), 1)
        chamar(self.p, "POST", "/api/desfazer")
        self.assertEqual(len(chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]), 2)
        self.assertEqual(conta(self.p, "transcricoes"), 0)

    def test_pasta_nao_sai_da_entrada(self):
        for nome in ("../ficticios.json", "/etc/passwd", ".oculto.txt", "nao-existe.txt"):
            st, _ = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": nome, "consentimento": True})
            self.assertIn(st, (400, 404), nome)

    def test_transcricao_hostil_volta_como_texto(self):
        # tags somem na leitura (como em transcricao.py); o que vem escapado volta como texto e a tela põe por textContent
        hostil = '&lt;img src=x onerror="window.__xss=1"&gt; <script>alert(2)</script>'
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao",
                       {"origem": "colado", "texto": "Marta Lins: %s\nBia: ok" % hostil, "consentimento": True})
        self.assertEqual(st, 200, r)
        falas = chamar(self.p, "GET", "/api/reunioes/1/transcricao")[1]["falas"]
        self.assertEqual(falas[0]["falante"], "Marta Lins")
        self.assertIn('<img src=x onerror="window.__xss=1">', falas[0]["texto"])
        self.assertNotIn("<script>", falas[0]["texto"])


class TestAdaptadorArquivo(unittest.TestCase):
    def test_pedido_e_resposta(self):
        raiz = tempfile.mkdtemp()
        try:
            import sugestoes
            cfg = apoio.config(sugestoes="arquivo", pasta_reunioes=os.path.join(raiz, "reunioes"))
            p = apoio.painel(cfg)
            p.sug = sugestoes.carregar(cfg, raiz)
            com_transcricao(p)
            st, r = chamar(p, "POST", "/api/reunioes/1/analisar")
            self.assertEqual(st, 200, r)
            codigo = r["codigo"]
            self.assertRegex(codigo, r"^R1-20261207T1040$")
            with open(os.path.join(raiz, "sugestoes", "pedidos", codigo + ".json"), encoding="utf-8") as f:
                pedido = json.load(f)
            self.assertEqual(pedido["formato"], "vendas-em-dia/pedido-analise@1")
            self.assertEqual(pedido["reuniao"]["evento_id"], 1)
            self.assertEqual(pedido["reuniao"]["cliente"]["codigo"], "C0001")
            self.assertEqual(pedido["transcricao"]["caminho"], "reunioes/analise/%s.txt" % codigo)
            self.assertEqual(pedido["responder_em"], "sugestoes/entrada/%s.json" % codigo)
            with open(os.path.join(raiz, "reunioes", "analise", codigo + ".txt"), encoding="utf-8") as f:
                linhas = f.read().splitlines()
            self.assertTrue(linhas[0].startswith("f1 [00:00:04] Bia: "), linhas[0])
            self.assertEqual(chamar(p, "GET", "/api/reunioes/1")[1]["estado"], "analisando")
            # o agente responde em sugestoes/entrada/, com o trecho de origem de cada item
            resposta = {"tipo": "pos_reuniao", "pedido": codigo, "alvo": {"tipo": "evento", "google_event_id": "e-aurora"},
                        "origem": "Agente do Claude Code", "fontes": ["Transcrição da reunião"], "criado_em": "2026-12-07T10:45",
                        "conteudo": {"resumo": "Resumo.", "quer": "Tabela nova.", "quer_itens": [{"texto": "Tabela nova", "trecho": {"fala": "f20"}}],
                                     "objecoes": "", "combinados": [{"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a lista do estoque",
                                                                     "data": "2026-12-09", "trecho": {"inicio": "00:05:53", "fim": "00:06:00"}}],
                                     "etapa": "Proposta enviada", "tarefa": {"titulo": "Enviar tabela", "data": "2026-12-09"},
                                     "email": {"assunto": "Tabela", "corpo": "Oi"}}}
            os.makedirs(os.path.join(raiz, "sugestoes", "entrada"), exist_ok=True)
            with open(os.path.join(raiz, "sugestoes", "entrada", codigo + ".json"), "w", encoding="utf-8") as f:
                json.dump(resposta, f, ensure_ascii=False)
            with open(os.path.join(raiz, "sugestoes", "entrada", "falso.json"), "w", encoding="utf-8") as f:
                json.dump(dict(resposta, pedido="../../etc"), f)
            self.assertEqual(chamar(p, "GET", "/api/reunioes/1")[1]["estado"], "sugestao")
            itens = chamar(p, "GET", "/api/reunioes/1/transcricao")[1]["itens"]
            self.assertEqual([(i["tipo"], i["falas"]) for i in itens], [("combinado", ["f24"]), ("pedido", ["f20"])])
            self.assertIn(("falso.json", "fora do formato"), p.sug.ignorados)
            # Desfazer de um pedido tira o arquivo do pedido e a cópia da transcrição
            p2 = apoio.painel(cfg)
            p2.sug = p.sug
            com_transcricao(p2, 6, "mercado-sol-2026-12-04.txt")
            c2 = chamar(p2, "POST", "/api/reunioes/6/analisar")[1]["codigo"]
            self.assertTrue(os.path.exists(os.path.join(raiz, "sugestoes", "pedidos", c2 + ".json")))
            chamar(p2, "POST", "/api/desfazer")
            self.assertFalse(os.path.exists(os.path.join(raiz, "sugestoes", "pedidos", c2 + ".json")))
            self.assertFalse(os.path.exists(os.path.join(raiz, "reunioes", "analise", c2 + ".txt")))
        finally:
            shutil.rmtree(raiz)


class TestCombinados(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def confirmar(self, pos):
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": pos["sugestao"]["conteudo"], "quais": pos["campos"], "encerrar": True})
        self.assertEqual(st, 200, r)
        return r

    def test_sugestao_traz_trecho_e_proposta_sem_gravar(self):
        p = self.p
        antes = {t: conta(p, t) for t in ("atividades", "eventos", "combinados")}
        ag_antes = len(p.con["agenda"]._eventos)
        pos = sugestao_pronta(p)
        c = pos["sugestao"]["conteudo"]
        self.assertEqual([x["tipo"] for x in c["combinados"]], ["bloco", "tarefa", "aguardando", "reuniao"])
        self.assertTrue(all(x["falas"] for x in c["combinados"]))
        self.assertEqual(c["combinados"][0]["agenda"], {"data": "2026-12-07", "inicio": "11:00", "fim": "11:45"})  # primeiro livre antes do prazo
        self.assertEqual(c["combinados"][3]["agenda"], {"data": "2026-12-14", "inicio": "10:00", "fim": "10:30"})
        self.assertEqual(c["quer_itens"][0]["falas"], ["f12"])
        self.assertEqual({t: conta(p, t) for t in antes}, antes)
        self.assertEqual(len(p.con["agenda"]._eventos), ag_antes)

    def test_confirmar_cria_tudo_de_uma_vez_e_desfazer_volta(self):
        p = self.p
        antes = {t: conta(p, t) for t in ("atividades", "eventos", "combinados", "associacoes")}
        ag_antes = len(p.con["agenda"]._eventos)
        r = self.confirmar(sugestao_pronta(p))
        self.assertEqual(r["criado"]["frase"], "3 tarefas, 2 eventos na agenda, 1 cobrança em 10/12")
        self.assertEqual(sorted(r["criado"]["proxima"]), ["data", "titulo"])  # a terceira tarefa, que não é combinado, também aparece na tela
        self.assertEqual(r["mensagem"], "Reunião registrada: 3 tarefas, 2 eventos na agenda, 1 cobrança em 10/12")
        self.assertEqual(conta(p, "combinados"), 5)  # 4 da reunião e 1 dos dados fictícios
        self.assertEqual(len(p.con["agenda"]._eventos), ag_antes + 2)
        reu = [e for e in p.con["agenda"]._eventos.values() if e["titulo"] == "Reunião para fechar o pedido de dezembro"][0]
        self.assertEqual(reu["participantes"], [])  # o convite só sai com Enviar
        ev = p.reg.achar("eventos", titulo="Reunião para fechar o pedido de dezembro")
        self.assertEqual(ev["convite"], "rascunho")
        bloco = p.reg.achar("eventos", titulo="Reservado: Montar a tabela nova com a sugestão de itens")
        self.assertEqual((bloco["tipo"], bloco["inicio"]), ("bloco", "2026-12-07T11:00"))
        chamar(p, "POST", "/api/agenda/%d/convite" % ev["id"])
        self.assertEqual(reu["participantes"], ["marta@emporioaurora.example"])
        chamar(p, "POST", "/api/desfazer")  # desfaz o convite
        self.assertEqual(reu["participantes"], [])
        chamar(p, "POST", "/api/desfazer")  # desfaz a reunião registrada inteira
        self.assertEqual({t: conta(p, t) for t in antes}, antes)
        self.assertEqual(len(p.con["agenda"]._eventos), ag_antes)
        self.assertFalse(p.reg.um("eventos", 1)["registrado"])

    def test_onde_aparecem(self):
        p = self.p
        self.confirmar(sugestao_pronta(p))
        # Hoje: tarefa com a origem em uma linha e o tempo reservado na agenda do dia
        h = chamar(p, "GET", "/api/hoje")[1]
        blocos = {b["id"]: b for b in h["blocos"]}
        bloco = [b for b in h["blocos"] if b["titulo"].startswith("Reservado:")]
        self.assertEqual(len(bloco), 1)
        self.assertEqual(bloco[0]["tipo"], "fixo")
        self.assertNotIn("b-cobrar", blocos)
        # Agenda: o bloco hoje e a reunião no dia 14
        ag = chamar(p, "GET", "/api/agenda", consulta={"inicio": "2026-12-07", "dias": "7"})[1]
        tipos = [(e["titulo"], e["tipo"], e["convite"]) for d in ag["dias"] for e in d["eventos"]]
        self.assertIn(("Reservado: Montar a tabela nova com a sugestão de itens", "bloco", ""), tipos)
        ag14 = chamar(p, "GET", "/api/agenda", consulta={"inicio": "2026-12-14", "dias": "1"})[1]
        self.assertEqual(ag14["dias"][0]["eventos"][0]["convite"], "rascunho")
        # ficha: Combinados separados entre Nós e Cliente, e a próxima reunião em destaque
        f = chamar(p, "GET", "/api/clientes/1")[1]
        self.assertEqual([c["texto"] for c in f["combinados"]["cliente"]["abertos"]], ["Mandar a lista do estoque atual"])
        self.assertEqual(len(f["combinados"]["nos"]["abertos"]), 4)  # 3 da reunião e o de 27/11
        self.assertEqual(f["proxima_reuniao"]["data_rotulo"], "Seg, 14 dez")
        self.assertNotIn("Mandar fotos dos potes com tampa dourada", [t["titulo"] for t in f["tarefas"]])  # não aparece duas vezes
        # funil: próximo passo do negócio
        neg = [n for e in chamar(p, "GET", "/api/funil")[1]["etapas"] for n in e["negocios"] if n["id"] == 1][0]
        self.assertEqual(neg["proximo"], "Mandar fotos dos potes com tampa dourada, até 8/12")
        # reunião: o que foi decidido; e o preparo da próxima mostra os abertos dos dois lados
        self.assertEqual(len(chamar(p, "GET", "/api/reunioes/1")[1]["decididos"]), 4)
        prox = [x for x in chamar(p, "GET", "/api/reunioes")[1]["proximas"] if x["cliente"]["id"] == 1][0]
        prep = chamar(p, "GET", "/api/reunioes/%d" % prox["id"])[1]
        self.assertEqual(len(prep["abertos"]["cliente"]["abertos"]), 1)
        self.assertEqual(len(prep["abertos"]["nos"]["abertos"]), 4)  # inclui o de 27/11, sem prazo

    def test_tarefa_no_dia_certo_com_origem(self):
        p = self.p
        self.confirmar(sugestao_pronta(p))
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        its = {i["titulo"]: i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"]}
        self.assertEqual(its["Mandar fotos dos potes com tampa dourada"]["motivo"], "Reunião Empório Aurora, 7/12")

    def test_cobranca_no_dia_seguinte_ao_prazo(self):
        p = self.p
        self.confirmar(sugestao_pronta(p))

        def cobrancas():
            return [i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-cobrar" for i in b["itens"]]
        for dias in (0, 1, 2):  # até o prazo (9/12), nada
            chamar(p, "POST", "/api/relogio", {"dias": dias})
            self.assertEqual(cobrancas(), [], dias)
        chamar(p, "POST", "/api/relogio", {"dias": 3})  # 10/12
        cob = cobrancas()
        self.assertEqual(len(cob), 1)
        self.assertEqual(cob[0]["titulo"], "Cobrar Empório Aurora: mandar a lista do estoque atual")
        self.assertEqual(cob[0]["motivo"], "Era até 9/12. Reunião Empório Aurora, 7/12")
        msg = chamar(p, "GET", "/api/combinados/%d/cobranca" % cob[0]["acao"]["combinado_id"])[1]
        self.assertIn("você ficou de mandar a lista do estoque atual até 9/12", msg["texto"])
        # mandar a cobrança pelo WhatsApp dá baixa no Hoje; o que chegou tira de vez
        kid = cob[0]["acao"]["combinado_id"]
        chamar(p, "POST", "/api/clientes/1/whatsapp", {"texto": msg["texto"], "combinado_id": kid})
        self.assertEqual(cobrancas()[0]["estado"], "feito")
        chamar(p, "POST", "/api/combinados/%d" % kid, {"cumprido": True})
        self.assertEqual([i["estado"] for i in cobrancas()], ["feito"])  # 15/12: continua no dia, como feita
        chamar(p, "POST", "/api/relogio", {"dias": 4})
        self.assertEqual(cobrancas(), [])

    def test_relogio_so_no_modo_demonstracao(self):
        p = apoio.painel(apoio.config(relogio="real"))
        self.assertEqual(chamar(p, "POST", "/api/relogio", {"dias": 3})[0], 403)

    def test_cumprido_em_todas_as_vistas(self):
        p = self.p
        self.confirmar(sugestao_pronta(p))
        k = p.reg.achar("combinados", texto="Mandar fotos dos potes com tampa dourada")
        # marcado na ficha (combinado) vira tarefa feita no Hoje e some do próximo passo do funil
        chamar(p, "POST", "/api/combinados/%d" % k["id"], {"cumprido": True})
        self.assertTrue(p.reg.um("atividades", k["atividade_id"])["feito"])
        f = chamar(p, "GET", "/api/clientes/1")[1]
        self.assertIn("Mandar fotos dos potes com tampa dourada", [c["texto"] for c in f["combinados"]["nos"]["cumpridos"]])
        neg = [n for e in chamar(p, "GET", "/api/funil")[1]["etapas"] for n in e["negocios"] if n["id"] == 1][0]
        self.assertTrue(neg["proximo"].startswith("Montar a tabela nova"))
        dec = {c["texto"]: c["cumprido"] for c in chamar(p, "GET", "/api/reunioes/1")[1]["decididos"]}
        self.assertTrue(dec["Mandar fotos dos potes com tampa dourada"])
        # marcado no Hoje (tarefa) vira combinado cumprido
        k2 = p.reg.achar("combinados", texto="Montar a tabela nova com a sugestão de itens")
        chamar(p, "POST", "/api/relogio", {"dias": 2})
        st, r = chamar(p, "POST", "/api/hoje", {"estados": {"t-%d" % k2["atividade_id"]: "feito"}, "rotulo": "Feito"})
        self.assertEqual(st, 200, r)
        self.assertTrue(chamar(p, "GET", "/api/reunioes/1")[1]["decididos"][1]["cumprido"] or
                        p.reg.um("combinados", k2["id"])["cumprido"])
        self.assertEqual(p.reg.um("combinados", k2["id"])["cumprido"], 1)
        # e pela ficha (Tarefas): reabrir
        chamar(p, "POST", "/api/tarefas/%d" % k2["atividade_id"], {"feito": False})
        self.assertEqual(p.reg.um("combinados", k2["id"])["cumprido"], 0)


class TestCorpoGrandeSoDepoisDaSenha(unittest.TestCase):
    def test_limite(self):
        s = apoio.servidor()
        try:
            grande = {"origem": "colado", "texto": "Bia: " + "a" * 100000, "consentimento": True}
            r = apoio.http(s, "POST", "/api/reunioes/1/transcricao", grande, {"Origin": s.origem})
            self.assertEqual(r.status, 401)  # sem sessão, nem lê o corpo
            r = apoio.http(s, "POST", "/api/senha", {"senha": "senha-de-teste"}, {"Origin": s.origem})
            cookie = r.cabecalhos["Set-Cookie"].split(";")[0]
            csrf = r.json()["csrf"]
            r = apoio.http(s, "POST", "/api/reunioes/1/transcricao", grande, {"Origin": s.origem}, cookie)
            self.assertEqual(r.status, 403)  # sem CSRF
            r = apoio.http(s, "POST", "/api/reunioes/1/transcricao", grande, {"Origin": s.origem, "X-CSRF": csrf}, cookie)
            self.assertEqual(r.status, 200, r.corpo)
            r = apoio.http(s, "POST", "/api/clientes/1/registrar", {"tipo": "anotacao", "texto": "a" * 100000}, {"Origin": s.origem, "X-CSRF": csrf}, cookie)
            self.assertEqual(r.status, 400)  # as outras rotas continuam com 64 KB
        finally:
            s.shutdown()
            s.server_close()


if __name__ == "__main__":
    unittest.main()
