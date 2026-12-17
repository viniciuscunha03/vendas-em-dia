"""Tarefa 1, etapas 1 e 2: o que identifica o cliente fica só em privado/, que a trava do agente de vendas já nega, e sai do
pedido antes de ir para o assistente de IA. O nome volta, aqui no computador, quando a resposta chega."""
import fnmatch
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from servidor import locais, protegido
from testes import apoio
from testes.apoio import chamar

TROCAS = protegido.trocas("Empório Aurora", "Marta Lins")
CASOS = [("MARTA, a aurora e o emporio  aurora fecharam.", "{nome}, a {cliente_curto} e o {cliente} fecharam."),
         ("Marta Lins: meu zap é (11) 98888-7777, ou 3222-1234.", "{nome_completo}: meu zap é [telefone], ou [telefone]."),
         ("+55 11 988887777 ou 1198888-7777", "[telefone] ou [telefone]"),
         ("marta@emporioaurora.example e www.aurora.com.br/loja", "[e-mail] e [site]"),
         # o que não é dado do cliente fica: quantidade, dinheiro, data, hora, número de pedido e palavra parecida
         ("De 1000 a 2000 caixas, R$ 4.800,00, 2026-12-07 às 10:30, pedido 12345678, 1.200.300", None), ("Martas e auroral", None), ("", None)]


class TestOcultar(unittest.TestCase):
    def test_tira_so_o_que_identifica(self):
        for antes, depois in CASOS:
            self.assertEqual(protegido.ocultar(antes, TROCAS), antes if depois is None else depois)

    def test_volta_com_os_nomes_em_todo_o_conteudo(self):
        o = {"resumo": "{nome} quer a tabela.", "itens": [{"texto": "{cliente}: 2 caixas", "n": 3}], "email": {"corpo": "Oi, {nome}! A {cliente_curto}..."}}
        self.assertEqual(protegido.revelar(o, TROCAS), {"resumo": "Marta quer a tabela.", "itens": [{"texto": "Empório Aurora: 2 caixas", "n": 3}],
                                                        "email": {"corpo": "Oi, Marta! A Aurora..."}})

    def test_consumidor_sem_loja_e_nome_de_uma_palavra(self):
        self.assertEqual(protegido.trocas("Camila Duarte", "Camila Duarte"), [("Camila Duarte", "{cliente}"), ("Duarte", "{cliente_curto}"), ("Camila", "{nome}")])
        self.assertEqual(protegido.trocas("Zé", "Zé"), [("Zé", "{cliente}")])
        self.assertEqual(protegido.trocas("", ""), [])


class TestPedidoAoAssistente(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.raiz)

    def pedir(self, **cfg):
        import sugestoes
        cfg = apoio.config(sugestoes="arquivo", pasta_reunioes=os.path.join(self.raiz, "reunioes"), **cfg)
        p = apoio.painel(cfg)
        p.sug = sugestoes.carregar(cfg, self.raiz)
        chamar(p, "POST", "/api/reunioes/1/transcricao", {"origem": "colado", "consentimento": True, "texto":
               "Bia: Oi, Marta! Como está a Aurora?\nMarta Lins: Tudo certo. Meu número novo é (11) 98888-7777.\nBia: Mando a tabela do Empório Aurora até quarta."})
        codigo = chamar(p, "POST", "/api/reunioes/1/analisar")[1]["codigo"]
        with open(os.path.join(self.raiz, "sugestoes", "pedidos", codigo + ".json"), encoding="utf-8") as f, \
                open(os.path.join(self.raiz, "reunioes", "analise", codigo + ".txt"), encoding="utf-8") as g:
            return p, codigo, f.read(), g.read()

    def test_nada_que_identifique_o_cliente_vai_para_o_assistente(self):
        p, codigo, pedido, texto = self.pedir()
        for vaza in ("Aurora", "Marta", "Lins", "98888"):
            self.assertNotIn(vaza.lower(), (pedido + texto).lower(), vaza)
        self.assertEqual(json.loads(pedido)["reuniao"]["cliente"], {"codigo": "C0001", "nome": "{cliente}", "pessoa": "{nome_completo}"})
        self.assertIn("f2 {nome_completo}: Tudo certo. Meu número novo é [telefone].", texto)
        self.assertIn("saem antes", chamar(p, "GET", "/api/reunioes/1")[1]["privacidade"])

    def test_a_resposta_chega_com_os_nomes(self):
        p, codigo, _, _ = self.pedir()
        os.makedirs(os.path.join(self.raiz, "sugestoes", "entrada"))
        with open(os.path.join(self.raiz, "sugestoes", "entrada", codigo + ".json"), "w", encoding="utf-8") as f:
            json.dump({"tipo": "pos_reuniao", "pedido": codigo, "alvo": {"tipo": "evento"}, "conteudo": {
                "resumo": "{nome} pediu a tabela.", "quer": "Tabela.", "objecoes": "", "combinados": [], "etapa": "Em conversa",
                "tarefa": {"titulo": "Mandar a tabela para {cliente}", "data": "2026-12-09"}, "email": {"assunto": "Tabela", "corpo": "Oi, {nome}!"}}}, f)
        c = chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["conteudo"]
        self.assertEqual((c["resumo"], c["tarefa"]["titulo"], c["email"]["corpo"]), ("Marta pediu a tabela.", "Mandar a tabela para Empório Aurora", "Oi, Marta!"))

    def test_modo_simples_e_decisao_do_dono(self):
        p, _, pedido, texto = self.pedir(modo_dados="simples")
        self.assertIn("Marta Lins", texto)
        self.assertEqual(json.loads(pedido)["reuniao"]["cliente"]["nome"], "Empório Aurora")
        conferir = chamar(p, "POST", "/api/reunioes/pasta/conferir", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "cliente_id": 1})[1]
        for r in (chamar(p, "GET", "/api/reunioes/1")[1], conferir):
            self.assertIn("Nomes e trechos da conversa passam por ele", r["privacidade"])


class TestLocais(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.raiz)

    def gravar(self, *partes, texto="x"):
        c = os.path.join(self.raiz, *partes)
        os.makedirs(os.path.dirname(c), exist_ok=True)
        with open(c, "w", encoding="utf-8") as f:
            f.write(texto)
        return c

    def test_a_trava_do_agente_cobre_os_dois_lugares(self):
        with open(os.path.join(os.path.dirname(apoio.RAIZ), "agente-de-vendas", ".claude", "settings.json"), encoding="utf-8") as f:
            negados = json.load(f)["permissions"]["deny"]
        for regra in ("Read(**/privado/**)", "Edit(**/privado/**)"):
            self.assertIn(regra, negados)
        for c in (locais.banco(self.raiz), os.path.join(locais.processadas(self.raiz), "conversa.txt")):
            self.assertTrue(fnmatch.fnmatch(c, "*/privado/*"), c)

    def test_registro_da_versao_antiga_muda_de_lugar_com_tudo(self):
        self.gravar("dados", "painel.db", texto="registro")
        self.gravar("dados", "painel.db-journal", texto="jornal")
        self.gravar("reunioes", "processadas", "R1-x.txt", texto="conversa")
        banco = locais.banco(self.raiz)
        with open(banco, encoding="utf-8") as f, open(banco + "-journal", encoding="utf-8") as g:
            self.assertEqual((f.read(), g.read()), ("registro", "jornal"))
        self.assertEqual(os.listdir(os.path.join(self.raiz, "dados")), [])
        self.assertEqual(os.listdir(locais.processadas(self.raiz)), ["R1-x.txt"])
        self.assertFalse(os.path.exists(os.path.join(self.raiz, "reunioes", "processadas")))
        if os.name != "nt":
            for c, modo in ((banco, 0o600), (os.path.dirname(banco), 0o700), (locais.processadas(self.raiz), 0o700)):
                self.assertEqual(stat.S_IMODE(os.stat(c).st_mode), modo, c)

    def test_dois_registros_para_e_avisa(self):
        self.gravar("dados", "painel.db", texto="velho")
        self.gravar("privado", "painel.db", texto="novo")
        with self.assertRaises(RuntimeError):
            locais.banco(self.raiz)
        with open(os.path.join(self.raiz, "privado", "painel.db"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "novo")

    def test_usado_de_verdade_so_privado_guarda_o_cliente(self):
        """Abre uma cópia do painel inteiro, usa, e procura o cliente em todo arquivo que nasceu ou mudou fora de privado/."""
        copia = os.path.join(self.raiz, "painel")
        shutil.copytree(apoio.RAIZ, copia, ignore=shutil.ignore_patterns("testes", "capturas", "demo", "__pycache__", "*.db"))
        cfg = os.path.join(copia, "config", "conectores.json")
        with open(cfg, encoding="utf-8") as f:
            c = json.load(f)
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump(dict(c, sugestoes="arquivo"), f)
        prog = ("import sys, os; sys.path.insert(0, %r)\n"
                "from servidor.montar import montar\nfrom servidor import api\np = montar()\n"
                "for m, c, b in [('POST', '/api/reunioes/1/transcricao', {'origem': 'pasta', 'nome': 'aurora-2026-12-07.vtt', 'consentimento': True}),"
                " ('POST', '/api/reunioes/1/analisar', {}), ('POST', '/api/clientes/1/registrar', {'tipo': 'ligacao', 'resultado': 'respondeu', 'texto': 'Marta gostou'})]:\n"
                "    st, r = api.tratar(p, m, c, {}, b)\n    assert st == 200, r\np.reg.db.close()\n" % copia)
        def fotos():
            return {os.path.join(d, n): os.stat(os.path.join(d, n)).st_mtime_ns for d, _, ns in os.walk(copia) for n in ns}
        antes = fotos()
        subprocess.run([sys.executable, "-B", "-c", prog], check=True, capture_output=True, text=True, timeout=60)
        novos = [c for c, t in fotos().items() if antes.get(c) != t]
        dentro = [os.path.relpath(c, copia) for c in novos if os.sep + "privado" + os.sep in c]
        self.assertIn(os.path.join("privado", "painel.db"), dentro)
        self.assertEqual(len([c for c in dentro if "reunioes-processadas" in c]), 1)
        fora = [c for c in novos if os.path.relpath(c, copia) not in dentro]
        self.assertEqual(len(fora), 2, fora)  # o pedido e a cópia da conversa para o assistente
        for c in fora:
            with open(c, encoding="utf-8") as f:
                texto = (os.path.basename(c) + f.read()).lower()
            for vaza in ("aurora", "marta", "lins", "90000-0101"):
                self.assertNotIn(vaza, texto, c)


if __name__ == "__main__":
    unittest.main()
