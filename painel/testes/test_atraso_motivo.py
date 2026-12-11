"""Tarefa 15, rodada das 5h de 11/12 (vendedora, 04h18): em Clientes e no Retomar do Início o retorno atrasado
mostra o combinado e a data, com o mesmo texto de Tarefas ("Retorno combinado para 01/12: ...")."""
import unittest

from testes import apoio


class TestAtrasoComMotivo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = apoio.painel()
        st, cls.cli = apoio.chamar(cls.p, "GET", "/api/clientes")
        assert st == 200
        cls.atr = [x for x in cls.cli["clientes"] if x["atrasado"] and not x["encerrado"]]

    def test_casa_pimenta_tem_a_data_e_o_combinado(self):
        cp = [x for x in self.atr if x["nome"] == "Casa Pimenta"]
        self.assertEqual(len(cp), 1)
        self.assertEqual(cp[0]["retorno_motivo"],
                         "Retorno combinado para 01/12: Chamar no começo de dezembro como ela pediu")

    def test_mesmo_texto_de_tarefas(self):
        self.assertTrue(self.atr)
        st, plano = apoio.chamar(self.p, "GET", "/api/hoje")
        self.assertEqual(st, 200)
        # em Tarefas o retorno pode vir junto de um e-mail esperando resposta ("...: Confirmar. E-mail: ...")
        motivos = {it["acao"].get("contato_id"): it["motivo"] for b in plano["blocos"] for it in b["itens"] if it.get("selo")}
        for x in self.atr:
            self.assertTrue((motivos.get(x["id"]) or "").startswith(x["retorno_motivo"]), x["nome"])

    def test_ficha_tambem_tem(self):
        x = self.atr[0]
        st, f = apoio.chamar(self.p, "GET", "/api/clientes/%d" % x["id"])
        self.assertEqual(st, 200)
        self.assertEqual(f["retorno_motivo"], x["retorno_motivo"])

    def test_quem_nao_esta_atrasado_fica_sem(self):
        for x in self.cli["clientes"]:
            if not x["atrasado"]:
                self.assertEqual(x["retorno_motivo"], "", x["nome"])


if __name__ == "__main__":
    unittest.main()
