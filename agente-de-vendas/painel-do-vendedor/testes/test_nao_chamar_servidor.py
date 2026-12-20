"""Auditor (15/12): quem pediu para não ser chamado fica protegido no servidor em todo caminho que leva a um contato, e não
só na tela. Registrar o que já aconteceu continua podendo. A demonstração responde igual."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.test_paridade import normal

NC = 20  # Rogério, da Feira Fina (CLI-020 na base)
RECUSA = "Este cliente pediu para não ser chamado."
REUNIAO = {"titulo": "Conversa na feira", "data": "2026-12-04", "inicio": "09:00", "fim": "09:30", "contato_id": NC}
CAMPOS = {"resumo": "Pediu para encerrar.", "quer": "Nada por agora.", "objecoes": "Sem interesse.",
          "combinados": [{"quem": "Cliente", "texto": "Devolver o mostruário", "data": "2026-12-04"},
                         {"quem": "Nós", "texto": "Buscar o mostruário", "data": "2026-12-09", "tipo": "reuniao",
                          "agenda": {"data": "2026-12-09", "inicio": "10:00", "fim": "10:30"}}],
          "tarefa": {"titulo": "Dar baixa no mostruário", "data": "2026-12-08"},
          "email": {"assunto": "Obrigada", "corpo": "Oi, Rogério."}}


def preparar(p):
    """Uma reunião já feita com ele, registrada por Confirmar tudo. Devolve (id da reunião, resposta do Confirmar)."""
    eid = apoio.chamar(p, "POST", "/api/agenda", REUNIAO)[1]["id"]
    return eid, apoio.chamar(p, "POST", "/api/pos/%d/confirmar" % eid, {
        "campos": CAMPOS, "quais": ["resumo", "quer", "objecoes", "combinados", "tarefa", "email"], "encerrar": True})


class TestNaoChamarNoServidor(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def recusa(self, caminho, corpo=None, metodo="POST"):
        antes = len(self.p.atividades_de(NC))
        st, r = apoio.chamar(self.p, metodo, caminho, corpo)
        self.assertEqual((st, r.get("erro")), (400, RECUSA), caminho)
        self.assertEqual(len(self.p.atividades_de(NC)), antes, "gravou mesmo recusando: " + caminho)

    def test_proximo_passo_recusado_e_tirar_pode(self):
        self.recusa("/api/clientes/20/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-09"})
        self.recusa("/api/clientes/20/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Ele ligou.",
                                                   "proximo_passo": "Ligar", "proximo_data": "2026-12-09"})
        self.assertEqual(apoio.chamar(self.p, "POST", "/api/clientes/20/proximo", {"proximo_passo": "", "proximo_data": ""})[0], 200)

    def test_mandei_do_whatsapp_recusado(self):
        self.recusa("/api/clientes/20/whatsapp", {"texto": "Oi, te retorno amanhã."})

    def test_registrar_o_que_ja_aconteceu_pode(self):
        self.assertEqual(apoio.chamar(self.p, "POST", "/api/clientes/20/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Ele ligou."})[0], 200)

    def test_reuniao_registrada_sem_abrir_contato(self):
        eid, (st, r) = preparar(self.p)
        self.assertEqual(st, 200)
        self.assertIn("Sem rascunho de e-mail: pediu para não ser chamado", r["mensagem"])
        self.assertEqual(self.p.reg.um("contatos", NC)["proximo_passo"], "")
        self.assertFalse([c for c in self.p.reg.todos("conversas") if c["assunto"] == "Obrigada"])
        self.assertFalse([b for b in self.p.plano_hoje()["blocos"] if b["categoria"] == "cobranca" for i in b["itens"] if i["acao"]["contato_id"] == NC])
        k = [c for c in self.p.reg.todos("combinados", "contato_id=?", (NC,))]
        self.recusa("/api/combinados/%d/cobranca" % [c for c in k if c["quem"] == "Cliente"][0]["id"], metodo="GET")
        prox = [c for c in k if c["tipo"] == "reuniao"][0]["agenda_id"]
        self.assertEqual(self.p.reg.um("eventos", prox)["convite"], "")  # sem convite a enviar
        self.recusa("/api/agenda/%d/convite" % prox)
        self.recusa("/api/pos/%d/confirmar" % eid, {"campos": CAMPOS, "quais": ["email"]})

    def conversa(self, categoria="principal", dele=True):
        with self.p.reg.sem_diario():
            i = self.p.reg.inserir("conversas", {"gmail_thread_id": "", "assunto": "Nota fiscal", "categoria": categoria, "estado": "precisa",
                                                 "ultima_em": "2026-12-07T09:00", "outro_nome": "Rogério",
                                                 "outro_email": "Rogerio@feirafina.example", "rascunho": "Oi"})
            if dele:
                self.p.reg.inserir("mensagens", {"conversa_id": i, "externo_id": "x1", "de": "rogerio@feirafina.example", "nome": "Rogério",
                                                 "quando": "2026-12-07T09:00", "corpo": "Pode me mandar a nota?", "minha": 0})
        return "/api/caixa/%d" % i

    def test_responder_quem_escreveu_pode_uma_vez(self):
        cv = self.conversa()
        self.assertEqual(apoio.chamar(self.p, "POST", cv + "/enviar", {"corpo": "Segue a nota."})[0], 200)
        self.recusa(cv + "/enviar", {"corpo": "E olha as novidades."})  # insistir sem ele ter respondido é começar conversa

    def test_comecar_conversa_recusado_mesmo_ligada_a_outro(self):
        cv = self.conversa(dele=False)
        self.recusa(cv + "/enviar", {"corpo": "Olha as novidades."})
        apoio.chamar(self.p, "POST", cv + "/ligar", {"contato_id": 1})
        self.recusa(cv + "/enviar", {"corpo": "Olha as novidades."})

    def test_propaganda_automatica_nao_e_ele_escrevendo(self):
        self.recusa(self.conversa(categoria="promocoes") + "/enviar", {"corpo": "Oi"})

    def test_rascunho_repetido_nao_escapa_e_sem_cobranca_prometida(self):
        eid = apoio.chamar(self.p, "POST", "/api/agenda", REUNIAO)[1]["id"]
        st, r = apoio.chamar(self.p, "POST", "/api/pos/%d/confirmar" % eid, {"campos": CAMPOS, "quais": ["combinados", "email", "email"]})
        self.assertEqual(st, 200)
        self.assertNotIn("cobrança", r["mensagem"])
        self.assertFalse([c for c in self.p.reg.todos("conversas") if c["assunto"] == "Obrigada"])
        self.recusa("/api/pos/%d/confirmar" % eid, {"campos": CAMPOS, "quais": ["email", "email"]})

    def test_mensagem_pronta_recusada(self):
        self.recusa("/api/clientes/20/whatsapp", metodo="GET")

    def na_demonstracao(self, pedidos):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pedidos, f)
        try:
            return json.loads(subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                             capture_output=True, text=True, timeout=60, check=True).stdout)
        finally:
            os.unlink(f.name)

    def propostas(self, hoje):
        return [i["titulo"] for b in hoje["blocos"] if b["id"] == "b-propostas" for i in b["itens"]]

    # desde 18/12 (tarefa 18, etapa 3), quem respondeu depois da proposta não é cobrado; o Bistrô escreveu. O exemplo passou a
    # ser a proposta do Sabor do Campo, montada e enviada pelo painel, sem resposta há 7 dias
    PROPOSTA_PARADA = [["POST", "/api/clientes/12/proposta/rascunho", {"itens": [{"codigo": "SC-03", "quantidade": 100}], "frete": "0",
                                                                       "chegada": "2026-12-15", "pagamento": "Boleto", "validade": "2026-12-30"}],
                       ["POST", "/api/clientes/12/proposta/email", {}], ["POST", "/api/caixa/13/enviar", {"corpo": "Segue a proposta."}],
                       ["POST", "/api/relogio", {"dias": 7}]]

    def test_proposta_parada_so_de_quem_pode_ser_chamado(self):
        """Descoberta de 16/12, defeito 1: o Hoje mandava cobrar a proposta de quem pediu para não ser chamado."""
        for q in self.PROPOSTA_PARADA:
            self.assertEqual(apoio.chamar(self.p, *q)[0], 200)
        self.assertEqual(self.propostas(self.p.plano_hoje()), ["Sabor do Campo"])
        for campo, valor in (("nao_chamar", 1), ("etapa", "Encerrado")):
            antes = self.p.reg.um("contatos", 12)[campo]
            with self.p.reg.sem_diario():
                self.p.reg.atualizar("contatos", 12, {campo: valor})
            self.assertEqual(self.propostas(self.p.plano_hoje()), [], campo)
            with self.p.reg.sem_diario():
                self.p.reg.atualizar("contatos", 12, {campo: antes})

    def do_bistro(self, hoje):
        """Os itens do Bistrô do Vale, que tem e-mail esperando e retorno para 09/12."""
        return [(b["id"], i["motivo"], i["prioridade"]) for b in hoje["blocos"] for i in b["itens"] if i["acao"].get("contato_id") == 3]

    SO_O_EMAIL = [("b-emails", "Dúvida sobre a proposta", "hoje")]

    def test_email_de_quem_nao_pode_ser_chamado_vem_sem_o_retorno(self):
        """Revisor (16/12): com e-mail esperando e retorno vencido, o Hoje ainda mandava cobrar a proposta."""
        self.p.desloc_dias = 3
        self.assertEqual([x[0] for x in self.do_bistro(self.p.plano_hoje())], ["b-atrasados"])
        contados = self.p.contadores()["clientes"]
        for campo, valor in (("nao_chamar", 1), ("etapa", "Encerrado")):
            antes = self.p.reg.um("contatos", 3)[campo]
            with self.p.reg.sem_diario():
                self.p.reg.atualizar("contatos", 3, {campo: valor})
            self.assertEqual(self.do_bistro(self.p.plano_hoje()), self.SO_O_EMAIL, campo)
            self.assertEqual(self.p.contadores()["clientes"], contados - 1, campo)
            with self.p.reg.sem_diario():
                self.p.reg.atualizar("contatos", 3, {campo: antes})

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_proposta_parada_igual_na_demonstracao(self):
        pedidos = self.PROPOSTA_PARADA + [["GET", "/api/hoje"], ["BASE", "davi@sabordocampo.example", {"nao_chamar": True}], ["GET", "/api/hoje"]]
        js = self.na_demonstracao(pedidos)
        self.assertEqual([self.propostas(js[i]["dados"]) for i in (4, 6)], [["Sabor do Campo"], []])

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_email_sem_o_retorno_igual_na_demonstracao(self):
        js = self.na_demonstracao([["POST", "/api/relogio", {"dias": 3}], ["GET", "/api/hoje"],
                                   ["BASE", "caio@bistrodovale.example", {"nao_chamar": True}], ["GET", "/api/hoje"]])
        self.assertEqual([x[0] for x in self.do_bistro(js[1]["dados"])], ["b-atrasados"])
        self.assertEqual(self.do_bistro(js[3]["dados"]), self.SO_O_EMAIL)

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demonstracao_igual(self):
        eid, _ = preparar(self.p)
        ks = {c["quem"]: c for c in self.p.reg.todos("combinados", "contato_id=?", (NC,))}
        pedidos = [["POST", "/api/clientes/20/proximo", {"proximo_passo": "Ligar", "proximo_data": "2026-12-09"}],
                   ["POST", "/api/clientes/20/proximo", {"proximo_passo": "", "proximo_data": ""}],
                   ["POST", "/api/clientes/20/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "a", "proximo_passo": "Ligar"}],
                   ["POST", "/api/clientes/20/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "a"}],
                   ["POST", "/api/clientes/20/whatsapp", {"texto": "Oi"}], ["POST", "/api/clientes/20/whatsapp/abrir", {"texto": "Oi"}],
                   ["POST", "/api/clientes/20/email", {"assunto": "Oi", "corpo": "Oi"}],
                   ["GET", "/api/combinados/%d/cobranca" % ks["Cliente"]["id"]],
                   ["POST", "/api/agenda/%d/convite" % ks["Nós"]["agenda_id"], {}],
                   ["POST", "/api/pos/%d/confirmar" % eid, {"campos": CAMPOS, "quais": ["email"]}],
                   ["POST", "/api/pos/%d/confirmar" % eid, {"campos": CAMPOS, "quais": ["email", "email"]}],
                   ["GET", "/api/pos/%d" % eid], ["GET", "/api/clientes/20/whatsapp"],
                   ["POST", "/api/caixa/12/ligar", {"contato_id": 1}], ["POST", "/api/caixa/12/enviar", {"corpo": "Oi"}],
                   ["POST", "/api/caixa/1/ligar", {"contato_id": 20}], ["POST", "/api/caixa/1/enviar", {"corpo": "Segue."}],
                   ["POST", "/api/caixa/1/enviar", {"corpo": "E mais."}],
                   ["GET", "/api/hoje"], ["GET", "/api/clientes/20"]]
        comeco = [["POST", "/api/agenda", REUNIAO], ["POST", "/api/pos/%d/confirmar" % eid, {
            "campos": CAMPOS, "quais": ["resumo", "quer", "objecoes", "combinados", "tarefa", "email"], "encerrar": True}]]
        js = self.na_demonstracao(comeco + pedidos)
        self.assertIn("Sem rascunho de e-mail", js[1]["dados"]["mensagem"])
        self.assertEqual([r["status"] for r in js[-5:-2]], [200, 200, 400])
        for q, r in zip(pedidos, js[2:]):
            st, obj = apoio.chamar(self.p, *q)
            self.assertEqual(normal({"status": st, "dados": obj}), normal(r), q[1])


if __name__ == "__main__":
    unittest.main()
