#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do painel visual (scripts/painel.py). Todos os dados são fictícios.

Rodar:  python3 -m unittest discover -s testes -v   (a partir da pasta do projeto)
"""
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(PROJETO, "scripts")
SINT = os.path.join(AQUI, "sinteticos", "dados")
sys.path.insert(0, SCRIPTS)

import painel  # noqa: E402

HOJE = "2026-12-03"
TRES = "clientes_ativos,clientes_que_compraram_no_mes,frequencia_media_pedidos_12m"
CPF_FALSO = "000.000.000-00"
CNPJ_FALSO = "11.222.333/0001-44"
CPF_SEM_PONTO = "52998224725"      # número de exemplo, com dígitos verificadores válidos
CNPJ_SEM_PONTO = "11222333000144"
ENTRADAS = ("lista", "placar", "agenda", "resumo", "mensagens", "para-saber")
TITULOS = ("Agenda de hoje", "Quem contatar hoje", "Retornos e pendências", "Para saber hoje", "Placar d")


def texto_visivel(pagina: str) -> str:
    """O que a pessoa lê: sem o CSS, sem o JavaScript e sem as marcas de HTML."""
    corpo = re.sub(r"<(style|script)>.*?</\1>", " ", pagina, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", corpo))


class ComPainel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="painel-")
        base = os.path.join(SINT, "base-sintetica.xlsx")
        pedidos = os.path.join(SINT, "pedidos_json")
        cls.arq = {n: os.path.join(cls.tmp, n + ".json") for n in ENTRADAS}

        def script(nome, *args, saida=None):
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, nome), *args],
                               capture_output=True, text=True, encoding="utf-8", cwd=cls.tmp)
            assert p.returncode == 0, (nome, p.stderr)
            if saida:
                with open(saida, "w", encoding="utf-8") as f:
                    f.write(p.stdout)

        script("lista_diaria.py", "--pedidos", pedidos, "--base", base, "--hoje", HOJE, "--saida", cls.arq["lista"])
        script("placar.py", "--base", base, "--pedidos", pedidos, "--hoje", HOJE, "--roteiro", "lojistas",
               "--partida", os.path.join(SINT, "partida.json"), "--saida", cls.arq["placar"])
        script("agenda_ics.py", os.path.join(AQUI, "exemplos", "agenda.ics"), "--dia", HOJE, saida=cls.arq["agenda"])
        script("resumo_periodo.py", "--base", base, "--dia", HOJE, "--hoje", HOJE, saida=cls.arq["resumo"])
        cls.lista = cls.ler_json(cls.arq["lista"])
        cls.placar = cls.ler_json(cls.arq["placar"])
        primeiro, segundo = cls.lista["lista"][0], cls.lista["lista"][1]
        cls.gravar("mensagens", {"mensagens": [
            {"contato_id": primeiro["contato_id"], "cliente": primeiro["cliente"], "modelo": "L1",
             "texto": "Oi, tudo bem?\nPassando para saber como estão as coisas."},
            {"cliente": segundo["cliente"], "variacao": "B", "texto": "Segue a tabela nova, como combinamos."},
        ]})
        cls.gravar("para-saber", {
            "prioridades": [{"texto": "Retorno vencido", "porque": "estava combinado para 01/12", "fonte": "base"},
                            {"texto": "Reunião das 10:00", "porque": "cliente fecha as compras na segunda", "fonte": "ficha"},
                            {"texto": "Rotina de contatos", "porque": "há clientes parados na lista", "fonte": "Bling"},
                            {"texto": "Quarta prioridade que não deve aparecer"}],
            "para_saber": {"texto": "Objeção que apareceu: pedido mínimo alto.", "origem": "reunião de 02/12"}})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @staticmethod
    def ler_json(caminho):
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)

    @classmethod
    def gravar(cls, nome, dados):
        caminho = os.path.join(cls.tmp, nome + ".json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False)
        return caminho

    def gerar(self, sem=(), trocar=None, extra=(), empresa="Serra Clara"):
        """Roda o painel e devolve (código, HTML gerado, saída na tela, erro)."""
        saida = os.path.join(self.tmp, "painel-teste.html")
        if os.path.exists(saida):
            os.remove(saida)
        # sem configuração: estes testes valem para o painel de fábrica, mesmo em pasta de cliente que já tem config.json
        args = ["--empresa", empresa, "--hoje", HOJE, "--hora", "08:40", "--numeros", TRES, "--saida", saida,
                "--config", os.path.join(self.tmp, "sem-config.json")]
        for n in ENTRADAS:
            if n not in sem:
                args += ["--" + n, (trocar or {}).get(n, self.arq[n])]
        args += list(extra)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                codigo = painel.principal(args)
            except SystemExit as erro:
                codigo = erro.code
        pagina = ""
        if os.path.exists(saida):
            with open(saida, encoding="utf-8") as f:
                pagina = f.read()
        return codigo, pagina, out.getvalue(), err.getvalue()


class TestePainelCompleto(ComPainel):
    def test_gera_com_todas_as_entradas(self):
        codigo, pagina, tela, _ = self.gerar()
        self.assertEqual(codigo, 0)
        self.assertIn("Painel gravado em:", tela)
        self.assertNotIn("Blocos sem dados", tela)
        visivel = texto_visivel(pagina)
        for trecho in ("Protótipo em teste, acompanhado pela Lumina", "Serra Clara", "Quinta-feira, 3 de dezembro de 2026",
                       "gerado em 03/12/2026, às 08:40", "Hoje em três prioridades", "Agenda de hoje", "Quem contatar hoje",
                       "Retornos e pendências", "Para saber hoje", "Placar de novembro de 2026", "Atenção: avisos do sistema",
                       "só para leitura", "feitos pela conversa com o agente", "Reunião Empório Aurora (Marta)", "10:00",
                       "Objeção que apareceu: pedido mínimo alto.", "Origem: reunião de 02/12",
                       "Ele não prova que a rotina causou a mudança"):
            self.assertIn(trecho, visivel, trecho)
        self.assertNotIn("Para preencher, peça ao agente", visivel)
        self.assertNotIn("Quarta prioridade", visivel)
        self.assertTrue(pagina.startswith("<!DOCTYPE html>"))
        self.assertIn('<html lang="pt-BR">', pagina)

    def test_ordem_dos_blocos_de_cima_para_baixo(self):
        _, pagina, _, _ = self.gerar()
        ordem = ["Protótipo em teste", "<h1>", "Hoje em três prioridades", "Agenda de hoje", "Quem contatar hoje",
                 "Retornos e pendências", "Para saber hoje", "Placar de novembro", "Atenção: avisos do sistema", "<footer>"]
        posicoes = [pagina.index(t) for t in ordem]
        self.assertEqual(posicoes, sorted(posicoes))

    def test_lista_em_cartoes_com_porque_etiqueta_e_ordem_do_script(self):
        _, pagina, _, _ = self.gerar()
        nomes = re.findall(r'<li class="cartao"[^>]*><span class="num" aria-hidden="true">(\d+)</span>'
                           r'<div class="conteudo"><div class="topo"><h3>(.*?)</h3><span class="etiqueta">(.*?)</span>', pagina)
        esperado = [(str(i["ordem"]), html.escape(i["cliente"]), i["motivo"].capitalize()) for i in self.lista["lista"]]
        self.assertEqual(nomes, esperado)
        visivel = texto_visivel(pagina).replace(" ", " ")
        for item in self.lista["lista"]:
            for parte in item["frase"].split("; "):
                self.assertIn(parte[1:], visivel, item["cliente"])
        # os primeiros ficam abertos e o resto fica em "ver os outros"
        self.assertEqual(pagina.split("<details")[0].count('<li class="cartao"'), painel.MOSTRAR_PADRAO)
        self.assertIn("Ver os outros nomes da lista", pagina)

    def test_mensagens_com_botao_copiar_e_nada_alem_disso(self):
        _, pagina, _, _ = self.gerar()
        self.assertEqual(pagina.count('<button type="button" class="copiar"'), 2)
        self.assertEqual(len(re.findall(r"<button", pagina)), 2)
        self.assertIn("Oi, tudo bem?\nPassando para saber como estão as coisas.", pagina)
        self.assertIn("Mensagem redigida (modelo L1)", pagina)
        self.assertIn("Mensagem redigida (variação B)", pagina)
        self.assertNotIn("Mensagens para quem não está na lista", pagina)
        # a mensagem fica dentro do cartão do cliente certo (por código e por nome)
        cartoes = pagina.split('<li class="cartao"')
        self.assertIn("Passando para saber", cartoes[1])
        self.assertIn("Segue a tabela nova", cartoes[2])
        # cada botão aponta para um texto que existe
        for alvo in re.findall(r'data-copiar="([^"]+)"', pagina):
            self.assertEqual(pagina.count(f'id="{alvo}"'), 1)
        self.assertIn("navigator.clipboard", pagina)
        self.assertIn("execCommand('copy')", pagina)   # alternativa quando o navegador não permite

    def test_so_leitura_sem_formulario_sem_envio_sem_rede(self):
        _, pagina, _, _ = self.gerar()
        baixo = pagina.lower()
        for proibido in ("<form", "<input", "<textarea", "<select", "<iframe", "<img", "<link", "<object", "<embed",
                         "wa.me", "whatsapp:", "mailto:", "tel:", "sms:", "fetch(", "xmlhttprequest", "sendbeacon",
                         "websocket", "localstorage", "sessionstorage", "document.cookie", "indexeddb", "@import",
                         "url(", "src=", "window.open", "location.href"):
            self.assertNotIn(proibido, baixo, proibido)
        self.assertEqual(re.findall(r'href="([^"]*)"', pagina), ["#avisos"])
        self.assertEqual(pagina.count("<script"), 1)

    def test_nenhum_recurso_externo(self):
        _, pagina, _, _ = self.gerar()
        self.assertNotIn("http://", pagina)
        self.assertNotIn("https://", pagina)
        self.assertIsNone(re.search(r"""(?:src|href)\s*=\s*["']?//""", pagina))

    def test_endereco_dentro_de_dado_aparece_so_como_texto(self):
        arq = self.gravar("saber-com-endereco", {"para_saber": {"texto": "Catálogo novo em https://exemplo.invalid/catalogo"}})
        _, pagina, _, _ = self.gerar(trocar={"para-saber": arq})
        self.assertEqual(pagina.count("https://"), 1)
        self.assertIn("<p>Catálogo novo em https://exemplo.invalid/catalogo</p>", pagina)
        self.assertEqual(re.findall(r'href="([^"]*)"', pagina), ["#avisos"])

    def test_sem_travessao_e_sem_emoji(self):
        _, pagina, _, _ = self.gerar()
        self.assertNotIn(chr(0x2014), pagina)
        self.assertNotIn(chr(0x2013), pagina)
        self.assertIsNone(re.search("[\U0001F000-\U0001FAFF☀-➿]", pagina))

    def test_temas_impressao_e_acessibilidade_basica(self):
        _, pagina, _, _ = self.gerar()
        for trecho in ("prefers-color-scheme:dark", "@media print", "size:A4", ":focus-visible", "<main>", "<header",
                       "<footer>", 'name="viewport"', 'aria-live="polite"', "min-height:2.9rem"):
            self.assertIn(trecho, pagina, trecho)
        self.assertEqual(pagina.count("<h1>"), 1)
        # toda seção tem título ligado a ela
        for ident in re.findall(r'aria-labelledby="([^"]+)"', pagina):
            self.assertEqual(pagina.count(f'<h2 id="{ident}"'), 1, ident)

    def test_avisos_dos_scripts_ficam_visiveis(self):
        _, pagina, _, _ = self.gerar()
        visivel = texto_visivel(pagina)
        avisos = self.lista["avisos"] + self.placar["avisos"] + self.ler_json(self.arq["agenda"])["avisos"]
        self.assertGreater(len(avisos), 1)
        for aviso in avisos:
            self.assertIn(aviso, visivel)
        self.assertIn("Há avisos do sistema no fim desta página.", visivel)
        css = re.search(r"<style>(.*?)</style>", pagina, re.S).group(1)
        tela = css.split("@media print")[0]
        self.assertIsNone(re.search(r"\.avisos[^{]*\{[^}]*display:none", tela))
        self.assertIsNone(re.search(r"\.avisos[^{]*\{[^}]*display:none", css.split("@media print")[1]))


class TestePlacarNoPainel(ComPainel):
    def test_numeros_identicos_aos_do_json(self):
        _, pagina, _, _ = self.gerar()
        mostrados = re.findall(r'data-indicador="([^"]+)" data-valor="([^"]*)">([^<]*)<', pagina)
        self.assertEqual([m[0] for m in mostrados], TRES.split(","))
        for chave, bruto, texto in mostrados:
            ind = self.placar["indicadores"][chave]
            self.assertEqual(json.loads(bruto), ind["valor"], chave)
            self.assertIs(type(json.loads(bruto)), type(ind["valor"]), chave)
            self.assertEqual(texto, str(ind["valor"]).replace(".", ","), chave)
            visivel = texto_visivel(pagina)
            self.assertIn(ind["rotulo"], visivel)
            self.assertIn(ind["definicao"], visivel)
            antes, dif = ind["partida"]["antes"], ind["partida"]["diferenca"]
            self.assertIn(f"Medição de partida (30/09/2026): {str(antes).replace('.', ',')} . Diferença: "
                          f"+{str(dif).replace('.', ',')}", re.sub(r"\s+", " ", visivel), chave)

    def test_sem_partida_diz_que_falta_e_nao_inventa_comparacao(self):
        placar = json.loads(json.dumps(self.placar))
        placar.pop("comparacoes")
        for ind in placar["indicadores"].values():
            ind.pop("partida")
        _, pagina, _, _ = self.gerar(trocar={"placar": self.gravar("placar-sem-partida", placar)})
        self.assertEqual(pagina.count("A medição de partida ainda não foi guardada."), 3)
        self.assertNotIn("Diferença", texto_visivel(pagina))

    def test_numero_nao_medido_aparece_com_o_motivo(self):
        placar = json.loads(json.dumps(self.placar))
        ind = placar["indicadores"]["clientes_ativos"]
        ind.update({"valor": None, "situacao": "não medido", "motivo_nao_medido": "pedidos não informados"})
        ind["partida"] = {"antes": 70, "depois": None, "diferenca": None, "observacao": "não medido neste mês"}
        _, pagina, _, _ = self.gerar(trocar={"placar": self.gravar("placar-nao-medido", placar)})
        self.assertIn('data-indicador="clientes_ativos" data-valor="">não medido<', pagina)
        visivel = texto_visivel(pagina)
        self.assertIn("Motivo: pedidos não informados.", visivel)
        self.assertIn("Diferença não calculada: não medido neste mês.", visivel)

    def test_sem_escolha_dos_tres_numeros_o_painel_avisa(self):
        saida = os.path.join(self.tmp, "sem-numeros.html")
        with redirect_stdout(io.StringIO()):
            painel.principal(["--placar", self.arq["placar"], "--hoje", HOJE, "--hora", "08:40", "--saida", saida,
                              "--config", os.path.join(self.tmp, "sem-config.json")])
        with open(saida, encoding="utf-8") as f:
            pagina = f.read()
        self.assertEqual(pagina.count("data-indicador="), 3)
        self.assertIn("Os três números da empresa não foram informados ao painel.", pagina)
        self.assertIn("Empresa não informada", pagina)

    def test_numero_pedido_que_nao_existe_vira_aviso(self):
        _, pagina, _, _ = self.gerar(extra=["--numeros", "clientes_ativos,conversao"])
        self.assertEqual(pagina.count("data-indicador="), 1)
        self.assertIn("O número &quot;conversao&quot; foi pedido para o painel, mas não está no placar gerado.", pagina)


class TesteEntradasFaltando(ComPainel):
    PEDIDO = {"lista": "quem eu contato hoje?", "placar": "mostra o placar", "agenda": "bom dia", "resumo": "bom dia",
              "para-saber": "bom dia"}

    def test_cada_entrada_faltando_gera_painel_com_aviso_simples(self):
        for falta in ENTRADAS:
            with self.subTest(falta=falta):
                codigo, pagina, tela, _ = self.gerar(sem=(falta,))
                self.assertEqual(codigo, 0)
                self.assertIn("Blocos sem dados:", tela)
                for titulo in TITULOS:
                    self.assertIn(titulo, pagina, titulo)
                visivel = texto_visivel(pagina)
                if falta == "mensagens":
                    self.assertEqual(pagina.count("<button"), 0)
                    self.assertIn("Nenhuma mensagem redigida neste painel.", visivel)
                else:
                    self.assertEqual(visivel.count("Para preencher, peça ao agente"), 1)
                    self.assertIn(f'"{self.PEDIDO[falta]}"', visivel)
                if falta == "para-saber":
                    self.assertNotIn("prioridades</h2>", pagina)
                if falta == "lista":   # mensagens sem lista continuam disponíveis para copiar
                    self.assertIn("Mensagens para quem não está na lista", pagina)
                    self.assertEqual(pagina.count("<button"), 2)

    def test_sem_nenhuma_entrada(self):
        codigo, pagina, tela, _ = self.gerar(sem=ENTRADAS)
        self.assertEqual(codigo, 0)
        self.assertEqual(texto_visivel(pagina).count("Para preencher, peça ao agente"), 5)
        self.assertNotIn("avisos do sistema", pagina)
        self.assertNotIn("<button", pagina)
        self.assertIn("só para leitura", pagina)

    def test_arquivo_que_nao_existe_ou_quebrado_nao_derruba_e_vira_aviso(self):
        quebrado = os.path.join(self.tmp, "quebrado.json")
        with open(quebrado, "w", encoding="utf-8") as f:
            f.write("{isto não é JSON")
        codigo, pagina, _, _ = self.gerar(trocar={"lista": os.path.join(self.tmp, "nao-existe.json"), "placar": quebrado,
                                                  "resumo": self.gravar("resumo-lista", [1, 2])})
        self.assertEqual(codigo, 0)
        visivel = texto_visivel(pagina)
        self.assertIn("Não encontrei o arquivo de lista do dia.", visivel)
        self.assertIn("Não consegui ler o arquivo de placar.", visivel)
        self.assertIn("O arquivo de resumo do dia não está no formato esperado.", visivel)

    def test_lista_vazia_e_agenda_sem_eventos(self):
        lista = dict(self.lista, lista=[])
        _, pagina, _, _ = self.gerar(trocar={"lista": self.gravar("lista-vazia", lista),
                                             "agenda": self.gravar("agenda-vazia", {"eventos": [], "avisos": []})})
        self.assertIn("Ninguém para contatar hoje pelas regras atuais.", pagina)
        self.assertIn("Nenhum compromisso na agenda de hoje.", pagina)

    def test_agenda_de_conector_no_formato_minimo(self):
        arq = self.gravar("agenda-conector", {"origem": "agenda conectada", "eventos": [
            {"hora_inicio": "09:15", "hora_fim": "09:45", "titulo": "Visita à loja"}, {"dia_inteiro": True, "titulo": "Feira"}]})
        _, pagina, _, _ = self.gerar(trocar={"agenda": arq})
        visivel = texto_visivel(pagina)
        for trecho in ("09:15", "até 09:45", "Visita à loja", "Dia todo", "Feira", "Origem: agenda conectada"):
            self.assertIn(trecho, visivel)

    def test_lista_de_outro_dia_vira_aviso(self):
        lista = dict(self.lista, data_referencia="2026-12-01")
        _, pagina, _, _ = self.gerar(trocar={"lista": self.gravar("lista-antiga", lista)})
        self.assertIn("A lista do dia neste painel é de 01/12/2026, não de hoje.", pagina)

    def test_parametros_invalidos_dao_erro_claro(self):
        for extra in (["--hora", "8h40"], ["--mostrar", "0"], ["--hoje", "ontem"]):
            with self.assertRaises(painel.vc.ErroVendas):
                with redirect_stdout(io.StringIO()):
                    painel.principal(["--saida", os.path.join(self.tmp, "x.html")] + extra)

    def test_painel_nao_altera_as_entradas(self):
        def bytes_das_entradas():
            conteudo = {}
            for n, c in self.arq.items():
                with open(c, "rb") as f:
                    conteudo[n] = f.read()
            return conteudo
        antes = bytes_das_entradas()
        arquivos = set(os.listdir(self.tmp))
        self.gerar()
        self.assertEqual(antes, bytes_das_entradas())
        self.assertLessEqual(set(os.listdir(self.tmp)) - arquivos, {"painel-teste.html"})


class TesteEscapeEDocumento(ComPainel):
    NOME = 'Açaí & Cia "D\'Ávila" <script>alert(1)</script> <b>'

    def test_escape_de_html_em_todos_os_campos(self):
        mau = '"><img src=x onerror=alert(1)> & <i>ção</i>'
        lista = json.loads(json.dumps(self.lista))
        item = lista["lista"][0]
        item.update({"cliente": self.NOME, "frase": "retorno <u>combinado</u>; último pedido de R$ 10,00 & \"aspas\"",
                     "motivo": "cliente <parado>", "telefone": "<tel>", "cidade": "São João <del Rei>"})
        lista["avisos"] = ["Aviso com <marca> & 'aspas'"]
        resumo = self.ler_json(self.arq["resumo"])
        resumo["retornos_vencidos"][0].update({"cliente": self.NOME, "proximo_passo": mau})
        placar = json.loads(json.dumps(self.placar))
        placar["indicadores"]["clientes_ativos"].update({"rotulo": "Ativos <x>", "definicao": mau, "unidade": "<un>"})
        trocar = {
            "lista": self.gravar("lista-ma", lista), "resumo": self.gravar("resumo-mau", resumo),
            "placar": self.gravar("placar-mau", placar),
            "agenda": self.gravar("agenda-ma", {"origem": mau, "eventos": [{"hora_inicio": "<10>", "hora_fim": mau,
                                                                             "titulo": self.NOME, "local": mau}]}),
            "mensagens": self.gravar("mensagens-mas", {"mensagens": [
                {"contato_id": item["contato_id"], "texto": "Oi </p></div><script>alert(2)</script> ção", "modelo": mau,
                 "variacao": "<v>"}, {"cliente": "Fora <da> lista", "texto": mau}]}),
            "para-saber": self.gravar("saber-mau", {"prioridades": [{"texto": mau, "porque": mau, "fonte": mau}],
                                                    "para_saber": {"texto": mau, "origem": self.NOME}}),
        }
        _, pagina, _, _ = self.gerar(trocar=trocar, empresa=self.NOME)
        corpo = re.sub(r"<(style|script)>.*?</\1>", "", pagina, flags=re.S)
        for marca in ("<img", "<i>", "<u>", "<b>", "<x>", "<un>", "<tel>", "<del", "<marca>", "<parado>", "<10>", "<v>", "<da>",
                      "alert(1)</script>", "alert(2)</script>", "onerror=alert(1)>"):
            self.assertNotIn(marca, corpo, marca)
        self.assertEqual(pagina.count("<script"), 1)
        self.assertEqual(pagina.count("</script>"), 1)
        # o texto continua legível, com aspas, sinal de menor e acento
        visivel = texto_visivel(pagina)
        self.assertGreaterEqual(visivel.count(self.NOME), 4)   # título, cabeçalho, cartão, retorno, agenda, origem
        self.assertIn(html.escape(self.NOME, quote=True), pagina)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", pagina)
        self.assertIn("D&#x27;Ávila", pagina)
        self.assertIn(mau, visivel)
        self.assertIn("Fora <da> lista", visivel)
        # as marcas do próprio painel continuam equilibradas
        for marca in ("section", "ol", "ul", "li", "div", "p", "h2", "h3", "main", "footer", "blockquote"):
            self.assertEqual(len(re.findall(rf"<{marca}[ >]", corpo)), corpo.count(f"</{marca}>"), marca)

    def test_documento_nunca_aparece(self):
        lista = json.loads(json.dumps(self.lista))
        a, b, c = lista["lista"][0], lista["lista"][1], lista["lista"][2]
        a.update({"numeroDocumento": CNPJ_FALSO, "cpf": CPF_SEM_PONTO, "observacoes": "doc " + CNPJ_FALSO,
                  "frase": a["frase"] + f", CPF {CPF_FALSO}"})
        a["contato"] = {"nome": "x", "numeroDocumento": CNPJ_SEM_PONTO, "CNPJ": CNPJ_FALSO}
        b["cliente"] = f"Loja do Zé {CPF_FALSO}"
        c["cidade"] = f"Centro, cnpj {CNPJ_SEM_PONTO}"
        resumo = self.ler_json(self.arq["resumo"])
        resumo["retornos_vencidos"][0]["proximo_passo"] = f"Mandar boleto para {CPF_SEM_PONTO}"
        trocar = {
            "lista": self.gravar("lista-doc", lista), "resumo": self.gravar("resumo-doc", resumo),
            "mensagens": self.gravar("mensagens-doc", {"mensagens": [
                {"contato_id": a["contato_id"], "texto": f"Seu cadastro {CNPJ_FALSO} está certo?"}]}),
            "agenda": self.gravar("agenda-doc", {"eventos": [{"hora_inicio": "10:00", "titulo": f"Reunião {CNPJ_SEM_PONTO}"}]}),
            "para-saber": self.gravar("saber-doc", {"prioridades": [{"texto": f"Ligar para o CPF {CPF_SEM_PONTO}"}],
                                                    "para_saber": {"texto": f"Cliente {CPF_FALSO} reclamou"}}),
        }
        codigo, pagina, tela, _ = self.gerar(trocar=trocar, empresa=f"Serra Clara {CNPJ_FALSO}")
        self.assertEqual(codigo, 0)
        for doc in (CPF_FALSO, CNPJ_FALSO, CPF_SEM_PONTO, CNPJ_SEM_PONTO, "numeroDocumento"):
            self.assertNotIn(doc, pagina, doc)
        self.assertIsNone(painel.vc._RE_DOCUMENTO.search(texto_visivel(pagina)))
        self.assertIsNone(re.search(r"(?<!\d)\d{11}(?!\d)|(?<!\d)\d{14}(?!\d)", texto_visivel(pagina)))
        self.assertIn("Loja do Zé (dado omitido)", pagina)
        self.assertIn("foram omitidos desta página", texto_visivel(pagina))
        self.assertIn("omitidos do painel", tela)

    def test_telefone_nao_e_confundido_com_documento(self):
        lista = json.loads(json.dumps(self.lista))
        lista["lista"][0]["telefone"] = "11987654321"
        lista["lista"][1]["telefone"] = "(11) 98765-4321"
        _, pagina, tela, _ = self.gerar(trocar={"lista": self.gravar("lista-fone", lista)})
        self.assertIn("11987654321", pagina)
        self.assertIn("(11) 98765-4321", pagina)
        self.assertNotIn("omitidos", tela)
        self.assertNotIn("(dado omitido)", pagina)

    def test_exemplo_sintetico_nao_traz_documento(self):
        _, pagina, tela, _ = self.gerar()
        self.assertIsNone(painel.vc._RE_DOCUMENTO.search(pagina))
        self.assertNotIn("omitid", pagina + tela)


class TestePainelPelaLinhaDeComando(ComPainel):
    def test_ajuda_documenta_os_formatos_novos(self):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel.py"), "--help"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        for trecho in ("--lista", "--placar", "--agenda", "--resumo", "--mensagens", "--para-saber", "--numeros", "--empresa",
                       "--saida", "Exemplo", '"mensagens": [', '"prioridades": [', '"para_saber": {', "contato_id", "texto",
                       "CPF e CNPJ nunca aparecem"):
            self.assertIn(trecho, p.stdout, trecho)

    def test_saida_padrao_e_saidas_painel_html(self):
        pasta = tempfile.mkdtemp(prefix="painel-cli-")
        try:
            p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel.py"), "--empresa", "Serra Clara", "--hoje", HOJE,
                                "--lista", self.arq["lista"]], capture_output=True, text=True, encoding="utf-8", cwd=pasta)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue(os.path.isfile(os.path.join(pasta, "saidas", "painel.html")))
            self.assertEqual(os.listdir(pasta), ["saidas"])
            self.assertEqual(os.listdir(os.path.join(pasta, "saidas")), ["painel.html"])
            ruim = subprocess.run([sys.executable, os.path.join(SCRIPTS, "painel.py"), "--hora", "25:00"],
                                  capture_output=True, text=True, encoding="utf-8", cwd=pasta)
            self.assertEqual(ruim.returncode, 2)
            self.assertIn("ERRO:", ruim.stderr)
            self.assertNotIn("Traceback", ruim.stderr)
        finally:
            shutil.rmtree(pasta, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
