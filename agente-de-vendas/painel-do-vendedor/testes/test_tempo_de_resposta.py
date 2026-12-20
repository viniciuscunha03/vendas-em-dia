"""Tarefa 6, etapa 4 (sessão das 10h de 13/12): "Tempo de resposta" no placar da vendedora. Da primeira mensagem do
cliente até a resposta dela, em minutos de expediente, o tempo do meio das respostas dadas no período. A espera
marcada à mão não é mensagem e fica de fora. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from servidor import espera as esp_

J = {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}}


def msg(quando, minha):
    return {"quando": quando, "minha": minha}


# (mensagens, ini, ate, esperado)
CASOS = [
    ([msg("2026-12-01T10:00", 0), msg("2026-12-02T09:20", 1)], "2026-12-01", "2026-12-07", [500]),    # 7 h no dia 1, 1h20 no dia 2
    ([msg("2026-12-01T10:00", 0), msg("2026-12-01T10:30", 0), msg("2026-12-01T11:00", 1)], "2026-12-01", "2026-12-07", [60]),  # conta da primeira
    ([msg("2026-12-01T10:00", 1), msg("2026-12-01T11:00", 1)], "2026-12-01", "2026-12-07", []),          # só minhas
    ([msg("2026-12-07T07:00", 0)], "2026-12-01", "2026-12-07", []),                                       # sem resposta ainda
    ([msg("2026-11-28T10:00", 0), msg("2026-12-01T09:00", 1)], "2026-12-01", "2026-12-07", [600]),       # sábado e domingo não; segunda 9 h, terça 1 h
    ([msg("2026-11-28T10:00", 0), msg("2026-12-01T09:00", 1)], "2026-11-01", "2026-11-07", []),          # resposta fora do período
    ([msg("2026-12-01T10:00", 0), msg("2026-12-01T10:20", 1), msg("2026-12-01T14:00", 0), msg("2026-12-01T15:00", 1)],
     "2026-12-01", "2026-12-07", [20, 60]),
]
MEDIANAS = [([], None), ([5], 5), ([30, 10, 20], 20), ([160, 500], 330), ([1, 2, 3, 4], 2)]
ROTULOS = [(0, "0 min"), (59, "59 min"), (60, "1 h"), (89, "1 h"), (90, "2 h"), (500, "8 h")]


class TestRegra(unittest.TestCase):
    def test_casos(self):
        self.assertEqual([esp_.tempos_de_resposta(m, a, b, J) for m, a, b, _ in CASOS], [e for *_, e in CASOS])
        self.assertEqual([esp_.mediana(v) for v, _ in MEDIANAS], [e for _, e in MEDIANAS])
        self.assertEqual([esp_.rotulo_tempo(m) for m, _ in ROTULOS], [e for _, e in ROTULOS])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};"
                "require(%r);var B=window.BackendDemo,J=%s;process.stdout.write(JSON.stringify(["
                "%s.map(function(c){return B.temposDeResposta(c[0],c[1],c[2],J);}),"
                "%s.map(function(v){return B.mediana(v);}),%s.map(function(m){return B.rotuloTempo(m);})]))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(J),
                   json.dumps([[m, a, b] for m, a, b, _ in CASOS]), json.dumps([v for v, _ in MEDIANAS]),
                   json.dumps([m for m, _ in ROTULOS])))
        saida = json.loads(subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout)
        self.assertEqual(saida, [[e for *_, e in CASOS], [e for _, e in MEDIANAS], [e for _, e in ROTULOS]])


def cartao(p):
    return [n for n in chamar(p, "GET", "/api/numeros")[1]["numeros"] if n["nome"] == "Tempo de resposta"][0]


class TestNoPainel(unittest.TestCase):
    def test_cartao_e_resposta_nova(self):
        """Relógio em 07/12 10h40. Em dezembro, uma resposta: a do dia 02 às 09h20 para a mensagem do dia 01 às 10h."""
        p = apoio.painel()
        c = cartao(p)
        self.assertEqual((c["valor"], c["unidade"], c["comparacao"]), ("8 h", "", "Conta 1 resposta, só no seu horário de trabalho. 1 a 7 de novembro: nenhuma resposta."))
        chamar(p, "POST", "/api/caixa/2/enviar", {"corpo": "Oi, tudo certo, já vejo."})   # mensagem das 07h48: 160 min de expediente
        self.assertEqual((cartao(p)["valor"], cartao(p)["comparacao"]), ("6 h", "Conta 2 respostas, só no seu horário de trabalho. 1 a 7 de novembro: nenhuma resposta."))

    def test_resposta_ao_fornecedor_nao_conta(self):
        """Revisor (13/12): o e-mail "Novos papéis kraft" é do fornecedor (promoções); responder não mexe no cartão."""
        p = apoio.painel()
        cv = [c for c in p.reg.todos("conversas") if c["categoria"] != "principal"][0]
        chamar(p, "POST", "/api/caixa/%d/enviar" % cv["id"], {"corpo": "Obrigada, vou ver."})
        self.assertEqual(cartao(p)["valor"], "8 h")

    def test_tela(self):
        with open(os.path.join(apoio.RAIZ, "web", "js", "06-numeros-conexoes.js"), encoding="utf-8") as f:
            self.assertIn("String(n.valor)", f.read())


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeTempo(unittest.TestCase):
    def test_mesmo_resultado(self):
        p = apoio.painel()
        fora = [c for c in p.reg.todos("conversas") if c["categoria"] != "principal"][0]["id"]
        pedidos = [["GET", "/api/numeros"], ["POST", "/api/caixa/2/enviar", {"corpo": "Oi, tudo certo, já vejo."}],
                   ["POST", "/api/caixa/%d/enviar" % fora, {"corpo": "Obrigada, vou ver."}],
                   ["GET", "/api/numeros"]]
        py = [dict(zip(("status", "dados"), chamar(p, *x))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))


if __name__ == "__main__":
    unittest.main()
