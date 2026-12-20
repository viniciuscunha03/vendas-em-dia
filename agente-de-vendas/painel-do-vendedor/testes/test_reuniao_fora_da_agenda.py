"""Tarefa 16 (itens 1 e 7 da vendedora, 10/12): conversa que não está na agenda e aviso ao escolher o arquivo.

1. Registrar conversa da pasta: ela escolhe o arquivo e o cliente (sugerido pelo nome do arquivo e por quem fala); o painel
   cria a reunião passada com a data da conversa e guarda a transcrição, tudo num passo do Desfazer.
7. Antes de ligar a conversa, a conferência roda no arquivo: data diferente da reunião, ou cliente que não fala e cuja
   loja não aparece, vira aviso.
Só dados fictícios (as conversas de teste de agente-de-vendas/painel-do-vendedor/reunioes/entrada/)."""
import base64
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar

ENTRADA = os.path.join(apoio.RAIZ, "reunioes", "entrada")
ATELIE = "atelie-margarida-2026-12-03.txt"
BOA_MESA = "boa-mesa-2026-12-03.vtt"


def cliente_por_email(p, email):
    return p.reg.db.execute("SELECT id FROM contatos WHERE email=?", (email,)).fetchone()[0]


class TestForaDaAgenda(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        for n in (ATELIE, BOA_MESA):
            shutil.copy(os.path.join(ENTRADA, n), self.p.pasta().entrada)
        self.atelie = cliente_por_email(self.p, "simone@ateliemargarida.example")
        self.boa_mesa = cliente_por_email(self.p, "wagner@restauranteboamesa.example")

    def test_sugere_o_cliente_pelo_arquivo_e_por_quem_fala(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": ATELIE})
        self.assertEqual(st, 200)
        self.assertEqual(r["sugerido"]["id"], self.atelie)
        self.assertEqual(r["data"], "2026-12-03")
        self.assertIn("Simone Farias", r["falantes"])
        st, r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": BOA_MESA})
        self.assertEqual(r["sugerido"]["id"], self.boa_mesa)

    def test_registra_a_conversa_fora_da_agenda(self):
        antes = len(chamar(self.p, "GET", "/api/reunioes")[1]["passadas"])
        st, r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "cliente_id": self.atelie, "consentimento": True})
        self.assertEqual(st, 200, r)
        self.assertTrue(r["desfazer"])
        lista = chamar(self.p, "GET", "/api/reunioes")[1]["passadas"]
        self.assertEqual(len(lista), antes + 1)
        nova = [x for x in lista if x["id"] == r["id"]][0]
        self.assertEqual(nova["cliente"]["id"], self.atelie)
        self.assertEqual(nova["titulo"], "Visita Ateliê Margarida")
        self.assertTrue(nova["passado"])
        self.assertEqual(nova["estado"], "recebida")
        # 16h30 (vendedora): a conversa é de 03/12 e o painel está em 07/12; a reunião fica com a data da conversa,
        # conta como já acontecida e a conferência da análise não acusa data diferente
        self.assertEqual(nova["data"], "2026-12-03")
        self.assertEqual(nova["inicio"], "09:00")
        self.assertEqual(chamar(self.p, "GET", "/api/reunioes/%d" % r["id"])[1]["evento"]["passado"], True)
        self.assertEqual(r["mensagem"], "Conversa registrada")
        self.assertNotIn(ATELIE, [a["nome"] for a in chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]])
        # dali segue o fluxo de sempre: analisar
        self.assertEqual(chamar(self.p, "POST", "/api/reunioes/%d/analisar" % r["id"], {})[0], 200)
        pos = chamar(self.p, "GET", "/api/pos/%d" % r["id"])[1]
        self.assertTrue(pos["evento"]["passado"])
        conf = pos.get("conferencia") or {}
        self.assertFalse(any("reunião é de" in m for m in conf.get("motivos", [])), conf)

    def test_desfazer_tira_a_reuniao_e_devolve_o_arquivo(self):
        r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "cliente_id": self.atelie, "consentimento": True})[1]
        chamar(self.p, "POST", "/api/desfazer", {})
        self.assertNotIn(r["id"], [x["id"] for x in chamar(self.p, "GET", "/api/reunioes")[1]["passadas"]])
        self.assertIn(ATELIE, [a["nome"] for a in chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]])

    def test_data_da_conversa_no_passado_vira_a_data_da_reuniao(self):
        p = apoio.painel()
        with open(os.path.join(ENTRADA, ATELIE), encoding="utf-8") as f:
            texto = f.read().replace("03/12/2026", "01/12/2026", 1)
        with open(os.path.join(p.pasta().entrada, "atelie.txt"), "w", encoding="utf-8") as f:
            f.write(texto)
        r = chamar(p, "POST", "/api/reunioes/registrar", {"nome": "atelie.txt", "cliente_id": self.atelie, "consentimento": True})[1]
        nova = [x for x in chamar(p, "GET", "/api/reunioes")[1]["passadas"] if x["id"] == r["id"]][0]
        self.assertEqual(nova["data"], "2026-12-01")
        self.assertEqual(nova["inicio"], "09:00")

    def test_hora_do_cabecalho(self):
        p = apoio.painel()
        with open(os.path.join(p.pasta().entrada, "x.txt"), "w", encoding="utf-8") as f:
            f.write("Transcrição: Visita Ateliê Margarida, 10/12/2026, às 14h30\n\n[00:00:03] Bia: Bom dia, Simone!\n[00:40:00] Simone Farias: Até mais.\n")
        r = chamar(p, "POST", "/api/reunioes/registrar", {"nome": "x.txt", "cliente_id": self.atelie, "consentimento": True})[1]
        nova = [x for x in chamar(p, "GET", "/api/reunioes")[1]["passadas"] if x["id"] == r["id"]][0]
        self.assertEqual((nova["data"], nova["inicio"], nova["fim"]), ("2026-12-10", "14:30", "15:10"))

    def test_sem_consentimento_ou_sem_cliente_nao_grava(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "cliente_id": self.atelie})
        self.assertEqual(st, 400)
        self.assertIn("concordaram", r["erro"])
        st, r = chamar(self.p, "POST", "/api/reunioes/registrar", {"nome": ATELIE, "consentimento": True})
        self.assertEqual(st, 400)
        self.assertIn(ATELIE, [a["nome"] for a in chamar(self.p, "GET", "/api/reunioes/pasta")[1]["arquivos"]])

    def test_aviso_quando_a_conversa_e_de_outro_cliente(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": BOA_MESA, "cliente_id": self.atelie})
        self.assertFalse(r["bate"])
        self.assertEqual(r["motivos"], ["Simone Farias não fala na conversa e o nome Ateliê Margarida não aparece."])
        r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": BOA_MESA, "cliente_id": self.boa_mesa})[1]
        self.assertTrue(r["bate"])

    def test_aviso_quando_a_conversa_nao_e_daquela_reuniao(self):
        # a reunião 1 é a da Marta (Empório Aurora) em 07/12; a conversa do Ateliê é de 03/12 e a Marta não fala nela
        r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": ATELIE, "evento_id": 1})[1]
        self.assertFalse(r["bate"])
        self.assertIn("A conversa é de 03/12/2026 e a reunião é de 07/12/2026.", r["motivos"])
        self.assertTrue(any("não fala na conversa" in m for m in r["motivos"]))
        # a conversa certa da reunião não avisa nada
        r = chamar(self.p, "POST", "/api/reunioes/pasta/conferir", {"nome": "aurora-2026-12-07.vtt", "evento_id": 1})[1]
        self.assertTrue(r["bate"], r["motivos"])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeForaDaAgenda(unittest.TestCase):
    """A demonstração responde igual ao servidor (arquivo escolhido, que não depende do que está na pasta)."""

    def test_mesmas_respostas(self):
        p = apoio.painel()
        atelie = cliente_por_email(p, "simone@ateliemargarida.example")
        boa = cliente_por_email(p, "wagner@restauranteboamesa.example")
        arqs = {}
        for n in (ATELIE, BOA_MESA):
            with open(os.path.join(ENTRADA, n), "rb") as f:
                arqs[n] = base64.b64encode(f.read()).decode()
        pedidos = [
            ["POST", "/api/reunioes/pasta/conferir", {"origem": "arquivo", "nome": ATELIE, "conteudo": arqs[ATELIE]}],
            ["POST", "/api/reunioes/pasta/conferir", {"origem": "arquivo", "nome": BOA_MESA, "conteudo": arqs[BOA_MESA], "cliente_id": atelie}],
            ["POST", "/api/reunioes/pasta/conferir", {"origem": "arquivo", "nome": ATELIE, "conteudo": arqs[ATELIE], "evento_id": 1}],
            ["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": BOA_MESA, "conteudo": arqs[BOA_MESA], "cliente_id": boa}],
            ["POST", "/api/reunioes/registrar", {"origem": "arquivo", "nome": ATELIE, "conteudo": arqs[ATELIE], "cliente_id": atelie, "consentimento": True}],
            ["GET", "/api/reunioes"],
        ]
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
