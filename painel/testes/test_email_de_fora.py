"""Antes do Gmail real (sobra do revisor, 15/12): o endereço com o nome junto, em maiúsculas, e a hora em outro fuso chegam
normalizados; e quem está em cópia escrever não libera resposta a quem pediu para não ser chamado. Demonstração igual."""
import json
import os
import shutil
import subprocess
import unittest

from servidor import util as u
from testes import apoio
from testes.apoio import chamar

NC, SOL = 20, 5
CASOS = [["Caio Rezende <CAIO@Bistro.example>", ["caio@bistro.example"]], ["  Bia@Serra.example ", ["bia@serra.example"]],
         ['"Lins, Marta" <marta@x.example>', ["marta@x.example"]], ["Rezende, Caio <a@x.example>", ["a@x.example"]], ['"b@y.example" <a@x.example>', ["a@x.example"]],
         ["Caio <a@x.example>, b@y.example; Sócio <c@z.example>", ["a@x.example", "c@z.example", "b@y.example"]], ["Sem endereço", []], ["", []], [None, []]]
HORAS = [["2026-12-07T12:30:00Z", "2026-12-07T09:30"], ["2026-12-07T01:10:00+00:00", "2026-12-06T22:10"], ["2026-12-07T09:30:00-03:00", "2026-12-07T09:30"],
         ["Mon, 7 Dec 2026 12:30:00 +0000", "2026-12-07T09:30"], ["", ""], ["ontem", ""], ["2026-99-99T10:00", ""], [None, ""],
         ["2026-12-07T09:30", "2026-12-07T09:30"], ["2026-12-07T14:30:00+02:00", "2026-12-07T09:30"]]


class TestEmailDeFora(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def chega(self, thread, *msgs):
        with self.p.reg.sem_diario():
            self.p._sincronizar_conversa({"thread_id": thread, "assunto": "Teste", "categoria": "principal",
                                          "mensagens": [{"id": "%s-%d" % (thread, i), "de": de, "nome": "", "para": para, "quando": quando, "corpo": "Oi"}
                                                        for i, (de, para, quando) in enumerate(msgs)]})
        return self.p.reg.achar("conversas", gmail_thread_id=thread)

    def responder(self, cv):
        return chamar(self.p, "POST", "/api/caixa/%d/enviar" % cv["id"], {"corpo": "Recebi, obrigada."})

    def test_endereco_e_hora(self):
        self.assertEqual([u.enderecos(a) for a, _ in CASOS], [b for _, b in CASOS])
        self.assertEqual([u.hora_de_brasilia(a) for a, _ in HORAS], [b for _, b in HORAS])

    def test_nome_junto_do_endereco_acha_o_cliente_e_a_hora(self):
        sol = self.p.reg.um("contatos", SOL)["email"]
        cv = self.chega("t1", ("Sérgio Nunes <%s>" % sol.upper(), "Bia <%s>" % self.p.eu.upper(), "2026-12-07T12:30:00Z"))
        self.assertEqual((cv["outro_email"], cv["ultima_em"], cv["estado"]), (sol, "2026-12-07T09:30", "precisa"))
        self.assertEqual(self.p.reg.primeiro("conversa", cv["id"], "contato"), SOL)
        cv = self.chega("t1", ("Sérgio <%s>" % sol, self.p.eu, "2026-12-07T12:30:00Z"), ("Bia <%s>" % self.p.eu.title(), sol, "2026-12-07T13:00:00Z"))
        self.assertEqual(cv["estado"], "aguardando")

    def test_copia_de_outra_pessoa_nao_libera_resposta_a_quem_pediu_sossego(self):
        nc = self.p.reg.um("contatos", NC)["email"]
        cv = self.chega("t2", ("Rogério <%s>" % nc.upper(), self.p.eu, "2026-12-07T09:00"))
        self.assertEqual(self.responder(cv)[0], 200)  # ele escreveu: uma resposta pode
        cv = self.chega("t3", (self.p.eu, nc, "2026-12-01T09:00"), ("Outra pessoa <socio@feirafina.example>", self.p.eu, "2026-12-07T09:00"))
        with self.p.reg.sem_diario():  # a conversa é com ele; quem escreveu foi o sócio, em cópia
            self.p.reg.atualizar("conversas", cv["id"], {"outro_email": nc})
        st, r = self.responder(cv)
        self.assertEqual((st, r["erro"]), (400, "Este cliente pediu para não ser chamado."))

    def test_com_outra_pessoa_no_mesmo_email_a_trava_vale(self):
        """Revisor (17/12): com dois destinatários, o endereço ficava vazio e dava para insistir com quem pediu sossego."""
        nc = self.p.reg.um("contatos", NC)["email"]
        for i, para in enumerate(("Rogério <%s>, Sócio <socio@feirafina.example>" % nc, "socio@feirafina.example, %s" % nc, "Alves, Rogério <%s>" % nc)):
            cv = self.chega("t4%d" % i, (self.p.eu, para, "2026-12-01T09:00"))
            st, r = self.responder(cv)
            self.assertEqual((st, r["erro"]), (400, "Este cliente pediu para não ser chamado."), para)

    def test_sem_endereco_nao_envia_e_hora_estranha_nao_para(self):
        cv = self.chega("t5", (self.p.eu, "Sem endereço", "ontem"))
        self.assertEqual(cv["ultima_em"], self.p.agora())
        st, r = self.responder(cv)
        self.assertEqual((st, r["erro"]), (400, "Esta conversa está sem endereço de e-mail."))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_igual_na_demonstracao(self):
        prog = ("global.window={DADOS_FICTICIOS:require(%r),DESCRICOES_CONEXOES:require(%r),console:console,ATRASO_ANALISE:0};require(%r);"
                "var b=window.BackendDemo;process.stdout.write(JSON.stringify([%s.map(function(x){return b.enderecos(x[0]);}),%s.map(function(x){return b.horaDeBrasilia(x[0]);})]))"
                % (os.path.join(apoio.RAIZ, "dados", "ficticios.json"), os.path.join(apoio.RAIZ, "conectores", "descricoes.json"),
                   os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(CASOS), json.dumps(HORAS)))
        saida = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=60, check=True).stdout
        self.assertEqual(json.loads(saida), [[b for _, b in CASOS], [b for _, b in HORAS]])


if __name__ == "__main__":
    unittest.main()
