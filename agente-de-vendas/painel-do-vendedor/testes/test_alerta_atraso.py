"""Tarefa 10, etapa 6 (sessão das 04h de 12/12): alerta de atraso. Só depois que a vendedora escreve o próprio horário
em Bem-estar (decisão de 08/12: sem horário, a noite viraria alerta falso), quem espera resposta há 4 horas ou mais
desse horário vira urgente em Tarefas. Noite, almoço e fim de semana não contam. Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from servidor import espera
from testes import apoio
from testes.apoio import chamar

JORNADA = {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}}


def responder(p):
    return {it["titulo"]: it["prioridade"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails" for it in b["itens"]}


class TestRegraDoAtraso(unittest.TestCase):
    def test_conta_so_o_horario(self):
        # sexta 17h até segunda 9h: 2 h de horário (17h às 18h e 8h às 9h), não passa do limite
        self.assertFalse(espera.atrasada("2026-12-04T17:00", "2026-12-07T09:00", JORNADA))
        # segunda 8h até 13h30: 4 h de horário (sem o almoço), passa
        self.assertTrue(espera.atrasada("2026-12-07T08:00", "2026-12-07T13:30", JORNADA))
        self.assertFalse(espera.atrasada("2026-12-07T08:00", "2026-12-07T11:59", JORNADA))


class TestAlertaNoPainel(unittest.TestCase):
    def test_sem_horario_ninguem_vira_urgente_pela_espera(self):
        p = apoio.painel()
        r = responder(p)
        self.assertTrue(r)
        self.assertEqual(set(r.values()), {"hoje"})
        self.assertFalse(chamar(p, "GET", "/api/bem-estar")[1]["horario_configurado"])

    def test_com_horario_quem_espera_demais_vira_urgente(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/relogio", {"dias": 1})  # terça: quem escreveu na sexta já espera mais de 4 h do horário
        antes = responder(p)
        self.assertEqual(set(antes.values()), {"hoje"})
        chamar(p, "POST", "/api/bem-estar", {"jornada": JORNADA})
        depois = responder(p)
        self.assertEqual(set(antes), set(depois))
        self.assertIn("urgente", depois.values())
        self.assertTrue(chamar(p, "GET", "/api/bem-estar")[1]["horario_configurado"])
        # a urgência vem da conta: cada urgente espera 4 h ou mais do horário, cada outro espera menos
        caixa = {c["de"]: c for g in chamar(p, "GET", "/api/caixa")[1]["grupos"] for c in g["conversas"] if c.get("espera")}
        for nome, prio in depois.items():
            if nome in caixa:
                self.assertEqual(prio == "urgente", caixa[nome]["espera"]["minutos"] >= espera.LIMITE_ATRASO_H * 60, nome)

    def test_linha_diz_relogio_e_horario(self):
        """Etapa 8 (usuária de teste, 12/12: "escolho os dois na linha"): "Espera há 2 dias, 3 h do seu horário"."""
        p = apoio.painel()
        caixa = lambda: [c for g in chamar(p, "GET", "/api/caixa")[1]["grupos"] for c in g["conversas"] if c.get("espera_real")]
        self.assertTrue(caixa())
        self.assertFalse([c for c in caixa() if "espera_horario" in c or "atrasada" in c])
        sem = [it["selo"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails" for it in b["itens"] if it["selo"]]
        self.assertFalse([s for s in sem if "do seu horário" in s])
        chamar(p, "POST", "/api/bem-estar", {"jornada": JORNADA})
        for c in caixa():
            self.assertEqual(c["espera_horario"], espera.com_horario(c["espera_real"]["rotulo"], c["espera"]["minutos"]))
            self.assertEqual(c["atrasada"], c["espera"]["minutos"] >= espera.LIMITE_ATRASO_H * 60)
        selos = [it["selo"] for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] if b["id"] == "b-emails" for it in b["itens"] if it["selo"]]
        self.assertTrue(selos)
        self.assertTrue(any(s.endswith(" do seu horário") for s in selos), selos)
        repetidos = [s for s in selos if ", " in s and s.split(", ")[0].replace("Espera há ", "") + " do seu horário" == s.split(", ")[1]]
        self.assertFalse(repetidos, selos)
        self.assertEqual(espera.rotulo_horario(40), "40 min do seu horário")
        self.assertEqual(espera.rotulo_horario(190), "3 h do seu horário")
        # revisor (05h36): quando os dois tempos dizem o mesmo, não repete
        self.assertEqual(espera.com_horario("Espera há 2 h", 150), "")
        self.assertEqual(espera.com_horario("Espera há 2 dias", 150), "2 h do seu horário")

    def test_quem_acabou_de_ser_marcado_nao_vira_urgente(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/bem-estar", {"jornada": JORNADA})
        chamar(p, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        self.assertEqual(responder(p)["Responder a Sérgio Alves"], "hoje")


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeAlerta(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["POST", "/api/relogio", {"dias": 1}], ["GET", "/api/hoje"], ["POST", "/api/bem-estar", {"jornada": JORNADA}],
                   ["GET", "/api/hoje"], ["GET", "/api/bem-estar"], ["GET", "/api/caixa"]]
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
