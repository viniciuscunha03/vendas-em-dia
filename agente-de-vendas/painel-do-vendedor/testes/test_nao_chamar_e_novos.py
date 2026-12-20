"""Tarefa 15, rodada das 16h de 10/12: quem pediu para não ser chamado (CLI-020) fica sem Ligar e sem E-mail,
e os 5 clientes novos da base (CLI-026 a 030) ganham a marca Novo na lista."""
import unittest

from conectores.simulado_crm_planilhas import Adaptador
from servidor.nucleo import Erro

NOVOS = ("Simone Farias", "Wagner Pires", "Edson Ramos", "Júlia Fontes", "Luiz Carvalho")


class TestNaoChamar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from testes import apoio
        cls.p = apoio.painel()
        cls.rogerio = [c for c in cls.p.reg.todos("contatos") if c["email"] == "rogerio@feirafina.example"][0]

    def test_ficha_sem_ligar_nem_email(self):
        f = self.p.ficha(self.rogerio["id"])
        self.assertTrue(f["nao_chamar"])
        self.assertTrue(f["telefone"] and f["email"])  # tem os dois, mas não pode usar
        self.assertIs(f["pode_ligar"], False)
        self.assertIs(f["pode_email"], False)
        self.assertIs(f["whatsapp"], False)

    def test_quem_pode_ser_chamado_tem_os_dois(self):
        c = [c for c in self.p.reg.todos("contatos") if c["email"] == "marta@emporioaurora.example"][0]
        f = self.p.ficha(c["id"])
        self.assertIs(f["pode_ligar"], True)
        self.assertIs(f["pode_email"], True)

    def test_servidor_recusa_email(self):
        with self.assertRaisesRegex(Erro, "pediu para não ser chamado"):
            self.p.email_novo(self.rogerio["id"], {"assunto": "Oi", "corpo": "Tudo bem?"})

    def test_servidor_recusa_whatsapp(self):
        with self.assertRaisesRegex(Erro, "pediu para não ser chamado"):
            self.p.whatsapp_abrir(self.rogerio["id"], {"texto": "Oi"})


class TestNovos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from testes import apoio
        cls.p = apoio.painel()

    def test_so_os_5_novos_tem_a_marca(self):
        linhas = self.p.clientes()["clientes"]
        novos = sorted(l["pessoa"] for l in linhas if l["novo"])
        self.assertEqual(novos, sorted(NOVOS))

    def test_base_sem_registro_nao_marca_ninguem(self):
        self.assertFalse(any(b["novo"] for b in Adaptador().resumo_por_email().values()))


if __name__ == "__main__":
    unittest.main()
