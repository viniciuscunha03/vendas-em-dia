"""Tarefa 14, Caixa com cara de e-mail: a linha mostra quem, loja, prévia e hora; "espera resposta" não é só cor;
no computador, lista e conversa na mesma superfície; o Fechar o dia do topo de Tarefas tem cara de botão."""
import os
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def ler(*c):
    with open(os.path.join(RAIZ, *c), encoding="utf-8") as f:
        return f.read()


class TestCaixaEmail(unittest.TestCase):
    def setUp(self):
        self.js, self.css, self.app = ler("web", "js", "03-caixa-agenda.js"), ler("web", "estilo.css"), ler("web", "app.js")
        self.linha = self.js[self.js.index("function linhaConversa"):]
        self.linha = self.linha[:self.linha.index("\n}\n")]

    def test_linha_tem_nome_loja_previa_hora(self):
        for trecho in ('"class": "nome"', '"class": "lj"', "c.assunto", "c.trecho", "c.quando_rotulo"):
            self.assertIn(trecho, self.linha)

    def test_espera_resposta_nao_e_so_cor(self):
        self.assertIn('"so-leitor", text: "Espera resposta: "', self.linha)
        self.assertIn(".lin.conv.espera .nome{font-weight:var(--p-forte)}", self.css)

    def test_mantem_alvos_dos_testes_e_acoes(self):
        for k in ('k: "conv:" + c.id', 'k: "enviar"', 'k: "conv-tarefa"', 'k: "ligar-cliente"', 'k: "conv-ficha"', 'k: "resposta"'):
            self.assertIn(k, self.js)

    def test_computador_lista_e_conversa_juntas(self):
        self.assertIn("dois-paineis caixa-email", self.js)
        self.assertIn(".caixa-email{", self.css)

    def test_app_montado_e_demo_tem_a_mudanca(self):
        self.assertIn("caixa-email", self.app)
        self.assertIn("caixa-email", ler("demo", "painel-demo.html"))

    def test_fechar_o_dia_com_cara_de_botao(self):
        hoje = ler("web", "js", "02-hoje.js")
        self.assertIn('"class": "bt contorno pequeno", k: "topo-fechar"', hoje)
        self.assertIn(".bt.contorno{", self.css)


if __name__ == "__main__":
    unittest.main()
