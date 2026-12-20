"""Sugestões simuladas: prontas e fictícias, vindas de dados/ficticios.json.

A análise de reunião chega alguns segundos depois do pedido (config "atraso_analise", em segundos). Só as reuniões
de exemplo (e a conversa de teste do Ateliê Margarida, pelo nome do arquivo) têm análise fictícia; as outras recebem uma sugestão vazia, para a vendedora preencher."""
import copy
import time

from . import FonteSugestoes, valida


def _chave(gid, arquivo):
    return ("evento", gid) if gid else (("arquivo", arquivo) if arquivo else None)


class Adaptador(FonteSugestoes):
    estado = "simulado"
    descricao = "Sugestões prontas e fictícias, para experimentar."

    def __init__(self, ficticios=None, config=None, **_):
        f = ficticios or {}
        self._s = [dict(s) for s in f.get("sugestoes", []) if valida(s)]
        # pela reunião da agenda (google_event_id) ou, na conversa registrada fora da agenda, pelo nome do arquivo
        self._analises = {_chave(s["alvo"].get("google_event_id"), s["alvo"].get("arquivo")): s
                          for s in f.get("analises", []) if valida(s)}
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
            base = (self._analises.get(_chave(pedido["reuniao"]["google_event_id"], None))
                    or self._analises.get(_chave(None, (pedido.get("transcricao") or {}).get("arquivo"))))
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
