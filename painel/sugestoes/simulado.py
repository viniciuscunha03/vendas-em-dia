"""Sugestões simuladas: prontas e fictícias, vindas de dados/ficticios.json.

A análise de reunião chega alguns segundos depois do pedido (config "atraso_analise", em segundos). Só as reuniões
de exemplo têm análise fictícia; as outras recebem uma sugestão vazia, para a vendedora preencher."""
import copy
import time

from . import FonteSugestoes, valida


class Adaptador(FonteSugestoes):
    estado = "simulado"
    descricao = "Sugestões prontas e fictícias, para experimentar."

    def __init__(self, ficticios=None, config=None, **_):
        f = ficticios or {}
        self._s = [dict(s) for s in f.get("sugestoes", []) if valida(s)]
        self._analises = {s["alvo"].get("google_event_id"): s for s in f.get("analises", []) if valida(s)}
        self.atraso = float((config or {}).get("atraso_analise", 3))
        self._pedidos = {}

    def listar(self):
        return [dict(s) for s in self._s]

    def pedir_analise(self, pedido, texto):
        self._pedidos[pedido["codigo"]] = (copy.deepcopy(pedido), time.monotonic())

    def cancelar_pedido(self, codigo):
        self._pedidos.pop(codigo, None)

    def respostas(self):
        saida = []
        for codigo, (pedido, t0) in self._pedidos.items():
            if time.monotonic() - t0 < self.atraso:
                continue
            base = self._analises.get(pedido["reuniao"]["google_event_id"])
            if base:
                s = copy.deepcopy(base)
            else:
                neg = pedido["reuniao"].get("negocio") or {}
                s = {"tipo": "pos_reuniao", "alvo": {"tipo": "evento", "google_event_id": pedido["reuniao"]["google_event_id"]},
                     "origem": "Assistente (simulado)", "fontes": ["Transcrição da reunião"],
                     "conteudo": {"resumo": "No simulado, só as reuniões de exemplo têm análise. Escreva aqui o resumo.",
                                  "quer": "", "objecoes": "", "combinados": [], "etapa": neg.get("etapa", ""),
                                  "tarefa": {"titulo": "", "data": ""}, "email": {"assunto": "", "corpo": ""}}}
            s["criado_em"] = pedido["pedido_em"]
            s["pedido"] = codigo
            saida.append(s)
        return saida
