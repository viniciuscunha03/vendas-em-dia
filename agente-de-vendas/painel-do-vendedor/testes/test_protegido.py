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
import time
import unicodedata
import unittest

from servidor import locais, protegido
from servidor.reunioes import PastaReunioes
from testes import apoio
from testes.apoio import chamar

AURORA = ("Empório Aurora", "Marta Lins")
# (cliente, texto, o que sai). O que sai volta igual; o que está fora da lista fica onde estava.
SAI = [(AURORA, "MARTA, a aurora, o emporio  aurora e o @emporioaurora fecharam. Dona Lins disse.", ["MARTA", "aurora", "emporio  aurora", "emporioaurora", "Lins"]),
       (AURORA, "Meu zap: (11) 98888-7777, 3222-1234, 988887777, (11)9.8888.7777, 11 9 8888 7777, +55 11 988887777.",
        ["(11) 98888-7777", "3222-1234", "988887777", "(11)9.8888.7777", "11 9 8888 7777", "+55 11 988887777"]),
       # revisor (17/12): colado a sinal, o telefone passava inteiro
       (AURORA, "Tel:98888-7777 zap:11988887777, tel.988887777; 11/98888-7777, 98888-7777/3222-1234, 11988887777: 98888\u20137777, em 10/12/2026 98888-7777",
        ["98888-7777", "11988887777", "988887777", "3222-1234", "98888\u20137777"]),
       (AURORA, "MartaLins, marta_lins", ["marta", "Lins"]), (AURORA, "É onze, nove, oito oito oito oito, sete sete sete sete.", ["oito oito oito", "sete sete sete"]),
       (AURORA, "marta@emporioaurora.example, www.aurora.com.br/loja e emporioaurora.com.br", ["marta@", "www.", ".com.br"]),
       # auditor (17/12): falado de dois em dois, escrito com ponto de milhar e nome curto em minúsculas passavam
       (AURORA, "Liga no onze, noventa e oito, oitenta e oito, setenta e sete, setenta e sete.", ["noventa e oito", "setenta e sete"]),
       (AURORA, "Meu número é 11.988.887.777 ou 988.887.777.", ["988.887", "887.777"]),
       # sobra de 17/12: com vírgula no lugar do traço, o telefone passava como número decimal
       (AURORA, "Zap 11 98888,7777, fixo 3222,1234 ou 988.887,7777.", ["98888", "7777", "3222", "1234", "988.887"]),
       # auditor (18/12): CNPJ com pontos e barra e telefone com vírgula e espaço passavam
       (AURORA, "CNPJ 12.345.678/0001-90, CPF 123.456.789-09 e zap 11 98888, 7777.", ["12.345", "0001", "456.789", "98888", "7777"]),
       (("Cantina da Gio", "Gio Reis"), "falei com a gio e a cantina da gio fechou; a dona Reis ligou", ["gio", "Reis"]),
       (AURORA, "a lins confirmou; liga no onze; noventa e oito; oitenta e oito; setenta e sete", ["lins", "noventa"]),
       # revisor (17/12): o primeiro nome curto sai sempre, mesmo quando é palavra do dia a dia
       (("Loja Azul", "Luz Prado"), "a luz confirmou", ["luz"]), (("Loja Azul", "Mel Prado"), "falei com a mel", ["mel"]),
       (("Loja Azul", "Tom Prado"), "o tom ligou", ["tom"]), (("Loja Azul", "Lima Duarte"), "seu lima pediu", ["lima"]),
       (("Padaria Dois Irmãos", "Ana Prado"), "a dois irmãos fechou", ["dois", "irmãos"]),
       (("Bela Casa Presentes", "Renata Prado"), "A Bela Casa pediu, e a Renata confirmou.", ["Bela Casa", "Renata"]),
       (("Café da Estação", "Paula Neves"), "Passei na Estação.", ["Estação"]), (("Mercado Sol", "Sérgio Alves"), "O Sol e o Se\u0301rgio.", ["Sol", "S\u00e9rgio"]),
       (("Camila Duarte", "Camila Duarte"), "Camila Duarte; a Camila; dona Duarte", ["Camila", "Duarte"])]
FICA = [(AURORA, "De 1000 a 2000 caixas, R$ 4.800,00, 2026-12-07 às 10:30, 07-12-2026, 10/12/2026, 1.200.300, 12.345.678 e 250,50."),
        (AURORA, "Martas e auroral. Duas ou três caixas, o empório dela."), (("Mercado Sol", "Rosa Reis"), "Dia de sol, sacola rosa."), (("Mercado Sol", "Rosa Reis"), "daqui a três reis, sol e rosa"), (("Casa Vale", "Ana Dias"), "Em dez dias, vale vinte e cinco, trinta ou quarenta e duas caixas."),
        (AURORA, "Caixas de 10, 20, 30 e 40; R$ 1500,00 e 2,5 kg; 1.250,75 ou 3,125 litros."), (AURORA, "Cento e vinte e cinco caixas a dois reais e cinquenta e três centavos, dia dez às quinze."), (("Padaria Dois Irmãos", "Ana Prado"), "Quero dois mil sacos, dois reais cada."),
        (("Mercado Três Irmãos", "Ana Prado"), "três caixas até dia três"), (("Loja As Marias", "Ana Prado"), "as caixas e as sacolas"), (("", ""), "Oi."), (AURORA, "")]


class TestOcultar(unittest.TestCase):
    def test_o_que_identifica_sai_e_volta_igual(self):
        for quem, texto, saem in SAI:
            p = protegido.Protecao(*quem)
            oculto = p.ocultar(texto)
            for x in saem:
                self.assertNotIn(x.lower(), oculto.lower(), texto)
            self.assertEqual(protegido.revelar(oculto, p.volta), unicodedata.normalize("NFC", texto))

    def test_o_que_nao_identifica_fica(self):
        for quem, texto in FICA:
            self.assertEqual(protegido.Protecao(*quem).ocultar(texto), texto)

    def test_quantidade_parecida_com_telefone_volta(self):
        """Revisor (17/12): "1000-2000 caixas" virava [telefone] e a quantidade combinada se perdia."""
        for texto in ("1000-2000 caixas", "safra 2025-2026", "pedido 1011 2022"):
            p = protegido.Protecao(*AURORA)
            self.assertEqual(protegido.revelar({"tarefa": ["Separar " + p.ocultar(texto)]}, p.volta), {"tarefa": ["Separar " + texto]})

    def test_texto_comprido_e_estranho_nao_trava(self):
        inicio = time.monotonic()
        for texto in ("a-" * 50000, "1 " * 50000, "a." * 50000, "um " * 30000, "vinte e um " * 20000, "vinte e " * 20000):
            protegido.Protecao(*AURORA).ocultar(texto)
        self.assertLess(time.monotonic() - inicio, 10)

    def test_marcas_de_sempre_valem_na_resposta(self):
        for quem, texto in ((AURORA, "Oi, Marta! Marta Lins, do Empório Aurora"), (("Camila Duarte", "Camila Duarte"), "Oi, Camila! Camila Duarte, do Camila Duarte"), (("Zé", "Zé"), None)):
            volta = protegido.Protecao(*quem).volta
            if texto:
                self.assertEqual(protegido.revelar("Oi, {nome}! {nome_completo}, do {cliente}", volta), texto)
        self.assertEqual(protegido.revelar("{Nome} e {outra}, {numero_9}", volta), "Zé e {outra}, [conferir]")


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
        self.assertIn("f2 {nome_completo}: Tudo certo. Meu número novo é {numero_1}.", texto)
        self.assertIn("que reconhecer", chamar(p, "GET", "/api/reunioes/1")[1]["privacidade"])

    def test_a_resposta_chega_com_os_nomes(self):
        p, codigo, _, _ = self.pedir()
        os.makedirs(os.path.join(self.raiz, "sugestoes", "entrada"))
        with open(os.path.join(self.raiz, "sugestoes", "entrada", codigo + ".json"), "w", encoding="utf-8") as f:
            json.dump({"tipo": "pos_reuniao", "pedido": codigo, "alvo": {"tipo": "evento"}, "conteudo": {
                "resumo": "{nome} pediu a tabela. O número é {numero_1}.", "quer": "Tabela.", "objecoes": "", "combinados": [], "etapa": "Em conversa",
                "tarefa": {"titulo": "Mandar a tabela para {cliente}", "data": "2026-12-09"}, "email": {"assunto": "Tabela", "corpo": "Oi, {nome}!"}}}, f)
        c = chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["conteudo"]
        self.assertEqual(os.listdir(os.path.join(self.raiz, "reunioes", "analise")) + os.listdir(os.path.join(self.raiz, "sugestoes", "pedidos"))
                         + os.listdir(os.path.join(self.raiz, "sugestoes", "entrada")), [])  # respondido, nada fica no disco
        self.assertEqual([a["marcas"] for a in p.reg.todos("analises")], [""])
        self.assertEqual((c["resumo"], c["tarefa"]["titulo"], c["email"]["corpo"]), ("Marta pediu a tabela. O número é (11) 98888-7777.", "Mandar a tabela para Empório Aurora", "Oi, Marta!"))

    def test_o_agente_responde_pelo_programa_de_conferencia(self):
        """Tarefa 1, etapa 5: o agente escreve a resposta com as marcas do pedido; o programa dele recusa marca inventada e
        trecho que não existe, e só grava o que está certo. O painel põe os nomes de volta."""
        import importlib.util
        caminho = os.path.join(apoio.AGENTE, "scripts", "painel_analise.py")
        spec = importlib.util.spec_from_file_location("painel_analise", caminho)
        pa = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pa)
        p, codigo, _, _ = self.pedir()
        self.assertEqual([x["codigo"] for x in pa.pendentes(self.raiz)], [codigo])
        r = {"tipo": "pos_reuniao", "pedido": codigo, "alvo": {"tipo": "evento"}, "origem": "Agente do Claude Code", "fontes": ["Transcrição"],
             "conteudo": {"resumo": "{nome} passou o número novo, {numero_2}.", "quer": "Tabela.", "objecoes": "", "combinados": [], "etapa": "Em conversa",
                          "tarefa": {"titulo": "Mandar a tabela para {cliente}", "data": "2026-12-09", "trecho": {"fala": "f9"}}, "email": {"assunto": "Tabela", "corpo": "Oi, {nome}!"}}}
        problemas = pa.gravar(self.raiz, codigo, r)
        self.assertTrue(any("{numero_2}" in x for x in problemas) and any("f9" in x for x in problemas), problemas)
        self.assertIsNone(chamar(p, "GET", "/api/pos/1")[1]["sugestao"])  # nada gravado: o painel segue esperando
        r["conteudo"]["resumo"] = "{nome} passou o número novo, {numero_1}."
        r["conteudo"]["tarefa"]["trecho"] = {"fala": "f3"}
        self.assertEqual(pa.gravar(self.raiz, codigo, r), [])
        c = chamar(p, "GET", "/api/pos/1")[1]["sugestao"]["conteudo"]
        self.assertEqual((c["resumo"], c["tarefa"]["titulo"]), ("Marta passou o número novo, (11) 98888-7777.", "Mandar a tabela para Empório Aurora"))
        self.assertEqual(pa.pendentes(self.raiz), [])  # respondido, o painel apaga o pedido

    def test_apagar_e_pedido_solto_nao_deixam_rastro(self):
        p, codigo, _, _ = self.pedir()
        self.assertEqual(p.sug.pedidos_guardados(), [codigo])
        chamar(p, "POST", "/api/reunioes/1/transcricao/apagar")
        self.assertEqual((p.sug.pedidos_guardados(), [a["marcas"] for a in p.reg.todos("analises")]), ([], [""]))
        p, codigo, _, _ = self.pedir()
        with p.reg.sem_diario():  # uma versão antiga do painel: respondido, e os arquivos continuavam lá
            p.reg.atualizar("analises", 1, {"estado": "pronta"})
        p.limpar_pedidos_soltos()
        self.assertEqual(p.sug.pedidos_guardados(), [])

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

    def test_tudo_em_privado_e_a_trava_existe(self):
        """A trava vale a partir da pasta onde o agente roda; desde a etapa 4 o painel está dentro dela."""
        with open(os.path.join(apoio.AGENTE, ".claude", "settings.json"), encoding="utf-8") as f:
            negados = json.load(f)["permissions"]["deny"]
        for regra in ("Read(**/privado/**)", "Edit(**/privado/**)"):
            self.assertIn(regra, negados)
        for c in (locais.banco(self.raiz), os.path.join(locais.processadas(self.raiz), "conversa.txt")):
            self.assertTrue(fnmatch.fnmatch(c, "*/privado/*"), c)

    def test_a_pasta_privado_do_painel_fica_dentro_da_pasta_do_agente(self):
        """Tarefa 1, etapa 4: o registro e as transcrições do painel de verdade caem na trava do agente, contada a partir da pasta dele."""
        self.assertEqual(os.path.realpath(locais.RAIZ), os.path.realpath(apoio.RAIZ))
        for c in (os.path.join(locais.RAIZ, locais.PASTA, locais.BANCO), os.path.join(locais.RAIZ, locais.PASTA, locais.PROCESSADAS, "x.txt")):
            rel = os.path.relpath(c, apoio.AGENTE)
            self.assertFalse(rel.startswith(".."), rel)
            self.assertTrue(fnmatch.fnmatch(rel, "*/privado/*"), rel)
        self.assertTrue(os.path.isfile(os.path.join(apoio.AGENTE, "scripts", "vendas_core.py")), "o painel não está dentro do agente")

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

    def test_transcricao_antiga_repetida_tambem_entra_em_privado(self):
        """Auditor (17/12): com o mesmo nome na pasta nova, a antiga ficava fora da trava, sem aviso."""
        self.gravar("reunioes", "processadas", "R1-x.txt", texto="antiga")
        self.gravar("privado", "reunioes-processadas", "R1-x.txt", texto="nova")
        pasta = locais.processadas(self.raiz)
        textos = {}
        for nome in os.listdir(pasta):
            with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                textos[nome] = f.read()
        self.assertEqual(textos, {"R1-x.txt": "nova", "copia-2-R1-x.txt": "antiga"})
        self.gravar("privado", "reunioes-processadas", "R11-x.txt", texto="outra")
        PastaReunioes(os.path.join(self.raiz, "reunioes"), pasta).apagar("R1-x.txt")  # apagar leva a cópia junto, e só ela
        self.assertEqual(os.listdir(pasta), ["R11-x.txt"])
        self.assertFalse(os.path.exists(os.path.join(self.raiz, "reunioes", "processadas")))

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
