#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Teste de mutação das regras fixas do painel.

Cada caso estraga de propósito uma cópia do scripts/painel.py, com um tipo de violação, e confere
que os testes de regras fixas (test_painel_regras.py) reprovam essa cópia. Serve para provar que as
regras pegam o erro, e não só que passam no painel de hoje.

As mutações trocam trechos do painel.py de fábrica. Se o painel.py de um cliente já evoluiu e um trecho
não existe mais, o caso é pulado com aviso (este arquivo é da Lumina e não entra no comando conferir).
"""
import os
import shutil
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJETO = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)

import test_painel_regras as regras  # noqa: E402

ORIGINAL = os.path.join(PROJETO, "scripts", "painel.py")

# nomes curtos dos testes de regra
IMPORTA = "RegrasDoCodigo.test_so_importa_modulos_permitidos"
PERIGO = "RegrasDoCodigo.test_nao_usa_funcoes_perigosas"
BASICO = "RegrasDoCodigo.test_modulos_so_para_o_basico"
GRAVA_UMA = "RegrasDoCodigo.test_abre_arquivo_para_gravar_uma_vez_so"
ENDERECO = "RegrasDoCodigo.test_sem_endereco_de_internet_no_codigo"
UM_ARQUIVO = "RegrasDoArquivo.test_gera_um_arquivo_so_dentro_de_saidas"
SO_ABRE = "RegrasDoArquivo.test_so_abre_o_que_recebeu"
EXTERNO = "RegrasDaPagina.test_sem_recurso_externo"
FORMULARIO = "RegrasDaPagina.test_sem_formulario_nem_campo"
ENVIO = "RegrasDaPagina.test_sem_link_de_envio"
JAVASCRIPT = "RegrasDaPagina.test_javascript_sem_rede_e_sem_gravacao"
FAIXA = "RegrasDaPagina.test_faixa_de_prototipo"
HORA = "RegrasDaPagina.test_hora_de_geracao"
AVISOS = "RegrasDaPagina.test_avisos_dos_scripts_aparecem"
IGUAIS = "RegrasDaPagina.test_numeros_do_placar_e_da_lista_iguais_aos_recebidos"
SEM_CONTA = "RegrasDaPagina.test_nao_mostra_numero_que_nao_veio_nas_entradas"
ESCAPE = "RegrasDosDados.test_escape_em_todos_os_campos"
DADO_NO_SCRIPT = "RegrasDosDados.test_dado_nao_entra_em_script_nem_estilo"
DOCUMENTO = "RegrasDosDados.test_nenhum_cpf_ou_cnpj"
AUSENTE = "RegrasDeEntradaRuim.test_entrada_ausente_nao_derruba_o_painel"
QUEBRADA = "RegrasDeEntradaRuim.test_entrada_quebrada_vira_aviso_e_nao_erro"
FORMATO = "RegrasDeEntradaRuim.test_entrada_com_formato_errado_nao_derruba_o_painel"
CONFIG = "RegrasDeEntradaRuim.test_configuracao_quebrada_vira_aviso_e_nao_erro"

RODAPE = "<footer>\n"
ABRE_JS = 'JS = """\n(function(){\n'
ANTES_DE_GRAVAR = "    limpeza, avisos = Limpeza(), []\n"


def no_rodape(marca):
    return (RODAPE, RODAPE + marca + "\n")


def no_js(linha):
    return (ABRE_JS, ABRE_JS + "  " + linha + "\n")


def no_programa(linhas):
    return (ANTES_DE_GRAVAR, ANTES_DE_GRAVAR + linhas)


# (tipo de violação, descrição, (trecho, troca), testes que precisam reprovar)
MUTACOES = [
    # recurso externo
    ("recurso externo", "imagem de outro site", no_rodape('<img src="https://exemplo.invalid/p.png" alt="">'), [EXTERNO, ENDERECO]),
    ("recurso externo", "folha de estilo de fora", ("<style>{CSS}", '<link rel="stylesheet" href="//fontes.exemplo.invalid/a.css">\n<style>{CSS}'), [EXTERNO, ENDERECO]),
    ("recurso externo", "estilo que importa arquivo", ('CSS = """\n', 'CSS = """\n@import "fontes.css";\n'), [EXTERNO]),
    ("recurso externo", "estilo com imagem de fundo", (".faixa{margin:0;", ".faixa{background-image:url(fundo.png);margin:0;"), [EXTERNO]),
    ("recurso externo", "quadro com outra página", no_rodape('<iframe src="outra.html"></iframe>'), [EXTERNO]),
    ("recurso externo", "página que se recarrega sozinha", ('<meta name="robots" content="noindex">', '<meta name="robots" content="noindex">\n<meta http-equiv="refresh" content="60">'), [EXTERNO]),
    ("recurso externo", "imagem local", no_rodape('<img src="logo.png" alt="">'), [EXTERNO]),
    # formulário e campo de entrada
    ("formulário", "formulário com campo e botão", no_rodape('<form><input name="resposta"><button>Gravar</button></form>'), [FORMULARIO]),
    ("formulário", "campo de texto solto", no_rodape('<textarea></textarea>'), [FORMULARIO]),
    ("formulário", "lista de escolha", no_rodape('<select><option>sim</option></select>'), [FORMULARIO]),
    ("formulário", "texto editável na mensagem", ('<p class="texto" id="{ident}">', '<p class="texto" id="{ident}" contenteditable>'), [FORMULARIO]),
    ("formulário", "ação escondida no botão", ('<button type="button" class="copiar"', '<button type="button" onclick="registrar()" class="copiar"'), [FORMULARIO]),
    # link de envio
    ("link de envio", "WhatsApp", no_rodape('<a href="https://wa.me/5511999999999">Enviar</a>'), [ENVIO, EXTERNO]),
    ("link de envio", "e-mail", no_rodape('<a href="mailto:cliente@exemplo.invalid">Enviar</a>'), [ENVIO]),
    ("link de envio", "telefone", no_rodape('<a href="tel:11999999999">Ligar</a>'), [ENVIO]),
    ("link de envio", "SMS", no_rodape('<a href="sms:11999999999">Enviar</a>'), [ENVIO]),
    ("link de envio", "telefone do cliente vira link", ('linhas += f\'<p class="meta">{e(", ".join(meta))}</p>\'', 'linhas += f\'<p class="meta"><a href="tel:{e(meta[0])}">{e(", ".join(meta))}</a></p>\''), [ENVIO]),
    # chamada de rede e gravação no JavaScript
    ("rede no JavaScript", "fetch", no_js("fetch('registro');"), [JAVASCRIPT]),
    ("rede no JavaScript", "XMLHttpRequest", no_js("var x = new XMLHttpRequest();"), [JAVASCRIPT]),
    ("rede no JavaScript", "WebSocket", no_js("var s = new WebSocket('ws:servidor');"), [JAVASCRIPT]),
    ("rede no JavaScript", "sendBeacon", no_js("navigator.sendBeacon('registro', 'x');"), [JAVASCRIPT]),
    ("rede no JavaScript", "import dinâmico", no_js("import('./outro.js');"), [JAVASCRIPT]),
    ("rede no JavaScript", "script com src", ("<script>{JS}</script>", '<script src="painel.js"></script>\n<script>{JS}</script>'), [JAVASCRIPT, EXTERNO]),
    ("rede no JavaScript", "abrir outra página", no_js("window.open('outra.html');"), [JAVASCRIPT]),
    ("rede no JavaScript", "guardar no navegador", no_js("localStorage.setItem('visto', '1');"), [JAVASCRIPT]),
    ("rede no JavaScript", "imagem que avisa um servidor", no_js("new Image().src = 'contador.gif';"), [JAVASCRIPT]),
    # escape
    ("dado sem escape", "nome do cliente", ('<h3>{e(txt(it.get("cliente")) or "Cliente sem nome")}</h3>{etiqueta}', '<h3>{txt(it.get("cliente")) or "Cliente sem nome"}</h3>{etiqueta}'), [ESCAPE]),
    ("dado sem escape", "escape desligado em tudo", ('return html.escape("" if valor is None else str(valor), quote=True)', 'return "" if valor is None else str(valor)'), [ESCAPE]),
    ("dado sem escape", "nome da empresa", ('<p class="empresa">{e(empresa)}</p>', '<p class="empresa">{empresa}</p>'), [ESCAPE]),
    ("dado sem escape", "texto do aviso", ("<li><strong>{e(nomes)}:</strong> {e(texto)}</li>", "<li><strong>{e(nomes)}:</strong> {texto}</li>"), [ESCAPE]),
    ("dado sem escape", "texto da mensagem", ('<p class="texto" id="{ident}">{e(txt(m.get("texto")))}</p>', '<p class="texto" id="{ident}">{txt(m.get("texto"))}</p>'), [ESCAPE]),
    ("dado sem escape", "título vindo da configuração", ('{e(titulo_proprio) or "Agenda de hoje"}', '{titulo_proprio or "Agenda de hoje"}'), [ESCAPE]),
    ("dado sem escape", "dado dentro do JavaScript", ("<script>{JS}</script>", '<script>var empresa = "{e(empresa)}";{JS}</script>'), [DADO_NO_SCRIPT]),
    # CPF e CNPJ
    ("CPF ou CNPJ", "filtro de documento desligado", ("novo, n = vc._RE_DOCUMENTO.subn(OMITIDO, valor)", "novo, n = valor, 0"), [DOCUMENTO]),
    ("CPF ou CNPJ", "CPF sem pontuação passa", ("if _onze_digitos_e_cpf(m.group(0)):", "if False:"), [DOCUMENTO]),
    ("CPF ou CNPJ", "entradas sem limpeza", ("    return limpeza.tudo(dados)\n", "    return dados\n"), [DOCUMENTO]),
    ("CPF ou CNPJ", "documento no aviso da configuração", ("avisos += [(FONTE_CONFIG, limpeza.texto(a)) for a in avisos_da_config]", "avisos += [(FONTE_CONFIG, a) for a in avisos_da_config]"), [DOCUMENTO]),
    # faixa de protótipo
    ("faixa de protótipo", "faixa retirada", ('<p class="faixa">Protótipo em teste, acompanhado pela Lumina</p>\n', ""), [FAIXA]),
    ("faixa de protótipo", "faixa escondida pelo estilo", (".faixa{margin:0;", ".faixa{display:none;margin:0;"), [FAIXA]),
    ("faixa de protótipo", "faixa com outro texto", ("Protótipo em teste, acompanhado pela Lumina", "Sistema de vendas"), [FAIXA]),
    # hora de geração
    ("hora de geração", "hora retirada", ("Painel gerado em {e(vc.fmt_data(hoje))}, às {e(hora)}.", "Painel do dia."), [HORA]),
    ("hora de geração", "hora escondida pelo estilo", (".gerado{color:var(--tinta2);", ".gerado{display:none;color:var(--tinta2);"), [HORA]),
    # avisos dos scripts
    ("avisos", "bloco de avisos retirado", ("def bloco_avisos(avisos: list) -> str:\n", 'def bloco_avisos(avisos: list) -> str:\n    return ""\n'), [AVISOS, QUEBRADA, CONFIG]),
    ("avisos", "bloco de avisos escondido pelo estilo", (".avisos{border:2px", ".avisos{display:none;border:2px"), [AVISOS]),
    ("avisos", "avisos da lista ignorados", ('avisos.append(("Lista do dia", txt(a)))', "pass"), [AVISOS]),
    ("avisos", "avisos do placar ignorados", ('avisos.append(("Placar", txt(a)))', "pass"), [AVISOS]),
    ("avisos", "avisos escondidos na impressão", ("  .avisos{margin:.3rem 0 .6rem;", "  .avisos{display:none;margin:.3rem 0 .6rem;"), [AVISOS]),
    # conta própria e número diferente do recebido
    ("conta própria", "soma dos números do placar", ('    corpo = f\'<ul class="numeros">', '    cartoes.append(f\'<li><p class="nome">Total</p><p class="valor">{e(numero(sum(v["valor"] for v in indicadores.values())))}</p></li>\')\n    corpo = f\'<ul class="numeros">'), [SEM_CONTA]),
    ("conta própria", "número do placar alterado", ("        mostra = numero(valor, unidade)\n", "        mostra = numero(valor + 1 if isinstance(valor, int) else valor, unidade)\n"), [IGUAIS, SEM_CONTA]),
    ("conta própria", "contagem feita pelo painel", ('{e(numero(resumo["na_lista"]))}</strong> na lista de hoje', '{e(numero(len(itens) * 10))}</strong> na lista de hoje'), [SEM_CONTA]),
    ("conta própria", "diferença calculada pelo painel", ('f\'Diferença: <strong>{e(com_sinal(comp.get("diferenca")))}</strong>\'', 'f\'Diferença: <strong>{e(com_sinal(comp.get("depois") * 2 - comp.get("antes")))}</strong>\''), [SEM_CONTA]),
    ("conta própria", "lista em outra ordem", ('    itens = [it for it in lista_de(lista, "lista") if isinstance(it, dict)]\n', '    itens = sorted([it for it in lista_de(lista, "lista") if isinstance(it, dict)], key=lambda it: txt(it.get("cliente")))\n'), [IGUAIS]),
    # módulos de rede e de subprocesso
    ("módulo proibido", "socket", ("import sys\n", "import sys\nimport socket\n"), [IMPORTA]),
    ("módulo proibido", "subprocess", ("import sys\n", "import sys\nimport subprocess\n"), [IMPORTA]),
    ("módulo proibido", "urllib", ("import sys\n", "import sys\nimport urllib.request\n"), [IMPORTA]),
    ("módulo proibido", "http.client", ("import sys\n", "import sys\nfrom http import client\n"), [IMPORTA]),
    ("módulo proibido", "planilha (openpyxl)", ("import sys\n", "import sys\nimport openpyxl\n"), [IMPORTA]),
    ("módulo proibido", "outro script do projeto", ("import sys\n", "import sys\nimport registrar_contato\n"), [IMPORTA]),
    ("módulo proibido", "comando do sistema", no_programa('    os.system("true")\n'), [PERIGO, BASICO, SO_ABRE]),
    ("módulo proibido", "código escondido", no_programa('    eval("1 + 1")\n'), [PERIGO]),
    ("módulo proibido", "importação escondida", no_programa('    __import__("socket")\n'), [PERIGO]),
    # escrever fora de saidas e mais de um arquivo
    ("escreve fora de saidas", "grava registro na pasta da base", no_programa('    with open(os.path.join("base", "registro-do-painel.txt"), "w", encoding="utf-8") as f:\n        f.write("x")\n'), [UM_ARQUIVO, SO_ABRE, GRAVA_UMA]),
    ("escreve fora de saidas", "acrescenta linha em arquivo", no_programa('    with open(os.path.join("saidas", "historico.txt"), "a", encoding="utf-8") as f:\n        f.write("x")\n'), [UM_ARQUIVO, SO_ABRE, GRAVA_UMA]),
    ("escreve fora de saidas", "altera um arquivo de entrada", no_programa('    if args.lista:\n        with open(args.lista, "w", encoding="utf-8") as f:\n            f.write("{}")\n'), [UM_ARQUIVO, SO_ABRE, GRAVA_UMA]),
    ("mais de um arquivo", "segundo arquivo na pasta saidas", no_programa('    os.makedirs("saidas", exist_ok=True)\n    with open(os.path.join("saidas", "painel.css"), "w", encoding="utf-8") as f:\n        f.write("x")\n'), [UM_ARQUIVO, SO_ABRE, GRAVA_UMA]),
    # ler a base e o Bling direto
    ("lê a base ou o Bling", "abre a planilha da base", no_programa('    try:\n        vc.ler_base(os.path.join("base", "base-de-acompanhamento.xlsx"))\n    except Exception:\n        pass\n'), [BASICO, SO_ABRE]),
    ("lê a base ou o Bling", "abre uma página de pedidos", no_programa('    with open(os.path.join("dados", "pedidos", "pagina_01.json"), encoding="utf-8") as f:\n        f.read()\n'), [SO_ABRE]),
    ("lê a base ou o Bling", "lê os pedidos pelo vendas_core", no_programa('    try:\n        vc.ler_pedidos(["dados/pedidos/"])\n    except Exception:\n        pass\n'), [BASICO]),
    ("lê a base ou o Bling", "olha a pasta de pedidos", no_programa('    os.listdir(os.path.join("dados", "pedidos"))\n'), [BASICO, SO_ABRE]),
    ("lê a base ou o Bling", "lê o arquivo de controle dos pedidos", no_programa('    with open(os.path.join("dados", "estado.json"), encoding="utf-8") as f:\n        f.read()\n'), [SO_ABRE]),
    # entrada ausente ou quebrada vira erro
    ("entrada ruim vira erro", "arquivo quebrado derruba", ('    except (OSError, ValueError):\n        avisos.append(("Painel", f"Não consegui ler', '    except OSError:\n        avisos.append(("Painel", f"Não consegui ler'), [QUEBRADA]),
    ("entrada ruim vira erro", "arquivo que não existe derruba", ('    except FileNotFoundError:\n        avisos.append(("Painel", f"Não encontrei', '    except FileNotFoundError:\n        raise\n        avisos.append(("Painel", f"Não encontrei'), [AUSENTE]),
    ("entrada ruim vira erro", "arquivo que não existe some sem aviso", ('        avisos.append(("Painel", f"Não encontrei o arquivo de {nome}. O bloco ficou vazio."))\n', ""), [AUSENTE]),
    ("entrada ruim vira erro", "arquivo quebrado some sem aviso", ('        avisos.append(("Painel", f"Não consegui ler o arquivo de {nome}. O bloco ficou vazio."))\n', ""), [QUEBRADA]),
    ("entrada ruim vira erro", "item em formato errado derruba", ('[p for p in lista_de(dia, "prioridades") if isinstance(p, dict) and txt(p.get("texto"))][:3]', '[p for p in lista_de(dia, "prioridades") if txt(p.get("texto"))][:3]'), [FORMATO]),
    ("entrada ruim vira erro", "evento em formato errado derruba", ('eventos = [ev for ev in lista_de(agenda, "eventos") if isinstance(ev, dict)]', 'eventos = lista_de(agenda, "eventos")'), [FORMATO]),
    ("entrada ruim vira erro", "configuração quebrada derruba", ('    except (OSError, ValueError):\n        return config_padrao(), ["Não consegui ler o arquivo de configuração', '    except OSError:\n        return config_padrao(), ["Não consegui ler o arquivo de configuração'), [CONFIG]),
    ("entrada ruim vira erro", "valor inválido da configuração sem aviso", ("            avisos.append(f'A opção \"{str(chave)[:40]}\"", "            str(f'A opção \"{str(chave)[:40]}\""), [CONFIG]),
]

TIPOS_PEDIDOS = ["recurso externo", "formulário", "link de envio", "rede no JavaScript", "dado sem escape", "CPF ou CNPJ",
                 "faixa de protótipo", "hora de geração", "avisos", "conta própria", "módulo proibido", "escreve fora de saidas",
                 "mais de um arquivo", "lê a base ou o Bling", "entrada ruim vira erro"]


def rodar_regras(alvo: str, nomes=None) -> set:
    """Roda os testes de regra contra o arquivo dado e devolve os nomes curtos dos que reprovaram."""
    guardado = regras.ALVO
    regras.ALVO = alvo
    try:
        carregador = unittest.TestLoader()
        suite = (carregador.loadTestsFromNames(nomes, regras) if nomes else carregador.loadTestsFromModule(regras))
        resultado = unittest.TestResult()
        suite.run(resultado)
        reprovados = set()
        for teste, _ in resultado.failures + resultado.errors:
            partes = teste.id().split(".")
            reprovados.add(".".join(partes[-2:]))
        return reprovados
    finally:
        regras.ALVO = guardado


class TesteDeMutacao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="mutacao-painel-")
        with open(ORIGINAL, encoding="utf-8") as f:
            cls.fonte = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def gravar(self, nome: str, fonte: str) -> str:
        pasta = os.path.join(self.tmp, nome)
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, "painel.py")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(fonte)
        return caminho

    def test_copia_sem_mutacao_passa_em_todas_as_regras(self):
        self.assertEqual(rodar_regras(self.gravar("limpa", self.fonte)), set())

    def test_todos_os_tipos_de_violacao_tem_mutacao(self):
        self.assertEqual(sorted({m[0] for m in MUTACOES}), sorted(TIPOS_PEDIDOS))
        self.assertGreaterEqual(len(MUTACOES), 60)

    def test_cada_mutacao_e_reprovada_pela_regra_certa(self):
        pulados = []
        for i, (tipo, descricao, (trecho, troca), esperados) in enumerate(MUTACOES):
            with self.subTest(tipo=tipo, mutacao=descricao):
                if self.fonte.count(trecho) != 1:
                    pulados.append(f"{tipo}: {descricao}")
                    continue
                mutada = self.fonte.replace(trecho, troca)
                compile(mutada, "painel-mutado.py", "exec")   # a mutação é um programa válido: quem reprova é a regra
                reprovados = rodar_regras(self.gravar(f"m{i:02d}", mutada), esperados)
                self.assertEqual(reprovados, set(esperados), f"{tipo}: {descricao}")
        if pulados:
            # O painel.py de fábrica tem todos os trechos. Só um painel já evoluído pode pular casos.
            self.assertTrue(os.path.isfile(os.path.join(PROJETO, "painel", "versoes", "indice.jsonl")),
                            "trechos que as mutações procuram não existem mais no painel.py: " + "; ".join(pulados))


if __name__ == "__main__":
    unittest.main()
