"""Tarefa 19, etapa 7 (auditor e revisor, 22/12): dois e-mails que só mudam na parte pessoal tinham a mesma cópia guardada (a
parte pessoal sai dela), e o segundo era barrado como "já enviado hoje". Agora o painel compara a marca do texto inteiro, que
fica só na memória do programa e nunca é gravada. O mesmo texto inteiro, duas vezes, segue barrado. Servidor e demonstração."""
import json
import unittest

from testes.test_ficha_combinado import js_passos, py_passos

A = "Oi, Fernanda! Melhoras da cirurgia. Segue a tabela das caixas."
B = "Oi, Fernanda! Melhoras da quimioterapia. Segue a tabela das caixas."


class TestEmailIgualPessoal(unittest.TestCase):
    def test_so_muda_a_parte_pessoal_sai(self):
        passos = [["POST", "/api/caixa/4/enviar", {"corpo": A}], ["POST", "/api/caixa/4/enviar", {"corpo": B}],
                  ["POST", "/api/caixa/4/enviar", {"corpo": B}], ["GET", "/api/caixa/4"]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertTrue(r[0].get("ok"), r[0])
                self.assertTrue(r[1].get("ok"), r[1])  # só a parte pessoal mudou: sai
                self.assertIn("já foi enviado hoje", r[2].get("erro", ""))  # o mesmo texto inteiro: barrado
                guardado = json.dumps(r[3], ensure_ascii=False)
                self.assertNotIn("cirurgia", guardado)
                self.assertNotIn("quimioterapia", guardado)

    def test_depois_de_reiniciar_o_mesmo_texto_segue_barrado(self):
        """Revisor (24/12): a marca ficava pelo id do envio, que recomeça ao reiniciar; um envio para outra conversa herdava a
        chave de um e-mail antigo, e o mesmo texto inteiro, repetido na conversa antiga, saía. Agora a chave é a linha da
        mensagem, a conversa e o minuto."""
        import itertools
        import secrets
        from testes import apoio
        p = apoio.painel()
        self.assertTrue(apoio.chamar(p, "POST", "/api/caixa/4/enviar", {"corpo": A})[1].get("ok"))
        p._marca_enviado, p._segredo_marca = {}, secrets.token_bytes(32)  # o programa reabriu: memória vazia
        p.con["email"]._seq = itertools.count(1)  # e o conector recomeça a contar os envios
        self.assertTrue(apoio.chamar(p, "POST", "/api/caixa/1/enviar", {"corpo": "Oi, Marta! Segue a tabela nova."})[1].get("ok"))
        st, r = apoio.chamar(p, "POST", "/api/caixa/4/enviar", {"corpo": A})
        self.assertEqual(st, 409, r)
        self.assertIn("já foi enviado hoje", r.get("erro", ""))

    def test_minuto_que_vira_nao_barra_o_email_certo(self):
        """Auditor (24/12): a chave da marca pedia a hora de novo; se o minuto virasse entre a mensagem e a marca, a marca não
        era achada e o e-mail que só muda na parte pessoal voltava a ser barrado. Agora a chave usa o minuto da mensagem."""
        from testes import apoio
        p = apoio.painel()
        virou = []  # o minuto vira logo depois de gravar a mensagem
        inserir, agora = p.reg.inserir, p.agora
        def inserir_e_virar(tabela, campos):
            r = inserir(tabela, campos)
            if tabela == "mensagens":
                virou.append(1)
            return r
        p.reg.inserir = inserir_e_virar
        p.agora = lambda: agora()[:11] + ("10:41" if virou else "10:40")
        self.assertTrue(apoio.chamar(p, "POST", "/api/caixa/4/enviar", {"corpo": A})[1].get("ok"))
        self.assertTrue(apoio.chamar(p, "POST", "/api/caixa/4/enviar", {"corpo": B})[1].get("ok"))  # só a parte pessoal mudou
        self.assertTrue(all(k[2] == p.reg.um("mensagens", k[0])["quando"] for k in p._marca_enviado))


if __name__ == "__main__":
    unittest.main()
