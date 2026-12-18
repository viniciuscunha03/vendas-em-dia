"""Tarefa 13: o fechamento mostra o que foi resolvido e o Hoje tem uma primeira coisa só."""
import json
import os
import re
import shutil
import subprocess
import unittest

from testes import apoio

HOJE_JS = os.path.join(apoio.RAIZ, "web", "js", "02-hoje.js")

RODAR = r"""
const fs = require("fs"), vm = require("vm");
const ctx = { TELAS: {}, setInterval: function () {}, plural: function (n, um, muitos) { return n + " " + (n === 1 ? um : muitos); } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
const blocos = { tarefas: { tipo: "tarefa" }, fixo: { tipo: "fixo" }, fechar: { tipo: "fechar_dia" } };
function it(id, estado, bloco, tipo) { return { id: id, titulo: "Item " + id, estado: estado, acao: { tipo: tipo || "contato" }, _b: blocos[bloco] }; }
const todos = [it("a", "feito", "tarefas"), it("b", "sem_resposta", "tarefas"), it("c", "pendente", "tarefas"),
  it("d", "amanha", "tarefas"), it("e", "feito", "fixo", "evento"), it("fechar", "feito", "fechar", "fechar")];
const D = { contatos: { outros: [], sem_passo: [], retornos: [] }, todos: todos, blocoDe: function (x) { return x._b; } };
const r = ctx.resolvidosDoDia(D);
const vazio = ctx.resolvidosDoDia({ contatos: { outros: [], sem_passo: [], retornos: [] }, todos: [], blocoDe: function () { return null; } });
console.log(JSON.stringify({ feitos: r.feitos.map(x => x.id), tentou: r.tentou.map(x => x.id), faltam: r.faltam.map(x => x.id),
  amanha: r.amanha, total: r.total, frase: ctx.frasePronto(r), fraseVazia: ctx.frasePronto(vazio) }));
"""


def fonte():
    with open(HOJE_JS, encoding="utf-8") as f:
        return f.read()


def corpo_funcao(texto, nome):
    i = texto.index("function " + nome + "(")
    j = texto.index("\nfunction ", i + 1)
    return texto[i:j]


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestResolvidos(unittest.TestCase):
    def test_conta_o_que_foi_resolvido(self):
        saida = subprocess.run(["node", "-e", RODAR, HOJE_JS], capture_output=True, text=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        r = json.loads(saida.stdout)
        self.assertEqual(r["feitos"], ["a"])          # compromisso fixo e o próprio fechamento não contam
        self.assertEqual(r["tentou"], ["b"])          # sem resposta conta como tentativa resolvida
        self.assertEqual(r["faltam"], ["c"])
        self.assertEqual(r["amanha"], 1)
        self.assertEqual(r["total"], 2)
        self.assertEqual(r["frase"], "Você resolveu 1 item e tentou contato com 1 cliente hoje.")  # 15/12: tentar não é resolver
        self.assertEqual(r["fraseVazia"], "Nenhum item marcado hoje.")


class TestTelaHoje(unittest.TestCase):
    def test_fechamento_nao_mostra_faltam(self):
        folha = corpo_funcao(fonte(), "folhaFecharDia")
        self.assertNotIn("Faltam", folha)
        self.assertIn("listaResolvidos", folha)
        # uma ação só: o mesmo botão fecha e passa o que falta para amanhã
        self.assertEqual(len(re.findall(r"botao\(", folha)), 1)
        self.assertIn('"amanha"', folha)

    def test_uma_primeira_coisa_so(self):
        texto = fonte()
        tela = texto[texto.index("TELAS.hoje = function"):]
        self.assertNotIn("folhaPrioridades", tela)    # prioridades sugeridas saem do topo do Hoje
        self.assertIn("folhaPrioridades", corpo_funcao(texto, "folhaReorganizar"))
        self.assertIn("H.px = px", tela)              # a agenda marca o mesmo item do cartão Agora
        self.assertIn('selo("sim", "Agora")', corpo_funcao(texto, "linhaBloco"))

    def test_sem_travessao(self):
        self.assertNotRegex(fonte(), "[" + chr(0x2013) + chr(0x2014) + "]")


ESPERA = r"""
const fs = require("fs"), vm = require("vm");
const ctx = { TELAS: {}, setInterval: function () {}, plural: function (n, um, muitos) { return n + " " + (n === 1 ? um : muitos); } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
console.log(JSON.stringify([ctx.esperaDe({ selo: "3 dias de atraso", motivo: "x" }), ctx.esperaDe({ selo: "1 dia de atraso" }),
  ctx.esperaDe({ selo: "", motivo: "Retorno combinado" })]));
"""


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestUrgentesQueFicam(unittest.TestCase):
    def test_espera_sem_culpa(self):
        saida = subprocess.run(["node", "-e", ESPERA, HOJE_JS], capture_output=True, text=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(json.loads(saida.stdout), ["esperando há 3 dias", "esperando há 1 dia", "Retorno combinado"])


class TestAjustesDaBia(unittest.TestCase):
    def test_hora_do_fechamento_aparece_uma_vez(self):
        # a hora fica no topo; o cartão não repete "Dia fechado às"
        self.assertNotIn("Dia fechado às", corpo_funcao(fonte(), "cartaoAgora"))
        tela = fonte()[fonte().index("TELAS.hoje = function"):]
        self.assertEqual(tela.count('"Dia fechado às "'), 1)

    def test_contador_nao_vira_1_de_1(self):
        tela = fonte()[fonte().index("TELAS.hoje = function"):]
        self.assertIn('p.estado.fechado ? contador(D, "feito", "feito", "Feito hoje", c.feito)', tela)

    def test_urgentes_em_destaque_sem_bloquear(self):
        texto = fonte()
        folha = corpo_funcao(texto, "folhaFecharDia")
        self.assertIn("urgentesQueFicam(r)", folha)
        self.assertLess(folha.index("urgentesQueFicam(r)"), folha.index('botao("Fechar o dia"'))
        urg = corpo_funcao(texto, "urgentesQueFicam")
        self.assertIn('"urgente"', urg)
        # desde 18/12 (revisor) a linha é por cliente: porCliente monta o texto de cada item com textoDoItem
        self.assertIn("porCliente(its, true)", urg)
        self.assertIn("textoDoItem(it", corpo_funcao(texto, "porCliente"))
        item = corpo_funcao(texto, "textoDoItem")
        self.assertIn("esperaDe(it)", item)
        self.assertIn("oQueEspera(it)", item)         # cada urgente diz o que espera, não só o nome
        self.assertIn("it.motivo", corpo_funcao(texto, "oQueEspera"))   # a tarefa diz de quem é
        self.assertNotIn("botao(", urg)            # só mostra; o fechamento continua com um toque
        self.assertNotIn("disabled", folha)
        for culpa in ("atrasou", "esqueceu", "deveria", "falhou"):
            self.assertNotIn(culpa, urg.lower())
            self.assertNotIn(culpa, item.lower())
            self.assertNotIn(culpa, corpo_funcao(texto, "oQueEspera").lower())

    def test_soma_do_topo_fecha(self):
        # 3 urgentes + 13 de hoje não davam 19: os "se der tempo" ganham contador próprio, sem toque a mais
        texto = fonte()
        self.assertIn("else c.extra++", corpo_funcao(texto, "montarDia"))
        tela = texto[texto.index("TELAS.hoje = function"):]
        self.assertIn('contador(D, "se_der_tempo", "extra", "Se der tempo", c.extra)', tela)
        self.assertIn('se_der_tempo: "Só se der tempo"', corpo_funcao(texto, "listaFiltrada"))


O_QUE_ESPERA = r"""
const fs = require("fs"), vm = require("vm");
const ctx = { TELAS: {}, setInterval: function () {}, plural: function (n, um, muitos) { return n + " " + (n === 1 ? um : muitos); } };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), ctx);
console.log(JSON.stringify([ctx.oQueEspera({ acao: { tipo: "email" }, motivo: "Pedido de dezembro" }),
  ctx.oQueEspera({ acao: { tipo: "contato" }, motivo: "Retorno combinado para 01/12" }),
  ctx.oQueEspera({ acao: { tipo: "tarefa" }, motivo: "Casa Pimenta" }), ctx.oQueEspera({ acao: { tipo: "cobranca" } })]));
"""


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestOQueEspera(unittest.TestCase):
    def test_diz_o_que_espera(self):
        saida = subprocess.run(["node", "-e", O_QUE_ESPERA, HOJE_JS], capture_output=True, text=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(json.loads(saida.stdout), ["e-mail sem resposta", "retorno combinado", "Casa Pimenta", ""])


if __name__ == "__main__":
    unittest.main()
