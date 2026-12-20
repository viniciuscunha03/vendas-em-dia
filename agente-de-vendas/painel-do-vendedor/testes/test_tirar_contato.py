"""Sobra de 16/12: tirar um contato registrado por engano. Se nada mudou depois, o painel volta exatamente para como estava antes
do registro; se ela já mexeu na ficha, o que ela fez fica e só o resto volta. Demonstração igual."""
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
        """Tudo o que está gravado."""
        t = {x: self.p.reg.todos(x) for x in ("contatos", "atividades", "associacoes", "retornos", "combinados", "negocios")}
        t["plano"] = sorted((r["data"], r["chave"], r["valor"]) for r in self.p.reg.todos("plano") if r["valor"] != "{}")
        return json.dumps(t, sort_keys=True)

    def marca(self, cid):
        """Quantos contatos da ficha têm o Tirar: só o último de hoje."""
        return len([x for x in self.pedir(["GET", "/api/clientes/%d" % cid])["linha"] if x.get("tirar")])

    def test_tirar_volta_tudo_como_estava(self):
        for forma, com_nota in itertools.product(FORMAS, (False, True)):
            self.p = apoio.painel()
            if com_nota:
                self.pedir(NOTA)
            antes = self.foto()
            self.pedir(forma)
            com = self.foto()
            self.assertNotEqual(com, antes)
            self.assertEqual(self.marca(PIMENTA), 1)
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

    def passo(self):
        f = self.pedir(["GET", "/api/clientes/4"])
        return f["proximo_passo"], f["proximo_data"]

    def test_o_que_ela_fez_depois_fica_e_o_resto_volta(self):
        """Usuária de teste (17/12): mudou o próximo passo e ficava com uma ligação que não aconteceu, sem saída."""
        era = self.passo()
        catalogo = ("Mandar o catálogo", "2026-12-10")
        depois = [(["POST", "/api/clientes/4/proximo", {"proximo_passo": catalogo[0], "proximo_data": catalogo[1]}], catalogo), (NOTA, era),
                  (["POST", "/api/clientes/4/whatsapp", {"texto": "Oi"}], era), (["POST", "/api/clientes/4/email", {"assunto": "Oi", "corpo": "Oi"}], era),
                  (["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}], era), (["POST", "/api/hoje", {"estados": {"c-4": "amanha"}}], era),
                  (["POST", "/api/clientes/4/tarefa", {"titulo": "Ver", "vence": "2026-12-09"}], era), (["POST", "/api/clientes/4/problema", {"texto": "Veio amassada."}], era)]
        for x, esperado in depois:
            self.p = apoio.painel()
            self.pedir(registrar(PIMENTA, texto="Engano"), x)
            outras = [a for a in self.p.atividades_de(PIMENTA) if a["corpo"] != "Engano"]
            r = self.pedir(tirar(PIMENTA))
            self.assertEqual(self.passo(), esperado, x)
            self.assertEqual(self.p.atividades_de(PIMENTA), outras, x)
            if esperado == catalogo:
                self.assertEqual(r["mensagem"], "Contato tirado. O próximo passo de agora continua. O de antes era: Chamar no começo de dezembro como ela pediu, 01/12")
                # o retorno de 01/12 saiu da ficha sem contato: segue na conta, como atrasado
                ret = next(n for n in self.pedir(["GET", "/api/numeros"])["numeros"] if n["nome"] == "Retornos em dia")["itens"]
                self.assertEqual([i["situacao"] for i in ret if i["contato_id"] == PIMENTA], ["Atrasado"])

    def test_nota_baixa_volta_a_esperar_mesmo_com_passo_novo(self):
        self.pedir(NOTA, registrar(PIMENTA), ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Mandar o catálogo", "proximo_data": "2026-12-10"}])
        self.assertIsNone(self.pedir(["GET", "/api/clientes/4"])["nota_baixa"])
        self.pedir(tirar(PIMENTA))
        self.assertTrue(self.pedir(["GET", "/api/clientes/4"])["nota_baixa"])

    def test_nao_apaga_a_linha_de_outro_cliente_que_herdou_o_id(self):
        """Revisor (17/12): devolvida à lista, a Pimenta perde o retorno 1; o da Rita nasce com o mesmo id e sumia no Tirar."""
        self.pedir(registrar(PIMENTA), ["POST", "/api/hoje", {"estados": {"c-4": "pendente"}}], registrar(RITA))
        antes = self.p.reg.todos("retornos")
        self.assertEqual([r["contato_id"] for r in antes], [RITA])
        self.pedir(tirar(PIMENTA))
        self.assertEqual(self.p.reg.todos("retornos"), antes)

    def test_passo_antigo_volta_se_a_ficha_ficou_sem_nenhum(self):
        era, p2 = self.passo(), dict(proximo_passo="P2", proximo_data="2026-12-10")
        for fim in ({"feito": True}, {"proximo_passo": "", "proximo_data": ""}):
            self.p = apoio.painel()
            self.pedir(registrar(PIMENTA, **p2), ["POST", "/api/clientes/4/proximo", fim])
            r = self.pedir(tirar(PIMENTA))
            self.assertEqual((self.passo(), r["mensagem"]), (era, "Contato tirado. Voltou o próximo passo: " + era[0]), fim)
            self.assertFalse([x for x in self.p.reg.todos("retornos") if x["vence"] == era[1]])

    def test_reuniao_confirmada_depois_diz_qual_era_o_passo(self):
        self.pedir(registrar(1), ["POST", "/api/pos/1/confirmar", {"campos": {"tarefa": {"titulo": "Enviar tabela", "data": "2026-12-09"}}, "quais": ["tarefa"]}])
        self.assertEqual(self.pedir(tirar(1))["mensagem"], "Contato tirado. O próximo passo de agora continua. O de antes era: "
                         "Dar retorno sobre a entrega atrasada do pedido 1011 e as 50 caixas que faltaram, 07/12")

    def test_tirar_nao_mexe_na_etapa_mudada_depois(self):
        """WhatsApp depois do engano tira o cliente de Parado: a etapa nova fica, e o próximo passo de antes volta."""
        era = self.pedir(["GET", "/api/clientes/8"])
        self.pedir(registrar(TRIGAL, proximo_passo="Outro", proximo_data="2026-12-20"), ["POST", "/api/clientes/8/whatsapp", {"texto": "Oi"}], tirar(TRIGAL))
        f = self.pedir(["GET", "/api/clientes/8"])
        self.assertEqual((f["etapa"], f["proximo_passo"], f["proximo_data"]), ("Em retomada", era["proximo_passo"], era["proximo_data"]))

    def test_dois_contatos_saem_do_ultimo_para_o_primeiro(self):
        """Revisor (16/12): com dois contatos no dia, tirar um perdia o passo certo ou escondia a nota baixa."""
        self.pedir(NOTA)
        vazio = self.foto()
        self.pedir(registrar(PIMENTA, "sem_resposta", proximo_data="2026-12-09"))
        um = self.foto()
        self.pedir(registrar(PIMENTA, proximo_passo="Mandar o catálogo", proximo_data="2026-12-10"), tirar(PIMENTA))
        self.assertEqual(self.foto(), um)
        self.assertEqual(self.marca(PIMENTA), 1)
        self.pedir(tirar(PIMENTA))
        self.assertEqual(self.foto(), vazio)
        self.assertEqual(self.marca(PIMENTA), 0)
        self.assertEqual(chamar(self.p, *tirar(PIMENTA))[0], 409)
        self.pedir(["POST", "/api/desfazer", {}], ["POST", "/api/desfazer", {}])
        self.assertEqual(self.marca(PIMENTA), 1)

    def test_so_no_mesmo_dia(self):
        self.pedir(registrar(PIMENTA))
        self.p.desloc_dias = 1
        self.assertEqual(self.marca(PIMENTA), 0)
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
                  ver[0], tirar(PIMENTA), ["GET", "/api/clientes/8"], registrar(PIMENTA, proximo_passo="Ver", proximo_data="2026-12-08"), ["POST", "/api/clientes/4/proximo", {"proximo_passo": "Outro"}],
                  ["POST", "/api/clientes/4/whatsapp", {"texto": "Oi"}], tirar(PIMENTA)] + ver + [registrar(16), ["POST", "/api/clientes/16/proximo", {"proximo_passo": "Outro"}], tirar(16), ["GET", "/api/numeros"], ["GET", "/api/hoje"],
                  registrar(22), ["POST", "/api/hoje", {"estados": {"c-22": "pendente"}}], registrar(RITA), tirar(22), ["GET", "/api/numeros"], registrar(6, proximo_passo="P2", proximo_data="2026-12-10"),
                  ["POST", "/api/clientes/6/proximo", {"feito": True}], tirar(6), ["GET", "/api/clientes/6"], ["GET", "/api/numeros"]]
        for x, py, js in zip(passos, [chamar(self.p, *x)[1] for x in passos], js_passos(passos)):
            self.assertEqual(py, js, x)


if __name__ == "__main__":
    unittest.main()
