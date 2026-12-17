"""Tarefa 11, etapa 2 (sessão das 04h de 12/12): a vendedora registra na ficha a nota que o cliente deu (0 a 10) e o
motivo. Nota de 0 a 6 vira item em Tarefas ("Ligar para X: nota 4 de 10"), com o motivo e prazo de 2 dias
úteis; o motivo passa pelo filtro de dado sensível; Resolvido e Desfazer como no problema aberto. Demonstração igual."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def itens(p):
    return [it for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-problemas" for it in b["itens"]]


class TestNotaDoCliente(unittest.TestCase):
    def test_nota_baixa_vira_ligar_com_motivo_e_prazo(self):
        p = apoio.painel()
        s, r = chamar(p, "POST", "/api/clientes/5/nota", {"nota": 4, "motivo": "A entrega veio sem aviso."})
        self.assertEqual(s, 200)
        self.assertRegex(r["mensagem"], r"^Nota 4 registrada: ligar até \d{2}/\d{2}$")  # a data, não "2 dias úteis"
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para ")][0]
        self.assertEqual(it["titulo"], "Ligar para Mercado Sol: nota 4 de 10")
        self.assertEqual(it["motivo"], "A entrega veio sem aviso.")
        self.assertTrue(it["selo"].startswith("Ligar até "))
        self.assertEqual(it["prioridade"], "hoje")

    def test_nota_boa_nao_vira_item(self):
        p = apoio.painel()
        antes = len(itens(p))
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 9, "motivo": "Gostou do kit."})
        self.assertEqual(len(itens(p)), antes)
        self.assertIn("Nota 9 de 10", [a["titulo"] for a in chamar(p, "GET", "/api/clientes/5")[1]["linha"]])

    def test_motivo_sensivel_e_descartado(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou de novo. Eu estava internada no hospital."})
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para ")][0]
        self.assertIn("Atrasou de novo.", it["motivo"])
        self.assertNotIn("internada", json.dumps(chamar(p, "GET", "/api/clientes/5")[1], ensure_ascii=False))

    def test_recusa_nota_fora(self):
        p = apoio.painel()
        for n in (11, -1, "5", True, None, 4.5):
            self.assertEqual(chamar(p, "POST", "/api/clientes/5/nota", {"nota": n})[0], 400, n)

    def test_quem_pediu_para_nao_ser_chamado_nao_ganha_ligar(self):
        """Revisor (06h35): a nota baixa de quem pediu para não ser chamado fica só no histórico."""
        p = apoio.painel()
        nc = [c for c in chamar(p, "GET", "/api/clientes")[1]["clientes"] if c.get("nao_chamar")][0]
        antes = len(itens(p))
        s, r = chamar(p, "POST", "/api/clientes/%d/nota" % nc["id"], {"nota": 3, "motivo": "Não gostou."})
        self.assertEqual(s, 200)
        self.assertIn("fica só no histórico", r["mensagem"])
        self.assertEqual(len(itens(p)), antes)
        self.assertIn("Nota 3 de 10", [a["titulo"] for a in chamar(p, "GET", "/api/clientes/%d" % nc["id"])[1]["linha"]])

    def test_nota_nao_conta_como_ultimo_contato(self):
        """Usuária de teste (12/12, 06h48): na Feira Fina o Último contato virava hoje só por registrar a nota."""
        p = apoio.painel()
        antes = chamar(p, "GET", "/api/clientes/20")[1]["ultimo_dia"]
        chamar(p, "POST", "/api/clientes/20/nota", {"nota": 3, "motivo": "Não gostou."})
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 9})
        self.assertEqual(chamar(p, "GET", "/api/clientes/20")[1]["ultimo_dia"], antes)
        self.assertNotEqual(chamar(p, "GET", "/api/clientes/5")[1]["ultimo_rotulo"], "Hoje")

    def test_ligacao_feita_da_nota_baixa_conta_como_contato(self):
        """Revisor (12/12, 10h42): ligar para quem deu nota baixa, marcado no dia, atualiza o Último contato."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."})
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para ")][0]
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Resolvido"})
        self.assertEqual(chamar(p, "GET", "/api/clientes/5")[1]["ultimo_rotulo"], "Hoje")

    def test_ligacao_conta_no_dia_dela_nao_no_da_nota(self):
        """Sobra da tarefa 11 (12/12): a ligação feita dias depois contava como contato na data da nota."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."})
        dia_nota = chamar(p, "GET", "/api/clientes/5")[1]["ultimo_dia"]
        chamar(p, "POST", "/api/relogio", {"dias": 1})
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para ")][0]
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Resolvido"})
        f = chamar(p, "GET", "/api/clientes/5")[1]
        self.assertEqual(f["ultimo_rotulo"], "Hoje")
        self.assertNotEqual(f["ultimo_dia"], dia_nota)
        self.assertIn("Ligação sobre a nota 3 de 10", [a["titulo"] for a in f["linha"]])
        chamar(p, "POST", "/api/desfazer", {})  # o Desfazer tira a ligação junto
        self.assertNotIn("Ligação sobre a nota 3 de 10", [a["titulo"] for a in chamar(p, "GET", "/api/clientes/5")[1]["linha"]])

    def test_desmarcar_tira_a_ligacao_e_marcar_de_novo_nao_duplica(self):
        """Revisor (13/12): o item feito volta para a lista com um toque; a ligação que não aconteceu sai."""
        p = apoio.painel()
        antes = chamar(p, "GET", "/api/clientes/5")[1]["ultimo_dia"]
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."})
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para ")][0]
        lig = lambda: [a for a in chamar(p, "GET", "/api/clientes/5")[1]["linha"] if a["titulo"] == "Ligação sobre a nota 3 de 10"]  # noqa: E731
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}})
        self.assertEqual(len(lig()), 1)
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "pendente"}})
        self.assertEqual(lig(), [])
        self.assertEqual(chamar(p, "GET", "/api/clientes/5")[1]["ultimo_dia"], antes)
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}})
        self.assertEqual(len(lig()), 1)

    def test_ligacao_registrada_na_ficha_resolve_o_ligar(self):
        """Usuária de teste (13/12, cenário do detrator): registrei a ligação na ficha e o item continuou em Tarefas."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."})
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "sem_resposta"})[1]
        self.assertTrue([x for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")])  # não atendeu: segue
        self.assertNotIn("saiu de Tarefas", r["mensagem"])
        self.assertEqual(r["mensagem"], "Contato registrado. A ligação da nota baixa continua esperando")  # usuária de teste, 14/12
        chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "texto": "Ligar amanhã cedo."})  # Só anotar
        self.assertTrue([x for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")])
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Pedi desculpas."})[1]
        self.assertIn("A ligação da nota baixa saiu de Tarefas", r["mensagem"])
        # revisor (15/12): feita pela ficha, a ligação fica no dia como feita, igual a marcar em Tarefas
        self.assertEqual([x["estado"] for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")], ["feito"])
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual([x["estado"] for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")], ["pendente"])

    def test_whatsapp_diz_que_a_ligacao_continua_esperando(self):
        """Usuária de teste (14/12): registrei um WhatsApp com a nota baixa esperando e o Ligar continuou sem aviso."""
        p = apoio.painel()
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "whatsapp", "resultado": "respondeu"})[1]
        self.assertEqual(r["mensagem"], "Contato registrado")  # sem nota baixa, nada a dizer
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 4, "motivo": "A caixa veio amassada."})
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "whatsapp", "resultado": "respondeu"})[1]
        self.assertEqual(r["mensagem"], "Contato registrado. A ligação da nota baixa continua esperando")
        self.assertTrue([x for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")])

    def test_quem_pediu_para_nao_ser_chamado_nao_ganha_o_aviso(self):
        """Revisor (14/12): nota baixa e depois o pedido de não ser chamado; o Ligar some de Tarefas e o aviso também."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 3, "motivo": "Atrasou."})
        with p.reg.grupo("teste"):
            p.reg.atualizar("contatos", 5, {"nao_chamar": 1})
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "anotacao", "texto": "Pediu para não ligar."})[1]
        self.assertEqual(r["mensagem"], "Anotado na ficha")
        self.assertFalse([x for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")])
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu"})[1]
        self.assertEqual(r["mensagem"], "Contato registrado")  # o Ligar nunca esteve em Tarefas: não "saiu de Tarefas"

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_whatsapp_igual_na_demonstracao(self):
        pedidos = [["POST", "/api/clientes/5/nota", {"nota": 4, "motivo": "A caixa veio amassada."}],
                   ["POST", "/api/clientes/5/registrar", {"tipo": "whatsapp", "resultado": "respondeu"}],
                   # sobra do revisor (14/12): depois do pedido de não ser chamado, nenhum aviso fala da ligação, nos dois lados
                   ["BASE", "sergio@mercadosol.example", {"nao_chamar": True}],
                   ["POST", "/api/clientes/5/registrar", {"tipo": "anotacao", "texto": "Pediu para não ligar."}],
                   ["POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu"}]]
        p = apoio.painel()
        py = []
        for x in pedidos:
            if x[0] == "BASE":
                p.crm[x[1]].update(x[2])
                py.append(None)
            else:
                py.append(dict(zip(("status", "dados"), chamar(p, *x))))
        self.assertIn("continua esperando", py[1]["dados"]["mensagem"])
        self.assertEqual([r["dados"]["mensagem"] for r in py[3:]], ["Anotado na ficha", "Contato registrado"])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))

    def test_ficha_diz_em_por_que_falar_hoje(self):
        """Usuária de teste (13/12, cenário do detrator): a ficha não falava da nota baixa em Por que falar hoje."""
        p = apoio.painel()
        self.assertIsNone(chamar(p, "GET", "/api/clientes/5")[1]["nota_baixa"])
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 2, "motivo": "Atrasou."})
        nb = chamar(p, "GET", "/api/clientes/5")[1]["nota_baixa"]
        self.assertTrue(nb["texto"].startswith("Ligar sobre a nota 2 de 10 que deu em "))
        self.assertEqual(nb["motivo"], "Atrasou.")
        self.assertEqual(nb["nota"], "nota 2 de 10")
        self.assertRegex(nb["prazo_rotulo"], r"^Ligar até \d{2}/\d{2}$")
        self.assertFalse(nb["urgente"])
        chamar(p, "POST", "/api/relogio", {"dias": 10})  # revisor (13/12): prazo vencido
        nb = chamar(p, "GET", "/api/clientes/5")[1]["nota_baixa"]
        self.assertTrue(nb["urgente"] and nb["prazo_rotulo"].startswith("Passou do prazo, era até "))
        r = chamar(p, "POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu"})[1]
        self.assertRegex(r["mensagem"], r"^Contato registrado\. Retorno de 12/12 feito, sem próximo passo marcado\. A ligação da nota baixa saiu de Tarefas")
        self.assertIsNone(chamar(p, "GET", "/api/clientes/5")[1]["nota_baixa"])
        chamar(p, "POST", "/api/clientes/20/nota", {"nota": 2})  # pediu para não ser chamado
        self.assertIsNone(chamar(p, "GET", "/api/clientes/20")[1]["nota_baixa"])

    def test_desfazer_tira(self):
        p = apoio.painel()
        antes = len(itens(p))
        chamar(p, "POST", "/api/clientes/5/nota", {"nota": 2})
        chamar(p, "POST", "/api/desfazer", {})
        self.assertEqual(len(itens(p)), antes)


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeNota(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["POST", "/api/clientes/5/nota", {"nota": 11}], ["POST", "/api/clientes/5/nota", {"nota": 4, "motivo": "Veio sem aviso. Estou com dengue."}],
                   ["POST", "/api/clientes/1/nota", {"nota": 9}], ["POST", "/api/clientes/20/nota", {"nota": 2}], ["GET", "/api/hoje"],
                   ["GET", "/api/clientes/5"], ["GET", "/api/clientes/20"],
                   ["POST", "/api/relogio", {"dias": 1}]]  # sessão das 04h de 13/12: a ligação no dia em que foi feita
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        it = [x for x in itens(p) if x["titulo"].startswith("Ligar para Mercado Sol")][0]
        mais = [["POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Resolvido"}], ["GET", "/api/clientes/5"],
                ["POST", "/api/hoje", {"estados": {it["id"]: "pendente"}}], ["GET", "/api/clientes/5"],
                ["POST", "/api/clientes/5/registrar", {"tipo": "ligacao"}],
                ["POST", "/api/clientes/5/registrar", {"tipo": "ligacao", "resultado": "respondeu"}], ["GET", "/api/hoje"]]
        py += [dict(zip(("status", "dados"), chamar(p, *x))) for x in mais]
        pedidos += mais
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        self.assertEqual(py, json.loads(saida))
        self.assertTrue(py[6]["dados"]["nao_chamar"])
        self.assertNotIn("Ligar para " + py[6]["dados"]["nome"], json.dumps(py[5], ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
