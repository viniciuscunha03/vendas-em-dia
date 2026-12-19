"""Tarefa 18, etapa 7: a mensagem pronta do WhatsApp lê a história do cliente. Problema aberto vem primeiro (a Aurora recebia
"faz um tempo que a gente não se fala"); proposta enviada sem resposta vira a mensagem da proposta; sem nada disso, o modelo
de sempre. A sugestão do assistente, quando existe, segue na frente. Servidor e demonstração iguais."""
import shutil
import unittest

from servidor import promessas
from testes import apoio
from testes.apoio import chamar
from testes.test_ficha_combinado import js_passos
from testes.test_proposta_resultado import MANDAR


class TestMensagemPelaHistoria(unittest.TestCase):
    def test_problema_aberto_vem_primeiro(self):
        r = chamar(apoio.painel(), "GET", "/api/clientes/1/whatsapp")[1]
        self.assertEqual(r["texto"], "Oi, Marta! Bia, da Serra Clara. Quero falar com você sobre o que aconteceu: entrega atrasada em 27/11 "
                                     "e pedido incompleto em 02/12. Você pode falar agora?")
        self.assertEqual(r["fontes"], ["Problema aberto desde 02/12"])
        self.assertIsNone(promessas.achar(r["texto"], "2026-12-07"))  # não promete prazo

    def test_proposta_sem_resposta(self):
        p = apoio.painel()
        self.assertIn("Faz um tempo", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        for x in MANDAR:
            chamar(p, *x)
        chamar(p, "POST", "/api/relogio", {"dias": 7})
        r = chamar(p, "GET", "/api/clientes/12/whatsapp")[1]
        self.assertEqual((r["texto"], r["fontes"]), ("Oi, Davi! Bia, da Serra Clara. Conseguiu ver a proposta de R$ 4.860,00 que te mandei em 07/12? "
                                                     "Ela vale até 30/12. Se precisar, ajusto quantidade, prazo ou frete.", ["Proposta de 07/12"]))
        chamar(p, "POST", "/api/relogio", {"dias": 25})  # vencida: não diz que vale
        self.assertNotIn("vale até", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])
        chamar(p, "POST", "/api/clientes/12/registrar", {"tipo": "ligacao", "resultado": "respondeu", "texto": "Vai pensar"})
        self.assertIn("Faz um tempo", chamar(p, "GET", "/api/clientes/12/whatsapp")[1]["texto"])  # respondeu: não cobra a proposta

    @unittest.skipUnless(shutil.which("node"), "sem node")
    def test_igual_na_demonstracao(self):
        passos = [["GET", "/api/clientes/1/whatsapp"], ["GET", "/api/clientes/12/whatsapp"]] + MANDAR + [
            ["POST", "/api/relogio", {"dias": 7}], ["GET", "/api/clientes/12/whatsapp"], ["POST", "/api/relogio", {"dias": 25}],
            ["GET", "/api/clientes/12/whatsapp"], ["GET", "/api/clientes/3/whatsapp"], ["GET", "/api/clientes/21/whatsapp"]]
        p = apoio.painel()
        self.assertEqual([chamar(p, *x)[1] for x in passos], js_passos(passos))


if __name__ == "__main__":
    unittest.main()
