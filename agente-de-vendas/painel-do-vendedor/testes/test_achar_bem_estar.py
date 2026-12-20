"""Tarefa 14, rodada das 5h de 09/12: a Bem-estar é fácil de achar no celular (atalho no Início, sem passar de
7 abas na barra de baixo) e a janela "Fechar o dia" de Tarefas começa pelo que ela resolveu, com a mesma conta e
a mesma frase da aba Bem-estar."""
import json
import os
import re
import shutil
import subprocess
import unittest

from testes import apoio

JS = os.path.join(apoio.RAIZ, "web", "js")


def ler(nome):
    with open(os.path.join(JS, nome), encoding="utf-8") as f:
        return f.read()


def corpo_funcao(texto, nome):
    i = texto.index("function " + nome + "(")
    j = texto.find("\nfunction ", i + 1)
    return texto[i:j if j > 0 else len(texto)]


class TestAcharBemEstar(unittest.TestCase):
    def test_barra_de_baixo_continua_com_7_abas(self):
        base = ler("01-base.js")
        nav = base[base.index("var NAV = ["):base.index("];", base.index("var NAV = ["))]
        self.assertEqual(len(re.findall(r"\{ r: ", nav)), 7)
        self.assertNotIn("bem-estar", nav)
        self.assertIn('r: "bem-estar"', base[base.index("var NAV_MAIS"):])   # segue na lateral e no Mais

    def test_atalho_no_inicio(self):
        ini = ler("02a-inicio.js")
        self.assertIn('href: "#/bem-estar"', ini)
        self.assertIn('k: "w-bem"', ini)
        self.assertIn('"Seu dia termina às "', ini)
        self.assertIn("text: fraseAtalhoBem(D, p)", ini)
        with open(os.path.join(apoio.RAIZ, "web", "estilo.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("@media (min-width:900px){ .w-dia .w-bem{display:none} }", css)   # só no celular

    def test_atalho_sem_saude(self):
        ini = ler("02a-inicio.js")
        trecho = ini[ini.index("atalho da aba Bem-estar"):ini.index("]));", ini.index("atalho da aba Bem-estar"))].lower()
        for palavra in ("humor", "sono", "sintoma", "cansa", "estresse", "ansiedade", "sentindo"):
            self.assertNotIn(palavra, trecho)


class TestFecharSemRolar(unittest.TestCase):
    def test_fechar_o_dia_no_topo_de_tarefas(self):
        hoje = ler("02-hoje.js")
        tela = hoje[hoje.index("TELAS.hoje = function"):]
        topo = tela[tela.index('var cab = el("header"'):tela.index("var px = proximaAcao(D)")]
        self.assertIn('k: "topo-fechar" }, folhaFecharDia)', topo)          # no topo, perto do resumo do dia
        self.assertIn('p.estado.fechado ? null : botao("Fechar o dia"', topo)  # some depois de fechado
        # tarefa 14 (09/12): com cara de botão (contorno), mas nunca cheio: o Agora segue como ação principal
        perto = topo[topo.index("topo-fechar") - 80:]
        self.assertIn('"bt contorno pequeno"', perto)
        self.assertNotIn("cheio", perto)


ATALHO = r"""
const fs = require("fs"), vm = require("vm");
const ctx = { TELAS: {}, setInterval: function () {}, hh: function (m) { return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0"); }, plural: function (n, um, muitos) { return n + " " + (n === 1 ? um : muitos); } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8") + "\n" + fs.readFileSync(process.argv[2], "utf8"), ctx);
const bl = { tipo: "tarefa" };
function D(agora, estado) { return { contatos: { outros: [], sem_passo: [], retornos: [] }, agoraM: agora, J: { fim: 18 * 60 }, todos: [{ id: "a", estado: estado, acao: { tipo: "contato" }, _b: bl }], blocoDe: function (x) { return x._b; } }; }
console.log(JSON.stringify([ctx.fraseAtalhoBem(D(600, "pendente"), { estado: {} }), ctx.fraseAtalhoBem(D(1100, "pendente"), { estado: {} }),
  ctx.fraseAtalhoBem(D(1100, "feito"), { estado: {} }), ctx.fraseAtalhoBem(D(900, "pendente"), { estado: { fechado: "15:00" } })]));
"""


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestAtalhoDepoisDoFim(unittest.TestCase):
    def test_atalho_nao_promete_o_que_nao_ha(self):
        saida = subprocess.run(["node", "-e", ATALHO, os.path.join(JS, "02-hoje.js"), os.path.join(JS, "02a-inicio.js")],
                               capture_output=True, text=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(json.loads(saida.stdout), ["Seu dia termina às 18:00", "Seu dia terminou às 18:00",
                                                    "Você resolveu 1 item hoje.", "Dia fechado às 15:00"])


RODAR = r"""
const fs = require("fs"), vm = require("vm");
const ctx = { TELAS: {}, setInterval: function () {}, plural: function (n, um, muitos) { return n + " " + (n === 1 ? um : muitos); } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const vazio = { total: 0 }, dois = { total: 2 , feitos: [1, 2], outros: [], tentou: [] };
console.log(JSON.stringify([ctx.fraseFechamento(vazio, false), ctx.fraseFechamento(vazio, true), ctx.fraseFechamento(dois, false)]));
"""


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestFraseDoFechamento(unittest.TestCase):
    def test_frase_comeca_pelo_que_ela_resolveu(self):
        saida = subprocess.run(["node", "-e", RODAR, os.path.join(JS, "02-hoje.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        antes, depois, com = json.loads(saida.stdout)
        self.assertEqual(antes, "Amanhã o painel começa pelo que ficou.")           # antes do fim não diz que terminou
        self.assertEqual(depois, "Seu dia terminou. Amanhã o painel começa pelo que ficou.")
        self.assertEqual(com, "Você resolveu 2 itens hoje.")
        for f in (antes, depois):
            self.assertNotIn("Nenhum item marcado", f)


class TestMesmaContaNasDuasAbas(unittest.TestCase):
    def test_tarefas_e_bem_estar_usam_a_mesma_frase(self):
        hoje, bem = ler("02-hoje.js"), ler("08-bem-estar.js")
        folha = corpo_funcao(hoje, "folhaFecharDia")
        self.assertIn("resolvidosDoDia(D)", folha)
        self.assertIn("fraseFechamento(r,", folha)
        self.assertNotIn("frasePronto(", folha)
        self.assertLess(folha.index("fraseFechamento"), folha.index("urgentesQueFicam"))   # começa pelo que resolveu
        self.assertIn("fraseFechamento(r, true)", corpo_funcao(hoje, "cartaoAgora"))
        self.assertIn("fraseFechamento(r, true)", bem)
        self.assertIn("resolvidosDoDia(D)", bem)
        self.assertNotIn("function fraseFechamento", bem)   # uma função só, sem cópia que possa divergir

    def test_aplicativo_e_demonstracao_iguais(self):
        with open(os.path.join(apoio.RAIZ, "web", "app.js"), encoding="utf-8") as f:
            app = f.read()
        self.assertEqual(app.count("function fraseFechamento("), 1)
        self.assertIn('k: "w-bem"', app)
        demo = os.path.join(apoio.RAIZ, "demo", "painel-demo.html")
        with open(demo, encoding="utf-8") as f:
            html = f.read()
        self.assertEqual(html.count("function fraseFechamento("), 1)   # a demonstração leva o mesmo app.js
        self.assertIn('k: "w-bem"', html)


if __name__ == "__main__":
    unittest.main()
