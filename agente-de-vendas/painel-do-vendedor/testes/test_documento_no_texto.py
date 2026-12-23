"""Tarefa 19, etapa 9 (revisor, 22/12): CPF e CNPJ que chegam de fora (e-mail do cliente, conversa de reunião, evento da
Agenda) ficavam na cópia guardada e iam para a IA. O filtro troca o número pela marca, com o resto da frase. Telefone escrito
em 11 números seguidos só sai se fechar a conta do CPF. O que ela digita segue recusado (util.limpo). Números calculados aqui,
sobre bases fictícias: nenhum documento escrito no arquivo."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import sensivel
from testes import apoio


def cpf(base):
    d = [int(x) for x in base]
    for n in (9, 10):
        d.append((sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11) % 10)
    return "".join(map(str, d))


def cnpj(base):
    d = [int(x) for x in base]
    for pesos in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        r = sum(a * b for a, b in zip(d, pesos)) % 11
        d.append(0 if r < 2 else 11 - r)
    return "".join(map(str, d))


C, J = cpf("123456789"), cnpj("112223330001")
CPF_PONTOS = "%s.%s.%s-%s" % (C[:3], C[3:6], C[6:9], C[9:])
CNPJ_PONTOS = "%s.%s.%s/%s-%s" % (J[:2], J[2:5], J[5:8], J[8:12], J[12:])
NAO_CPF = C[:10] + str((int(C[10]) + 1) % 10)  # 11 números que não fecham a conta: telefone

CASOS = [
    ("Segue meu CPF %s para a nota. Quero 40 caixas." % CPF_PONTOS, "Segue meu CPF %s para a nota. Quero 40 caixas." % sensivel.MARCA_DOCUMENTO, 1),
    ("Cadastro com CNPJ %s, por favor." % CNPJ_PONTOS, "Cadastro com CNPJ %s, por favor." % sensivel.MARCA_DOCUMENTO, 1),
    ("O CNPJ é %s." % J, "O CNPJ é %s." % sensivel.MARCA_DOCUMENTO, 1),
    ("Documento %s e o pedido de sexta." % C, "Documento %s e o pedido de sexta." % sensivel.MARCA_DOCUMENTO, 1),
    ("Me chama no %s amanhã." % NAO_CPF, "Me chama no %s amanhã." % NAO_CPF, 0),
    ("Quero 40 caixas do SC-03.", "Quero 40 caixas do SC-03.", 0),
]


class TestDocumentoNoTexto(unittest.TestCase):
    def test_numero_vira_marca_e_o_resto_fica(self):
        for texto, esperado, n in CASOS:
            with self.subTest(texto=texto):
                self.assertEqual(sensivel.limpar_texto(texto), (esperado, n))

    def test_documento_e_frase_sensivel_juntos(self):
        t, n = sensivel.limpar_texto("Meu CPF é %s. Estou fazendo quimioterapia. Quero 40 caixas." % CPF_PONTOS)
        self.assertEqual((t, n), ("Meu CPF é %s. %s. Quero 40 caixas." % (sensivel.MARCA_DOCUMENTO, sensivel.MARCA), 2))

    def test_conteudo_da_ia_sem_documento(self):
        c, n = sensivel.limpar_conteudo({"resumo": "Pediu nota no CNPJ %s." % CNPJ_PONTOS, "itens": ["CPF %s" % CPF_PONTOS, "Mandar tabela"]})
        self.assertNotIn(J[:2] + "." + J[2:5], json.dumps(c))
        self.assertNotIn(C[:3] + "." + C[3:6], json.dumps(c))
        self.assertGreaterEqual(n, 2)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        textos = [c[0] for c in CASOS] + ["Meu CPF é %s. Estou fazendo quimioterapia. Quero 40 caixas." % CPF_PONTOS]
        codigo = ("global.window = {DADOS_FICTICIOS: {}, DESCRICOES_CONEXOES: {}};"
                  "var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  var SENSIVEL = '), fim = js.indexOf('})();', ini) + 5;"
                  "function semAcento(t) { return String(t || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase(); }"
                  "eval(js.slice(ini, fim));"
                  "var e = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));"
                  "process.stdout.write(JSON.stringify(e.map(function (x) { return SENSIVEL.texto(x); })));")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(textos, f, ensure_ascii=False)
        try:
            saida = subprocess.run(["node", "-e", codigo, os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(json.loads(saida), [list(sensivel.limpar_texto(t)) for t in textos])


if __name__ == "__main__":
    unittest.main()
