"""Sobra de 16/12: tirar um contato registrado por engano, pelo caminho seguro. Tirar volta o painel exatamente para como estava
antes do registro, e só é possível enquanto nada mudou no cliente depois dele. Demonstração igual."""
import itertools
import json
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos

PIMENTA, SOL, RITA, TRIGAL = 4, 5, 7, 8


def registrar(cid, resultado="respondeu", tipo="ligacao", **mais):
    return ["POST", "/api/clientes/%d/registrar" % cid, dict({"tipo": tipo, "resultado": resultado, "texto": ""}, **mais)]


def tirar(cid):
    return ["POST", "/api/clientes/%d/tirar" % cid, {}]


NOTA = ["POST", "/api/clientes/4/nota", {"nota": 3, "motivo": "Atrasou."}]
# cada forma de registrar mexe em coisas diferentes: retorno, passo novo, nota baixa, só anotação, tentativa remarcada
FORMAS = [registrar(PIMENTA), registrar(PIMENTA, proximo_passo="Mandar o catálogo", proximo_data="2026-12-10"), registrar(PIMENTA, "sem_resposta"),
          registrar(PIMENTA, "sem_resposta", proximo_data="2026-12-09"), registrar(PIMENTA, ""), registrar(PIMENTA, tipo="reuniao")]


class TestTirarContato(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def pedir(self, *passos):
        for x in passos:
            st, r = chamar(self.p, *x)
            self.assertEqual(st, 200, (x, r))
        return r

    def foto(self):
        """Tudo o que está gravado, fora a marca de que houve uma saída."""
        t = {x: self.p.reg.todos(x) for x in ("contatos", "atividades", "associacoes", "retornos", "combinados", "negocios")}
        t["plano"] = sorted((r["data"], r["chave"], r["valor"]) for r in self.p.reg.todos("plano") if r["chave"] != "tirados" and r["valor"] != "{}")
        return json.dumps(t, sort_keys=True)

    def marca(self, cid):
        return [x["tirar"] for x in self.pedir(["GET", "/api/clientes/%d" % cid])["linha"] if x.get("tirar")]

    def test_tirar_volta_tudo_como_estava(self):
        for forma, com_nota in itertools.product(FORMAS, (False, True)):
            self.p = apoio.painel()
            if com_nota:
                self.pedir(NOTA)
            antes = self.foto()
            self.pedir(forma)
            com = self.foto()
            self.assertNotEqual(com, antes)
            self.assertEqual(self.marca(PIMENTA), ["pode"])
            self.pedir(tirar(PIMENTA))
            self.assertEqual(self.foto(), antes, forma)
            self.pedir(["POST", "/api/desfazer", {}])
            self.assertEqual(self.foto(), com, "Desfazer do Tirar")

    def test_mexer_em_outro_cliente_no_meio_nao_atrapalha(self):
        self.pedir(registrar(PIMENTA), registrar(TRIGAL), registrar(RITA), ["POST", "/api/hoje", {"estados": {"c-22": "sem_resposta"}}], tirar(PIMENTA))
        com = self.foto()
        self.p = apoio.painel()
        self.pedir(registrar(TRIGAL), registrar(RITA), ["POST", "/api/hoje", {"estados": {"c-22": "sem_resposta"}}])
        sem, com = json.loads(self.foto()), json.loads(com)
        self.assertEqual(com["plano"], sem["plano"])
        self.assertEqual(com["contatos"], sem["contatos"])
        self.assertEqual(len(com["atividades"]), len(sem["atividades"]))

    def test_se_o_cliente_mudou_depois_nao_tira(self):
        depois = [["POST", "/api/clientes/4/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"}], NOTA,
                  ["POST", "/api/clientes/4/whatsapp", {"texto": "Oi"}], ["POST", "/api/clientes/4/email", {"assunto": "Oi", "corpo": "Oi"}],
                  ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}], ["POST", "/api/hoje", {"estados": {"c-4": "amanha"}}],
                  ["POST", "/api/clientes/4/tarefa", {"titulo": "Ver", "vence": "2026-12-09"}], ["POST", "/api/clientes/4/escreveu", {"canal": "whatsapp"}],
                  ["POST", "/api/clientes/4/problema", {"texto": "Veio amassada."}]]
        for x in depois:
            self.p = apoio.painel()
            self.pedir(registrar(PIMENTA), x)
            self.assertEqual(self.marca(PIMENTA), ["mudou"], x)
            antes = self.foto()
            st, r = chamar(self.p, *tirar(PIMENTA))
            self.assertEqual((st, r["erro"]), (409, "Não dá para tirar: esta ficha mudou depois deste registro."), x)
            self.assertEqual(self.foto(), antes)

    def test_dois_contatos_saem_do_ultimo_para_o_primeiro(self):
        """Revisor (16/12): com dois contatos no dia, tirar um perdia o passo certo ou escondia a nota baixa."""
        self.pedir(NOTA)
        vazio = self.foto()
        self.pedir(registrar(PIMENTA, "sem_resposta", proximo_data="2026-12-09"))
        um = self.foto()
        self.pedir(registrar(PIMENTA, proximo_passo="Mandar o catálogo", proximo_data="2026-12-10"), tirar(PIMENTA))
        self.assertEqual(self.foto(), um)
        self.assertEqual(self.marca(PIMENTA), ["pode"])
        self.pedir(tirar(PIMENTA))
        self.assertEqual(self.foto(), vazio)
        self.assertEqual(self.marca(PIMENTA), [])
        self.assertEqual(chamar(self.p, *tirar(PIMENTA))[0], 409)
        self.pedir(["POST", "/api/desfazer", {}], ["POST", "/api/desfazer", {}])
        self.assertEqual(self.marca(PIMENTA), ["pode"])

    def test_so_no_mesmo_dia(self):
        self.pedir(registrar(PIMENTA))
        self.p.desloc_dias = 1
        self.assertEqual(self.marca(PIMENTA), [])
        self.assertEqual(chamar(self.p, *tirar(PIMENTA))[0], 409)

    def test_contato_apagado_nao_deixa_ligacao_com_o_cliente(self):
        """O id do contato apagado é reaproveitado: o próximo contato, de outro cliente, aparecia também na ficha do primeiro."""
        self.pedir(["POST", "/api/hoje", {"estados": {"c-4": "feito"}}], ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}], registrar(TRIGAL, texto="Só da Trigal"))
        self.assertNotIn("Só da Trigal", [x["corpo"] for x in self.pedir(["GET", "/api/clientes/4"])["linha"]])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        ver = [["GET", "/api/clientes/4"], ["GET", "/api/hoje"], ["GET", "/api/numeros"]]
        passos = [NOTA] + [x for f in FORMAS for x in [f, ver[0], tirar(PIMENTA)] + ver] + [registrar(PIMENTA), registrar(TRIGAL), registrar(PIMENTA, "sem_resposta"),
                  tirar(PIMENTA), ver[0], tirar(PIMENTA)] + ver + [["POST", "/api/desfazer", {}]] + ver + [["POST", "/api/clientes/4/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-10"}],
                  ver[0], tirar(PIMENTA), ["GET", "/api/clientes/8"]]
        for x, py, js in zip(passos, [chamar(self.p, *x)[1] for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
