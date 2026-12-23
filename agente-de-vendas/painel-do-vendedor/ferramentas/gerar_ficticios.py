#!/usr/bin/env python3
"""Gera dados/ficticios.json: a empresa fictícia Serra Clara, a vendedora Bia e o que os sistemas
simulados (Bling, Gmail, Google Agenda) e o assistente simulado devolvem. Tudo é inventado.

Os dois backends (o servidor Python e o backend da demonstração) partem deste arquivo.
Determinístico: rodar de novo dá o mesmo arquivo.
"""
import json
import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import transcricoes_ficticias  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "..", "dados", "ficticios.json")
HOJE = date(2026, 12, 7)
R = random.Random(7)

# loja, pessoa, cargo, cidade, dias desde o último pedido (None = nunca comprou), pedidos em 12 meses, ticket médio
LOJAS = [
    ("Empório Aurora", "Marta Lins", "Compradora", "Cidade A", 12, 11, 1900),
    ("Bela Casa Presentes", "Renata Prado", "Sócia", "Cidade B", 40, 6, 1500),
    ("Bistrô do Vale", "Caio Rezende", "Gerente", "Cidade B", None, 0, 0),
    ("Casa Pimenta", "Joana Pimentel", "Dona", "Cidade B", 174, 5, 2060),
    ("Mercado Sol", "Sérgio Alves", "Comprador", "Cidade A", 20, 12, 1840),
    ("Quitanda do Ipê", "Lúcia Moraes", "Dona", "Cidade A", 17, 9, 640),
    ("Armazém Dona Rita", "Rita Campos", "Dona", "Cidade C", 94, 7, 1950),
    ("Padaria Trigal", "André Matos", "Sócio", "Cidade A", 91, 8, 917),
    ("Café da Estação", "Paula Neves", "Gerente", "Cidade B", 95, 9, 373),
    ("Empório Figueira", "Hélio Rocha", "Comprador", "Cidade D", 76, 5, 2346),
    ("Mercearia da Ponte", "Tânia Souza", "Dona", "Cidade A", 61, 5, 1488),
    ("Sabor do Campo", "Davi Lopes", "Sócio", "Cidade C", 137, 6, 278),
    ("Cantina da Nonna", "Giovana Bellini", "Dona", "Cidade D", 65, 5, 1351),
    ("Doceria Lume", "Clara Teles", "Dona", "Cidade A", 71, 5, 546),
    ("Venda do Zé", "José Barros", "Dono", "Cidade C", 121, 4, 1004),
    ("Loja Ninho", "Fernanda Reis", "Sócia", "Cidade A", None, 0, 0),
    ("Floricultura Jasmim", "Beatriz Kato", "Dona", "Cidade B", 4, 10, 820),  # 13/12: pedido atendido há 4 dias (pedir a nota, tarefa 11)
    ("Papelaria Traço", "Otávio Lima", "Comprador", "Cidade A", 26, 8, 1210),
    ("Casa do Chá Serena", "Yara Mendes", "Dona", "Cidade D", 33, 7, 690),
    ("Feira Fina", "Rogério Paiva", "Gerente", "Cidade C", 200, 3, 2400),
]
CONSUMIDORES = [
    ("Camila Duarte", "Cidade A", None, 0, 0),
    ("Rafael Tavares", "Cidade B", 18, 2, 210),
    ("Helena Prates", "Cidade A", 85, 3, 160),
    ("Marcos Vieira", "Cidade C", 5, 1, 380),
    ("Lívia Arantes", "Cidade B", 150, 2, 240),
]
ITENS = ["Caixa kraft média", "Sacola de papel com alça", "Caixa para presente", "Papel de seda", "Pote de vidro 250 ml",
         "Fita de cetim", "Etiqueta adesiva", "Caixa para doces", "Saco de papel para pão", "Embalagem para delivery"]


def dia(d):
    return d.isoformat()


def slug(s):
    t = s.lower()
    for a, b in (("á", "a"), ("ã", "a"), ("â", "a"), ("é", "e"), ("ê", "e"), ("í", "i"), ("ó", "o"), ("ô", "o"), ("ú", "u"), ("ç", "c")):
        t = t.replace(a, b)
    return "".join(c for c in t if c.isalnum())


PRECO = {"Caixa kraft média": 3.9, "Sacola de papel com alça": 2.4, "Caixa para presente": 4.8, "Papel de seda": 0.35,
         "Pote de vidro 250 ml": 4.2, "Fita de cetim": 6.5, "Etiqueta adesiva": 0.12, "Caixa para doces": 1.9,
         "Saco de papel para pão": 0.45, "Embalagem para delivery": 1.6}
# Marta (Empório Aurora), cenários de 08/12: mês comum 300 sacolas, 100 caixas para presente, 500 sacos para pão;
# no Natal passado foram 250 caixas. Giro das caixas: 1.200 em 12 meses, 100 por mês.
MARTA_MES = [("Sacola de papel com alça", 300), ("Caixa para presente", 100), ("Saco de papel para pão", 500)]
MARTA_NATAL = {"bling_id": "P0901", "numero": "901", "cliente_bling_id": "B0201", "data": "2025-12-15", "valor": 2680.0,
               "situacao": "Atendido"}
MARTA_CAIXAS = {"2026-02-11": 50, "2026-07-05": 50, "2026-07-29": 50}  # fevereiro fraco; julho em duas entregas


def item(nome, qtd):
    return {"codigo": "SC-%02d" % (ITENS.index(nome) + 1), "produto": nome, "quantidade": qtd, "unidade": "un", "valor_unitario": PRECO[nome]}


def dar_quantidades(pedidos):
    """Troca o nome dos itens por item com quantidade (formato do conector de pedidos). Random próprio, para não
    mudar o resto dos dados. Os pedidos da Marta seguem o cenário; os outros têm quantidade pelo valor do pedido."""
    r2 = random.Random(12)
    for p in pedidos:
        if p["cliente_bling_id"] == "B0201":
            p["itens"] = [item(n, MARTA_CAIXAS.get(p["data"], q) if n == "Caixa para presente" else q) for n, q in MARTA_MES]
        else:
            p["itens"] = [item(n, max(1, int(round(p["valor"] / len(p["itens"]) / PRECO[n] * r2.uniform(0.8, 1.0)))))
                          for n in p["itens"]]
    natal = dict(MARTA_NATAL, itens=[item("Sacola de papel com alça", 350), item("Caixa para presente", 250),
                                     item("Saco de papel para pão", 600)])
    pedidos.append(natal)


def gerar():
    empresas, contatos, negocios, atividades, assoc, pedidos = [], [], [], [], [], []
    tel = 100
    pid = 1000
    for i, (loja, pessoa, cargo, cidade, dias, n, ticket) in enumerate(LOJAS, start=1):
        tel += 1
        empresas.append({"id": i, "nome": loja, "cidade": cidade, "segmento": "Loja", "bling_id": "", "hubspot_id": ""})
        bling = "B%04d" % (200 + i) if n else ""
        contatos.append({"id": i, "nome": pessoa, "cargo": cargo, "email": "%s@%s.example" % (slug(pessoa.split()[0]), slug(loja)),
                         "telefone": "(00) 90000-0%d" % tel, "cidade": cidade, "roteiro": "lojistas", "etapa": "",
                         "proximo_passo": "", "proximo_data": "", "nao_chamar": 0, "bling_id": bling, "hubspot_id": ""})
        assoc.append(["contato", i, "empresa", i])
        if n:
            ultimo = HOJE - timedelta(days=dias)
            datas = [ultimo]
            # pedidos anteriores espalhados nos 12 meses
            passo = max(20, int(330 / n))
            d = ultimo
            for _ in range(n - 1):
                d = d - timedelta(days=passo + R.randint(-6, 6))
                if (HOJE - d).days > 360:
                    break
                datas.append(d)
            for d in sorted(datas):
                pid += 1
                valor = round(ticket * R.uniform(0.7, 1.3), 2)
                pedidos.append({"bling_id": "P%d" % pid, "numero": str(pid), "cliente_bling_id": bling, "data": dia(d),
                                "valor": valor, "situacao": "Atendido", "itens": R.sample(ITENS, 2)})
    base = len(LOJAS)
    for j, (pessoa, cidade, dias, n, ticket) in enumerate(CONSUMIDORES, start=1):
        cid = base + j
        tel += 1
        bling = "B%04d" % (300 + j) if n else ""
        contatos.append({"id": cid, "nome": pessoa, "cargo": "", "email": "%s.%s@correio.example" % (slug(pessoa.split()[0]), slug(pessoa.split()[1])),
                         "telefone": "(00) 90000-0%d" % tel, "cidade": cidade, "roteiro": "consumidor", "etapa": "",
                         "proximo_passo": "", "proximo_data": "", "nao_chamar": 0, "bling_id": bling, "hubspot_id": ""})
        if n:
            d = HOJE - timedelta(days=dias)
            for k in range(n):
                pid += 1
                pedidos.append({"bling_id": "P%d" % pid, "numero": str(pid), "cliente_bling_id": bling, "data": dia(d - timedelta(days=60 * k)),
                                "valor": round(ticket * R.uniform(0.8, 1.2), 2), "situacao": "Atendido", "itens": R.sample(ITENS, 1)})
    dar_quantidades(pedidos)
    pedidos.sort(key=lambda p: p["data"])

    # etapas do cliente (roteiro), coerentes com os pedidos
    for c in contatos:
        ult = max((p["data"] for p in pedidos if p["cliente_bling_id"] and p["cliente_bling_id"] == c["bling_id"]), default="")
        if not ult:
            c["etapa"] = "Novo contato"
        else:
            dias = (HOJE - date.fromisoformat(ult)).days
            if c["roteiro"] == "lojistas":
                c["etapa"] = "Ativo" if dias <= 60 else "Parado"
            else:
                c["etapa"] = "Comprou" if dias <= 60 else "Parado"
    por_nome = {c["nome"]: c for c in contatos}

    def ct(nome):
        return por_nome[nome]

    ct("Joana Pimentel").update(etapa="Em retomada", proximo_passo="Chamar no começo de dezembro", proximo_data="2026-12-01")
    ct("Lúcia Moraes").update(proximo_passo="Confirmar a data da entrega", proximo_data="2026-12-04")
    ct("Rita Campos").update(etapa="Em retomada", proximo_passo="Mandar a tabela nova", proximo_data="2026-12-07")
    ct("Sérgio Alves").update(proximo_passo="Confirmar reposição de dezembro", proximo_data="2026-12-15")
    ct("Marta Lins").update(proximo_passo="Reunião de dezembro", proximo_data="2026-12-07")
    ct("Renata Prado").update(etapa="Ativo", proximo_passo="Reunião sobre a linha de presentes", proximo_data="2026-12-08")
    ct("Caio Rezende").update(etapa="Proposta enviada", proximo_passo="Cobrar resposta da proposta", proximo_data="2026-12-09")
    ct("Fernanda Reis").update(etapa="Novo contato", proximo_passo="Responder pedido de informação", proximo_data="2026-12-07")
    ct("Rogério Paiva").update(etapa="Encerrado", nao_chamar=1, proximo_passo="", proximo_data="")
    ct("Camila Duarte").update(etapa="Oferta enviada", proximo_passo="Confirmar o kit de Natal", proximo_data="2026-12-10")

    # negócios (funil): 7 de lojistas, 1 de consumidor
    def neg(nid, titulo, valor, funil, etapa, desde, pessoa):
        c = ct(pessoa)
        negocios.append({"id": nid, "titulo": titulo, "valor": valor, "funil": funil, "etapa": etapa,
                         "etapa_desde": desde, "criado_em": desde, "hubspot_id": ""})
        assoc.append(["negocio", nid, "contato", c["id"]])
        if c["roteiro"] == "lojistas":
            assoc.append(["negocio", nid, "empresa", c["id"]])
    neg(1, "Pedido de dezembro", 4800.0, "lojistas", "Em conversa", "2026-11-26", "Marta Lins")
    neg(2, "Linha de presentes", 3200.0, "lojistas", "Em conversa", "2026-12-02", "Renata Prado")
    neg(3, "Embalagens para delivery", 3120.0, "lojistas", "Proposta enviada", "2026-11-24", "Caio Rezende")
    neg(4, "Retomada", 2000.0, "lojistas", "Em retomada", "2026-11-20", "Joana Pimentel")
    neg(5, "Retomada", 900.0, "lojistas", "Parado", "2026-11-30", "André Matos")
    neg(6, "Reposição mensal", 1840.0, "lojistas", "Ativo", "2026-11-17", "Sérgio Alves")
    neg(7, "Embalagens para presente", 1500.0, "lojistas", "Novo contato", "2026-12-04", "Fernanda Reis")
    neg(8, "Kit presente de Natal", 380.0, "consumidor", "Oferta enviada", "2026-12-03", "Camila Duarte")

    # atividades anteriores (linha do tempo)
    aid = 0

    def ativ(tipo, titulo, corpo, quando, pessoa, origem="painel", vence="", feito=1, negocio=None, resultado=""):
        nonlocal aid
        aid += 1
        c = ct(pessoa)
        atividades.append({"id": aid, "tipo": tipo, "titulo": titulo, "corpo": corpo, "quando": quando, "vence": vence,
                           "feito": feito, "origem": origem, "resultado": resultado, "hubspot_id": "", "gmail_thread_id": "",
                           "google_event_id": "", "whatsapp_id": ""})
        assoc.append(["atividade", aid, "contato", c["id"]])
        if c["roteiro"] == "lojistas":
            assoc.append(["atividade", aid, "empresa", c["id"]])
        if negocio:
            assoc.append(["atividade", aid, "negocio", negocio])

    ativ("whatsapp", "Mensagem de retomada", "Perguntei como estão as vendas de fim de ano.", "2026-11-20T10:05", "Joana Pimentel", negocio=4, resultado="respondeu")
    ativ("anotacao", "Resposta", "Pediu para chamar no começo de dezembro.", "2026-11-20T15:30", "Joana Pimentel", negocio=4)
    ativ("ligacao", "Ligação", "Combinamos a entrega da próxima semana. Ficou de confirmar a data.", "2026-11-27T11:10", "Lúcia Moraes", resultado="respondeu")
    ativ("reuniao", "Reunião de novembro", "Gostou da linha de geleias. Quer tabela nova em dezembro.", "2026-11-26T10:00", "Marta Lins", negocio=1)
    ativ("email", "Proposta enviada", "Proposta de embalagens para delivery, R$ 3.120,00.", "2026-11-24T16:20", "Caio Rezende", origem="gmail", negocio=3)
    ativ("whatsapp", "Mensagem de retomada", "Ofereci a tabela atual.", "2026-11-23T09:40", "Rita Campos", resultado="respondeu")
    ativ("anotacao", "Resposta", "Pediu para mandar a tabela nova no dia 7.", "2026-11-23T14:00", "Rita Campos")
    ativ("ligacao", "Ligação", "Pedido de reposição combinado.", "2026-11-17T09:30", "Sérgio Alves", negocio=6, resultado="respondeu")
    ativ("whatsapp", "Mensagem de retomada", "Sem resposta.", "2026-11-30T10:20", "André Matos", negocio=5, resultado="sem_resposta")
    ativ("email", "Pedido de informação", "Fernanda pediu informação sobre caixas para presente.", "2026-12-04T17:45", "Fernanda Reis", origem="gmail", negocio=7)
    ativ("anotacao", "Pediu para não ser chamado", "Fechou a loja de Cidade C. Pediu para não receber mais mensagens.", "2026-10-02T11:00", "Rogério Paiva")
    ativ("tarefa", "Conferir prazo de entrega com o dono", "", "2026-12-03T09:00", "Marta Lins", vence="2026-12-07", feito=0, negocio=1)
    ativ("tarefa", "Separar amostras de papel kraft", "", "2026-12-02T09:00", "Renata Prado", vence="2026-12-04", feito=0, negocio=2)
    ativ("whatsapp", "Oferta do kit", "Mandei fotos do kit presente de Natal.", "2026-12-03T18:10", "Camila Duarte", negocio=8)
    # tarefa 12: problema aberto da Marta (cenário lojista de 08/12, "silêncio e reclamação"); resolvido = feito
    ativ("anotacao", "Problema aberto", "Entrega atrasada em 27/11 e pedido incompleto em 02/12.", "2026-12-02T10:12", "Marta Lins",
         feito=0, negocio=1, resultado="problema")

    # 14/12 (tarefa 6, sobra do revisor): tarefas feitas em outubro e novembro, para a evolução do placar ter histórico
    # de retornos em dia. "quando" é a hora em que foi marcada feita; duas foram feitas depois do dia (atrasadas).
    for titulo, pessoa, vence, quando in [
            ("Enviar o catálogo de Natal", "Sérgio Alves", "2026-10-20", "2026-10-20T15:00"),
            ("Confirmar a entrega de outubro", "Lúcia Moraes", "2026-10-28", "2026-10-30T10:00"),
            ("Mandar a tabela de novembro", "Rita Campos", "2026-11-05", "2026-11-05T11:00"),
            ("Combinar a reposição", "Sérgio Alves", "2026-11-12", "2026-11-11T16:00"),
            ("Retornar sobre as amostras", "Renata Prado", "2026-11-18", "2026-11-20T09:30"),
            ("Preparar a proposta de embalagens", "Caio Rezende", "2026-11-24", "2026-11-24T12:00"),
            ("Confirmar o pagamento", "Joana Pimentel", "2026-11-27", "2026-11-27T14:00")]:
        ativ("tarefa", titulo, "", quando, pessoa, vence=vence, feito=1)

    # tarefa 12, etapa 13: combinado da Marta do cenário de 08/12 ("silêncio e reclamação"): em 27/11 a Bia disse
    # "vou verificar e te retorno", sem dia, e não cumpriu. Promessa sem data não some: entra como combinado aberto.
    combinados = [{"evento_id": None, "contato_id": ct("Marta Lins")["id"], "negocio_id": None, "quem": "Nós", "tipo": "tarefa",
                   "texto": "Verificar a entrega atrasada e dar retorno", "data": "", "atividade_id": None, "agenda_id": None,
                   "cumprido": 0, "cumprido_em": "", "cobrado_em": "", "criado_em": "2026-11-27T18:45"}]

    registro = {"empresas": empresas, "contatos": contatos, "negocios": negocios, "atividades": atividades,
                "associacoes": assoc, "combinados": combinados}

    # ---------------- Gmail simulado: 12 conversas
    eu = "bia@serraclara.example"

    def conversa(tid, assunto, categoria, msgs):
        return {"thread_id": tid, "assunto": assunto, "categoria": categoria,
                "mensagens": [{"id": "%s-%d" % (tid, k), "de": de, "nome": nome, "para": para, "quando": q, "corpo": corpo}
                              for k, (de, nome, para, q, corpo) in enumerate(msgs, start=1)]}

    def email_de(nome):
        return ct(nome)["email"]

    conversas = [
        conversa("g-bistro", "Dúvida sobre a proposta", "principal", [
            (eu, "Bia", email_de("Caio Rezende"), "2026-11-24T16:20", "Oi, Caio. Segue a proposta das embalagens para delivery, como conversamos. Qualquer dúvida, estou por aqui.\n\nBia, Serra Clara"),
            (email_de("Caio Rezende"), "Caio Rezende", eu, "2026-12-06T19:02", "Oi, Bia. Olhei a proposta. Dá para começar com metade da quantidade no primeiro pedido? Queremos testar com os clientes antes.\n\nCaio")]),
        conversa("g-rita", "Tabela nova?", "principal", [
            (email_de("Rita Campos"), "Rita Campos", eu, "2026-12-07T07:48", "Bom dia, Bia! Você ficou de me mandar a tabela nova hoje. Consegue mandar por aqui?\n\nRita")]),
        conversa("g-ipe", "Data da entrega", "principal", [
            (eu, "Bia", email_de("Lúcia Moraes"), "2026-11-27T11:30", "Oi, Lúcia. Combinado, confirmo a data da entrega até o dia 4."),
            (email_de("Lúcia Moraes"), "Lúcia Moraes", eu, "2026-12-05T09:15", "Oi, Bia. Ainda não recebi a confirmação da entrega. Vai ser nesta semana?")]),
        conversa("g-ninho", "Embalagens para presente", "principal", [
            (email_de("Fernanda Reis"), "Fernanda Reis", eu, "2026-12-04T17:45", "Olá! Vi o trabalho de vocês numa feira. Vocês fazem caixas para presente em quantidade pequena? Abrimos a loja há pouco.\n\nFernanda, Loja Ninho")]),
        conversa("g-camila", "Kit presente de Natal", "principal", [
            (eu, "Bia", email_de("Camila Duarte"), "2026-12-03T18:15", "Oi, Camila! Mandei as fotos do kit pelo WhatsApp também. Qualquer coisa, me chama."),
            (email_de("Camila Duarte"), "Camila Duarte", eu, "2026-12-06T21:30", "Oi, Bia! Gostei do kit. Estou de repouso depois de uma cirurgia, então respondo devagar. Dá para entregar até o dia 20?")]),  # tarefa 19: caso da linha "Uma parte pessoal ficou fora do painel" na Caixa
        conversa("g-flor", "Orçamento de sacolas", "principal", [
            ("compras@lojaflor.example", "Compras Loja Flor", eu, "2026-12-07T08:05", "Bom dia. Gostaria de um orçamento de 300 sacolas de papel com alça, tamanho médio. Obrigado.")]),
        conversa("g-aurora", "Reunião de segunda", "principal", [
            (eu, "Bia", email_de("Marta Lins"), "2026-12-04T15:00", "Oi, Marta! Confirmando nossa conversa de segunda, às 9h, por videochamada. Levo a tabela nova.")]),
        conversa("g-belacasa", "Linha de presentes", "principal", [
            (email_de("Renata Prado"), "Renata Prado", eu, "2026-12-01T10:00", "Bia, quero ver a linha de presentes para o fim do ano."),
            (eu, "Bia", email_de("Renata Prado"), "2026-12-02T09:20", "Oi, Renata! Separei as opções. Podemos conversar na terça, dia 8, às 10h?")]),
        conversa("g-sol", "Reposição de dezembro", "principal", [
            (eu, "Bia", email_de("Sérgio Alves"), "2026-12-03T14:10", "Oi, Sérgio. Segue a lista da reposição de dezembro para você conferir.")]),
        conversa("g-bling", "Resumo de vendas da semana", "atualizacoes", [
            ("avisos@erp.example", "Avisos do ERP", eu, "2026-12-07T06:00", "Resumo automático: 14 pedidos na semana passada.")]),
        conversa("g-fornecedor", "Novos papéis kraft", "promocoes", [
            ("vendas@papeis.example", "Papéis Bom Corte", eu, "2026-12-05T11:00", "Chegaram papéis kraft em novas gramaturas. Veja o catálogo.")]),
        conversa("g-feira", "Promoção de fim de ano", "promocoes", [
            (email_de("Rogério Paiva"), "Feira Fina", eu, "2026-12-02T08:00", "Ofertas de fim de ano para clientes cadastrados.")]),
    ]

    # ---------------- Google Agenda simulado: semana de 07 a 11/12
    eventos = [
        {"event_id": "e-aurora", "titulo": "Reunião Empório Aurora", "inicio": "2026-12-07T09:00", "fim": "2026-12-07T09:45",
         "local": "Videochamada", "participantes": [email_de("Marta Lins")], "descricao": "Pedido de dezembro"},
        {"event_id": "e-dono", "titulo": "Alinhamento com o dono", "inicio": "2026-12-07T16:00", "fim": "2026-12-07T16:30",
         "local": "Escritório", "participantes": [], "descricao": ""},
        {"event_id": "e-belacasa", "titulo": "Reunião Bela Casa", "inicio": "2026-12-08T10:00", "fim": "2026-12-08T10:45",
         "local": "Na loja", "participantes": [email_de("Renata Prado")], "descricao": "Linha de presentes"},
        {"event_id": "e-estoque", "titulo": "Conferir estoque de caixas", "inicio": "2026-12-09T08:30", "fim": "2026-12-09T09:00",
         "local": "Depósito", "participantes": [], "descricao": ""},
        {"event_id": "e-equipe", "titulo": "Reunião da equipe", "inicio": "2026-12-11T15:00", "fim": "2026-12-11T15:45",
         "local": "Escritório", "participantes": [], "descricao": ""},
        {"event_id": "e-sol", "titulo": "Reunião Mercado Sol", "inicio": "2026-12-04T14:00", "fim": "2026-12-04T14:40",
         "local": "Videochamada", "participantes": [email_de("Sérgio Alves")], "descricao": "Reposição de dezembro"},
    ]

    # ---------------- Assistente simulado: sugestões prontas
    def zap(pessoa, texto):
        return {"tipo": "rascunho_whatsapp", "alvo": {"tipo": "contato", "email": email_de(pessoa)},
                "origem": "Assistente (simulado)", "fontes": ["Modelos de mensagem", "Histórico do cliente"],
                "criado_em": "2026-12-07T08:40", "conteudo": {"texto": texto}}

    def resp(tid, texto, fontes):
        return {"tipo": "resposta_email", "alvo": {"tipo": "conversa", "gmail_thread_id": tid},
                "origem": "Assistente (simulado)", "fontes": fontes, "criado_em": "2026-12-07T08:40",
                "conteudo": {"corpo": texto}}

    sugestoes = [
        {"tipo": "prioridades", "alvo": {"tipo": "dia", "data": "2026-12-07"}, "origem": "Assistente (simulado)",
         "fontes": ["Retornos combinados", "Agenda", "Caixa de entrada"], "criado_em": "2026-12-07T08:40",
         "conteudo": {"itens": [
             {"titulo": "Registrar a reunião da Aurora", "porque": "A Marta fecha as compras na segunda e a tabela vence na quarta."},
             {"titulo": "Retorno da Casa Pimenta", "porque": "Combinado para 01/12, está 6 dias atrasado."},
             {"titulo": "Responder o Bistrô do Vale", "porque": "Proposta de R$ 3.120,00 com dúvida em aberto."}]}},
        resp("g-bistro", "Oi, Caio, tudo bem?\n\nDá sim para começar com metade da quantidade no primeiro pedido. Quer que eu ajuste a proposta e te mande hoje?\n\nBia, Serra Clara",
             ["Conversa do e-mail", "Proposta de 24/11"]),
        resp("g-rita", "Oi, Rita, bom dia!\n\nA tabela nova já está valendo, e mando os preços por aqui ainda hoje. Quer que eu separe os itens que mais combinam com o Armazém?\n\nBia, Serra Clara",
             ["Conversa do e-mail", "Combinado de 23/11"]),
        resp("g-ipe", "Oi, Lúcia!\n\nDesculpe a demora. Confirmo a data com a expedição ainda hoje e te aviso por aqui. Pode ser?\n\nBia, Serra Clara",
             ["Conversa do e-mail", "Ligação de 27/11"]),
        resp("g-ninho", "Oi, Fernanda, tudo bem?\n\nObrigada pela mensagem. Fazemos caixas para presente em quantidade pequena, sim. Quer que eu mande a tabela com as opções?\n\nBia, Serra Clara",
             ["Conversa do e-mail", "Modelo C1"]),
        resp("g-camila", "Oi, Camila!\n\nQue bom que gostou. Vou confirmar a entrega até o dia 20 e te respondo hoje. Prefere receber em casa ou retirar?\n\nBia, Serra Clara",
             ["Conversa do e-mail", "Modelo C1"]),
        resp("g-flor", "Bom dia!\n\nObrigada pelo contato. Para montar o orçamento das 300 sacolas, você prefere com ou sem impressão do logo?\n\nBia, Serra Clara",
             ["Conversa do e-mail"]),
        zap("Joana Pimentel", "Oi, Joana, tudo bem? Aqui é a Bia, da Serra Clara. Você pediu para eu chamar no começo de dezembro, então passei para saber como estão as coisas por aí. Quer que eu mande a lista do que temos para este mês?"),
        zap("Lúcia Moraes", "Oi, Lúcia! Bia, da Serra Clara. Fiquei de confirmar a data da entrega com você. Posso te passar agora?"),
        zap("Rita Campos", "Oi, Rita! Bia, da Serra Clara. Como combinamos, segue hoje a tabela nova. Prefere receber por aqui mesmo?"),
        zap("André Matos", "Oi, André, tudo bem? Aqui é a Bia, da Serra Clara. Faz um tempo que a gente não se fala e lembrei da Padaria Trigal. Posso te mandar a tabela atual?"),
        zap("Caio Rezende", "Oi, Caio! Bia aqui. Passando para saber se você conseguiu olhar a proposta das embalagens para delivery. Quer ajustar algum item?"),
    ]

    return {
        "versao": 1,
        "aviso": "Dados fictícios. Nenhuma pessoa, loja ou número é real.",
        "empresa": "Serra Clara", "vendedor": "Bia", "vendedor_email": eu,
        "relogio": "2026-12-07T10:40",
        "jornada": {"inicio": "08:00", "fim": "18:00", "almoco": {"inicio": "12:00", "fim": "13:00"}},
        # pedido mínimo da Serra Clara (tarefa 18): R$ 300,00, em centavos; condição fictícia
        "regras": {"dias_parado": 60, "dias_proposta_aberta": 7, "dias_sem_movimento": 10, "intervalo_contatos": 15, "pedido_minimo_centavos": 30000},
        "funis": {
            "lojistas": ["Novo contato", "Em conversa", "Proposta enviada", "Ativo", "Parado", "Em retomada", "Encerrado"],
            "consumidor": ["Novo contato", "Em atendimento", "Oferta enviada", "Comprou", "Parado", "Em reativação", "Encerrado"]},
        "registro": registro,
        # tabela de preços (tarefa 18): os mesmos preços dos pedidos, em centavos, com a data em que passou a valer
        "bling": {"pedidos": pedidos, "tabela_de_precos": {"em": "2026-12-01", "itens": [
            {"codigo": "SC-%02d" % (i + 1), "produto": n, "unidade": "un", "preco_centavos": int(round(PRECO[n] * 100))} for i, n in enumerate(ITENS)]}},
        "gmail": {"conversas": conversas},
        "google_agenda": {"eventos": eventos},
        "sugestoes": sugestoes,
        # análises que o assistente simulado devolve quando a vendedora toca em Analisar
        "analises": transcricoes_ficticias.sugestoes(),
        # transcrições fictícias que a demonstração põe na pasta de entrada (privado/reunioes-entrada no uso normal)
        "reunioes_entrada": [{"nome": n, "conteudo": f()} for n, f in sorted(transcricoes_ficticias.ARQUIVOS.items())],
    }


if __name__ == "__main__":
    dados = gerar()
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
    print("gravado", os.path.normpath(SAIDA), "clientes:", len(dados["registro"]["contatos"]),
          "pedidos:", len(dados["bling"]["pedidos"]), "conversas:", len(dados["gmail"]["conversas"]))
