"""Interface das sugestões do assistente de IA.

O painel não chama nenhuma API de IA. As sugestões chegam prontas por um adaptador:
  simulado  sugestões fictícias de dados/ficticios.json; a análise de reunião chega alguns segundos depois do pedido;
  arquivo   lê os arquivos .json que o agente do Claude Code grava em sugestoes/entrada/ e grava os pedidos de
            análise de reunião em sugestoes/pedidos/ (formato em sugestoes/LEIA-ME.md).
Toda sugestão entra no painel com origem e hora, e nada é gravado no registro sem confirmação do vendedor.
"""
import importlib
import re

TIPOS = {"pos_reuniao", "resposta_email", "rascunho_whatsapp", "prioridades"}
CODIGO = re.compile(r"^R\d{1,9}-\d{8}T\d{4}(-\d{1,3})?$")


class FonteSugestoes:
    estado = "desligado"
    descricao = ""

    def listar(self):
        """Lista de sugestões: {tipo, alvo, origem, fontes, criado_em, conteudo}. Não inclui respostas de análise."""
        raise NotImplementedError

    def pedir_analise(self, pedido, texto):
        """Pede a análise de uma reunião. `pedido` segue o formato de sugestoes/LEIA-ME.md; `texto` é a transcrição,
        uma fala por linha, com o identificador da fala."""
        raise NotImplementedError

    def respostas(self):
        """Análises prontas: sugestões do tipo pos_reuniao com a chave "pedido" (o código do pedido)."""
        raise NotImplementedError

    def cancelar_pedido(self, codigo):
        """Tira o pedido, a cópia da conversa e a resposta (Desfazer, transcrição apagada ou análise já recebida)."""
        raise NotImplementedError

    def pedidos_guardados(self):
        """Códigos dos pedidos que ainda têm arquivo no computador."""
        return []


def valida(s):
    """Confere o formato mínimo. Sugestão fora do formato é ignorada, nunca gravada."""
    if not isinstance(s, dict) or s.get("tipo") not in TIPOS:
        return False
    if not isinstance(s.get("alvo"), dict) or not isinstance(s.get("conteudo"), dict):
        return False
    if not isinstance(s.get("origem", ""), str) or not isinstance(s.get("criado_em", ""), str):
        return False
    if not isinstance(s.get("fontes", []), list):
        return False
    if "pedido" in s and not (isinstance(s["pedido"], str) and CODIGO.match(s["pedido"])):
        return False
    return True


def carregar(config, raiz, ficticios=None):
    nome = config.get("sugestoes", "simulado")
    if nome not in ("simulado", "arquivo"):
        raise ValueError("Adaptador de sugestões desconhecido: %s" % nome)
    return importlib.import_module("sugestoes." + nome).Adaptador(raiz=raiz, ficticios=ficticios, config=config)
