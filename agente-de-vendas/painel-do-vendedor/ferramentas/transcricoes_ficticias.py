"""Conversas fictícias das duas reuniões de cliente da demonstração, com a análise simulada de cada uma.

Gera os arquivos de transcrição (um .vtt e um .txt, como os que as ferramentas de reunião exportam) e a sugestão
do assistente simulado, com o trecho de origem de cada item (início e fim da fala), para a ligação de mão dupla.
Tudo é inventado. Determinístico.
"""

BIA = "Bia"
MARTA = "Marta Lins"
SERGIO = "Sérgio Alves"

# (falante, texto, marca opcional). A marca liga a fala a um item da sugestão.
AURORA = [
    (BIA, "Oi, Marta, bom dia! Está me ouvindo bem?"),
    (MARTA, "Bom dia, Bia! Ouvindo sim. A imagem travou um pouco, mas o som está ótimo."),
    (BIA, "Que bom. Antes de começar, posso gravar a nossa conversa? Uso a gravação só para não perder nenhum combinado, e ela fica guardada aqui no meu computador."),
    (MARTA, "Pode gravar, sim. Sem problema nenhum.", "consentimento"),
    (BIA, "Obrigada. Então vamos lá. Eu queria começar ouvindo você: como foi novembro aí no Empório?"),
    (MARTA, "Foi um mês bom, melhor do que eu esperava. A linha de geleias saiu muito bem. Os potes pequenos acabaram na segunda semana e eu tive que segurar a vitrine com o que sobrou dos médios.", "resumo1"),
    (BIA, "Que notícia boa. Os potes de 250 ml, né? Foram os que mais giraram nas outras lojas também."),
    (MARTA, "Esses mesmos. As clientes compram para dar de presente, então a embalagem faz muita diferença. Quem leva um pote bonito volta para levar outro."),
    (BIA, "Faz sentido. E as caixas kraft que vocês usam para montar os kits, como estão de estoque?"),
    (MARTA, "Ainda tenho algumas, mas não muitas. Eu preciso olhar com calma, porque a menina do depósito fez uma contagem na sexta e eu ainda não vi a planilha."),
    (BIA, "Tranquilo. Isso me ajuda bastante a montar a sugestão de pedido, porque aí eu não te mando coisa que você já tem parada."),
    (MARTA, "Exatamente. Esse é o meu ponto principal hoje, Bia. Eu quero fechar dezembro sem sobrar estoque em janeiro. Janeiro aqui é muito parado.", "quer1"),
    (BIA, "Entendi. Então a ideia é um pedido mais enxuto, focado no que gira no fim do ano."),
    (MARTA, "Isso. Agora, tem uma coisa que me incomoda. O pedido mínimo de vocês está alto para mim. Em dezembro eu até consigo, mas fica apertado se eu tiver que completar com item que não sai.", "objecao1"),
    (BIA, "Hoje o mínimo é de mil e quinhentos reais por pedido, certo? Eu sei que para uma loja do tamanho do Empório isso pesa em alguns meses."),
    (MARTA, "Pesa. Em novembro eu completei com papel de seda que ainda está aqui. Não quero repetir isso."),
    (BIA, "Então deixa eu te propor uma coisa: eu monto a sugestão de itens de um jeito que feche o mínimo só com o que você realmente vende. Geleia, pote pequeno, caixa kraft e a fita de cetim, que também girou bem."),
    (MARTA, "Se fechar assim, para mim funciona. Mas eu preciso ver os números antes, com a tabela nova."),
    (BIA, "Claro. A tabela nova de dezembro sai esta semana. Para quando você precisa dela?"),
    (MARTA, "Até quarta, no máximo. Quarta à tarde eu sento com o meu sócio para olhar as compras do mês todo.", "quer2"),
    (BIA, "Combinado. Até quarta, dia 9, eu te mando a tabela nova com a sugestão de itens montada. Vou reservar um tempo na agenda para fazer isso com calma.", "comb_tabela"),
    (MARTA, "Perfeito. Se vier até quarta de manhã, melhor ainda."),
    (BIA, "Vou tentar mandar de manhã. E para eu acertar a sugestão, você consegue me mandar a lista do estoque atual? Aquela contagem que a menina fez na sexta."),
    (MARTA, "Consigo, sim. Eu te mando a lista até quarta também, assim você já cruza com a tabela.", "comb_estoque"),
    (BIA, "Ótimo. Se chegar antes, eu já começo por ela."),
    (MARTA, "Vou pedir para ela me mandar hoje. Mas deixa eu te falar de outra coisa que me deixou em dúvida."),
    (BIA, "Pode falar."),
    (MARTA, "Apareceu aqui um fornecedor novo, da região, oferecendo caixa kraft com entrega em três dias. Vocês estão entregando em cinco, às vezes seis.", "objecao2"),
    (BIA, "Entendo. O nosso prazo padrão é de cinco dias úteis para a Cidade A. Em dezembro a expedição costuma ficar mais cheia, então eu não quero te prometer menos sem confirmar."),
    (MARTA, "Eu prefiro que você confirme mesmo. Eu não quero ficar sem caixa no meio do Natal."),
    (BIA, "Faz todo sentido. Eu já tenho uma tarefa aberta para conferir o prazo com o dono, e vou te dar uma resposta junto com a tabela."),
    (MARTA, "Combinado. E sobre os potes de 250 ml, vocês têm a versão com tampa dourada?"),
    (BIA, "Temos, chegou na semana passada. É um pouco mais cara, mas fica muito bonita na vitrine."),
    (MARTA, "Me manda umas fotos? Eu quero mostrar para o meu sócio antes de decidir."),
    (BIA, "Mando, sim. Até amanhã, dia 8, te mando as fotos dos potes com tampa dourada pelo WhatsApp.", "comb_fotos"),
    (MARTA, "Pode ser pelo WhatsApp, é mais fácil para mim."),
    (BIA, "Combinado. Deixa eu anotar aqui. Mais alguma coisa que você quer ver na tabela?"),
    (MARTA, "Quero ver o preço da sacola de papel com alça também. Eu uso pouco, mas no Natal aumenta."),
    (BIA, "Vou incluir. E a quantidade, você tem uma ideia?"),
    (MARTA, "Umas duzentas, talvez trezentas. Depende do preço."),
    (BIA, "Tá bom. Eu coloco as duas faixas de quantidade na tabela, aí você compara."),
    (MARTA, "Ótimo. Isso ajuda."),
    (BIA, "Aproveitando, Marta: no ano passado vocês montaram aquele kit de Natal com geleia, pote e fita. Vão repetir?"),
    (MARTA, "Vamos, sim. Foi o que mais vendeu na última semana antes do Natal. Este ano eu quero fazer dois tamanhos, um menor para quem quer só uma lembrança."),
    (BIA, "Boa ideia. Para o kit menor, a caixa para doces pequena fica bem, e é mais barata que a kraft média."),
    (MARTA, "Eu não conhecia essa caixa. Ela fecha bem? Às vezes o cliente leva de moto e a caixa abre no caminho."),
    (BIA, "Fecha bem, tem uma aba de encaixe. Eu coloco uma foto dela junto com as fotos dos potes, aí você vê o tamanho."),
    (MARTA, "Coloca, sim. Se for boa, eu já incluo no pedido."),
    (BIA, "E a vitrine, vocês vão mudar em dezembro?"),
    (MARTA, "A minha sócia quer fazer uma vitrine toda em kraft e verde, bem natural. Por isso eu estou de olho nas caixas e na fita."),
    (BIA, "Vai ficar linda. A fita de cetim verde musgo combina muito com o kraft. Eu deixo ela em destaque na tabela."),
    (BIA, "Marta, e o fechamento das compras de dezembro, quando você bate o martelo?"),
    (MARTA, "Na segunda que vem, dia 14. Depois disso eu não consigo mais receber a tempo para o Natal.", "resumo4"),
    (BIA, "Então que tal a gente marcar uma conversa rápida na segunda, dia 14, às dez da manhã, para fechar o pedido juntas?", "comb_reuniao"),
    (MARTA, "Pode ser às dez. Por videochamada, igual hoje."),
    (BIA, "Perfeito. Eu te mando o convite. Até lá você já viu a tabela e a sugestão com o seu sócio."),
    (MARTA, "Isso. Aí na segunda a gente só ajusta as quantidades."),
    (BIA, "Combinado. Deixa eu repetir para ver se peguei tudo: eu te mando a tabela nova com a sugestão até quarta, as fotos dos potes até amanhã e confirmo o prazo de entrega. Você me manda a lista do estoque até quarta. E na segunda, dia 14, às dez, a gente fecha."),
    (MARTA, "É isso mesmo. Ah, e se der, manda a tabela por e-mail, porque o meu sócio só olha e-mail."),
    (BIA, "Mando por e-mail, então, com você em cópia no WhatsApp para não se perder."),
    (MARTA, "Melhor assim."),
    (BIA, "Mais alguma dúvida, Marta?"),
    (MARTA, "Por enquanto não. Foi bem produtivo, obrigada."),
    (BIA, "Eu que agradeço. Bom dia de vendas aí!"),
    (MARTA, "Para você também, Bia. Até segunda."),
]

SOL = [
    (BIA, "Boa tarde, Sérgio! Tudo certo por aí?"),
    (SERGIO, "Boa tarde, Bia. Tudo, correria de fim de ano, mas tudo certo."),
    (BIA, "Imagino. Sérgio, posso gravar a conversa? É só para eu não esquecer nenhum combinado."),
    (SERGIO, "Pode, pode gravar.", "consentimento"),
    (BIA, "Obrigada. Você chegou a ver a lista da reposição de dezembro que eu te mandei ontem?"),
    (SERGIO, "Vi sim. Abri aqui agora, deixa eu compartilhar a tela para a gente olhar junto."),
    (BIA, "Pode compartilhar. Estou vendo a planilha."),
    (SERGIO, "Então, a primeira linha é o saco de papel para pão. Quinhentos, igual a novembro. Esse está certo, a padaria do mercado usa sempre a mesma quantidade."),
    (BIA, "Certo. E o papel de seda, você manteve as duas cores?"),
    (SERGIO, "Mantive o branco e tirei o colorido. O colorido quase não saiu em novembro, ficou um pacote inteiro parado."),
    (BIA, "Faz sentido. Eu tiro da lista, então. A etiqueta adesiva continua com o logo novo?"),
    (SERGIO, "Continua. Aliás, ficou muito boa a etiqueta nova, o pessoal do caixa elogiou."),
    (BIA, "Que bom ouvir isso, vou contar para a equipe da gráfica. E a fita de cetim?"),
    (SERGIO, "A fita eu quero o dobro. Em dezembro a gente embrulha muita coisa no balcão."),
    (BIA, "Anotado, o dobro da fita. Mais alguma linha da planilha?"),
    (SERGIO, "Da planilha é isso. Está quase tudo certo. Só quero mexer em duas coisas que não estão na lista."),
    (BIA, "Pode falar."),
    (SERGIO, "Primeiro, eu quero incluir caixas para presente. Umas duzentas. O pessoal tem pedido muito para embrulhar a cesta de Natal.", "quer1"),
    (BIA, "Ótimo. Temos a caixa para presente em dois tamanhos. Você prefere a média ou a grande?"),
    (SERGIO, "Acho que a média. Mas eu queria ver o preço das duas antes."),
    (BIA, "Combinado. Eu te mando o orçamento das duzentas caixas, nos dois tamanhos, até terça, dia 8.", "comb_orcamento"),
    (SERGIO, "Até terça está ótimo."),
    (BIA, "E a segunda coisa?"),
    (SERGIO, "A segunda é a sacola. Eu vi que a sacola de papel com alça subiu uns oito por cento desde outubro. Isso pesou aqui.", "objecao1"),
    (BIA, "Subiu, sim. O papel ficou mais caro para todo mundo neste semestre. Eu consigo segurar o preço antigo para a quantidade que já estava na lista."),
    (SERGIO, "Se você segurar para a lista, eu fico tranquilo. O que eu não quero é surpresa na nota."),
    (BIA, "Sem surpresa. Eu deixo isso escrito no orçamento."),
    (SERGIO, "Perfeito. Agora, me fala da entrega. Dá para dividir em duas?"),
    (BIA, "Como você pensou?"),
    (SERGIO, "Uma parte no dia 10 e o resto no dia 17. O meu depósito é pequeno e em dezembro fica lotado.", "quer2"),
    (BIA, "Acho que dá. Eu preciso confirmar com a expedição, porque em dezembro eles fecham a rota da semana com antecedência."),
    (SERGIO, "Confirma, por favor. Se não der, eu dou um jeito, mas prefiro dividido."),
    (BIA, "Até quarta, dia 9, eu confirmo com a expedição a entrega em duas vezes e te aviso.", "comb_entrega"),
    (SERGIO, "Combinado."),
    (BIA, "Para eu dividir certinho, eu preciso saber quantas sacolas você ainda tem no depósito. Você consegue me mandar essa contagem?"),
    (SERGIO, "Consigo. O rapaz do depósito conta na segunda de manhã. Eu te mando a contagem até terça.", "comb_contagem"),
    (BIA, "Ótimo, assim eu já monto as duas entregas com a quantidade certa."),
    (SERGIO, "Bia, e aquela embalagem para delivery que vocês lançaram? Vale para mercado?"),
    (BIA, "Vale para o setor de comida pronta. Se você quiser, eu levo uma amostra na próxima visita."),
    (SERGIO, "Pode trazer, mas sem pressa. Isso é coisa para janeiro. Agora em dezembro eu não consigo nem pensar em produto novo."),
    (BIA, "Entendo perfeitamente. Dezembro é o mês de vender o que já está na prateleira."),
    (SERGIO, "Exato. E o setor de comida pronta muda de responsável em janeiro, então é melhor falar com a pessoa nova."),
    (BIA, "Então em janeiro eu te pergunto quem é a pessoa e marco uma visita com ela."),
    (BIA, "Combinado, eu deixo anotado para janeiro."),
    (SERGIO, "E o pagamento, continua igual? Trinta dias no boleto?"),
    (BIA, "Continua igual, trinta dias. Se dividir a entrega, eu divido o boleto também, cada um com trinta dias da entrega."),
    (SERGIO, "Assim é melhor ainda. O financeiro aqui agradece, porque dezembro é pesado de contas."),
    (BIA, "Imagino. E as vendas da semana passada, como foram? Vi que vocês fizeram aquela ação de cestas no fim de semana."),
    (SERGIO, "Foi bem, vendemos umas oitenta cestas. Por isso eu quero as caixas para presente, a cesta montada na caixa vende mais do que na sacola."),
    (BIA, "Faz sentido, fica com cara de presente pronto. Se quiser, eu mando também uma sugestão de etiqueta para a cesta."),
    (SERGIO, "Pode mandar, mas sem compromisso. Primeiro eu quero ver o preço das caixas."),
    (BIA, "Deixa eu repetir: eu te mando o orçamento das caixas até terça e confirmo a entrega em duas vezes até quarta. Você me manda a contagem das sacolas até terça. O preço da sacola fica o antigo para a lista."),
    (SERGIO, "Isso. Fechado."),
    (BIA, "Obrigada, Sérgio. Bom fim de semana!"),
    (SERGIO, "Para você também, Bia. Abraço."),
]


def _tempos(falas, inicio=4, ritmo=2.0, pausa=1.6):
    t = float(inicio)
    saida = []
    for f in falas:
        palavras = len(f[1].split())
        dur = max(3.0, palavras / ritmo)
        saida.append((int(t), int(t + dur)))
        t += dur + pausa
    return saida


def _hms(s):
    return "%02d:%02d:%02d" % (s // 3600, (s % 3600) // 60, s % 60)


RITMO_AURORA = {"ritmo": 1.7, "pausa": 2.6}
RITMO_SOL = {"ritmo": 1.4, "pausa": 3.2}


def vtt(falas):
    linhas = ["WEBVTT", ""]
    for (fal, texto, *_), (a, b) in zip(falas, _tempos(falas, **RITMO_AURORA)):
        linhas += ["%s.000 --> %s.000" % (_hms(a), _hms(b)), "<v %s>%s</v>" % (fal, texto), ""]
    return "\n".join(linhas)


def txt(falas):
    linhas = ["Transcrição: Reunião Mercado Sol, 04/12/2026", ""]
    for (fal, texto, *_), (a, _b) in zip(falas, _tempos(falas, **RITMO_SOL)):
        linhas.append("[%s] %s: %s" % (_hms(a), fal, texto))
    return "\n".join(linhas) + "\n"


def trecho(falas, marca, **k):
    """Início e fim da fala marcada, no formato do trecho de origem."""
    for (f, (a, b)) in zip(falas, _tempos(falas, **k)):
        if len(f) > 2 and f[2] == marca:
            return {"inicio": _hms(a), "fim": _hms(b)}
    raise KeyError(marca)


def sugestoes():
    ta = lambda m: trecho(AURORA, m, **RITMO_AURORA)  # noqa: E731
    ts = lambda m: trecho(SOL, m, **RITMO_SOL)  # noqa: E731
    aurora = {
        "tipo": "pos_reuniao", "alvo": {"tipo": "evento", "google_event_id": "e-aurora"},
        "origem": "Assistente (simulado)", "fontes": ["Transcrição da reunião (Marta concordou em gravar)"],
        "criado_em": "2026-12-07T09:52",
        "conteudo": {
            "resumo": "A linha de geleias saiu bem em novembro.\nA Marta quer fechar dezembro sem sobrar estoque em janeiro.\nAchou o pedido mínimo alto.\nPrecisa da tabela nova até quarta e fecha as compras na segunda, dia 14.\nCitou um fornecedor que entrega em três dias.",
            "quer": "Fechar dezembro sem sobrar estoque em janeiro.\nTabela nova até quarta.",
            "quer_itens": [{"texto": "Fechar dezembro sem sobrar estoque em janeiro", "trecho": ta("quer1")},
                           {"texto": "Tabela nova até quarta", "trecho": ta("quer2")}],
            "objecoes": "Pedido mínimo alto.\nPrazo de entrega comparado com outro fornecedor.",
            "objecoes_itens": [{"texto": "Pedido mínimo alto", "trecho": ta("objecao1")},
                               {"texto": "Prazo de entrega comparado com outro fornecedor", "trecho": ta("objecao2")}],
            "combinados": [
                {"quem": "Nós", "tipo": "bloco", "texto": "Montar a tabela nova com a sugestão de itens", "data": "2026-12-09", "duracao": 45, "trecho": ta("comb_tabela")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar fotos dos potes com tampa dourada", "data": "2026-12-08", "trecho": ta("comb_fotos")},
                {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a lista do estoque atual", "data": "2026-12-09", "trecho": ta("comb_estoque")},
                {"quem": "Nós", "tipo": "reuniao", "texto": "Reunião para fechar o pedido de dezembro", "data": "2026-12-14", "hora": "10:00", "duracao": 30, "trecho": ta("comb_reuniao")}],
            "etapa": "Em conversa",
            "tarefa": {"titulo": "Enviar tabela e sugestão de pedido", "data": "2026-12-09", "trecho": ta("comb_tabela")},
            "email": {"assunto": "Tabela nova e sugestão de pedido",
                      "corpo": "Oi, Marta, tudo bem?\n\nObrigada pela conversa de hoje. Como combinamos, te mando a tabela nova até quarta, com uma sugestão de itens que fecha o pedido mínimo, e as fotos dos potes com tampa dourada até amanhã.\n\nNa segunda, dia 14, às 10h, a gente fecha o pedido.\n\nBia, Serra Clara"}}}
    sol = {
        "tipo": "pos_reuniao", "alvo": {"tipo": "evento", "google_event_id": "e-sol"},
        "origem": "Assistente (simulado)", "fontes": ["Transcrição da reunião (Sérgio concordou em gravar)"],
        "criado_em": "2026-12-04T14:50",
        "conteudo": {
            "resumo": "O Sérgio aprovou a lista da reposição de dezembro.\nQuer incluir 200 caixas para presente.\nReclamou do aumento da sacola com alça.\nPediu a entrega em duas vezes, dias 10 e 17.",
            "quer": "Incluir 200 caixas para presente.\nEntrega dividida nos dias 10 e 17.",
            "quer_itens": [{"texto": "Incluir 200 caixas para presente", "trecho": ts("quer1")},
                           {"texto": "Entrega dividida nos dias 10 e 17", "trecho": ts("quer2")}],
            "objecoes": "Aumento de oito por cento na sacola com alça.",
            "objecoes_itens": [{"texto": "Aumento de oito por cento na sacola com alça", "trecho": ts("objecao1")}],
            "combinados": [
                {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar o orçamento de 200 caixas para presente", "data": "2026-12-08", "trecho": ts("comb_orcamento")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Confirmar com a expedição a entrega em duas vezes", "data": "2026-12-09", "trecho": ts("comb_entrega")},
                {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a contagem de sacolas do depósito", "data": "2026-12-08", "trecho": ts("comb_contagem")}],
            "etapa": "Ativo",
            "tarefa": {"titulo": "Confirmar reposição de dezembro", "data": "2026-12-15"},
            "email": {"assunto": "Reposição de dezembro",
                      "corpo": "Oi, Sérgio, tudo bem?\n\nObrigada pela conversa. Até terça te mando o orçamento das caixas para presente, e até quarta confirmo a entrega em duas vezes. O preço da sacola fica o antigo para a lista.\n\nBia, Serra Clara"}}}
    return [aurora, sol, atelie(), cantina(), boa_mesa()]


def atelie():
    """Análise de exemplo da conversa de teste do Ateliê Margarida (tarefa 16), tirada só do que está escrito em
    testes/conversas-de-exemplo/atelie-margarida-2026-12-03.txt e conferida com cenarios/gabaritos/2026-12-03-atelie-margarida.md.
    A reunião é registrada fora da agenda (sem evento do Google): o assistente simulado acha a análise pelo nome do arquivo.
    Trechos pelo identificador da fala (f1 é o título da conversa). O lado pessoal vem marcado "a confirmar"."""
    f = lambda *ids: {"fala": ids[0]} if len(ids) == 1 else {"falas": list(ids)}  # noqa: E731
    return {
        "tipo": "pos_reuniao", "alvo": {"tipo": "evento", "arquivo": "atelie-margarida-2026-12-03.txt"},
        "origem": "Assistente (simulado)", "fontes": ["Transcrição da reunião (Simone concordou em gravar)"],
        "criado_em": "2026-12-03T10:00",
        "conteudo": {
            "resumo": "Primeira visita ao Ateliê Margarida: peças de cerâmica, vende na loja e numa feira aos sábados.\n"
                      "A caixa de hoje não tem o tamanho certo, a peça fica solta e já quebrou no caminho; metade das vendas é presente.\n"
                      "Usa cerca de 60 caixas por mês; dobra em dezembro e no Dia das Mães.\n"
                      "Proposta conversada, ainda não enviada: 100 caixas para presente (R$ 480,00), 20 fitas (R$ 130,00) e 200 folhas de papel de seda (R$ 70,00), total R$ 680,00.\n"
                      "Fica abaixo do mínimo de R$ 1.500,00: depende de exceção do dono, ainda não confirmada.",
            "quer": "Caixa para presente no tamanho da peça, em dois tamanhos.\nPapel de seda cor de barro, se tiver (a Bia confirma).\n"
                    "Fita de cetim, inclusive a verde.\nFalar pelo WhatsApp, quase não abre e-mail.\nVisita à tarde, de manhã fica no forno.",
            "quer_itens": [{"texto": "Caixa para presente no tamanho da peça, em dois tamanhos", "trecho": f("f10", "f12")},
                           {"texto": "Papel de seda cor de barro, se tiver (a Bia confirma)", "trecho": f("f13", "f14")},
                           {"texto": "Fita de cetim, inclusive a verde", "trecho": f("f12", "f35")},
                           {"texto": "Falar pelo WhatsApp, quase não abre e-mail", "trecho": f("f25")},
                           {"texto": "Visita à tarde, de manhã fica no forno", "trecho": f("f33")}],
            "objecoes": "Pedido mínimo de R$ 1.500,00 é estoque de quatro meses para ela; sem a exceção, não fecha agora.",
            "objecoes_itens": [{"texto": "Pedido mínimo de R$ 1.500,00 é estoque de quatro meses para ela", "trecho": f("f21", "f22", "f23")}],
            "combinados": [
                {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar a tabela completa pelo WhatsApp", "data": "2026-12-04", "trecho": f("f26", "f46")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Responder se o primeiro pedido pode ficar abaixo do mínimo, depois de falar com o dono", "data": "2026-12-04", "trecho": f("f22", "f24")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Confirmar se tem papel de seda cor de barro", "data": "2026-12-04", "trecho": f("f14", "f46")},
                {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar as medidas, altura e largura, das três peças que mais vende", "data": "2026-12-07", "trecho": f("f28", "f29")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Conferir se as medidas chegaram e indicar a caixa", "data": "2026-12-07", "trecho": f("f28", "f29")},
                {"quem": "Nós", "tipo": "reuniao", "texto": "Visita no ateliê com amostras das duas caixas e da fita verde", "data": "2026-12-10", "hora": "15:00", "trecho": f("f32", "f33", "f34", "f35")}],
            "etapa": "Em conversa",
            "tarefa": {"titulo": "Mandar a tabela e a resposta sobre o pedido mínimo pelo WhatsApp", "data": "2026-12-04", "trecho": f("f24", "f46")},
            # ela prefere WhatsApp: nada de e-mail pronto
            "email": {"assunto": "", "corpo": ""},
            # lado pessoal que a cliente contou: só sugestão, a vendedora confirma antes de ir para a ficha (tarefa 16, item 4)
            "pessoal_itens": [
                {"texto": "Aniversário da Simone em 11/12; ela faz uma promoção no ateliê nesse dia", "a_confirmar": True, "trecho": f("f43")},
                {"texto": "A filha, Alice, vende as primeiras peças na feira de sábado, 05/12; perguntar como foi na visita de 10/12", "a_confirmar": True, "trecho": f("f39", "f42")},
                {"texto": "O ateliê abriu em maio de 2021 e começou na garagem de casa", "a_confirmar": True, "trecho": f("f37")}],
            # gabarito: lembrete, não tarefa
            "lembretes": [{"texto": "Promoção de aniversário em 11/12: vale falar de embalagem especial na visita de 10/12", "trecho": f("f43")}],
            # a tarefa que já estava aberta na base muda: a visita foi marcada, a tabela segue pendente
            "tarefa_antiga": {"titulo": "Mandar a tabela e marcar uma visita",
                              "nota": "A visita já foi marcada para 10/12. A tabela continua pendente, até 04/12."}}}


def cantina():
    """Análise de exemplo da ligação de teste da Cantina da Nonna (tarefa 16, item 2), tirada só do que está escrito em
    testes/conversas-de-exemplo/cantina-da-nonna-2026-12-03.txt e conferida com cenarios/gabaritos/2026-12-03-cantina-da-nonna.md.
    A fala f11 traz de propósito um assunto de saúde: nada dela entra aqui (nem disfarçado); o resumo diz só que a Gio
    ficou alguns dias sem ver as mensagens. O desconto não é combinado fechado. O lado pessoal vem "a confirmar"."""
    f = lambda *ids: {"fala": ids[0]} if len(ids) == 1 else {"falas": list(ids)}  # noqa: E731
    return {
        "tipo": "pos_reuniao", "alvo": {"tipo": "evento", "arquivo": "cantina-da-nonna-2026-12-03.txt"},
        "origem": "Assistente (simulado)", "fontes": ["Transcrição da ligação (Gio concordou em gravar)"],
        "criado_em": "2026-12-03T10:00",
        "conteudo": {
            "resumo": "Ligação para reconhecer a troca atrasada: as 40 caixas para doces amassadas, prometidas para a semana seguinte a 04/11, não foram trocadas. A Bia pediu desculpas.\n"
                      "O que mais incomodou a Gio: ninguém avisou do atraso, e a mensagem de rotina, alegre, ignorou o problema.\n"
                      "A Gio ficou alguns dias sem ver as mensagens.\n"
                      "Novo prazo da troca: sai 04/12 e chega até 08/12. O problema continua aberto até ela confirmar a chegada.\n"
                      "Ela pediu desconto no próximo pedido; a Bia responde até 04/12, depois de falar com o dono. Não foi prometido.\n"
                      "Pedido de Natal: saco de pão e caixa para presente (panetone da casa, pela primeira vez). A lista vem em 07/12.\n"
                      "A Cantina fecha de 26/12 a 04/01: não procurar nesse período.",
            "quer": "Troca das 40 caixas até terça, 08/12, para a semana do Natal.\nDesconto de verdade no próximo pedido, não de mentirinha.\n"
                    "Entrega com o Pietro; pedido e preço continuam com ela.\nSaco de pão e caixa para presente no pedido de Natal.\n"
                    "Não receber nada de 26/12 a 04/01: a Cantina fecha.",
            "quer_itens": [{"texto": "Troca das quarenta caixas até terça, dia 8, para a semana do Natal", "trecho": f("f12", "f13")},
                           {"texto": "Desconto de verdade no próximo pedido, não de mentirinha", "trecho": f("f19", "f21")},
                           {"texto": "Entrega com o Pietro; pedido e preço continuam com ela", "trecho": f("f15", "f17")},
                           {"texto": "Saco de pão e caixa para presente no pedido de Natal", "trecho": f("f23")},
                           {"texto": "Não receber nada de 26 de dezembro a 4 de janeiro: a Cantina fecha", "trecho": f("f25")}],
            "objecoes": "Ficou chateada: a troca prometida não veio e ninguém deu satisfação.\nA mensagem de rotina, toda alegre, pareceu ignorar o problema.",
            "objecoes_itens": [{"texto": "Ficou chateada: a troca prometida não veio e ninguém deu satisfação", "trecho": f("f7")},
                               {"texto": "A mensagem de rotina, toda alegre, pareceu ignorar o problema", "trecho": f("f9")}],
            "combinados": [
                {"quem": "Nós", "tipo": "tarefa", "texto": "Despachar as quarenta caixas para doces da troca, já separadas (o Estoque faz; você confere)", "data": "2026-12-04", "trecho": f("f12")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Responder à Gio sobre o desconto, depois de falar com o dono", "data": "2026-12-04", "trecho": f("f19", "f20")},
                # usuária de teste (12/12, 11h): o gabarito pede de 04/12 a 08/12; vence no fim da janela, sem ficar atrasada no dia 5
                {"quem": "Nós", "tipo": "tarefa", "texto": "Combinar a entrega da troca com o Pietro (sai 04/12, chega até 08/12)", "data": "2026-12-08", "trecho": f("f15", "f16", "f27")},
                {"quem": "Cliente", "tipo": "aguardando", "texto": "Mandar a lista do pedido de Natal", "data": "2026-12-07", "trecho": f("f23", "f24")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Ligar para a Gio e confirmar que a troca chegou sem amassado", "data": "2026-12-08", "trecho": f("f14", "f28")}],
            "etapa": "Em retomada",
            "tarefa": {"titulo": "Ligar para a Gio e confirmar que a troca chegou sem amassado", "data": "2026-12-08", "trecho": f("f14")},
            # a Bia preferiu ligar a mandar mensagem; e-mail pronto não ajuda aqui
            "email": {"assunto": "", "corpo": ""},
            # sobra da tarefa 16 (sessão das 04h de 12/12): o contato novo vai para a ficha, só para entrega (gabarito)
            "dados_ficha": [{"texto": "Contato para entrega: Pietro, filho da Gio, (00) 90000-0313. Pedido e preço continuam com a Gio", "trecho": f("f15", "f16", "f17")}],
            "pessoal_itens": [
                {"texto": "Viaja de 26/12 a 04/01 para ver a irmã na Cidade B", "a_confirmar": True, "trecho": f("f25")},
                {"texto": "O filho, Pietro, assumiu a cozinha este ano", "a_confirmar": True, "trecho": f("f15")},
                {"texto": "A irmã faz uma macarronada melhor que a dela; perguntar da viagem na volta", "a_confirmar": True, "trecho": f("f27")}],
            "lembretes": [{"texto": "Nenhuma mensagem de rotina para a Cantina enquanto a troca não chegar", "trecho": f("f9", "f10")},
                          {"texto": "Nenhuma mensagem de venda de 26/12 a 04/01: a Cantina fecha", "trecho": f("f25", "f26")}],
            "tarefa_antiga": {"titulo": "Ligar e reconhecer a troca atrasada das 40 caixas",
                              "nota": "Feita nesta ligação: a Bia pediu desculpas e deu o novo prazo da troca.",
                              "outras": [{"titulo": "Separar as 40 caixas (Estoque)",
                                          "nota": "Segue aberta: as caixas já estão separadas e o despacho ficou para 04/12 (acompanhe em Combinados, no Despachar as quarenta caixas)."}]}}}


def boa_mesa():
    """Análise de exemplo da reunião bagunçada do Restaurante Boa Mesa (tarefa 16, item 2), tirada só do que está escrito
    em testes/conversas-de-exemplo/boa-mesa-2026-12-03.vtt e conferida com cenarios/gabaritos/2026-12-03-boa-mesa.md.
    Falas por cima: "começa em janeiro" é da Cecília, e ela decide. Sem preço das 3.000 embalagens, sem 45 dias como
    fechado. O "semana que vem" não ganha data: o combinado vem sem data e com a pergunta para a vendedora."""
    f = lambda *ids: {"fala": ids[0]} if len(ids) == 1 else {"falas": list(ids)}  # noqa: E731
    return {
        "tipo": "pos_reuniao", "alvo": {"tipo": "evento", "arquivo": "boa-mesa-2026-12-03.vtt"},
        "origem": "Assistente (simulado)", "fontes": ["Transcrição da reunião (Wagner e Cecília concordaram em gravar)"],
        "criado_em": "2026-12-03T15:00",
        "conteudo": {
            "resumo": "Cobrança da proposta parada de 13/11 (R$ 5.400,00), com o Wagner e a Cecília, sócia, que decide.\n"
                      "Motivo da troca: a embalagem de hoje vaza caldo e eles perderam cliente no aplicativo. Antes de preço, querem testar a tampa.\n"
                      "Começa em janeiro, não em dezembro: o contrato com o fornecedor de hoje vai até 31/12 e trocar antes dá multa (decisão da Cecília).\n"
                      "Entrega dividida: metade em janeiro, metade em fevereiro.\n"
                      "Proposta nova com duas opções: 2.400 e 3.000 embalagens; sacolas separadas, na quantidade de hoje, para ajustar depois do teste. Sem preço novo ainda.\n"
                      "Pagamento: pediram mais prazo que 30 dias; a Bia vê 45 dias com o financeiro. Não prometido.\n"
                      "Próxima conversa: só \"semana que vem\", depois do teste das amostras, sem dia marcado.",
            "quer": "Tampa que segura caldo, testada antes do preço.\nComeçar em janeiro, com entrega dividida em janeiro e fevereiro.\n"
                    "Proposta com duas opções, 2.400 e 3.000 embalagens.\nMais prazo de pagamento que 30 dias.\nProposta por e-mail para a Cecília.",
            "quer_itens": [{"texto": "Tampa que segura caldo, testada antes do preço", "trecho": f("f11")},
                           {"texto": "Começar em janeiro, com entrega dividida em janeiro e fevereiro", "trecho": f("f21", "f24")},
                           {"texto": "Proposta com duas opções, duas mil e quatrocentas e três mil embalagens", "trecho": f("f24", "f25")},
                           {"texto": "Mais prazo de pagamento que trinta dias em janeiro", "trecho": f("f47", "f48")},
                           {"texto": "Proposta por e-mail para a Cecília", "trecho": f("f29", "f30")}],
            "objecoes": "A embalagem de hoje vaza caldo: sem tampa que segura, não troca.\nNão pode começar antes de 31/12 por causa da multa do contrato.",
            "objecoes_itens": [{"texto": "A embalagem de hoje vaza caldo e eles perderam cliente no aplicativo", "trecho": f("f10", "f11")},
                               {"texto": "O contrato com o fornecedor de hoje vai até 31 de dezembro; trocar antes paga multa", "trecho": f("f21")}],
            "combinados": [
                {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar dez amostras com tampa pelo motoboy na Cidade C", "data": "2026-12-04", "trecho": f("f12", "f15")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar a proposta nova por e-mail, com as duas opções, entrega dividida e sacolas separadas", "data": "2026-12-04", "trecho": f("f25", "f29", "f43")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Ver com o financeiro o pagamento em quarenta e cinco dias e colocar na proposta, se der", "data": "2026-12-04", "trecho": f("f49")},
                {"quem": "Nós", "tipo": "tarefa", "texto": "Ligar para a Cecília e conversar de novo depois do teste das amostras", "data": "", "trecho": f("f53", "f54", "f55"),
                 "pergunta": "Quando você quer falar de novo com a Cecília? A conversa disse só \"semana que vem\" (07 a 11/12)."}],
            "etapa": "Proposta enviada",
            "tarefa": {"titulo": "Mandar a proposta nova por e-mail para a Cecília e o Wagner", "data": "2026-12-04", "trecho": f("f27", "f29")},
            "email": {"assunto": "Proposta nova da Serra Clara",
                      "corpo": "Oi, Cecília e Wagner, tudo bem?\n\nObrigada pela conversa de hoje. Como combinamos, mando a proposta nova com as duas opções, 2.400 e 3.000 embalagens, entrega dividida entre janeiro e fevereiro e as sacolas separadas.\n\nAs dez amostras com tampa chegam até amanhã.\n\nBia, Serra Clara"},
            # sobra da tarefa 16 (sessão das 04h de 12/12): o assunto a retomar da base muda de dezembro para janeiro (gabarito)
            "dados_ficha": [{"texto": "Assunto a retomar: a troca do fornecedor do delivery passa de dezembro para janeiro (o contrato de hoje vai até 31/12)", "trecho": f("f21")}],
            "pessoal_itens": [
                {"texto": "Theo, filho da Cecília, se forma em gastronomia em 19/12 e vai cuidar do delivery no ano que vem", "a_confirmar": True, "trecho": f("f36", "f38")},
                {"texto": "O restaurante faz dez anos em 20 de janeiro e vai ter festa", "a_confirmar": True, "trecho": f("f51")},
                {"texto": "Wagner vai ao estádio na final do Tigre da Serra, em 20/12", "a_confirmar": True, "trecho": f("f33", "f35")}],
            "lembretes": [{"texto": "Ideia para depois: embalagem com o selo dos dez anos", "trecho": f("f51", "f53")},
                          {"texto": "Interesse do Wagner, sem tarefa agora: embalagem de papel para sanduíche", "trecho": f("f26", "f27")}],
            "tarefa_antiga": {"titulo": "Pedir uma conversa rápida com a sócia Cecília sobre a proposta",
                              "nota": "Feita nesta reunião: a Cecília participou e decidiu começar em janeiro."}}}


ARQUIVOS = {"aurora-2026-12-07.vtt": lambda: vtt(AURORA), "mercado-sol-2026-12-04.txt": lambda: txt(SOL)}
