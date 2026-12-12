"""Tarefa 10, etapa 5 (sessão das 04h de 12/12): a vendedora configura o próprio horário de trabalho em Bem-estar.
O servidor confere o horário (começo antes do fim, pelo menos 1 hora, almoço dentro), guarda e passa a usá-lo na
espera dos clientes, no Meu dia e no "seu dia cabe". Sem configuração, vale o dos dados fictícios. Demonstração igual."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import espera
from testes import apoio
from testes.apoio import chamar

CERTO = {"inicio": "09:00", "fim": "17:00", "almoco": {"inicio": "12:30", "fim": "13:30"}}
ERRADOS = [({"inicio": "9h", "fim": "17:00"}, "Escreva o começo no formato 08:30."),
           ({"inicio": "09:00", "fim": "25:00"}, "Escreva o fim no formato 08:30."),
           ({"inicio": "17:00", "fim": "09:00"}, "O fim tem que ser pelo menos 1 hora depois do começo."),
           ({"inicio": "09:00", "fim": "09:30"}, "O fim tem que ser pelo menos 1 hora depois do começo."),
           ({"inicio": "09:00", "fim": "17:00", "almoco": {"inicio": "08:00", "fim": "09:30"}}, "O almoço tem que começar e acabar dentro do horário de trabalho."),
           ({"inicio": "09:00", "fim": "17:00", "almoco": {"inicio": "13:00", "fim": "12:00"}}, "O almoço tem que começar e acabar dentro do horário de trabalho."),
           ({"inicio": "09:00", "fim": "17:00", "almoco": {"inicio": "12:00"}}, "Escreva o fim do almoço no formato 08:30."),
           ("das 9 às 5", "Horário inválido.")]


class TestValidarHorario(unittest.TestCase):
    def test_certo_e_sem_almoco(self):
        self.assertEqual(espera.validar_jornada(CERTO), CERTO)
        self.assertEqual(espera.validar_jornada({"inicio": "07:30", "fim": "16:00", "almoco": None}), {"inicio": "07:30", "fim": "16:00"})

    def test_errados_dizem_o_que_arrumar(self):
        for j, frase in ERRADOS:
            with self.assertRaises(ValueError) as e:
                espera.validar_jornada(j)
            self.assertEqual(str(e.exception), frase, j)


class TestHorarioNoPainel(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_sem_configuracao_vale_o_dos_dados(self):
        self.assertEqual(chamar(self.p, "GET", "/api/bem-estar")[1]["jornada"]["inicio"], "08:00")

    def test_salva_e_vale_no_bem_estar_e_no_meu_dia(self):
        s, r = chamar(self.p, "POST", "/api/bem-estar", {"jornada": CERTO})
        self.assertEqual(s, 200)
        self.assertEqual(r["mensagem"], "Horário salvo: das 09:00 às 17:00")
        self.assertEqual(chamar(self.p, "GET", "/api/bem-estar")[1]["jornada"], CERTO)
        self.assertEqual(chamar(self.p, "GET", "/api/hoje")[1]["jornada"], CERTO)

    def test_espera_da_caixa_conta_pelo_horario_novo(self):
        def esperas():
            return {c["id"]: c["espera"]["minutos"] for g in chamar(self.p, "GET", "/api/caixa")[1]["grupos"]
                    for c in g["conversas"] if c.get("espera")}
        antes = esperas()
        self.assertTrue(antes)
        chamar(self.p, "POST", "/api/bem-estar", {"jornada": {"inicio": "10:00", "fim": "12:00"}})
        depois = esperas()
        self.assertEqual(set(antes), set(depois))
        self.assertTrue(any(depois[k] < antes[k] for k in antes), (antes, depois))

    def test_recusa_errado_e_nao_guarda(self):
        for j, frase in ERRADOS:
            s, r = chamar(self.p, "POST", "/api/bem-estar", {"jornada": j})
            self.assertEqual((s, r["erro"]), (400, frase))
        self.assertEqual(chamar(self.p, "GET", "/api/bem-estar")[1]["jornada"]["inicio"], "08:00")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeHorario(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["POST", "/api/bem-estar", {"jornada": j}] for j, _ in ERRADOS] + [
            ["POST", "/api/bem-estar", {"jornada": CERTO}], ["GET", "/api/bem-estar"], ["GET", "/api/caixa"]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(a, b, "pedido %d: %s" % (i, pedidos[i][1]))


if __name__ == "__main__":
    unittest.main()
