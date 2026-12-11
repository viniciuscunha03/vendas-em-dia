"""Tarefa 15 (sobra da vendedora, 11/12): o Ateliê Margarida mostrava "último contato há 2 dias", mas a conversa foi em 03/12.

A mensagem pelo site da base de clientes estava em 05/12, depois da conversa. Ela passou para 01/12: antes da conversa
registrada, o último contato é 01/12; depois, é a conversa de 03/12. Só dados fictícios."""
import os
import shutil
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_analise_atelie import ATELIE, ENTRADA, registrar_e_analisar


class TestUltimoContatoAtelie(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        shutil.copy(os.path.join(ENTRADA, ATELIE), self.p.pasta().entrada)
        self.atelie = self.p.reg.db.execute("SELECT id FROM contatos WHERE email=?",
                                            ("simone@ateliemargarida.example",)).fetchone()[0]

    def linha(self):
        return [l for l in chamar(self.p, "GET", "/api/clientes")[1]["clientes"] if l["id"] == self.atelie][0]

    def test_mensagem_do_site_vem_antes_da_conversa(self):
        self.assertEqual(self.linha()["ultimo_contato"], "2026-12-01")

    def test_conversa_de_03_12_conta_como_ultimo_contato(self):
        eid = registrar_e_analisar(self.p)
        # a vendedora leva para a ficha: a reunião de 03/12 entra na linha do tempo
        st, r = chamar(self.p, "POST", "/api/pos/%d/ficha" % eid, {"etapa": True})
        self.assertEqual(st, 200, r)
        l = self.linha()
        self.assertEqual(l["ultimo_contato"][:10], "2026-12-03")
        self.assertNotIn("2 dias", l["ultimo_rotulo"])
        self.assertEqual(l["proximo_rotulo"], "Atrasado 3 dias")
        self.assertIn("04/12", l["retorno_motivo"])


if __name__ == "__main__":
    unittest.main()
