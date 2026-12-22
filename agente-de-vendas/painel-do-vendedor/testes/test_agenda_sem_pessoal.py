"""Tarefa 19, etapa 5: título e local de evento da Agenda sem dado sensível. Servidor e demonstração iguais.

O evento que ela cria ou muda pelo painel vai para a Agenda Google (e, com cliente, para o convite dele): com dado sensível,
o painel recusa e pede para tirar a parte pessoal, como no próximo passo. O evento que vem da Agenda dela fica inteiro lá;
a cópia do painel perde a parte pessoal. Título que era só pessoal vira "Compromisso pessoal": o horário continua ocupado."""
import json
import os
import unittest

from testes import apoio
from testes.test_ficha_combinado import js_passos, py_passos

ERRO = "Tire a parte pessoal do %s: o painel não guarda dado sensível."
EVENTOS = [{"event_id": "ev-teste-pessoal-1", "titulo": "Consulta médica", "inicio": "2026-12-08T15:00", "fim": "2026-12-08T16:00",
            "local": "Hospital do Coração, fui ao hospital", "participantes": []},
           {"event_id": "ev-teste-pessoal-2", "titulo": "Visita à Casa Pimenta. Ela está internada, falar com o filho.",
            "inicio": "2026-12-09T10:00", "fim": "2026-12-09T11:00", "local": "Rua das Flores, 10", "participantes": ["joana@casapimenta.example"]}]


def ficticios_com_eventos():
    import tempfile
    with open(os.path.join(apoio.RAIZ, "dados", "ficticios.json"), encoding="utf-8") as f:
        d = json.load(f)
    agenda = d["google_agenda"]
    (agenda["eventos"] if isinstance(agenda, dict) else agenda).extend(EVENTOS)
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(d, f, ensure_ascii=False)
    f.close()
    return f.name


class TestAgendaSemPessoal(unittest.TestCase):
    def test_evento_com_dado_sensivel_e_recusado(self):
        base = {"data": "2026-12-10", "inicio": "10:00", "fim": "11:00"}
        passos = [["POST", "/api/agenda", dict(base, titulo="Levar a Joana depois da quimioterapia")],
                  ["POST", "/api/agenda", dict(base, titulo="Visita à Casa Pimenta", local="Saída do pronto-socorro")],
                  ["POST", "/api/agenda", dict(base, titulo="Visita à Casa Pimenta", local="Rua das Flores, 10")]]
        for nome, r in (("servidor", py_passos(passos)), ("demonstração", js_passos(passos))):
            with self.subTest(nome):
                self.assertEqual([x.get("erro") for x in r[:2]], [ERRO % "título", ERRO % "local"])
                self.assertIsNone(r[2].get("erro"))
                eid = r[2]["id"]
                r2 = (py_passos if nome == "servidor" else js_passos)(
                    [["POST", "/api/agenda", dict(base, titulo="Visita")], ["POST", "/api/agenda/%d" % eid, dict(base, titulo="Visita, ela fez cirurgia")]])
                self.assertEqual(r2[1].get("erro"), ERRO % "título")

    def test_evento_da_agenda_dela_perde_a_parte_pessoal(self):
        caminho = ficticios_com_eventos()
        try:
            p = apoio.painel(apoio.config(dados_ficticios=caminho))
            py = {e["google_event_id"]: (e["titulo"], e["local"]) for e in p.reg.todos("eventos")}
            os.environ["DADOS_FICTICIOS"] = caminho
            try:
                js_semana = js_passos([["GET", "/api/agenda?inicio=2026-12-07&dias=7"]])
            finally:
                del os.environ["DADOS_FICTICIOS"]
            py_semana = apoio.chamar(p, "GET", "/api/agenda", None, {"inicio": "2026-12-07", "dias": "7"})[1]
            convites = {}
            for nome, semana in (("servidor", py_semana), ("demonstração", js_semana[0])):
                eid = next(e["id"] for d in semana["dias"] for e in d["eventos"] if e["titulo"].startswith("Visita à Casa Pimenta"))
                if nome == "servidor":
                    convites[nome] = apoio.chamar(p, "POST", "/api/agenda/%d/convite" % eid)[1].get("erro")
                else:
                    os.environ["DADOS_FICTICIOS"] = caminho
                    try:
                        convites[nome] = js_passos([["POST", "/api/agenda/%d/convite" % eid]])[0].get("erro")
                    finally:
                        del os.environ["DADOS_FICTICIOS"]
        finally:
            os.unlink(caminho)
        aviso = "Este evento tem uma parte pessoal no título ou no local. Tire na sua Agenda antes de convidar o cliente."
        self.assertEqual(convites, {"servidor": aviso, "demonstração": aviso})
        self.assertEqual(py["ev-teste-pessoal-1"], ("Compromisso pessoal", ""))
        self.assertEqual(py["ev-teste-pessoal-2"], ("Visita à Casa Pimenta. [trecho pessoal descartado]", "Rua das Flores, 10"))
        for nome, semana in (("servidor", py_semana), ("demonstração", js_semana[0])):
            with self.subTest(nome):
                texto = json.dumps(semana, ensure_ascii=False)
                self.assertIn("Compromisso pessoal", texto)
                for termo in ("médica", "hospital", "internada"):
                    self.assertNotIn(termo, texto.lower())


if __name__ == "__main__":
    unittest.main()
