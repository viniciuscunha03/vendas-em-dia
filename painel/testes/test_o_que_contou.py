"""Tarefa 12, etapa 5 (sessão das 13h30 de 11/12): "o que a pessoa contou" no Antes de ligar da ficha.
Só o lado pessoal confirmado pela vendedora (com o sim dela e Desfazer, decisão de 08/12; a base de clientes não entra
sem esse sim, devolução do revisor); item com trecho sensível sai inteiro; quem pediu para não ser chamado não tem nada; no máximo 4. Só lembrete, nunca mensagem pronta.
Servidor e demonstração iguais. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar


def cid_por_email(p, email):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (email,)).fetchone()[0]


class TestOQueContou(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_base_de_clientes_nao_entra_sem_o_sim(self):
        cid = cid_por_email(self.p, "marta@emporioaurora.example")
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["contou"], {"itens": [], "mais": 0})

    def test_confirmado_vem_primeiro_e_sensivel_sai(self):
        cid = cid_por_email(self.p, "marta@emporioaurora.example")
        with self.p.reg.grupo("Teste: lado pessoal confirmado"):
            self.p.nova_atividade("anotacao", "Lado pessoal", "Vai à feira de artesanato em janeiro", cid)
            self.p.nova_atividade("anotacao", "Lado pessoal", "Fez cirurgia no joelho em novembro", cid)
        itens = chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["contou"]["itens"]
        self.assertEqual(itens, ["Vai à feira de artesanato em janeiro"])
        self.assertFalse([t for t in itens if "cirurgia" in t.lower()])

    def test_lembrete_marcado_tambem_entra(self):
        cid = cid_por_email(self.p, "marta@emporioaurora.example")
        with self.p.reg.grupo("Teste: lembrete levado para a ficha"):
            self.p.nova_atividade("anotacao", "Lembrete (não é tarefa)", "Falar da embalagem especial de Natal", cid)
            self.p.nova_atividade("anotacao", "Lado pessoal, a confirmar", "Ainda não confirmado", cid)
        itens = chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["contou"]["itens"]
        self.assertEqual(itens, ["Falar da embalagem especial de Natal"])

    def test_o_que_tem_data_vem_primeiro(self):
        cid = cid_por_email(self.p, "marta@emporioaurora.example")
        with self.p.reg.grupo("Teste: lado pessoal confirmado"):
            self.p.nova_atividade("anotacao", "Lado pessoal", "A loja abriu em 2015", cid)
            self.p.nova_atividade("anotacao", "Lado pessoal", "Aniversário da Marta em 18/03", cid)
        itens = chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["contou"]["itens"]
        self.assertEqual(itens[0], "Aniversário da Marta em 18/03")

    def test_quem_pediu_para_nao_ser_chamado_nao_tem_nada(self):
        cid = cid_por_email(self.p, "rogerio@feirafina.example")
        self.assertEqual(chamar(self.p, "GET", "/api/clientes/%d" % cid)[1]["contou"], {"itens": [], "mais": 0})


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeOQueContou(unittest.TestCase):
    def test_mesma_ficha(self):
        p = apoio.painel()
        pedidos = [["GET", "/api/clientes/%d" % cid_por_email(p, e)] for e in ("marta@emporioaurora.example", "rogerio@feirafina.example",
                                                                               "giovana@cantinadanonna.example")]
        py = [chamar(p, x[0], x[1])[1]["contou"] for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = [x["dados"]["contou"] for x in json.loads(saida)]
        self.assertEqual(py, js)


if __name__ == "__main__":
    unittest.main()
