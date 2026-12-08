"""Interface de e-mail (hoje: Gmail). Enviar só com clique em Enviar."""
from ._base import descricao


class Email:
    sistema, le, grava, ia, passos = descricao("email")
    estado = "desligado"

    def listar_conversas(self, desde):
        """Conversas com mensagem a partir de `desde`. Cada uma:
        {thread_id, assunto, categoria ('principal', 'promocoes', 'atualizacoes'),
         mensagens: [{id, de, nome, para, quando, corpo}]}."""
        raise NotImplementedError

    def enviar(self, thread_id, para, assunto, corpo):
        """Envia (ou responde na conversa `thread_id`). Devolve {id, thread_id}."""
        raise NotImplementedError

    def desfazer_envio(self, mensagem_id):
        """Cancela um envio ainda na espera (o real segura o envio alguns segundos, como o Gmail)."""
        raise NotImplementedError

    def falhas_de_envio(self):
        """Envios que não saíram, para o aviso do painel: [{id, para}]. Quem envia na hora (o simulado) não tem."""
        return []
