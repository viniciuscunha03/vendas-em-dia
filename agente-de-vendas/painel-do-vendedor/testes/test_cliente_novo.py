"""Decisão do Vini (21/12): quem ainda não é cliente pode receber proposta, cadastrado no painel. A Nova proposta cadastra
a pessoa (e a loja, se tiver) e abre a montagem. Servidor e demonstração dão o mesmo resultado."""
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

# a base fictícia tem 30 contatos: o cadastrado ganha o 31
LOJA = {"pessoa": "Rita Campos", "loja": "Mercearia do Largo", "telefone": "(00) 90000-0777", "email": "rita@largo.example"}


def os_dois(passos):
    return py_passos(passos), js_passos(passos)


class TestClienteNovo(unittest.TestCase):
    def test_loja_nova_entra_em_novo_contato_e_aparece_na_nova_proposta(self):
        passos = [["POST", "/api/clientes/novo", LOJA], ["GET", "/api/propostas"], ["GET", "/api/funil"],
                  ["POST", "/api/clientes/31/proposta/calcular", {"itens": []}], ["POST", "/api/desfazer", {}], ["GET", "/api/propostas"]]
        for nome, r in zip(("servidor", "demonstração"), os_dois(passos)):
            with self.subTest(nome):
                self.assertEqual((r[0]["id"], r[0]["mensagem"], r[0]["desfazer"]), (31, "Cliente cadastrado: Mercearia do Largo", True))
                self.assertIn({"id": 31, "nome": "Mercearia do Largo", "pessoa": "Rita Campos"}, r[1]["clientes"])
                self.assertTrue(r[3].get("ok", True), r[3])
                self.assertNotIn(31, [c["id"] for c in r[5]["clientes"]])

    def test_as_outras_telas_abrem_com_o_cliente_novo(self):
        telas = ["/api/inicio", "/api/hoje", "/api/clientes", "/api/clientes/31", "/api/funil", "/api/numeros"]
        py, js = os_dois([["POST", "/api/clientes/novo", LOJA]] + [["GET", t] for t in telas])
        for nome, r in (("servidor", py), ("demonstração", js)):
            with self.subTest(nome):
                self.assertEqual([x.get("erro") for x in r[1:]], [None] * len(telas))
                self.assertTrue(any(x["id"] == 31 for x in r[3]["clientes"]))
        self.assertEqual(py[4]["nome"], js[4]["nome"])

    def test_telefone_so_com_numeros_nao_vira_documento(self):
        """Revisor (22/12): no celular o teclado de telefone dá 11 números seguidos; não é CPF."""
        passos = [["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha", "telefone": "00900000777"}],
                  ["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha 123.456.789-09", "telefone": "0090000077"}]]
        for nome, r in zip(("servidor", "demonstração"), os_dois(passos)):
            with self.subTest(nome):
                self.assertEqual((r[0].get("erro"), r[0].get("id")), (None, 31))
                self.assertEqual(r[1]["erro"], "Tire o CPF ou CNPJ do texto. O painel não guarda documento.")

    def test_pessoa_sem_loja_vai_para_consumidor(self):
        passos = [["POST", "/api/clientes/novo", {"pessoa": "Caio Prado", "email": "Caio@Exemplo.example"}], ["GET", "/api/clientes/31"]]
        py, js = os_dois(passos)
        self.assertEqual(py[0]["mensagem"], "Cliente cadastrado: Caio Prado")
        self.assertEqual(py[0], js[0])
        for f in (py[1], js[1]):
            self.assertEqual(f["nome"], "Caio Prado")

    def test_recusa_o_que_falta_ou_ja_existe(self):
        casos = [({"loja": "X", "telefone": "(00) 90000-0778"}, "Preencha o nome da pessoa."),
                 ({"pessoa": "Rita"}, "Preencha o telefone ou o e-mail, para mandar a proposta."),
                 ({"pessoa": "Rita", "telefone": "9000"}, "Telefone com DDD, como (00) 90000-0101."),
                 ({"pessoa": "Rita", "email": "rita@largo"}, "E-mail incompleto, como nome@loja.com.br."),
                 ({"pessoa": "Rita", "email": "MARTA@emporioaurora.example"}, "Esse e-mail já é de Empório Aurora."),
                 ({"pessoa": "Rita", "telefone": "00 90000 0101"}, "Esse telefone já é de Empório Aurora."),
                 ({"pessoa": "Rita", "loja": "emporio aurora ", "telefone": "(00) 90000-0779"}, "Empório Aurora já está cadastrada."),
                 ({"pessoa": "Rita", "email": "rogerio@feirafina.example"}, "Esse e-mail já é de Feira Fina. Veja a ficha em Clientes."),
                 ({"pessoa": "Rita", "telefone": "ligue 00 90000-0777"}, "Telefone com DDD, como (00) 90000-0101."),
                 ({"pessoa": "Rita", "loja": "Empório  Aurora", "telefone": "(00) 90000-0779"}, "Empório Aurora já está cadastrada."),
                 ({"pessoa": "Rita 123.456.789-09", "telefone": "(00) 90000-0779"}, "Tire o CPF ou CNPJ do texto. O painel não guarda documento."),
                 ({"pessoa": "Rita", "telefone": "\u0660\u0660\u0669\u0660\u0660\u0660\u0660\u0660\u0667\u0667\u0667"}, "Telefone com DDD, como (00) 90000-0101.")]
        passos = [["POST", "/api/clientes/novo", c] for c, _ in casos] + [["GET", "/api/propostas"]]
        for nome, r in zip(("servidor", "demonstração"), os_dois(passos)):
            with self.subTest(nome):
                self.assertEqual([x.get("erro") for x in r[:-1]], [m for _, m in casos])
                self.assertEqual(max(c["id"] for c in r[-1]["clientes"]), 30)
                # já é cliente: a tela oferece a proposta dele; quem pediu para não ser chamado, não (usuária de teste, 22/12)
                self.assertEqual([x.get("cliente_id") for x in r[4:8]], [1, 1, 1, None])
                self.assertEqual(r[9].get("cliente_id"), 1)
                self.assertEqual(r[4]["cliente_nome"], "Empório Aurora")


if __name__ == "__main__":
    unittest.main()


def _com_digitos_de_cpf(base):
    """Os dois dígitos de conferência de CPF calculados aqui, sobre uma base fictícia: nenhum número de documento escrito."""
    d = base
    for n in (9, 10):
        d += str(sum(int(d[i]) * (n + 1 - i) for i in range(n)) * 10 % 11 % 10)
    return d


class TestTelefoneParecidoComCpf(unittest.TestCase):
    def test_onze_numeros_com_conferencia_de_cpf_pedem_o_ddd_entre_parenteses(self):
        """Tarefa 19, etapa 8 (auditor, 22/12): 11 números seguidos que fecham a conta do CPF são recusados; escrito como
        telefone, com o DDD entre parênteses, passa. Servidor e demonstração iguais."""
        numero = _com_digitos_de_cpf("009000001")
        passos = [["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha", "telefone": numero}],
                  ["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha", "telefone": "(" + numero + ")"}],  # revisor (22/12)
                  ["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha", "telefone": numero[0] + "(" + numero[1:3] + ")" + numero[3:]}],
                  ["POST", "/api/clientes/novo", {"pessoa": "Lia Rocha", "telefone": "(%s) %s-%s" % (numero[:2], numero[2:7], numero[7:])}]]
        for nome, r in zip(("servidor", "demonstração"), os_dois(passos)):
            with self.subTest(nome):
                erro = "Este número parece um CPF, e o painel não guarda CPF. Se é telefone, escreva o DDD entre parênteses, como (00) 90000-0101."
                self.assertEqual([x.get("erro") for x in r[:3]], [erro, erro, erro])
                self.assertIsNone(r[3].get("erro"))
