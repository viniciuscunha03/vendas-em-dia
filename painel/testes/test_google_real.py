"""Adaptadores reais do Google (Agenda e envio pelo Gmail) contra um servidor falso local. Sem rede, sem conta real."""
import os
import ssl
import stat
import tempfile
import sys
import threading
import time
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

from conectores import carregar
from conectores import gmail as gmail_real
from conectores import google_agenda
from conectores._base import AindaNaoConectado
from conectores._google import ClienteGoogle, ErroGoogle, cliente_da_raiz, gravar_credenciais
from conectores.agenda import Agenda
from conectores.email import Email
from testes import google_falso

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ferramentas"))
import conectar_google  # noqa: E402


def ev(eid, ini, fim, titulo="Reunião fictícia", convidados=()):
    return {"id": eid, "summary": titulo, "location": "Videochamada",
            "start": {"dateTime": "2026-12-08T%s:00-03:00" % ini}, "end": {"dateTime": "2026-12-08T%s:00-03:00" % fim},
            "attendees": [{"email": "eu@exemplo.example", "self": True}] + [{"email": c} for c in convidados]}


EVENTOS = [ev("a1", "09:00", "09:30", "Reunião Empório Aurora", ["marta@emporioaurora.example"]),
           ev("a2", "11:00", "11:45"), ev("a3", "15:00", "16:00")]


class BaseGoogle(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.srv = google_falso.ServidorFalso(self.pasta, EVENTOS).__enter__()
        self.addCleanup(self.srv.__exit__)
        self.renovados = []
        self.cli = ClienteGoogle(self.srv.credenciais(), ao_renovar=self.renovados.append, dormir=lambda s: None)


class TestAgendaReal(BaseGoogle):
    def setUp(self):
        super().setUp()
        self.ag = google_agenda.Adaptador(cliente=self.cli)

    def test_segue_a_interface(self):
        self.assertIsInstance(self.ag, Agenda)

    def test_lista_com_paginas_no_formato_do_simulado(self):
        evs = self.ag.listar_eventos("2026-12-08T00:00", "2026-12-09T00:00")
        self.assertEqual([e["event_id"] for e in evs], ["a1", "a2", "a3"])     # 2 páginas no falso
        self.assertEqual(evs[0], {"event_id": "a1", "titulo": "Reunião Empório Aurora", "inicio": "2026-12-08T09:00",
                                  "fim": "2026-12-08T09:30", "local": "Videochamada",
                                  "participantes": ["marta@emporioaurora.example"], "descricao": ""})
        q = [r[2] for r in self.srv.estado.requisicoes if r[1].endswith("/events")][0]
        self.assertEqual(q["timeMin"], "2026-12-08T00:00:00-03:00")
        self.assertEqual(q["singleEvents"], "true")
        self.assertEqual(len(self.renovados), 1)      # renovou o token uma vez e avisou para gravar

    def test_horario_em_utc_vira_brasilia(self):
        self.assertEqual(self.ag._de_google({"dateTime": "2026-12-08T13:00:00Z"}), "2026-12-08T10:00")
        self.assertEqual(self.ag._de_google({"date": "2026-12-08"}), "2026-12-08T00:00")

    def test_criar_nao_convida_cliente_por_padrao(self):
        eid = self.ag.criar_evento({"titulo": "Retorno fictício", "inicio": "2026-12-09T10:00", "fim": "2026-12-09T10:30",
                                    "local": "Telefone", "participantes": ["cliente@exemplo.example"]})
        criado = self.srv.estado.eventos[eid]
        self.assertNotIn("attendees", criado)
        self.assertEqual(criado["start"], {"dateTime": "2026-12-09T10:00:00-03:00", "timeZone": "America/Sao_Paulo"})
        post = [r for r in self.srv.estado.requisicoes if r[0] == "POST" and r[1].endswith("/events")][0]
        self.assertEqual(post[2]["sendUpdates"], "none")

    def test_convida_so_quando_marcado(self):
        eid = self.ag.criar_evento({"titulo": "Reunião", "inicio": "2026-12-09T10:00", "fim": "2026-12-09T10:30",
                                    "participantes": ["cliente@exemplo.example"], "convidar": True})
        self.assertEqual(self.srv.estado.eventos[eid]["attendees"], [{"email": "cliente@exemplo.example"}])

    def test_mudar_e_apagar(self):
        self.ag.mudar_evento("a2", {"inicio": "2026-12-08T12:00", "fim": "2026-12-08T12:45"})
        self.assertEqual(self.srv.estado.eventos["a2"]["start"]["dateTime"], "2026-12-08T12:00:00-03:00")
        self.ag.apagar_evento("a2")
        self.assertNotIn("a2", self.srv.estado.eventos)
        self.ag.apagar_evento("a2")     # Desfazer repetido não quebra

    def test_espera_no_429_e_desiste(self):
        self.srv.estado.limite_vezes = 1
        self.assertEqual(len(self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")), 1)
        self.srv.estado.limite_vezes = 10
        with self.assertRaises(ErroGoogle) as c:
            self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")
        self.assertEqual(c.exception.tipo, "limite")

    def test_autorizacao_vencida_pede_reconectar(self):
        self.srv.estado.refresh_valido = False
        self.srv.estado.tokens.clear()
        with self.assertRaises(ErroGoogle) as c:
            self.ag.listar_eventos("2026-12-08T00:00", "2026-12-09T00:00")
        self.assertEqual(c.exception.tipo, "reconectar")
        self.assertNotIn("refresh-de-teste", str(c.exception))

    def test_token_revogado_no_meio_renova_uma_vez(self):
        self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")
        self.srv.estado.tokens.clear()
        self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")
        self.assertEqual(len(self.renovados), 2)

    def test_503_na_leitura_repete(self):
        self.srv.estado.fora_vezes = 1
        self.assertEqual(len(self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")), 1)

    def test_503_ao_criar_evento_tenta_uma_vez_so(self):
        self.ag.listar_eventos("2026-12-08T00:00", "2026-12-08T10:00")     # já com token
        self.srv.estado.fora_vezes = 5
        antes = len(self.srv.estado.requisicoes)
        with self.assertRaises(ErroGoogle):
            self.ag.criar_evento({"titulo": "Visita", "inicio": "2026-12-09T10:00", "fim": "2026-12-09T11:00",
                                  "participantes": ["marta@emporioaurora.example"], "convidar": True})
        criacoes = [r for r in self.srv.estado.requisicoes[antes:]
                    if r[0] == "POST" and r[1] == "/calendar/v3/calendars/primary/events"]
        self.assertEqual(len(criacoes), 1)     # convite nunca vai em dobro


class TestSeguranca(BaseGoogle):
    def test_recusa_http(self):
        cred = dict(self.srv.credenciais(), calendar_url="http://127.0.0.1:1/calendar/v3")
        with self.assertRaises(ErroGoogle):
            ClienteGoogle(cred)

    def test_recusa_certificado_desconhecido(self):
        cred = dict(self.srv.credenciais())
        cred.pop("cafile")
        ag = google_agenda.Adaptador(cliente=ClienteGoogle(cred, dormir=lambda s: None))
        with self.assertRaises(ErroGoogle) as c:
            ag.listar_eventos("2026-12-08T00:00", "2026-12-09T00:00")
        self.assertEqual(c.exception.tipo, "certificado")

    def test_sem_credenciais_pede_conectar(self):
        with self.assertRaises(ErroGoogle) as c:
            cliente_da_raiz(tempfile.mkdtemp())
        self.assertEqual(c.exception.tipo, "reconectar")

    def test_credenciais_gravadas_so_para_o_usuario(self):
        caminho = os.path.join(tempfile.mkdtemp(), "privado", "google-credenciais.json")
        gravar_credenciais(caminho, {"client_id": "x"})
        self.assertEqual(stat.S_IMODE(os.stat(caminho).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(caminho)).st_mode), 0o700)


class TestGmailReal(BaseGoogle):
    def novo(self, espera):
        return gmail_real.Adaptador(cliente=self.cli, config={"gmail_espera_segundos": espera})

    def test_segue_a_interface_e_nao_le(self):
        g = self.novo(0)
        self.assertIsInstance(g, Email)
        self.assertEqual(g.listar_conversas("2026-12-01T00:00"), [])

    def test_envia_na_conversa(self):
        g = self.novo(0)
        r = g.enviar("th-ficticio", "marta@emporioaurora.example", "Re: Pedido", "Olá, Marta. Tudo certo.")
        self.assertEqual(len(self.srv.estado.enviados), 1)
        env = self.srv.estado.enviados[0]
        self.assertEqual(env["threadId"], "th-ficticio")
        self.assertIn("To: marta@emporioaurora.example", env["texto"])
        self.assertTrue(g.enviados[r["id"]])
        with self.assertRaises(RuntimeError):
            g.desfazer_envio(r["id"])

    def test_desfazer_antes_de_sair_nao_envia(self):
        g = self.novo(60)
        r = g.enviar("", "cliente@exemplo.example", "Assunto", "Texto")
        g.desfazer_envio(r["id"])
        self.assertIsNone(g.despachar(r["id"]))
        self.assertEqual(self.srv.estado.enviados, [])

    def test_espera_curta_envia_sozinho_depois_do_clique(self):
        g = self.novo(0.05)
        r = g.enviar("", "cliente@exemplo.example", "Assunto", "Texto")
        self.assertEqual(self.srv.estado.enviados, [])     # ainda na espera do Desfazer
        for _ in range(100):
            if r["id"] in g.enviados:
                break
            time.sleep(0.02)
        self.assertEqual(len(self.srv.estado.enviados), 1)

    def test_falha_nao_reenvia(self):
        self.srv.estado.limite_vezes = 10
        g = self.novo(0)
        r = g.enviar("", "cliente@exemplo.example", "Assunto", "Texto")
        self.assertIn(r["id"], g.falhas)
        self.assertEqual(self.srv.estado.enviados, [])

    def test_503_no_envio_tenta_uma_vez_so(self):
        g = self.novo(0)
        self.cli._token()
        self.srv.estado.fora_vezes = 5
        r = g.enviar("", "cliente@exemplo.example", "Assunto", "Texto")
        envios = [x for x in self.srv.estado.requisicoes if x[1] == "/gmail/v1/users/me/messages/send"]
        self.assertEqual(len(envios), 1)       # e-mail nunca vai em dobro
        self.assertIn(r["id"], g.falhas)
        self.assertEqual(g.falhas_de_envio(), [{"id": r["id"], "para": "cliente@exemplo.example"}])

    def test_envio_que_sai_depois_apaga_o_aviso(self):
        g = self.novo(0)
        self.srv.estado.limite_vezes = 10
        g.enviar("", "cliente@exemplo.example", "Assunto", "Texto")
        self.assertEqual(len(g.falhas_de_envio()), 1)
        self.srv.estado.limite_vezes = 0
        g.enviar("", "Cliente@exemplo.example", "Assunto", "Texto")
        self.assertEqual(g.falhas_de_envio(), [])

    def test_falha_chega_ao_painel_como_aviso(self):
        from testes import apoio
        p = apoio.painel()
        self.assertEqual(p.con["email"].falhas_de_envio(), [])      # o simulado não tem falha
        c = next(x for x in p.reg.todos("contatos") if x["email"])
        p.con["email"] = self.novo(0)
        self.srv.estado.limite_vezes = 10
        r = apoio.chamar(p, "POST", "/api/clientes/%d/email" % c["id"], {"assunto": "Pedido", "corpo": "Olá."})
        avisos = [a["titulo"] + ". " + a["detalhe"] for a in p.plano_hoje()["avisos"]]
        self.assertIn("O e-mail para %s não saiu. Tente de novo." % c["nome"], avisos, r)


class TestConectarGoogle(BaseGoogle):
    def test_pkce_s256(self):
        import base64
        import hashlib
        verif, desafio = conectar_google.gerar_pkce()
        self.assertTrue(43 <= len(verif) <= 128)
        esperado = base64.urlsafe_b64encode(hashlib.sha256(verif.encode()).digest()).rstrip(b"=").decode()
        self.assertEqual(desafio, esperado)

    def test_link_pede_so_agenda_propria_e_envio(self):
        link = conectar_google.link_de_autorizacao("id", "http://127.0.0.1:5555", "d", "s")
        q = dict(parse_qsl(urlsplit(link).query))
        self.assertTrue(link.startswith("https://accounts.google.com/o/oauth2/v2/auth?"))
        self.assertEqual(q["scope"].split(), ["https://www.googleapis.com/auth/calendar.events.owned",
                                              "https://www.googleapis.com/auth/gmail.send"])
        self.assertEqual(q["code_challenge_method"], "S256")
        self.assertEqual(q["redirect_uri"], "http://127.0.0.1:5555")

    def test_troca_codigo_e_credencial_funciona_na_agenda(self):
        verif, _ = conectar_google.gerar_pkce()
        self.srv.estado.verificador_esperado = verif
        cred = conectar_google.trocar_codigo(google_falso.CLIENT_ID, "", google_falso.CODIGO_BOM, verif,
                                             "http://127.0.0.1:5555", token_url=self.srv.base + "/token",
                                             cafile=self.srv.certs["ca"])
        self.assertEqual(cred["refresh_token"], google_falso.REFRESH_BOM)
        base = self.srv.credenciais()
        cli = ClienteGoogle(dict(base, **cred), dormir=lambda s: None)
        self.assertEqual(len(google_agenda.Adaptador(cliente=cli).listar_eventos("2026-12-08T00:00", "2026-12-09T00:00")), 3)
        with self.assertRaises(ErroGoogle):
            conectar_google.trocar_codigo(google_falso.CLIENT_ID, "", "codigo-errado", verif, "http://127.0.0.1:5555",
                                          token_url=self.srv.base + "/token", cafile=self.srv.certs["ca"])

    def test_receptor_confere_state(self):
        import urllib.request
        r = conectar_google.Receptor("estado-certo")
        fio = threading.Thread(target=r.esperar, args=(5,))
        fio.start()
        urllib.request.urlopen(r.retorno + "/?state=estado-errado&code=x", timeout=5).read()
        fio.join(5)
        self.assertIsNone(r.codigo)
        r = conectar_google.Receptor("estado-certo")
        fio = threading.Thread(target=r.esperar, args=(5,))
        fio.start()
        urllib.request.urlopen(r.retorno + "/?state=estado-certo&code=abc", timeout=5).read()
        fio.join(5)
        self.assertEqual(r.codigo, "abc")

    def test_sem_terminal_recusa(self):
        with mock.patch("sys.stdin.isatty", return_value=False), mock.patch("builtins.print"):
            self.assertEqual(conectar_google.principal([]), 2)


class TestSimuladoContinua(unittest.TestCase):
    def test_config_padrao_segue_simulada_e_real_sem_raiz_avisa(self):
        con = carregar({"agenda": "simulado_google_agenda", "email": "simulado_gmail"}, raiz=None, ficticios={})
        self.assertEqual(con["agenda"].estado, "simulado")
        with self.assertRaises(AindaNaoConectado):
            google_agenda.Adaptador().listar_eventos("2026-12-08T00:00", "2026-12-09T00:00")


if __name__ == "__main__":
    unittest.main()
