"""Tarefa 10, etapa 7 (sessão das 04h de 12/12): a espera marcada à mão ("Cliente escreveu") aparece em Tarefas como
aproximada, porque o painel não sabe a hora exata da mensagem do WhatsApp: "Espera há cerca de 2 h", ou "Espera há
menos de 1 h". A espera dos e-mails, que tem a hora certa, continua sem o "cerca de". Servidor e demonstração iguais."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta

from servidor import espera
from testes import apoio
from testes.apoio import chamar


class TestRotuloAproximado(unittest.TestCase):
    def test_rotulos(self):
        self.assertEqual(espera.espera_aproximada("2026-12-07T10:00", "2026-12-07T10:20")["rotulo"], "Espera há menos de 1 h")
        self.assertEqual(espera.espera_aproximada("2026-12-07T08:00", "2026-12-07T10:30")["rotulo"], "Espera há cerca de 2 h")
        self.assertEqual(espera.espera_aproximada("2026-12-05T10:00", "2026-12-07T10:30")["rotulo"], "Espera há cerca de 2 dias")


class TestFilaDeQuemEspera(unittest.TestCase):
    """Usuária de teste (12/12, 05h05): o Sérgio, marcado à mão, fica na fila de quem espera resposta, não em Tarefas avulsas."""
    def test_entra_no_bloco_de_responder_na_ordem_da_espera(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        blocos = {b["id"]: b for b in chamar(p, "GET", "/api/hoje")[1]["blocos"]}
        self.assertEqual(blocos["b-emails"]["titulo"], "Responder clientes")
        ids = [it["titulo"] for it in blocos["b-emails"]["itens"]]
        self.assertEqual(ids[-1], "Responder a Sérgio Alves")  # acabou de escrever: espera menos que os e-mails
        self.assertNotIn("Responder a Sérgio Alves", [it["titulo"] for b in blocos.values() if b["id"] != "b-emails" for it in b["itens"]])

    def test_feito_e_atrasado_continuam_no_grupo(self):
        """Revisor (05h15): marcar Feito não pode mandar a linha para Tarefas avulsas; no dia seguinte também não."""
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        it = [i for b in chamar(p, "GET", "/api/hoje")[1]["blocos"] for i in b["itens"] if i["titulo"] == "Responder a Sérgio Alves"][0]
        chamar(p, "POST", "/api/hoje", {"estados": {it["id"]: "feito"}, "rotulo": "Feito"})  # como a tela faz
        blocos = {b["id"]: b for b in chamar(p, "GET", "/api/hoje")[1]["blocos"]}
        self.assertEqual(blocos["b-emails"]["titulo"], "Responder clientes")
        self.assertIn("Responder a Sérgio Alves", [i["titulo"] for i in blocos["b-emails"]["itens"]])
        p2 = apoio.painel()
        chamar(p2, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        chamar(p2, "POST", "/api/relogio", {"dias": 1})
        blocos = {b["id"]: b for b in chamar(p2, "GET", "/api/hoje")[1]["blocos"]}
        self.assertIn("Responder a Sérgio Alves", [i["titulo"] for i in blocos["b-emails"]["itens"]])

    def test_sem_marcado_a_mao_o_titulo_continua(self):
        p = apoio.painel()
        blocos = {b["id"]: b for b in chamar(p, "GET", "/api/hoje")[1]["blocos"]}
        self.assertEqual(blocos["b-emails"]["titulo"], "Responder e-mails")


def linha_responder(p):
    h = chamar(p, "GET", "/api/hoje")[1]
    return [it for b in h["blocos"] for it in b["itens"] if it["titulo"].startswith("Responder a ")]


class TestTarefasMostramAproximado(unittest.TestCase):
    def test_cliente_escreveu_vira_linha_aproximada(self):
        p = apoio.painel()
        chamar(p, "POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"})
        its = linha_responder(p)
        self.assertEqual(len(its), 1)
        self.assertEqual(its[0]["selo"], "Espera há menos de 1 h")
        aid = its[0]["acao"]["atividade_id"]
        with p.reg.grupo("teste"):
            tres_horas_antes = (datetime.strptime(p.agora()[:16], "%Y-%m-%dT%H:%M") - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")
            p.reg.atualizar("atividades", aid, {"quando": tres_horas_antes})
        self.assertEqual(linha_responder(p)[0]["selo"], "Espera há cerca de 3 h")

    def test_email_continua_sem_cerca_de(self):
        p = apoio.painel()
        h = chamar(p, "GET", "/api/hoje")[1]
        selos = [it["selo"] for b in h["blocos"] for it in b["itens"] if it["acao"].get("tipo") == "email" and it["selo"]]
        self.assertTrue(selos)
        self.assertFalse([s for s in selos if "cerca de" in s or "menos de" in s])


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeAproximado(unittest.TestCase):
    def test_mesmo_resultado_na_demonstracao(self):
        p = apoio.painel()
        pedidos = [["POST", "/api/clientes/5/escreveu", {"canal": "whatsapp"}], ["GET", "/api/hoje"]]
        py = [dict(zip(("status", "dados"), chamar(p, x[0], x[1], x[2] if len(x) > 2 else None))) for x in pedidos]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(py, js)
        self.assertIn("Espera há menos de 1 h", json.dumps(js, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
