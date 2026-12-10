"""O número de Tarefas que o servidor manda (/api/contadores) é a mesma conta do cartão do Início e da tela Tarefas:
pendentes de hoje (urgentes, para hoje e se der tempo), sem os compromissos fixos e sem o Fechar o dia.
Antes de 10/12 o servidor contava 17 e a tela recalculava para 19."""
import os
import unittest

from testes import apoio


def conta_da_tela(plano):
    """A conta que a tela mostra (montarDia em web/js/02-hoje.js), refeita aqui à parte."""
    c = {"urgente": 0, "hoje": 0, "se_der_tempo": 0}
    for b in plano["blocos"]:
        if b["tipo"] == "fixo":
            continue
        for it in b["itens"]:
            if it["acao"]["tipo"] == "fechar" or it["estado"] != "pendente":
                continue
            c[it["prioridade"]] += 1
    return c


class TestContadorTarefas(unittest.TestCase):
    def test_servidor_conta_igual_a_tela(self):
        # desde 10/12 às 17h o dia usa o próximo passo da base de clientes: 7 clientes parados já têm retorno marcado
        # e saem do dia (19 viraram 12, e o dia fictício ficou sem "se der tempo"; ver test_se_der_tempo_entra_na_conta)
        p = apoio.painel()
        _, plano = apoio.chamar(p, "GET", "/api/hoje")
        c = conta_da_tela(plano)
        _, ct = apoio.chamar(p, "GET", "/api/contadores")
        self.assertEqual(ct["hoje"], sum(c.values()))
        # desde 10/12 às 18h as datas da base andam para o dia de exemplo: 4 retornos de hoje entram (Marcos, Rafael,
        # Júlia, Ateliê) e Bistrô do Vale e Armazém Dona Rita viram atrasados
        self.assertEqual(c, {"urgente": 6, "hoje": 10, "se_der_tempo": 0})
        self.assertEqual(ct["hoje"], 16)
        _, ini = apoio.chamar(p, "GET", "/api/inicio")
        self.assertEqual(ini["contadores"]["hoje"], 16)

    def test_se_der_tempo_entra_na_conta(self):
        p = apoio.painel()
        p.crm = {}   # sem a base de clientes, o dia fictício tem 3 "se der tempo"; eles entram na conta
        _, plano = apoio.chamar(p, "GET", "/api/hoje")
        c = conta_da_tela(plano)
        self.assertGreater(c["se_der_tempo"], 0)
        _, ct = apoio.chamar(p, "GET", "/api/contadores")
        self.assertEqual(ct["hoje"], sum(c.values()))
        self.assertEqual(ct["hoje"], 19)            # 3 urgentes + 13 para hoje + 3 se der tempo

    def test_feito_tira_um_e_fechar_nao_conta(self):
        p = apoio.painel()
        _, plano = apoio.chamar(p, "GET", "/api/hoje")
        it = next(i for b in plano["blocos"] if b["tipo"] == "sugestao" for i in b["itens"]
                  if i["prioridade"] == "urgente" and i["estado"] == "pendente")
        st, _ = apoio.chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Feito"})
        self.assertEqual(st, 200)
        self.assertEqual(apoio.chamar(p, "GET", "/api/contadores")[1]["hoje"], 15)
        apoio.chamar(p, "POST", "/api/hoje", {"estados": {"fechar": "feito"}, "rotulo": "Fechar"})
        self.assertEqual(apoio.chamar(p, "GET", "/api/contadores")[1]["hoje"], 15)   # Fechar o dia não é tarefa

    def test_tela_nao_recalcula(self):
        pasta = os.path.join(apoio.RAIZ, "web", "js")
        texto = "".join(open(os.path.join(pasta, n), encoding="utf-8").read() for n in sorted(os.listdir(pasta)))
        self.assertNotIn("contaTarefas", texto)   # menu e cartão leem o número do servidor


if __name__ == "__main__":
    unittest.main()
