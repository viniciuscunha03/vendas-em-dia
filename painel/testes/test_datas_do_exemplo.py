"""Tarefa 15, rodada das 6h de 11/12 (vendedora): o dia de exemplo do painel é 07/12, mas as conversas do Ateliê
Margarida, da Boa Mesa e da Cantina da Nonna eram de 10/12, e a análise do Ateliê levava a ficha para 11/12.
As três conversas andaram 7 dias para trás (quinta, 03/12, mesmo dia da semana), com as datas faladas nelas,
os gabaritos em cenarios/gabaritos/ e a análise de exemplo. Data depois de 07/12 só em compromisso marcado à frente."""
import json
import os
import re
import unittest

from testes import apoio

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
GABARITOS = os.path.join(os.path.dirname(apoio.RAIZ), "cenarios", "gabaritos")


def data_do_cabecalho(caminho):
    with open(caminho, encoding="utf-8") as f:
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", f.readline())
    return m and "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))


class TestDatasDoExemplo(unittest.TestCase):
    def setUp(self):
        self.hoje = apoio.painel().hoje()
        self.assertEqual(self.hoje, "2026-12-07")

    def test_nenhuma_conversa_da_pasta_depois_do_dia_de_exemplo(self):
        nomes = sorted(os.listdir(ENTRADA))
        self.assertEqual(len(nomes), 5)
        for n in nomes:
            data = re.search(r"(\d{4}-\d{2}-\d{2})", n).group(1)
            self.assertLessEqual(data, self.hoje, n)
            cab = data_do_cabecalho(os.path.join(ENTRADA, n))
            if cab:  # .txt traz a data no título; tem de bater com o nome do arquivo
                self.assertEqual(cab, data, n)
        self.assertIn("atelie-margarida-2026-12-03.txt", nomes)

    def test_gabarito_acompanha_a_conversa(self):
        for n in ("atelie-margarida", "boa-mesa", "cantina-da-nonna"):
            with open(os.path.join(GABARITOS, "2026-12-03-%s.md" % n), encoding="utf-8") as f:
                t = f.read()
            self.assertIn("-2026-12-03.", t, n)
            self.assertNotIn("2026-12-10", t, n)

    def test_analise_do_atelie_no_passado_e_compromissos_a_frente(self):
        with open(os.path.join(apoio.RAIZ, "dados", "ficticios.json"), encoding="utf-8") as f:
            dados = json.load(f)
        a = [x for x in dados["analises"] if x["alvo"].get("arquivo", "").startswith("atelie-margarida")][0]
        self.assertEqual(a["alvo"]["arquivo"], "atelie-margarida-2026-12-03.txt")
        self.assertLessEqual(a["criado_em"][:10], self.hoje)
        comb = a["conteudo"]["combinados"]
        # o que a Bia prometeu para o dia seguinte já venceu em 07/12; a visita marcada fica à frente, em 10/12
        self.assertEqual(sorted({x["data"] for x in comb if x["tipo"] == "tarefa"}), ["2026-12-04", "2026-12-07"])
        self.assertEqual([x["data"] for x in comb if x["tipo"] == "reuniao"], ["2026-12-10"])
        self.assertEqual(a["conteudo"]["tarefa"]["data"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
