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
        # desde 11/12 a base usa o dia de exemplo (07/12): os retornos que ela marca para hoje entram (Marcos, Rafael,
        # Júlia, Ateliê); atrasados só Casa Pimenta e Quitanda do Ipê
        # desde 12/12 (tarefa 11) o problema aberto do Empório Aurora também é item do dia, urgente (prazo hoje): 3 viraram 4
        # desde 13/12 (tarefa 11, etapa 6) a Floricultura Jasmim, com pedido atendido há 4 dias, é "pedir a nota", se der tempo
        self.assertEqual(c, {"urgente": 4, "hoje": 13, "se_der_tempo": 1})
        self.assertEqual(ct["hoje"], 18)
        _, ini = apoio.chamar(p, "GET", "/api/inicio")
        self.assertEqual(ini["contadores"]["hoje"], 18)

    def test_se_der_tempo_entra_na_conta(self):
        p = apoio.painel()
        p.crm = {}   # sem a base de clientes, o dia fictício tem 3 "se der tempo"; eles entram na conta
        _, plano = apoio.chamar(p, "GET", "/api/hoje")
        c = conta_da_tela(plano)
        self.assertGreater(c["se_der_tempo"], 0)
        _, ct = apoio.chamar(p, "GET", "/api/contadores")
        self.assertEqual(ct["hoje"], sum(c.values()))
        self.assertEqual(ct["hoje"], 22)            # 4 urgentes (com o problema aberto) + 13 para hoje + 3 se der tempo + 2 pedir a nota (13/12: Floricultura Jasmim e Marcos Vieira, que sem a base não tem retorno marcado)

    def test_feito_tira_um_e_fechar_nao_conta(self):
        p = apoio.painel()
        _, plano = apoio.chamar(p, "GET", "/api/hoje")
        # 17/12: resolver o problema do Empório Aurora traz o retorno dele para hoje, então a conta usa outro urgente
        it = next(i for b in plano["blocos"] if b["tipo"] == "sugestao" for i in b["itens"]
                  if i["prioridade"] == "urgente" and i["estado"] == "pendente" and i["acao"]["tipo"] != "problema")
        st, _ = apoio.chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Feito"})
        self.assertEqual(st, 200)
        self.assertEqual(apoio.chamar(p, "GET", "/api/contadores")[1]["hoje"], 17)
        apoio.chamar(p, "POST", "/api/hoje", {"estados": {"fechar": "feito"}, "rotulo": "Fechar"})
        self.assertEqual(apoio.chamar(p, "GET", "/api/contadores")[1]["hoje"], 17)   # Fechar o dia não é tarefa

    def test_tela_nao_recalcula(self):
        pasta = os.path.join(apoio.RAIZ, "web", "js")
        texto = "".join(open(os.path.join(pasta, n), encoding="utf-8").read() for n in sorted(os.listdir(pasta)))
        self.assertNotIn("contaTarefas", texto)   # menu e cartão leem o número do servidor


if __name__ == "__main__":
    unittest.main()
