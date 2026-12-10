"""Leitor da base de clientes que simula o CRM (tarefa 15, etapa 3)."""
import csv
import os
import shutil
import tempfile
import unittest

from conectores.simulado_crm_planilhas import ARQUIVOS, PASTA_PADRAO, Adaptador, DadoForaDoPadrao


class TestBaseReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clientes = Adaptador().listar_clientes()
        cls.por_id = {c["id"]: c for c in cls.clientes}

    def test_le_os_30(self):
        self.assertEqual(len(self.clientes), 30)
        self.assertEqual(self.clientes[0]["id"], "CLI-001")
        self.assertEqual(self.clientes[-1]["id"], "CLI-030")

    def test_liga_os_arquivos_pelo_id(self):
        for nome, campo in (("relacionamento.csv", "relacionamento"), ("historico.csv", "historico"),
                            ("proximos-passos.csv", "proximos_passos")):
            with open(os.path.join(PASTA_PADRAO, nome), encoding="utf-8") as f:
                total = len(list(csv.DictReader(f)))
            self.assertEqual(sum(len(c[campo]) for c in self.clientes), total, nome)
        c = self.por_id["CLI-001"]
        self.assertTrue(c["historico"] and c["relacionamento"] and c["proximos_passos"])
        self.assertTrue(all("id" not in h for h in c["historico"]))

    def test_ultimo_contato_e_proximo_passo(self):
        for c in self.clientes:
            if c["historico"]:
                self.assertEqual(c["ultimo_contato"], max(h["data"] for h in c["historico"]))
            if c["proximos_passos"]:
                self.assertEqual(c["proximo_passo"]["quando"], min(p["quando"] for p in c["proximos_passos"]))

    def test_encerrado_sem_relacionamento_nem_proximo_passo(self):
        c = self.por_id["CLI-020"]
        self.assertEqual(c["etapa_funil"], "Encerrado")
        self.assertEqual(c["relacionamento"], [])
        self.assertIsNone(c["proximo_passo"])

    def test_numeros_convertidos(self):
        pedidos = [h for c in self.clientes for h in c["historico"] if h["tipo"] == "pedido"]
        self.assertTrue(pedidos)
        self.assertTrue(all(isinstance(p["quantidade"], int) and isinstance(p["valor"], float) for p in pedidos))
        self.assertIsInstance(self.por_id["CLI-001"]["valor_em_aberto"], float)


class TestRecusa(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        for nome in ARQUIVOS:
            shutil.copy(os.path.join(PASTA_PADRAO, nome), self.pasta)

    def tearDown(self):
        shutil.rmtree(self.pasta)

    def _trocar(self, nome, antes, depois):
        caminho = os.path.join(self.pasta, nome)
        with open(caminho, encoding="utf-8") as f:
            txt = f.read()
        self.assertIn(antes, txt)
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(txt.replace(antes, depois, 1))

    def test_copia_intacta_le(self):
        self.assertEqual(len(Adaptador(pasta=self.pasta).listar_clientes()), 30)

    def test_recusa_telefone_fora_do_padrao(self):
        self._trocar("clientes.csv", "(00) 90000-0101", "(11) 98765-0101")
        with self.assertRaisesRegex(DadoForaDoPadrao, "CLI-001.*telefone"):
            Adaptador(pasta=self.pasta).listar_clientes()

    def test_recusa_email_que_nao_termina_em_example(self):
        self._trocar("clientes.csv", "marta@emporioaurora.example", "marta@emporioaurora.com.br")
        with self.assertRaisesRegex(DadoForaDoPadrao, "CLI-001.*example"):
            Adaptador(pasta=self.pasta).listar_clientes()

    def test_recusa_id_que_nao_existe(self):
        self._trocar("historico.csv", "CLI-001,2026-09-14", "CLI-099,2026-09-14")
        with self.assertRaisesRegex(DadoForaDoPadrao, "CLI-099"):
            Adaptador(pasta=self.pasta).listar_clientes()


class TestTelaClientes(unittest.TestCase):
    """O servidor usa a base para o último contato e o próximo passo da lista e da ficha de Clientes."""

    @classmethod
    def setUpClass(cls):
        from testes import apoio
        cls.p = apoio.painel()
        cls.base = Adaptador().resumo_por_email()

    def test_lista_vem_viva(self):
        linhas = self.p.clientes()["clientes"]
        ativos = [l for l in linhas if not l["encerrado"]]
        self.assertTrue(ativos)
        hoje = self.p.hoje()
        for c in self.p.reg.todos("contatos"):
            l = self.p._linha_cliente(c)
            datas = [d for d in self.base.get(c["email"].lower(), {}).get("contatos", []) if d <= hoje]
            if datas and not l["encerrado"]:
                self.assertGreaterEqual(l["ultimo_contato"], datas[-1], c["email"])
        self.assertGreater(sum(1 for l in ativos if l["ultimo_contato"]), len(ativos) // 2)
        sem_passo = [l for l in ativos if not (l["proximo_passo"] and l["proximo_data"])]
        self.assertLessEqual(len(sem_passo), 1)  # um cliente da base está sem próximo passo de propósito

    def test_encerrado_nao_ganha_proximo_passo_da_base(self):
        for c in self.p.reg.todos("contatos"):
            if c["etapa"] == "Encerrado" or c["nao_chamar"]:
                l = self.p._linha_cliente(c)
                self.assertEqual((l["proximo_passo"], l["proximo_data"]), (c["proximo_passo"], c["proximo_data"]))

    def test_ficha_usa_o_mesmo(self):
        for c in self.p.reg.todos("contatos"):
            b = self.base.get(c["email"].lower())
            if b and not c["proximo_data"] and not c["nao_chamar"] and c["etapa"] != "Encerrado":
                f = self.p.ficha(c["id"])
                texto = repr(f)
                self.assertIn(b["proximo_passo"], texto)
                return
        self.fail("nenhum cliente sem próximo passo no registro para conferir")


if __name__ == "__main__":
    unittest.main()
