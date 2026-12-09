import base64

SRT = base64.b64encode("1\n00:00:01,000 --> 00:00:04,000\nBia: Oi, tudo bem?\n\n2\n00:00:05,000 --> 00:00:09,000\nRenata: Tudo. Vamos ver a linha?\n".encode()).decode()
COLADO = "[00:00:02] Bia: Bom dia, Marta! Posso gravar?\n[00:00:06] Marta Lins: Pode gravar.\n[00:00:10] Bia: Mando a tabela até quarta.\n"

"""Roteiro de pedidos que percorre o dia inteiro da vendedora pela API. Usado no teste de paridade
(Python e JavaScript devolvem o mesmo) e no teste sem rede."""
ROTEIRO = [
    ["GET", "/api/inicio"], ["GET", "/api/hoje"], ["GET", "/api/contadores"],
    ["POST", "/api/hoje", {"inicial": True, "ref": 640}],
    ["POST", "/api/hoje", {"estados": {"t-13": "feito"}, "rotulo": "Feito"}],
    ["POST", "/api/hoje", {"estados": {"c-4": "sem_resposta"}, "rotulo": "Sem resposta"}],
    ["POST", "/api/hoje", {"pede": {"b-parados-1": 840}, "mov": {"b-parados-1": 5}, "rotulo": "Depois"}],
    ["GET", "/api/hoje"],
    ["GET", "/api/caixa"], ["GET", "/api/caixa/1"],
    ["POST", "/api/caixa/1/enviar", {"corpo": "Oi, Caio. Dá sim. Ajusto a proposta e te mando hoje."}],
    ["POST", "/api/caixa/6/ligar", {"contato_id": 17}],
    ["POST", "/api/caixa/6/tarefa", {"titulo": "Orçamento de sacolas", "vence": "2026-12-08"}],
    ["GET", "/api/caixa"],
    ["GET", "/api/clientes"], ["GET", "/api/clientes", None, {"q": "pimenta"}], ["GET", "/api/clientes/4"],
    ["POST", "/api/clientes/4/registrar", {"tipo": "ligacao", "texto": "Não atendeu", "resultado": "sem_resposta", "proximo_passo": "Ligar de novo", "proximo_data": "2026-12-09"}],
    ["POST", "/api/clientes/4/tarefa", {"titulo": "Mandar catálogo", "vence": "2026-12-10"}],
    ["GET", "/api/clientes/10/whatsapp"], ["GET", "/api/clientes/4/whatsapp"],
    ["POST", "/api/clientes/10/whatsapp/abrir", {"texto": "Oi, Hélio! Posso te mandar a tabela?"}],
    ["POST", "/api/clientes/10/whatsapp", {"texto": "Oi, Hélio! Posso te mandar a tabela?"}],
    ["POST", "/api/clientes/1/email", {"assunto": "Tabela", "corpo": "Segue a tabela."}],
    ["POST", "/api/clientes/1/proximo", {"proximo_passo": "Confirmar pedido", "proximo_data": "2026-12-14"}],
    ["POST", "/api/tarefas/12", {"feito": True}],
    ["GET", "/api/funil"], ["GET", "/api/funil", None, {"funil": "consumidor"}],
    ["POST", "/api/negocios/2/etapa", {"etapa": "Proposta enviada"}],
    ["POST", "/api/negocios/2/etapa", {"etapa": "Etapa que não existe"}],
    # reuniões: transcrição, leitura, análise e combinados
    ["GET", "/api/reunioes"], ["GET", "/api/reunioes/pasta"],
    ["POST", "/api/reunioes/6/transcricao", {"origem": "pasta", "nome": "mercado-sol-2026-12-04.txt"}],
    ["POST", "/api/reunioes/6/transcricao", {"origem": "pasta", "nome": "mercado-sol-2026-12-04.txt", "consentimento": True}],
    ["POST", "/api/reunioes/3/transcricao", {"origem": "arquivo", "nome": "bela.srt", "conteudo": SRT, "consentimento": True}],
    ["GET", "/api/reunioes/6"], ["GET", "/api/reunioes/6/transcricao"], ["GET", "/api/reunioes/pasta"],
    ["POST", "/api/reunioes/6/analisar"], ["GET", "/api/reunioes/6"], ["GET", "/api/pos/6"], ["GET", "/api/reunioes/6/transcricao"],
    ["POST", "/api/pos/6/confirmar", {"campos": {"resumo": "Aprovou a lista.", "quer": "Caixas para presente.", "objecoes": "Preço da sacola.",
        "combinados": [{"quem": "Nós", "tipo": "tarefa", "texto": "Mandar o orçamento das caixas", "data": "2026-12-08"},
                       {"quem": "Nós", "tipo": "bloco", "texto": "Separar amostras", "data": "2026-12-09", "agenda": {"data": "2026-12-08", "inicio": "14:00", "fim": "14:45"}},
                       {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a contagem de sacolas", "data": "2026-12-08"},
                       {"quem": "Nós", "tipo": "reuniao", "texto": "Visita no Mercado Sol", "data": "2026-12-15", "agenda": {"data": "2026-12-15", "inicio": "09:00", "fim": "09:30"}}],
        "etapa": "Ativo", "tarefa": {"titulo": "Confirmar reposição de dezembro", "data": "2026-12-15"}, "email": {"assunto": "Reposição", "corpo": "Oi, Sérgio."}},
        "quais": ["resumo", "quer", "objecoes", "combinados", "etapa", "tarefa", "email"], "encerrar": True}],
    ["GET", "/api/reunioes"], ["GET", "/api/reunioes/6"], ["GET", "/api/clientes/5"], ["GET", "/api/funil"],
    ["POST", "/api/combinados/2", {"cumprido": True}], ["GET", "/api/clientes/5"],  # o 1 é o da Marta, dos dados fictícios
    ["GET", "/api/combinados/4/cobranca"], ["GET", "/api/combinados/2/cobranca"],
    ["POST", "/api/agenda/8/convite"], ["POST", "/api/agenda/8/convite"], ["POST", "/api/desfazer"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": COLADO, "consentimento": True}],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": COLADO, "consentimento": True}],
    ["POST", "/api/reunioes/1/transcricao/apagar"], ["GET", "/api/reunioes/1"],
    ["POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": "aurora-2026-12-07.vtt", "consentimento": True}],
    ["POST", "/api/reunioes/1/analisar"], ["POST", "/api/desfazer"], ["GET", "/api/reunioes/1"],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/reunioes/1/transcricao"],
    ["POST", "/api/relogio", {"dias": 2}], ["GET", "/api/hoje"], ["POST", "/api/hoje", {"estados": {"k-3": "feito"}, "rotulo": "Cobrado"}],
    ["GET", "/api/hoje"], ["POST", "/api/relogio", {"dias": 0}],
    ["POST", "/api/reunioes/9/transcricao", {"origem": "colado", "texto": "x", "consentimento": True}],
    ["GET", "/api/pos/1"],
    ["POST", "/api/pos/1/confirmar", {"campos": {"etapa": "Proposta enviada"}, "quais": ["etapa"]}],
    ["GET", "/api/pos/1"],
    ["POST", "/api/pos/1/confirmar", {"campos": {"resumo": "Resumo.", "quer": "Tabela.", "objecoes": "Mínimo alto.",
        "combinados": [{"quem": "Nós", "texto": "Enviar tabela", "data": "2026-12-09"}, {"quem": "Cliente", "texto": "Confirmar pedido", "data": "2026-12-14"}],
        "tarefa": {"titulo": "Enviar tabela e sugestão", "data": "2026-12-09"}, "email": {"assunto": "Tabela nova", "corpo": "Oi, Marta."}},
        "quais": ["resumo", "quer", "objecoes", "combinados", "tarefa", "email"], "encerrar": True}],
    ["GET", "/api/agenda", None, {"inicio": "2026-12-07", "dias": "5"}],
    ["POST", "/api/agenda/3", {"data": "2026-12-08", "inicio": "11:00", "fim": "11:45", "contato_id": 2, "negocio_id": 2}],
    ["POST", "/api/agenda", {"titulo": "Visita Café da Estação", "data": "2026-12-10", "inicio": "15:00", "fim": "15:30", "local": "Na loja", "contato_id": 9}],
    ["POST", "/api/agenda", {"titulo": "Errado", "data": "2026-12-10", "inicio": "15:00", "fim": "14:00"}],
    ["GET", "/api/agenda", None, {"inicio": "2026-12-07", "dias": "5"}],
    ["POST", "/api/desfazer"], ["GET", "/api/agenda", None, {"inicio": "2026-12-07", "dias": "5"}],
    ["POST", "/api/desfazer"], ["POST", "/api/desfazer"],
    ["GET", "/api/hoje"], ["GET", "/api/contadores"], ["GET", "/api/numeros"], ["GET", "/api/conexoes"],
    ["GET", "/api/busca", None, {"q": "mar"}], ["GET", "/api/busca", None, {"q": "x"}],
    ["POST", "/api/clientes/1/registrar", {"tipo": "anotacao", "texto": "CPF 123.456.789-09"}],
    ["GET", "/api/clientes/999"], ["PUT", "/api/hoje"], ["GET", "/api/nada"],
    ["POST", "/api/preferencias", {"dicas": 2, "tema": "escuro"}], ["GET", "/api/inicio"],
    ["GET", "/api/clientes/1"], ["GET", "/api/caixa"],
]


def com_consulta(passo):
    """Junta a consulta ao caminho, como o navegador faz."""
    from urllib.parse import urlencode
    if len(passo) > 3 and passo[3]:
        return passo[1] + "?" + urlencode(passo[3])
    return passo[1]
