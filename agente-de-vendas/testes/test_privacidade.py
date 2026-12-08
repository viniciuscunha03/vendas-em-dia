#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes de privacidade com CANÁRIOS: dados de mentira inconfundíveis que não podem aparecer fora da pasta privado.

Monta um projeto no modo protegido, com um Bling falso que devolve clientes com nomes, telefones, e-mails,
cidades e documentos inconfundíveis. Roda, pela linha de comando, todos os comandos da rotina que o agente roda
(inclusive o plano do dia, a tela Meu dia e a tradução do resumo da tela) e confere que nenhum canário aparece:
  - em nenhuma saída de terminal (o que o modelo de IA veria);
  - em dados/, em saidas/ (o painel e o Meu dia cifrados inclusive, e o plano do dia), na base (dentro do .xlsx)
    nem nas fichas.
Só a pasta privado e as telas decifradas podem ter os canários, e o teste confere que eles estão lá (prova de que
passaram pelo sistema).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import date, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, AQUI)

import conectar_bling  # noqa: E402
import painel_senha  # noqa: E402
import servidor_bling_falso as sbf  # noqa: E402
from fontes import bling_api  # noqa: E402

HOJE = date(2026, 12, 3)
BASE = "base/base-de-acompanhamento.xlsx"
SENHA = "senha dos canarios do teste"

# Canários: inconfundíveis, para qualquer aparição ser um vazamento.
CLIENTES = [
    {"nome": "Zebulom Canarinho Quatrocentos", "telefone": "(00) 97531-0864", "email": "zebulom.canario@exemplo.invalid",
     "cidade": "Canaropolis do Norte", "doc": "529.982.247-25"},
    {"nome": "Xandoca Periquito Vinteenove", "telefone": "(00) 96420-8642", "email": "xandoca.periquito@exemplo.invalid",
     "cidade": "Periquitania", "doc": "00.000.111/0001-91"},
    {"nome": "Wiltrudes Sabiá Cinquentona", "telefone": "(00) 95319-7531", "email": "wiltrudes.sabia@exemplo.invalid",
     "cidade": "Sabiazal de Cima", "doc": "52998224725"},
]
CANARIOS = []
for c in CLIENTES:
    CANARIOS += [c["nome"], c["nome"].split()[1], c["email"], c["email"].split("@")[0], c["cidade"],
                 c["telefone"], re.sub(r"\D", "", c["telefone"]), c["telefone"][5:], c["doc"], re.sub(r"\D", "", c["doc"])]


def pedidos_e_contatos():
    pedidos, contatos = [], {}
    for k, c in enumerate(CLIENTES):
        cid = 7700 + k
        contatos[str(cid)] = {"id": cid, "nome": c["nome"], "celular": c["telefone"], "email": c["email"],
                              "numeroDocumento": c["doc"], "endereco": {"geral": {"municipio": c["cidade"]}}}
        for n in range(4):
            pedidos.append({"id": 99000 + k * 10 + n, "numero": n, "data": (HOJE - timedelta(days=70 + k * 5 + n * 60)).isoformat(),
                            "total": 300 + k * 10 + n, "situacao": {"id": 9, "valor": 1},
                            "contato": {"id": cid, "nome": c["nome"], "tipoPessoa": "J" if k % 2 else "F",
                                        "numeroDocumento": c["doc"]}})
    # mais clientes comuns, para a lista ter mais gente
    for i in range(40):
        pedidos.append({"id": 98000 + i, "data": (HOJE - timedelta(days=(i * 13) % 300)).isoformat(), "total": 100 + i,
                        "situacao": {"id": 9}, "contato": {"id": 5000 + i % 9, "nome": f"Loja Comum {i % 9}", "tipoPessoa": "J"}})
    return pedidos, contatos


class TesteCanarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="canarios-")
        cls.proj = os.path.join(cls.tmp, "vendas-em-dia")
        ignorar = shutil.ignore_patterns("__pycache__", "sinteticos", "versoes")
        for pasta in ("scripts", "referencias", "painel", ".claude"):
            shutil.copytree(os.path.join(PROJETO, pasta), os.path.join(cls.proj, pasta), ignore=ignorar)
        for pasta in ("base", "dados/pedidos", "dados/propostas", "saidas", "conhecimento/clientes", "agenda",
                      "reunioes/entrada", "reunioes/processadas", "painel/versoes"):
            os.makedirs(os.path.join(cls.proj, pasta), exist_ok=True)
        shutil.copy(os.path.join(PROJETO, "CLAUDE.md"), cls.proj)
        pedidos, contatos = pedidos_e_contatos()
        cls.srv = sbf.ServidorFalso(os.path.join(cls.tmp, "certs"), pedidos, contatos)
        cls.srv.__enter__()
        cls.env = dict(os.environ, SSL_CERT_FILE=cls.srv.ca)
        cls.saidas_de_terminal = []
        cls.rodar("criar_base.py", "--saida", BASE)
        # a pessoa conecta o Bling e define a senha no terminal dela (simulado pelas mesmas funções)
        ctx = bling_api.contexto_ssl()
        ctx.load_verify_locations(cls.srv.ca)
        conectar_bling.trocar_e_guardar(cls.proj, sbf.CLIENT_ID, sbf.CLIENT_SECRET, sbf.CODIGO_BOM, contexto=ctx,
                                        token_url=cls.srv.url_token, api_url=cls.srv.url_api)
        painel_senha.gravar_chave(cls.proj, painel_senha.nova_chave(SENHA, iteracoes=1000))
        cls.rotina()

    @classmethod
    def tearDownClass(cls):
        cls.srv.__exit__()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def rodar(cls, script, *args, espera=0):
        p = subprocess.run([sys.executable, os.path.join("scripts", script), *args], cwd=cls.proj, capture_output=True,
                           text=True, encoding="utf-8", env=cls.env, stdin=subprocess.DEVNULL)
        cls.saidas_de_terminal.append((script + " " + " ".join(args), p.stdout + p.stderr))
        assert p.returncode == espera, (script, args, p.returncode, p.stdout[-500:], p.stderr[-500:])
        return p.stdout

    @classmethod
    def rotina(cls):
        h = HOJE.isoformat()
        r = cls.rodar
        r("resumo_periodo.py", "--agora")
        r("privado.py", "situacao")
        r("pedidos_bling.py", "status", "--hoje", h, "--json")
        r("atualizar_pedidos.py", "ler", "--base", BASE, "--hoje", h, "--json")
        r("pedidos_bling.py", "status", "--hoje", h)
        r("pedidos_bling.py", "plano", "--base", BASE, "--hoje", h, espera=2)      # o conector é recusado
        lista = f"saidas/lista-do-dia-{h}.json"
        r("lista_diaria.py", "--pedidos", "dados/pedidos/", "--base", BASE, "--hoje", h, "--saida", lista)
        r("lista_diaria.py", "--pedidos", "dados/pedidos/", "--base", BASE, "--hoje", h, "--saida", lista, "--tipo-pessoa", "F")
        r("lista_diaria.py", "--pedidos", "dados/pedidos/", "--base", BASE, "--hoje", h, "--saida", lista)
        with open(os.path.join(cls.proj, lista), encoding="utf-8") as f:
            codigos = [i["contato_id"] for i in json.load(f)["lista"]]
        cls.codigos = codigos
        # o vendedor digita um trecho do nome na conversa: a resposta volta só com o código
        cls.busca = r("buscar_cliente.py", "procurar", "--nome", "canarinho")
        cls.saidas_de_terminal[-1] = ("buscar_cliente.py procurar", cls.saidas_de_terminal[-1][1])
        alvo = re.search(r"C\d{4}", cls.busca).group(0)
        cls.alvo = alvo
        r("buscar_cliente.py", "procurar", "--telefone", "0000")
        r("registrar_contato.py", "--base", BASE, "--hoje", h, "--contato-id", alvo, "--motivo", "cliente parado",
          "--canal", "WhatsApp", "--mensagem", "L1", "--respondeu", "sim", "--resposta", "Volta a comprar em janeiro",
          "--etapa", "Em retomada", "--proximo-passo", "Chamar de novo", "--data-proximo-contato", "2027-01-12", "--simular")
        r("registrar_contato.py", "--base", BASE, "--hoje", h, "--contato-id", alvo, "--motivo", "cliente parado",
          "--canal", "WhatsApp", "--mensagem", "L1", "--respondeu", "sim", "--resposta", "Volta a comprar em janeiro",
          "--etapa", "Em retomada", "--proximo-passo", "Chamar de novo", "--data-proximo-contato", "2027-01-12")
        r("conhecimento.py", "criar-ficha", "--contato-id", alvo)
        r("conhecimento.py", "anotar", "--contato-id", alvo, "--secao", "combinados", "--quem-disse", "cliente",
          "--texto", "Mandar a tabela nova", "--quem-deve", "nos", "--prazo", "2026-12-10", "--origem", "contado pelo vendedor", "--data", h)
        r("conhecimento.py", "aprender", "--tipo", "objecao", "--quem-disse", "cliente", "--texto", "Pedido mínimo alto",
          "--origem", "contado pelo vendedor", "--contato-id", alvo)
        r("conhecimento.py", "ver", "--contato-id", alvo)
        r("conhecimento.py", "listar")
        r("conhecimento.py", "pendencias", "--data", h, "--json")
        r("conhecimento.py", "para-saber", "--data", h, "--json")
        r("resumo_periodo.py", "--base", BASE, "--cliente", alvo, "--pedidos", "dados/pedidos/")
        resumo = r("resumo_periodo.py", "--base", BASE, "--dia", h, "--hoje", h)
        with open(os.path.join(cls.proj, "saidas", f"resumo-{h}.json"), "w", encoding="utf-8") as f:
            f.write(resumo)
        r("resumo_periodo.py", "--base", BASE, "--semana", h, "--hoje", h)
        r("placar.py", "--base", BASE, "--pedidos", "dados/pedidos/", "--hoje", h, "--roteiro", "lojistas",
          "--saida", "saidas/placar-2026-11.json")
        with open(os.path.join(cls.proj, "saidas", f"mensagens-{h}.json"), "w", encoding="utf-8") as f:
            json.dump({"mensagens": [{"contato_id": alvo, "cliente": alvo, "modelo": "L1",
                                      "texto": "Oi, {nome}, tudo bem? Faz um tempo que não conversamos."}]}, f, ensure_ascii=False)
        with open(os.path.join(cls.proj, "saidas", f"para-saber-{h}.json"), "w", encoding="utf-8") as f:
            json.dump({"prioridades": [{"texto": f"Retorno de {alvo}", "porque": "estava combinado", "fonte": "base"}]}, f)
        args = ["--empresa", "Empresa de Teste", "--hoje", h, "--hora", "08:40", "--lista", lista,
                "--placar", "saidas/placar-2026-11.json", "--resumo", f"saidas/resumo-{h}.json",
                "--mensagens", f"saidas/mensagens-{h}.json", "--para-saber", f"saidas/para-saber-{h}.json",
                "--numeros", "clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m"]
        r("painel_protegido.py", *args)
        # tela Meu dia: o plano só com códigos, a tela cifrada e a tradução do resumo colado
        r("conhecimento.py", "anotar", "--contato-id", alvo, "--secao", "combinados", "--quem-disse", "vendedor",
          "--texto", "Ligar para confirmar a entrega", "--quem-deve", "nos", "--prazo", h, "--origem", "contado pelo vendedor", "--data", h)
        with open(os.path.join(cls.proj, "saidas", f"pendencias-{h}.json"), "w", encoding="utf-8") as f:
            f.write(r("conhecimento.py", "pendencias", "--data", h, "--json"))
        plano = f"saidas/plano-do-dia-{h}.json"
        cls.plano_terminal = r("plano_do_dia.py", "montar", "--empresa", "Empresa de Teste", "--vendedor", "Bia", "--hoje", h,
                               "--hora", "08:40", "--jornada", "08:00-18:00", "--almoco", "12:00-13:00", "--lista", lista,
                               "--resumo", f"saidas/resumo-{h}.json", "--pendencias", f"saidas/pendencias-{h}.json",
                               "--mensagens", f"saidas/mensagens-{h}.json", "--para-saber", f"saidas/para-saber-{h}.json",
                               "--placar", "saidas/placar-2026-11.json", "--sem-agenda",
                               "--numeros", "clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m")
        r("plano_do_dia.py", "montar", "--hoje", h, "--hora", "08:40", "--lista", lista, "--json", "--saida", "saidas/plano-copia.json")
        r("meu_dia.py", "--plano", plano)
        r("plano_do_dia.py", "traduzir", "--plano", plano, "--texto", "Resumo do meu dia, 03/12, plano das 08:40, Bia. Feitos: 1, 2. "
          "Sem resposta: 3. Adiados para amanhã: 4.")
        r("painel_config.py", "ver")
        r("painel_versoes.py", "situacao")
        # segundo dia: leitura só do que é novo
        r("atualizar_pedidos.py", "ler", "--base", BASE, "--hoje", (HOJE + timedelta(days=1)).isoformat())
        # os comandos que só a pessoa roda recusam sem terminal, sem mostrar nada
        r("conectar_bling.py", "--testar", espera=2)
        r("painel_senha.py", espera=2)
        r("apagar_dados.py", "encerrar", espera=2)
        r("buscar_cliente.py", "procurar", "--nome", "canarinho", "--mostrar-nomes", espera=2)

    def achar(self, texto):
        baixo = texto.lower()
        return [c for c in CANARIOS if c.lower() in baixo]

    def conteudo(self, caminho):
        if caminho.endswith(".xlsx"):
            with zipfile.ZipFile(caminho) as z:
                return "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())
        with open(caminho, "rb") as f:
            return f.read().decode("utf-8", "replace")

    def test_canarios_passaram_pelo_sistema(self):
        pessoas = self.conteudo(os.path.join(self.proj, "privado", "pessoas.json"))
        for c in CLIENTES:
            for campo in ("nome", "telefone", "email", "cidade"):
                self.assertIn(c[campo], pessoas, campo)
        self.assertTrue(self.alvo)

    def test_nenhum_canario_na_saida_de_terminal(self):
        self.assertGreater(len(self.saidas_de_terminal), 30)
        for comando, saida in self.saidas_de_terminal:
            self.assertEqual(self.achar(saida), [], comando)

    def test_nenhum_canario_fora_da_pasta_privado(self):
        olhados = 0
        for pasta in ("dados", "saidas", "base", "conhecimento", "painel", "agenda", "reunioes"):
            for raiz, _, nomes in os.walk(os.path.join(self.proj, pasta)):
                for n in nomes:
                    caminho = os.path.join(raiz, n)
                    self.assertEqual(self.achar(self.conteudo(caminho)), [], os.path.relpath(caminho, self.proj))
                    olhados += 1
        self.assertGreater(olhados, 10)
        for n in os.listdir(self.proj):   # nada solto na raiz do projeto
            if os.path.isfile(os.path.join(self.proj, n)):
                self.assertEqual(self.achar(self.conteudo(os.path.join(self.proj, n))), [], n)

    def test_documento_em_lugar_nenhum_nem_na_pasta_privado(self):
        for raiz, _, nomes in os.walk(self.proj):
            for n in nomes:
                texto = self.conteudo(os.path.join(raiz, n))
                for c in CLIENTES:
                    self.assertNotIn(c["doc"], texto, n)
                    self.assertNotIn(re.sub(r"\D", "", c["doc"]), texto, n)

    def test_painel_cifrado_tem_os_canarios_so_depois_de_decifrar(self):
        with open(os.path.join(self.proj, "saidas", "painel.html"), encoding="utf-8") as f:
            cifrado = f.read()
        pacote = json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', cifrado, re.S).group(1))
        claro = painel_senha.decifrar(pacote, SENHA)
        self.assertIn(CLIENTES[0]["nome"], claro)
        self.assertIn(f"Oi, {CLIENTES[0]['nome']}, tudo bem?", claro)
        self.assertEqual(self.achar(cifrado), [])

    def test_plano_do_dia_so_com_codigos(self):
        with open(os.path.join(self.proj, "saidas", f"plano-do-dia-{HOJE.isoformat()}.json"), encoding="utf-8") as f:
            texto = f.read()
        self.assertEqual(self.achar(texto), [])
        plano = json.loads(texto)
        titulos = [it["titulo"] for b in plano["blocos"] for it in (b.get("itens") or []) if b["categoria"] == "cliente_parado"]
        self.assertTrue(titulos)
        self.assertTrue(all(re.fullmatch(r"C\d{4}", t) for t in titulos), titulos)
        self.assertIn("{nome}", texto, "no plano a mensagem fica com o marcador")
        self.assertIn(self.alvo, texto)

    def test_meu_dia_cifrado_tem_os_canarios_so_depois_de_decifrar(self):
        with open(os.path.join(self.proj, "saidas", "meu-dia.html"), encoding="utf-8") as f:
            cifrado = f.read()
        self.assertEqual(self.achar(cifrado), [])
        pacote = json.loads(re.search(r'id="dados-cifrados">(.*?)</script>', cifrado, re.S).group(1))
        claro = painel_senha.decifrar(pacote, SENHA)
        self.assertIn(CLIENTES[0]["nome"], claro)
        self.assertIn(f"Oi, {CLIENTES[0]['nome']}, tudo bem?", claro)
        self.assertNotIn("{nome}", claro)

    def test_busca_devolve_so_o_codigo(self):
        self.assertRegex(self.busca.strip(), r"^1 cliente encontrado: C\d{4}\.$")


if __name__ == "__main__":
    unittest.main()
