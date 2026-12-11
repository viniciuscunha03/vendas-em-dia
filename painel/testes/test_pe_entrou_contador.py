"""Tarefa 16, rodada das 6h de 11/12. A vendedora (rodada das 5h) hesitou em três pontos:
1. "o pé não diz se Levar para a ficha também confirma as tarefas": o pé fixo da revisão tem uma frase curta.
2. "Confirmar e Não é isso ficam no meio da linha do tempo, longe do quadro Entrou agora": também no quadro.
3. "o ícone de Tarefas diz 16 e o Início diz 15": Levar para a ficha muda de tela sem atualizar o número do menu
   (pode tirar um item do dia ao trocar o próximo passo do cliente); a cada troca de tela os contadores vêm de novo.
O mesmo código de tela serve o servidor e a demonstração. Teste no navegador: testes/navegador_levar_ficha_pe.py."""
import os
import unittest

from testes import apoio

WEB = os.path.join(apoio.RAIZ, "web", "js")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class TestPeDaRevisao(unittest.TestCase):
    def test_pe_diz_o_que_cada_botao_faz(self):
        pos = ler("05-funil-pos.js")
        pe = pos[pos.index('el("div", { "class": "pe-fixo"'):]
        pe = pe[:pe.index("])\n")]
        self.assertIn('k: "pos-pe-diz"', pe)
        self.assertIn("PE_DIZ", pe)
        frase = pos[pos.index("var PE_DIZ = "):].split("\n")[0]
        for parte in ("Confirmar tudo", "com as tarefas", "Levar para a ficha", "não confirma as tarefas"):
            self.assertIn(parte, frase)
        self.assertNotIn("—", frase)
        self.assertNotIn("–", frase)
        # os dois botões apontam para a frase (leitor de tela)
        self.assertEqual(pe.count('"pos-pe-diz"'), 4)  # k, id e os dois botões
        with open(os.path.join(apoio.RAIZ, "web", "estilo.css"), encoding="utf-8") as f:
            self.assertIn(".pe-fixo .pe-diz{", f.read())


class TestEntrouAgora(unittest.TestCase):
    def test_confirmar_tambem_no_quadro_entrou_agora(self):
        cli = ler("04-clientes.js")
        entrou = cli[cli.index('"Entrou agora pela reunião", k: "f-entrou"'):]
        entrou = entrou[:entrou.index("var col =")]
        self.assertIn('botoesPessoal(a, "entrou-")', entrou)
        self.assertIn("Lado pessoal, confirmado: ", entrou)
        # a linha do tempo continua com os mesmos botões
        self.assertIn('aConfirmar(a) ? botoesPessoal(a, "") : null', cli)
        self.assertIn('"/api/atividades/" + a.id + "/pessoal"', cli)


class TestContadorAoTrocarDeTela(unittest.TestCase):
    def test_troca_de_tela_busca_os_contadores(self):
        base = ler("01-base.js")
        ir = base[base.index("function irPara()"):]
        ir = ir[:ir.index("\n}\n")]
        self.assertIn('api("GET", "/api/contadores")', ir)
        self.assertIn("ESTADO.contadores = c", ir)


if __name__ == "__main__":
    unittest.main()
