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
            contatos = [h["data"] for h in c["historico"] if h["tipo"] != "pedido"]
            if contatos:
                self.assertEqual(c["ultimo_contato"], max(contatos))
            if c["proximos_passos"]:
                self.assertEqual(c["proximo_passo"]["quando"], min(p["quando"] for p in c["proximos_passos"]))

    def test_encerrado_sem_relacionamento_nem_proximo_passo(self):
        c = self.por_id["CLI-020"]
        self.assertEqual(c["etapa_funil"], "Encerrado")
        self.assertEqual(c["relacionamento"], [])
        self.assertIsNone(c["proximo_passo"])

    def test_numeros_convertidos(self):
        # pedidos ficam só no Bling simulado (decisão de 10/12 às 15h08); se algum aparecer, os números vêm convertidos
        for h in (h for c in self.clientes for h in c["historico"]):
            self.assertTrue(h["quantidade"] is None or isinstance(h["quantidade"], int))
            self.assertTrue(h["valor"] is None or isinstance(h["valor"], float))
        self.assertIsInstance(self.por_id["CLI-001"]["valor_em_aberto"], float)

    def test_nao_chamar_lido(self):
        self.assertIs(self.por_id["CLI-020"]["nao_chamar"], True)
        self.assertIs(self.por_id["CLI-001"]["nao_chamar"], False)
        resumo = Adaptador().resumo_por_email()
        r = resumo["rogerio@feirafina.example"]
        self.assertTrue(r["nao_chamar"])
        self.assertEqual((r["proximo_passo"], r["proximo_data"]), ("", ""))

    def test_completar_registro_traz_os_novos(self):
        import json
        with open(os.path.join(os.path.dirname(PASTA_PADRAO), "ficticios.json"), encoding="utf-8") as f:
            reg = json.load(f)["registro"]
        novo = Adaptador().completar_registro(reg)
        self.assertEqual(len(reg["contatos"]), 25)  # o original não muda
        emails = [c["email"] for c in novo["contatos"]]
        self.assertEqual(len(emails), 30)
        self.assertEqual(len(set(emails)), 30)
        self.assertEqual(len({c["id"] for c in novo["contatos"]}), 30)
        for cid in ("CLI-026", "CLI-027", "CLI-028", "CLI-029", "CLI-030"):
            self.assertIn(self.por_id[cid]["email"], emails)
        julia = [c for c in novo["contatos"] if c["email"] == "julia.fontes@correio.example"][0]
        self.assertEqual((julia["roteiro"], julia["etapa"]), ("consumidor", "Novo contato"))
        simone = [c for c in novo["contatos"] if c["email"] == "simone@ateliemargarida.example"][0]
        empresa = [b for a, i, t, b in novo["associacoes"] if a == "contato" and i == simone["id"] and t == "empresa"]
        self.assertEqual([e["nome"] for e in novo["empresas"] if e["id"] in empresa], ["Ateliê Margarida"])
        self.assertFalse([b for a, i, t, b in novo["associacoes"] if a == "contato" and i == julia["id"] and t == "empresa"])
        self.assertEqual(Adaptador().completar_registro(novo)["contatos"], novo["contatos"])  # rodar de novo não duplica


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

    def test_recusa_nao_chamar_estranho(self):
        self._trocar("clientes.csv", "Encerrado,0.00,sim", "Encerrado,0.00,talvez")
        with self.assertRaisesRegex(DadoForaDoPadrao, "CLI-020.*nao_chamar"):
            Adaptador(pasta=self.pasta).listar_clientes()

    def test_nao_chamar_da_base_vale_na_tela(self):
        self._trocar("clientes.csv", "Ativo,4800.00,nao", "Ativo,4800.00,sim")  # CLI-001 passa a pedir para não ser chamada
        from testes import apoio
        p = apoio.painel()
        p.crm = Adaptador(pasta=self.pasta).resumo_por_email()
        c = [c for c in p.reg.todos("contatos") if c["email"] == "marta@emporioaurora.example"][0]
        l = p._linha_cliente(c)
        self.assertTrue(l["encerrado"] and l["nao_chamar"])
        self.assertEqual((l["proximo_passo"], l["proximo_data"]), (c["proximo_passo"], c["proximo_data"]))
        self.assertFalse(p.ficha(c["id"])["whatsapp"])

    def test_pedido_nao_vira_ultimo_contato(self):
        caminho = os.path.join(self.pasta, "historico.csv")
        with open(caminho, "a", encoding="utf-8") as f:
            f.write("CLI-002,2026-12-07,pedido,Pedido de teste,Caixa para presente,10,48.00\n")
        a = Adaptador(pasta=self.pasta)
        c = [c for c in a.listar_clientes() if c["id"] == "CLI-002"][0]
        self.assertIn("2026-12-07", [h["data"] for h in c["historico"]])
        self.assertNotEqual(c["ultimo_contato"], "2026-12-07")
        r = a.resumo_por_email()["renata@belacasapresentes.example"]
        self.assertNotIn("2026-12-07", r["contatos"])
        from testes import apoio
        p = apoio.painel()
        p.crm = a.resumo_por_email()
        c = [c for c in p.reg.todos("contatos") if c["email"] == "renata@belacasapresentes.example"][0]
        self.assertNotEqual(p._linha_cliente(c)["ultimo_contato"], "2026-12-07")  # hoje nos testes é 07/12

    def test_encerrado_e_nao_chamar_do_registro_nao_ganham_nada_da_base(self):
        from testes import apoio
        p = apoio.painel()
        alvos = []
        for c in p.reg.todos("contatos"):  # clientes que hoje ganham algo da base (contato mais recente ou próximo passo)
            l = p._linha_cliente(c)
            if c["etapa"] != "Encerrado" and not c["nao_chamar"] and (
                    l["ultimo_contato"] != p.ultimo_contato(c["id"]) or l["proximo_data"] != c["proximo_data"]):
                alvos.append(c["id"])
        self.assertGreaterEqual(len(alvos), 2)
        for cid, troca in ((alvos[0], {"etapa": "Encerrado"}), (alvos[1], {"nao_chamar": 1})):
            with p.reg.sem_diario():
                p.reg.atualizar("contatos", cid, troca)
            c = p.reg.um("contatos", cid)
            l = p._linha_cliente(c)
            self.assertTrue(l["encerrado"], troca)
            self.assertEqual((l["ultimo_contato"], l["proximo_passo"], l["proximo_data"]),
                             (p.ultimo_contato(cid), c["proximo_passo"], c["proximo_data"]), troca)

    def test_recusa_id_que_nao_existe(self):
        self._trocar("historico.csv", "CLI-001,2026-11-26", "CLI-099,2026-11-26")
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

    def test_clientes_novos_na_lista_e_na_ficha(self):
        linhas = {l["pessoa"]: l for l in self.p.clientes()["clientes"]}
        self.assertEqual(self.p.clientes()["total"], 30)
        for pessoa in ("Simone Farias", "Wagner Pires", "Edson Ramos", "Júlia Fontes", "Luiz Carvalho"):
            self.assertIn(pessoa, linhas)
        w = linhas["Wagner Pires"]
        self.assertEqual(w["nome"], "Restaurante Boa Mesa")
        b = self.base["wagner@restauranteboamesa.example"]
        self.assertEqual((w["proximo_passo"], w["proximo_data"]), (b["proximo_passo"], self.p.data_da_base(b["proximo_data"])))
        f = self.p.ficha(w["id"])
        self.assertEqual((f["email"], f["telefone"], f["cargo"]), ("wagner@restauranteboamesa.example", "(00) 90000-0127", "Gerente"))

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
