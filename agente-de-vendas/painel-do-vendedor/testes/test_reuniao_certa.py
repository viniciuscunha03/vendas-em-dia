"""Tarefa 7, reunião certa: a revisão confere se a análise é da conversa colada (data, falantes e trechos).

Se não bater, "Confirmar tudo" fica desligado (na tela e no servidor); confirmar campo por campo continua possível.
A demonstração avisa quando a análise é de exemplo. Python e JavaScript devolvem o mesmo. Só dados fictícios."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal

# conversa de outra reunião, colada na reunião da Marta (07/12): sem hora, nada da análise de exemplo aparece nela
OUTRA = "Bia: Bom dia, Marta! Posso gravar?\nMarta Lins: Pode gravar.\nBia: Então mando o orçamento das caixas amanhã.\n"
# conversa com data no cabeçalho diferente da data da reunião
DATA_ERRADA = ("Reunião Empório Aurora, 05/12/2026\n[00:00:02] Bia: Bom dia, Marta! Posso gravar?\n"
               "[00:00:06] Marta Lins: Pode gravar.\n")
# falas com hora que cobrem os trechos da análise, mas quem fala é outro cliente
OUTRO_CLIENTE = "".join("[00:%02d:00] %s: Fala de teste número %d.\n" % (m, "Bia" if m % 2 else "Sérgio Alves", m) for m in range(0, 12))
# tarefa 16, item 3: a Marta fala e as horas cobrem os trechos, mas nenhuma fala tem as palavras dos itens (não é prova)
SEM_RELACAO = "".join("[00:%02d:00] %s: Fala de teste número %d.\n" % (m, "Bia" if m % 2 else "Marta Lins", m) for m in range(0, 12))

# conversa do cenário da Marta (08/12): data no cabeçalho, hora colada ao nome de quem fala
CENARIO = ("# Reunião de fim de ano: Marta (Empório Aurora) e Bia (Serra Clara)\n\n"
           "Cenário fictício. Terça, 08/12/2026, das 10h05 às 10h40, chamada de vídeo.\n\n## Transcrição\n\n"
           "Bia (10h05): Oi, Marta, obrigada por topar conversar numa terça.\n\n"
           "Marta (10h05): Pois é, ontem eu estava sem cabeça.\n\n"
           "Bia (10h06): Os sacos de pão saíram ontem.\n\nMarta (10h06): Tá, chegando amanhã eu esqueço.\n")
# data só no meio da conversa (sem cabeçalho): não é a data da conversa
DATA_NO_CORPO = "Bia: Bom dia, Marta!\nMarta Lins: Hoje, 09/12/2026, eu queria fechar o Natal.\n"
ENTREGA = "Marta Lins: A entrega fica para 15/12/2026, pode ser?"


def conversa_certa_com_entrega():
    """A conversa certa da Marta (07/12), sem cabeçalho, com uma data de entrega dita no meio."""
    from servidor import reunioes as r, transcricao as tr
    with open(os.path.join(apoio.EXEMPLOS, "aurora-2026-12-07.vtt"), encoding="utf-8") as f:
        falas = [dict(x, inicio=tr.fmt_tempo(x["inicio"])) for x in tr.converter_legenda(f.read())]
    linhas = r.texto_das_falas(falas).splitlines()
    return "\n".join(linhas[:10] + ["[%s] %s" % (falas[9]["inicio"], ENTREGA)] + linhas[10:]) + "\n"

def conversa_certa_sem_horas():
    """Usuária de teste (28/12): a conversa certa da Marta colada sem os horários ("Nome: fala")."""
    return "".join(l.split("] ", 1)[1] + "\n" for l in conversa_certa_com_entrega().splitlines() if ENTREGA not in l)


# revisor (28/12): sem horário, falas inventadas com as palavras dos itens, ou outra reunião da mesma cliente, não podem bater
DUAS_LINHAS = "Bia: Mando a tabela nova e a sugestão de pedido.\nMarta Lins: Pedido mínimo alto, hein.\n"
NOVEMBRO = ("Bia: Oi, Marta! Mando as fotos dos potes novos amanhã.\nMarta Lins: O estoque atual está ok, não preciso de lista.\n"
            "Bia: Então fechamos o pedido de dezembro na reunião da semana que vem.\nMarta Lins: O pedido mínimo está alto e o prazo de entrega do outro fornecedor é menor.\n"
            "Bia: Te mando a tabela nova com a sugestão de itens.\n")
# sem horário e sem as palavras dos itens: continua sem prova
SEM_RELACAO_SEM_HORAS = "".join("%s: Fala de teste número %d.\n" % ("Bia" if m % 2 else "Marta Lins", m) for m in range(0, 12))

TODOS = {"resumo": "Resumo.", "quer": "Tabela.", "objecoes": "Mínimo alto.", "combinados": [], "etapa": "Proposta enviada",
         "tarefa": {"titulo": "Ligar", "data": "2026-12-14"}, "email": {"assunto": "Tabela", "corpo": "Oi, Marta."}}


def colar(p, texto, eid=1):
    st, r = chamar(p, "POST", "/api/reunioes/%d/transcricao" % eid, {"origem": "colado", "texto": texto, "consentimento": True})
    assert st == 200, r
    st, r = chamar(p, "POST", "/api/reunioes/%d/analisar" % eid)
    assert st == 200, r
    return chamar(p, "GET", "/api/pos/%d" % eid)[1]


class TestConferencia(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()

    def test_conversa_certa_bate_e_mostra_trechos(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
        self.assertEqual(st, 200, r)
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        k = chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"]
        self.assertTrue(k["bate"], k)
        self.assertEqual(k["motivos"], [])
        self.assertEqual(k["data_reuniao"], "Seg, 7 dez")
        self.assertEqual(k["falantes"], ["Bia", "Marta Lins"])
        self.assertEqual(k["achados"], k["itens"])
        self.assertEqual(len(k["trechos"]), 3)
        self.assertTrue(all(t["trecho"] and t["fala"].startswith("f") for t in k["trechos"]))

    def test_analise_de_exemplo_e_avisada(self):
        k = colar(self.p, OUTRA)["conferencia"]
        self.assertTrue(k["exemplo"])

    def test_outra_conversa_nao_bate(self):
        k = colar(self.p, OUTRA)["conferencia"]
        self.assertFalse(k["bate"])
        # 28/12: OUTRA não tem horários; o motivo diz isso
        from servidor.reunioes import MOTIVO_SEM_HORA
        self.assertEqual(k["motivos"], [MOTIVO_SEM_HORA])
        self.assertTrue(k["sem_hora"])
        self.assertEqual(k["achados"], 0)
        self.assertEqual(k["trechos"], [])

    def test_data_diferente_nao_bate(self):
        k = colar(self.p, DATA_ERRADA)["conferencia"]
        self.assertFalse(k["bate"])
        self.assertEqual(k["data_conversa"], "05/12/2026")
        self.assertIn("A conversa colada é de 05/12/2026 e a reunião é de 07/12/2026.", k["motivos"])

    def test_cliente_que_nao_fala_nao_bate(self):
        k = colar(self.p, OUTRO_CLIENTE)["conferencia"]
        self.assertFalse(k["bate"])
        self.assertIn("Marta, cliente desta reunião, não fala na conversa colada.", k["motivos"])

    def test_fala_sem_as_palavras_do_item_nao_vira_prova(self):
        k = colar(self.p, SEM_RELACAO)["conferencia"]
        self.assertGreater(k["itens"], 0)
        self.assertEqual(k["achados"], 0, k["trechos"])
        self.assertEqual(k["trechos"], [])
        self.assertEqual(len(k["nao_achei"]), k["itens"])
        self.assertFalse(k["bate"])
        self.assertIn("Nenhum item da análise aparece na conversa colada.", k["motivos"])

    def test_sem_horas_nao_bate_e_diz_por_que(self):
        """Usuária de teste e revisor (28/12): sem horário a análise de exemplo não se confere. Não bate (a proteção fica),
        nem com a conversa certa, nem com falas inventadas que têm as palavras dos itens, e o motivo diz a verdade."""
        from servidor.reunioes import MOTIVO_SEM_HORA
        for texto in (conversa_certa_sem_horas(), SEM_RELACAO_SEM_HORAS, OUTRA, DUAS_LINHAS, NOVEMBRO):
            k = colar(apoio.painel(), texto)["conferencia"]
            self.assertFalse(k["bate"], texto)
            self.assertEqual(k["motivos"], [MOTIVO_SEM_HORA], texto)
            self.assertEqual(k["achados"], 0, k["trechos"])

    def test_com_horas_continua_nenhum_item(self):
        k = colar(self.p, SEM_RELACAO)["conferencia"]
        self.assertFalse(k["sem_hora"])
        self.assertIn("Nenhum item da análise aparece na conversa colada.", k["motivos"])

    def test_conversa_certa_nao_tem_item_sem_prova(self):
        chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        k = chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"]
        self.assertEqual(k["nao_achei"], [])

    def test_palavras_principais_do_item(self):
        from servidor.reunioes import fala_prova_item
        self.assertTrue(fala_prova_item("Marta Lins: Me manda a tabela de preços nova?", "Enviar tabela de preços"))
        self.assertFalse(fala_prova_item("Marta Lins: Bom dia, tudo bem com vocês?", "Enviar tabela de preços"))
        self.assertFalse(fala_prova_item("qualquer coisa", "de para com"))

    def test_confirmar_tudo_bloqueado_mas_campo_a_campo_pode(self):
        colar(self.p, OUTRA)
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": TODOS, "quais": list(TODOS), "encerrar": True})
        self.assertEqual(st, 400, r)
        self.assertIn("não bate", r["erro"])
        self.assertEqual(chamar(self.p, "GET", "/api/reunioes/1")[1]["estado"], "sugestao", "nada pode ter sido gravado")
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": {"resumo": "Conferido à mão."}, "quais": ["resumo"]})
        self.assertEqual(st, 200, r)

    def test_falam_mostra_so_nomes_sem_hora_e_sem_repetir(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": CENARIO, "consentimento": True})
        self.assertEqual(st, 200, r)
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        k = chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"]
        self.assertEqual(k["falantes"], ["Bia", "Marta"])

    def test_titulo_do_cabecalho_nao_e_gente(self):
        from servidor.reunioes import parece_titulo
        for t in ("Reunião de fim de ano", "Pauta da semana"):
            self.assertTrue(parece_titulo(t), t)
        for n in ("Bia", "Marta Lins", "Seu Dito", "Maria das Graças da Silva", "bia", "Ana e Rui"):
            self.assertFalse(parece_titulo(n), n)
        k = colar(self.p, "Reunião de fim de ano: Marta e Bia, 07/12/2026\nBia (10h05): Oi.\nMarta (10h05): Oi, Bia.\n")["conferencia"]
        self.assertEqual(k["falantes"], ["Bia", "Marta"])

    def test_data_do_cabecalho_do_cenario_nao_bate(self):
        k = colar(self.p, CENARIO)["conferencia"]
        self.assertEqual(k["data_conversa"], "08/12/2026")
        self.assertFalse(k["bate"])
        self.assertIn("A conversa colada é de 08/12/2026 e a reunião é de 07/12/2026.", k["motivos"])

    def test_data_no_corpo_nao_conta(self):
        k = colar(self.p, DATA_NO_CORPO)["conferencia"]
        self.assertEqual(k["data_conversa"], "")
        self.assertFalse(any("A conversa colada é de" in m for m in k["motivos"]), k["motivos"])

    def test_data_de_entrega_no_corpo_sem_cabecalho_bate(self):
        texto = conversa_certa_com_entrega()
        self.assertIn(ENTREGA, texto)
        k = colar(self.p, texto)["conferencia"]
        self.assertEqual(k["data_conversa"], "")
        self.assertFalse(any("A conversa colada é de" in m for m in k["motivos"]), k["motivos"])
        self.assertTrue(k["bate"], k["motivos"])

    def test_data_de_entrega_nao_vence_o_cabecalho(self):
        k = colar(self.p, "Reunião Empório Aurora, 07/12/2026\n" + conversa_certa_com_entrega())["conferencia"]
        self.assertEqual(k["data_conversa"], "07/12/2026")
        self.assertTrue(k["bate"], k["motivos"])

    def test_conversa_sem_data_fica_vazia(self):
        k = colar(self.p, OUTRA)["conferencia"]
        self.assertEqual(k["data_conversa"], "")
        self.assertFalse(any("A conversa colada é de" in m for m in k["motivos"]))

    def test_rascunho_de_email_desligado_quando_nao_bate(self):
        colar(self.p, OUTRA)
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": {"email": TODOS["email"]}, "quais": ["email"]})
        self.assertEqual(st, 400, r)
        self.assertTrue(r["erro"].startswith("Rascunho de e-mail desligado: "), r)
        self.assertNotIn("email", chamar(self.p, "GET", "/api/pos/1")[1]["sugestao"]["gravados"])

    def test_rascunho_de_email_liberado_quando_bate(self):
        chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True})
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        st, r = chamar(self.p, "POST", "/api/pos/1/confirmar", {"campos": {"email": TODOS["email"]}, "quais": ["email"]})
        self.assertEqual(st, 200, r)

    def test_sem_transcricao_nao_confere(self):
        self.assertIsNone(chamar(self.p, "GET", "/api/pos/1")[1]["conferencia"])


ROTEIRO = [
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": OUTRA, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/pos/1/confirmar", {"campos": TODOS, "quais": list(TODOS), "encerrar": True}],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": DATA_ERRADA, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": OUTRO_CLIENTE, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": SEM_RELACAO, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": CENARIO, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/pos/1/confirmar", {"campos": {"email": TODOS["email"]}, "quais": ["email"]}],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": "Reunião de fim de ano: Marta e Bia\nBia (10h05): Oi.\nMarta (10h05): Oi.\n",
                                             "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": DATA_NO_CORPO, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": conversa_certa_com_entrega(), "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": conversa_certa_sem_horas(), "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": SEM_RELACAO_SEM_HORAS, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": NOVEMBRO, "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    ["POST", "/api/reunioes/1/transcricao/apagar"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
]


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeConferencia(unittest.TestCase):
    def test_demo_confere_igual_ao_servidor(self):
        p = apoio.painel()
        py = []
        for passo in ROTEIRO:
            st, obj = chamar(p, passo[0], passo[1], passo[2] if len(passo) > 2 else None)
            py.append({"status": st, "dados": obj})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in ROTEIRO], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(len(js), len(py))
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s %s" % (i, ROTEIRO[i][0], ROTEIRO[i][1]))
        self.assertFalse(py[2]["dados"]["conferencia"]["bate"])
        self.assertEqual(py[3]["status"], 400)
        self.assertTrue(py[-1]["dados"]["conferencia"]["bate"])


if __name__ == "__main__":
    unittest.main()
