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
const D = { todos: todos, blocoDe: function (x) { return x._b; } };
const r = ctx.resolvidosDoDia(D);
const vazio = ctx.resolvidosDoDia({ todos: [], blocoDe: function () { return null; } });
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
        self.assertEqual(r["frase"], "Você resolveu 2 itens hoje.")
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


if __name__ == "__main__":
    unittest.main()
