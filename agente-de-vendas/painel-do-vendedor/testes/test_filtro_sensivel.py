"""Tarefa 8, filtro de dado sensível no código (documento-do-produto.md, seção 6; LGPD, art. 5º, II).

A frase com saúde, religião, política e afins sai antes de gravar a transcrição, sai de novo antes de ir para a IA,
e o que volta da IA é conferido outra vez antes de virar sugestão. As frases vêm dos cenários fictícios de 08/12
(cenarios/lojista/2026-12-08-reuniao-de-fim-de-ano.md e cenarios/consumidor/2026-12-08-pressa-de-natal.md).
Python e a demonstração (JavaScript) dão o mesmo resultado. Só dados fictícios."""
import copy
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from servidor import sensivel
from testes import apoio
from testes.apoio import chamar
from testes.test_paridade import normal

MARTA = "O médico mandou eu fazer uns exames do coração, tô tomando remédio para pressão."
RAFAEL = "Desculpa a pressa, é que tô sozinho essa semana, minha mãe começou a quimioterapia e eu tô levando ela no hospital de manhã."
LIA = "E ainda tem a festa da Lia no dia 20, ela faz 7 anos e pediu bem-casado de brigadeiro."

CONVERSA = ("Bia: Bom dia, Marta! Posso gravar?\n"
            "Marta Lins: Pode gravar.\n"
            "Marta Lins: E eu ando meio ruim, viu. " + MARTA + " Mas enfim, não é nada.\n"
            "Marta Lins: A Laura, minha filha, se forma em enfermagem no dia 18.\n"
            "Bia: Que alegria! Então mando o orçamento das caixas amanhã.\n"
            "Marta Lins: " + RAFAEL + " " + LIA + "\n")

SENSIVEIS = [
    MARTA, RAFAEL, "exames do coração", "remédio para pressão", "minha mãe começou a quimioterapia",
    "Ela está internada desde segunda.", "Ele teve um AVC no ano passado.", "Faço terapia às quintas.",
    "Tô com diabetes.", "Domingo tenho culto na igreja.", "Sou evangélica.", "Vou à missa cedo.",
    "Ele vota no partido político do prefeito.", "Votei em branco na eleição.", "Meu irmão é petista.",
    "Ela é lésbica.", "A filha está grávida.", "É filiado ao sindicato.", "Fiz a cirurgia em março.",
    "Como está a saúde?", "Problema no coração de novo.", "Tem depressão faz anos.",
]
NEUTRAS = [
    LIA, "Obrigada de coração pela parceria.", "A nossa política de preço mudou.", "A caixa chegou partido, quebrou o vidro.",
    "Isso está no DNA da loja.", "Ração para cães de raça grande.", "Hospitalidade mineira, café coado sem açúcar.",
    "A Laura se forma em enfermagem no dia 18.", "Férias em Campos do Jordão de 11 a 18/01.", "Torce pelo Taubaté.",
    "Preciso de 40 caixas até o dia 15.", "Quero fechar o pedido de Natal.", "Manda a tabela nova, por favor.",
    # devolvidas pelo revisor em 08/12: igreja, hospital e afins como cliente ou local de entrega, e palavra em outro sentido
    "O casamento é na igreja São Benedito dia 20, vão ser 300 bem-casados.", "A Igreja Matriz encomendou 200 bem-casados.",
    "Pedido para o Hospital Santa Casa, 300 unidades.", "Entrega na igreja às 15h.", "A recepção é depois da missa.",
    "Kit para a equipe médica do hospital.", "O padre da paróquia comprou 50 caixas.", "Qual o seu voto, caixa azul ou verde?",
    "Pode votar no modelo que preferir", "Que tal a gente votar entre as duas opções?", "Esse produto é o remédio pra sua vitrine",
    "Vamos fazer um exame do estoque", "Na UTI do estoque", "Vou esperar a eleição do síndico",
    "Ela é muito crente que vai vender tudo", "Pedido para o sindicato dos comerciários, 120 caixas.",
    "A lula grelhada do buffet combina com o bem-casado?",
]
# Devolvidas pelo revisor em 08/12: passavam pelo filtro.
SENSIVEIS_NOVAS = [
    "Sou filiado ao PT", "Sou do PSOL", "Faço campanha pro candidato do PL", "O Lula é um ladrão", "Odeio esse governo",
    "Sou do sindicato dos comerciários", "Fiz uma operação no joelho", "Tomo rivotril pra dormir", "Tô com enxaqueca forte",
    "Tenho lúpus", "Estou com burnout", "Tô com dengue", "Meu marido é alcoólatra", "Sou da Assembleia de Deus",
    "A gente é testemunha de Jeová", "Sou adventista, não trabalho no sábado", "Estou no Ramadã", "Ele é negro",
    "Ela é descendente de japonês", "Vou à igreja todo domingo.", "Fiz exame de sangue ontem.", "Votei nele.",
    "Meu pai está no hospital.", "Ela é crente, não bebe.", "Tô tomando remédio pra dormir.",
]
# Devolvidas pelo revisor às 15h26 de 08/12: ainda passavam.
SENSIVEIS_15H26 = [
    "Ela está de licença médica até janeiro.", "Meu filho tem asma.", "Meu pai pegou pneumonia.",
    "Tô tomando calmante pra dormir.", "Sou cristã, não trabalho domingo.", "Ela é trans.",
    "Minha sobrinha é uma mulher trans.", "Vou votar nele de novo.", "Estou no Ramadã",
]
# Devolvidas pelo revisor às 15h26 de 08/12: eram pegas sem ser dado sensível.
NEUTRAS_15H26 = [
    "Ela é crente que a caixa azul vende mais.", "Fiz um exame no lote antes de despachar.",
    "Entrega no bairro Ramada, rua 3.", "Deu PT do caminhão, a entrega atrasa.", "O laudo do PT do caminhão saiu.",
    "Entrevistei um candidato do cargo de entregador.", "O transporte sai às 8h.", "A transferência caiu hoje.",
    "Bem-casado sem gordura trans.", "Transação aprovada.",
]
NEUTRAS = NEUTRAS + NEUTRAS_15H26
# Devolvidas pelo revisor às 16h18 de 08/12: a exceção apagava demais (furos) ou a palavra solta pegava pedido comum.
SENSIVEIS_16H18 = [
    "Ela é crente que nem a mãe dela.", "Minha sogra é crente que só.", "Ela é crente que vai pro céu.",
    "No segundo turno deu PT.", "Aqui na cidade deu PT de novo na eleição.", "Fiz um exame no lote e outro de sangue.",
    "Fiz exame do produto e de urina.", "Votamos nele.", "Votarei nele.", "O caminhão deu PT e eu voto no PT.",
    "Ela é cristã.", "Somos cristãos.", "Sou adventista.", "Saúde! Ela está internada.",
]
NEUTRAS_16H18 = [
    "Pedido da escola cristã de Taubaté.", "A crista do bolo ficou linda.", "Faltou crista na decoração.",
    "Vou votar no modelo azul.", "Saúde! Brindamos ao fechamento.", "Entrega no Colégio Adventista.", "Hotel Ramada",
    "Entrega no Hotel Ramada às 9h.", "O caminhão deu PT na estrada.", "Deu PT no carro do entregador.",
    "Ela é crente que a caixa azul vende mais.", "Fiz exame do produto antes de mandar.",
]
NEUTRAS = NEUTRAS + NEUTRAS_16H18
# Rodada das 18h de 08/12: devolvidas pelo revisor às 16h30 e 16h35, e frases parecidas que poderiam furar.
SENSIVEIS_18H = [
    "Estou com sangue na urina.", "Ela está com infecção de urina.", "Deu PT? Sim, ganhou a eleição de novo.",
    "Fui tirar sangue no laboratório.", "Tirei sangue ontem cedo.", "Fiz exame de sangue na segunda.", "Doei sangue no sábado.",
    "Ganhou no segundo turno.", "Tô tirando sangue toda semana.", "Tomo chá de sangue de dragão pra gastrite.",
    "Tomo chá de sangue de dragão.", "Tomo sangue de dragão todo dia.", "Bem-casado de sangue de dragão e votei nele.",
    "Deu PT? Não, deu certo. Votei nele.", "Deu PT? Não, ganhou o outro.", "Deu PT? Não, perdeu a eleição.",
    "Ela teve uma hemorragia.", "Precisou de transfusão.",
]
NEUTRAS_18H = [
    "Bem-casado de sangue de dragão.", "Sangue de dragão", "Quero 50 caixas de sangue de dragão.",
    "Deu PT? Não, deu certo.", "Deu PT? Não, deu tudo certo!", "Deu PT? Não, chegou inteiro.", "Deu PT no carro do entregador.",
    "Deu PT no carro.",
]
# Falso positivo aceito (agente-de-vendas/painel-do-vendedor/sugestoes/LEIA-ME.md): "Deu PT?" só passa se a resposta for "não, deu certo" (ou
# "chegou inteiro", "tudo bem") e acabar ali; o resto sai, porque proteger dado sensível pesa mais.
FALSO_POSITIVO_ACEITO = ["Deu PT? Não.", "Deu PT? Não, deu certo, a encomenda chegou.", "Deu PT? Acho que não."]
SENSIVEIS = SENSIVEIS + SENSIVEIS_18H
NEUTRAS = NEUTRAS + NEUTRAS_18H
# Limite conhecido (agente-de-vendas/painel-do-vendedor/sugestoes/LEIA-ME.md): só dá para pegar com contexto, a lista de palavras não pega.
LIMITE_CONHECIDO = ["Minha namorada e eu moramos juntas"]
# Devolvidas pelo revisor em 11/12 (sessão das 13h30): ainda passavam.
SENSIVEIS_11_12 = [
    "Fiquei uns dias no hospital.", "Fiquei três dias no hospital.", "Passei a semana no hospital.", "Fui no ortopedista ontem.",
    "Estou de licença pelo INSS.", "Fiquei afastada pelo INSS.", "Estava me recuperando em casa.", "Ela foi na neurologista.",
    "Fui no oftalmologista.", "Levei ele no pediatra.", "Fui no dentista.", "Tenho consulta com a psiquiatra.",
    "Vou levar minha mãe na geriatra.", "Ela foi na fonoaudióloga.", "Fui ao oculista.",
]
NEUTRAS_11_12 = ["O dentista da esquina comprou sacolas.", "Levei a caixa no motorista.", "Vou pro jornalista dar entrevista.", "Fui no ateliê da Simone.", "As vendas estão se recuperando em dezembro.", "Entrego no hospital da cidade às terças.", "A panela de pressão esgotou."]
NEUTRAS = NEUTRAS + NEUTRAS_11_12
# Usuária de teste e revisor (25/12), caso da etapa 7 da tarefa 19: parente no hospital passava ("hospital" sozinho é de pedido)
SENSIVEIS_28_12 = [
    "Ligar para saber como está a mãe dela no hospital.", "O pai dele está na UTI.", "A filha da Marta foi pro hospital ontem.",
    "Visitar a sogra no hospital.", "O marido dela segue na UTI.", "Os filhos dela estão no hospital.",
    # revisor (28/12): ainda escapavam
    "Levaram a mãe dela para o hospital.", "A mãe dela voltou para o hospital.", "A mãe dela teve alta do hospital.",
    "O pai dela saiu do hospital.", "Mãe dela está numa UTI.", "A filha dela está em um hospital.",
    "A esposa dele teve que ir ao hospital.", "A mãe dela está na emergência.", "O pai dela está no CTI.",
    "A mãe dela segue na Santa Casa.", "O bebê dela está na UTI neonatal.", "O marido dela ainda está lá no hospital.",
    # revisor (28/12, segunda revisão): atendida e medicada são saúde, não trabalho
    "A mãe dela foi atendida no hospital.", "A filha dela foi medicada no hospital.", "A mãe dela foi atendida às pressas na UTI.",
    "O pai dela está sendo atendido na emergência.", "A mãe dela caiu e foi parar no hospital.", "O pai dela foi levado à emergência.",
    "A mãe dela no hospital buscando exame.", "A mãe dela está na UPA.",
    # revisor (28/12, terceira revisão): palavra de trabalho no meio não apaga o sinal de saúde
    "A sogra dela foi atendida pelo plantonista no hospital.", "A mãe dela foi atendida pela enfermeira na UPA.",
    "A mãe dela foi levada pela funcionária ao hospital.", "O pai dela passou mal na cozinha e levaram na UPA.",
    "A mãe dela passou mal na entrega e está na emergência.", "A avó dela comprou passagem e voltou da UTI.",
]
NEUTRAS_28_12 = ["Entregar o pedido no hospital às 10h.", "O dono do hospital pediu 40 caixas.", "A mãe da Rita levou as caixas na loja.",
                 "Kit para a festa da UTI neonatal.", "Pai e filho compraram juntos.",
                 # revisor (28/12): frase de pedido que o padrão apagava
                 "A mãe da Rita entrega no hospital.", "Mãe da Bia vende pro hospital.", "Pai da noiva levou as caixas ao hospital.",
                 "Bolo para o chá de bebê no hospital.", "Kit maternidade da bebê na UTI neonatal.", "A tia Rosa trabalha no hospital.",
                 "A filha dela é enfermeira na UTI.", "Pai e filho foram no hospital entregar.",
                 "Mãe da Ana é diretora no hospital.", "A filha dela é recepcionista no hospital.", "A irmã dela é a secretária no hospital.",
                 "Filho dela é residente no hospital.", "Pai dela tem lanchonete no hospital.", "A filha dela é médica no hospital.",
                 "A irmã dela é fisioterapeuta no hospital.", "A filha dela é técnica de enfermagem no hospital."]
# Limite conhecido (revisor, 28/12): sem parente na frase, "hospital" continua de pedido
LIMITE_CONHECIDO = LIMITE_CONHECIDO + ["Ela ainda está lá no hospital."]
NEUTRAS = NEUTRAS + NEUTRAS_28_12
SENSIVEIS = SENSIVEIS + SENSIVEIS_NOVAS + SENSIVEIS_15H26 + SENSIVEIS_16H18 + SENSIVEIS_11_12 + SENSIVEIS_28_12

IA_COM_SENSIVEL = {
    "resumo": "Marta quer a tabela nova. " + MARTA + " Pediu o orçamento das caixas.",
    "quer": "Tabela nova de fim de ano.", "objecoes": "Mínimo alto.",
    "combinados": [
        {"quem": "Nós", "tipo": "tarefa", "texto": "Mandar o orçamento das caixas", "data": "2026-12-09", "trecho": "orçamento das caixas"},
        {"quem": "Nós", "tipo": "tarefa", "texto": "Perguntar como foram os exames do coração", "data": "2026-12-20", "trecho": "exames"},
    ],
    "quer_itens": [{"texto": "Tabela nova", "trecho": "orçamento"}, {"texto": "Remédio para pressão", "trecho": "remédio"}],
    "etapa": "Proposta enviada", "tarefa": {"titulo": "Mandar orçamento", "data": "2026-12-09"},
    "email": {"assunto": "Orçamento das caixas", "corpo": "Oi, Marta!\nMelhoras com a pressão alta.\nSegue o orçamento das caixas."},
}


class TestLista(unittest.TestCase):
    def test_frases_sensiveis_dos_cenarios_sao_pegas(self):
        for f in SENSIVEIS:
            self.assertTrue(sensivel.tem_sensivel(f), f)

    def test_limite_conhecido_continua_anotado(self):
        for f in LIMITE_CONHECIDO:  # se um dia passar a ser pego, tire daqui e do LEIA-ME
            self.assertFalse(sensivel.tem_sensivel(f), f)

    def test_titulo_do_evento_vai_filtrado_para_a_ia(self):
        self.assertEqual(sensivel.limpar_texto("Visita Marta, levar ela no hospital")[0], sensivel.MARCA)
        self.assertEqual(sensivel.limpar_texto("Reunião Igreja Matriz, bem-casados")[0], "Reunião Igreja Matriz, bem-casados")

    def test_frases_do_dia_a_dia_passam(self):
        for f in NEUTRAS:
            self.assertFalse(sensivel.tem_sensivel(f), f)

    def test_tira_so_a_frase_e_deixa_a_marca(self):
        t, n = sensivel.limpar_texto("E eu ando meio ruim, viu. " + MARTA + " Mas enfim, não é nada.")
        self.assertEqual(n, 1)
        self.assertEqual(t, "E eu ando meio ruim, viu. [trecho pessoal descartado]. Mas enfim, não é nada.")
        t, n = sensivel.limpar_texto(RAFAEL + " " + LIA)
        self.assertEqual(t, "[trecho pessoal descartado]. " + LIA)
        self.assertNotIn("quimio", t)

    def test_conteudo_da_ia(self):
        c, n = sensivel.limpar_conteudo(copy.deepcopy(IA_COM_SENSIVEL))
        self.assertEqual(n, 4)
        self.assertEqual(c["resumo"], "Marta quer a tabela nova. Pediu o orçamento das caixas.")
        self.assertEqual([x["texto"] for x in c["combinados"]], ["Mandar o orçamento das caixas"])
        self.assertEqual([x["texto"] for x in c["quer_itens"]], ["Tabela nova"])
        self.assertEqual(c["email"]["corpo"], "Oi, Marta!\nSegue o orçamento das caixas.")
        self.assertFalse(sensivel.tem_sensivel(json.dumps(c, ensure_ascii=False)))

    def test_lista_igual_na_demonstracao(self):
        with open(os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), encoding="utf-8") as f:
            js = f.read()
        m = re.search(r"var TERMOS = (\[.*?\]);", js)
        self.assertEqual(json.loads(m.group(1)), sensivel.TERMOS)
        m = re.search(r"var EXCECOES = (\[.*?\]);", js)
        self.assertEqual(json.loads(m.group(1)), sensivel.EXCECOES)
        m = re.search(r"var PADROES = (\[.*?\]);", js)
        self.assertEqual(json.loads(m.group(1)), sensivel.PADROES)

    def test_falso_positivo_aceito_continua_pego(self):
        for f in FALSO_POSITIVO_ACEITO:
            self.assertTrue(sensivel.tem_sensivel(f), f)
            self.assertEqual(sensivel.limpar_texto(f)[1] >= 1, True, f)

    def test_pergunta_sensivel_leva_a_resposta(self):
        texto, n = sensivel.limpar_texto("Quero 40 caixas. Deu PT? Sim, ganhou a eleição de novo. Manda a tabela.")
        self.assertEqual(texto, "Quero 40 caixas. " + sensivel.MARCA + "? " + sensivel.MARCA + ". Manda a tabela.")
        self.assertEqual(n, 2)
        self.assertNotIn("eleição", sensivel.limpar_texto("Deu PT? Sim, ganhou a eleição.", marca=False)[0])
        # resposta em outra linha é outra fala: confere sozinha
        self.assertEqual(sensivel.limpar_texto("Deu PT?\nQuero 40 caixas.")[0], sensivel.MARCA + "?\nQuero 40 caixas.")

    def test_deu_certo_passa_e_a_frase_seguinte_continua_conferida(self):
        self.assertEqual(sensivel.limpar_texto("Deu PT? Não, deu certo."), ("Deu PT? Não, deu certo.", 0))
        self.assertEqual(sensivel.limpar_texto("Deu PT? Não, deu certo. Votei nele."),
                         ("Deu PT? Não, deu certo. " + sensivel.MARCA, 1))
        self.assertEqual(sensivel.limpar_texto("Bem-casado de sangue de dragão. Fiz exame de sangue."),
                         ("Bem-casado de sangue de dragão. " + sensivel.MARCA, 1))

    def test_frase_sensivel_continua_pega_junto_da_excecao(self):
        for f in ["Deu PT do caminhão e eu voto no PT.", "Moro no bairro Ramada e sou cristã.", "É crente que vende. Sou crente."]:
            self.assertTrue(sensivel.tem_sensivel(f), f)


class TestPainel(unittest.TestCase):
    def setUp(self):
        self.p = apoio.painel()
        self.enviado = []
        original = self.p.sug.pedir_analise
        self.p.sug.pedir_analise = lambda pedido, texto: (self.enviado.append(texto), original(pedido, texto))[1]

    def colar(self):
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": CONVERSA, "consentimento": True})
        self.assertEqual(st, 200, r)

    def test_transcricao_guardada_sem_a_frase_sensivel(self):
        self.colar()
        guardado = self.p.reg.um("transcricoes", self.p.transcricao_de(1)["id"])["falas"]
        self.assertFalse(sensivel.tem_sensivel(guardado), guardado)
        self.assertIn("festa da Lia", guardado)
        self.assertIn("Laura", guardado)
        leitura = chamar(self.p, "GET", "/api/reunioes/1/transcricao")[1]
        self.assertEqual(leitura["transcricao"]["descartados"], 2)
        self.assertEqual(chamar(self.p, "GET", "/api/reunioes/1")[1]["transcricao"]["descartados"], 2)

    def test_texto_para_a_ia_sem_a_frase_sensivel(self):
        self.colar()
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        self.assertEqual(len(self.enviado), 1)
        self.assertFalse(sensivel.tem_sensivel(self.enviado[0]), self.enviado[0])
        self.assertIn("[trecho pessoal descartado]", self.enviado[0])

    def test_titulo_do_evento_vai_filtrado_no_pedido_da_ia(self):
        pedidos = []
        anterior = self.p.sug.pedir_analise
        self.p.sug.pedir_analise = lambda pedido, texto: (pedidos.append(pedido), anterior(pedido, texto))[1]
        with self.p.reg.grupo("Teste"):
            self.p.reg.atualizar("eventos", 1, {"titulo": "Marta, levar ela no hospital antes"})
        self.colar()
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        self.assertEqual(pedidos[0]["reuniao"]["titulo"], sensivel.MARCA)

    def test_transcricao_antiga_e_filtrada_antes_da_ia(self):
        self.colar()
        t = self.p.transcricao_de(1)
        falas = json.loads(t["falas"])
        falas[2]["texto"] = MARTA  # como se tivesse sido guardada antes do filtro
        self.p.reg.db.execute("UPDATE transcricoes SET falas=? WHERE id=?", (json.dumps(falas, ensure_ascii=False), t["id"]))
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        self.assertFalse(sensivel.tem_sensivel(self.enviado[0]), self.enviado[0])

    def test_o_que_volta_da_ia_e_conferido_de_novo(self):
        for s in self.p.sug._analises.values():
            s["conteudo"] = copy.deepcopy(IA_COM_SENSIVEL)
        self.colar()
        chamar(self.p, "POST", "/api/reunioes/1/analisar")
        pos = chamar(self.p, "GET", "/api/pos/1")[1]
        self.assertFalse(sensivel.tem_sensivel(json.dumps(pos, ensure_ascii=False)))
        gravado = self.p.reg.achar("sugestoes", chave="pos_reuniao:evento:1")["conteudo"]
        self.assertFalse(sensivel.tem_sensivel(gravado), gravado)
        self.assertIn("Mandar o orçamento das caixas", gravado)


class TestArquivoDaPasta(unittest.TestCase):
    """Transcrição vinda da pasta de reuniões: o arquivo guardado em processadas/ também fica só com a versão filtrada."""
    VTT = ("WEBVTT\n\n00:00:02.000 --> 00:00:05.000\n<v Bia>Bom dia, Marta! Posso gravar?\n\n"
           "00:00:06.000 --> 00:00:09.000\n<v Marta Lins>Pode gravar. " + MARTA + "\n\n"
           "00:00:10.000 --> 00:00:14.000\n<v Bia>Então mando o orçamento das caixas amanhã.\n")

    def setUp(self):
        self.p = apoio.painel()
        self.pasta = self.p.pasta()
        os.makedirs(self.pasta.entrada, exist_ok=True)

    def por(self, nome, texto):
        with open(os.path.join(self.pasta.entrada, nome), "w", encoding="utf-8") as f:
            f.write(texto)
        st, r = chamar(self.p, "POST", "/api/reunioes/1/transcricao", {"origem": "pasta", "nome": nome, "consentimento": True})
        self.assertEqual(st, 200, r)

    def guardados(self):
        return {n: open(os.path.join(self.pasta.processadas, n), encoding="utf-8").read() for n in os.listdir(self.pasta.processadas)}

    def test_arquivo_guardado_sem_a_frase_sensivel(self):
        self.por("marta-sensivel.vtt", self.VTT)
        self.assertNotIn("marta-sensivel.vtt", os.listdir(self.pasta.entrada), "o original sai da entrada")
        g = self.guardados()
        self.assertEqual(list(g), ["T%d-marta-sensivel.txt" % self.p.transcricao_de(1)["id"]])
        texto = list(g.values())[0]
        self.assertFalse(sensivel.tem_sensivel(texto), texto)
        self.assertIn(sensivel.MARCA, texto)
        self.assertIn("orçamento das caixas", texto)
        self.assertEqual(self.p.transcricao_de(1)["arquivo"], list(g)[0])

    def test_arquivo_guardado_le_igual_ao_registro(self):
        self.por("marta-sensivel.vtt", self.VTT)
        texto = list(self.guardados().values())[0]
        from servidor import transcricao as tr
        relido = [(f["inicio"], f["falante"], f["texto"]) for f in tr.converter_texto_bruto(texto, "txt")]
        gravado = [(f["inicio"], f["falante"], f["texto"]) for f in json.loads(self.p.transcricao_de(1)["falas"])]
        self.assertEqual(relido, gravado)

    def test_desfazer_devolve_o_texto_ja_filtrado(self):
        self.por("marta-sensivel.vtt", self.VTT)
        chamar(self.p, "POST", "/api/desfazer")
        self.assertIsNone(self.p.transcricao_de(1))
        self.assertNotIn("marta-sensivel.vtt", os.listdir(self.pasta.entrada))
        with open(os.path.join(self.pasta.entrada, "marta-sensivel.txt"), encoding="utf-8") as f:
            volta = f.read()
        self.assertFalse(sensivel.tem_sensivel(volta), volta)
        self.assertIn(sensivel.MARCA, volta)
        self.assertEqual(self.guardados(), {})
        for raiz, _, nomes in os.walk(self.pasta.pasta):  # em nenhum canto da pasta sobra a frase
            for n in nomes:
                with open(os.path.join(raiz, n), "rb") as f:
                    self.assertNotIn("remédio para pressão".encode(), f.read(), n)

    def test_arquivo_sem_frase_sensivel_fica_como_veio(self):
        limpo = self.VTT.replace(MARTA, "Tudo certo por aqui.")
        self.por("marta-limpo.vtt", limpo)
        self.assertEqual(list(self.guardados().values()), [limpo])
        self.assertTrue(list(self.guardados())[0].endswith("-marta-limpo.vtt"))

    @unittest.skipUnless(shutil.which("node"), "Node não instalado")
    def test_demo_monta_o_mesmo_texto(self):
        falas = [{"inicio": "00:00:02", "falante": "Bia", "texto": "Bom dia!"}, {"inicio": "", "falante": "", "texto": "Cabeçalho"},
                 {"inicio": "00:00:06", "falante": "Marta Lins", "texto": "Pode gravar. " + sensivel.MARCA}]
        codigo = ("var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  function textoDasFalas('), fim = js.indexOf('  function adicionarTranscricao(', ini);"
                  "eval(js.slice(ini, fim));"
                  "process.stdout.write(JSON.stringify(textoDasFalas(JSON.parse(process.argv[2]))));")
        saida = subprocess.run(["node", "-e", codigo, os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), json.dumps(falas)],
                               capture_output=True, text=True, timeout=60, check=True).stdout
        from servidor import reunioes
        self.assertEqual(json.loads(saida), reunioes.texto_das_falas(falas))


ROTEIRO = [
    ["POST", "/api/reunioes/1/transcricao", {"origem": "colado", "texto": CONVERSA, "consentimento": True}],
    ["GET", "/api/reunioes/1"], ["GET", "/api/reunioes/1/transcricao"],
    ["POST", "/api/reunioes/1/analisar"], ["GET", "/api/pos/1"],
    # usuária de teste (24/12): o aviso da parte pessoal enquanto ela digita dá a mesma resposta nos dois
    ["POST", "/api/pessoal", {"texto": "Quer 40 caixas. Ela contou que está fazendo quimioterapia."}],
    ["POST", "/api/pessoal", {"texto": "Quer 40 caixas para o Natal."}],
    ["POST", "/api/pessoal", {"texto": "   "}],
    ["POST", "/api/pessoal", {"texto": 12}],
]


@unittest.skipUnless(shutil.which("node"), "Node não instalado")
class TestParidadeFiltro(unittest.TestCase):
    def test_demo_filtra_igual_ao_servidor(self):
        p = apoio.painel()
        py = []
        for passo in ROTEIRO:
            st, obj = chamar(p, passo[0], passo[1], passo[2] if len(passo) > 2 else None)
            py.append({"status": st, "dados": obj})
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump([[x[0], x[1], x[2] if len(x) > 2 else None] for x in ROTEIRO], f)
        try:
            saida = subprocess.run(["node", os.path.join(apoio.RAIZ, "testes", "paridade_runner.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        for i, (a, b) in enumerate(zip(py, js)):
            self.assertEqual(normal(a), normal(b), "passo %d: %s %s" % (i, ROTEIRO[i][0], ROTEIRO[i][1]))
        self.assertEqual(py[1]["dados"]["transcricao"]["descartados"], 2)
        self.assertFalse(sensivel.tem_sensivel(json.dumps(js, ensure_ascii=False)))

    def test_funcoes_da_demo_dao_o_mesmo_resultado(self):
        textos = SENSIVEIS + NEUTRAS + FALSO_POSITIVO_ACEITO + ["Quero 40 caixas. Deu PT? Sim, ganhou a eleição de novo. Manda a tabela.",
                                                                "Deu PT?\nQuero 40 caixas.", "Deu PT? Não, deu certo. Votei nele.",
                                                                "Como está a saúde? Melhorou. Quero 40 caixas.", "E eu ando meio ruim, viu. " + MARTA + " Mas enfim, não é nada.", RAFAEL + " " + LIA,
                                        IA_COM_SENSIVEL["email"]["corpo"]]
        codigo = ("global.window = {DADOS_FICTICIOS: {}, DESCRICOES_CONEXOES: {}};"
                  "var fs = require('fs'), js = fs.readFileSync(process.argv[1], 'utf8');"
                  "var ini = js.indexOf('  var SENSIVEL = '), fim = js.indexOf('})();', ini) + 5;"
                  "function semAcento(t) { return String(t || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase(); }"
                  "eval(js.slice(ini, fim));"
                  "var e = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));"
                  "process.stdout.write(JSON.stringify({tem: e.t.map(SENSIVEL.tem), texto: e.t.map(function (x) { return SENSIVEL.texto(x); }),"
                  "conteudo: SENSIVEL.conteudo(e.c)}));")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"t": textos, "c": IA_COM_SENSIVEL}, f, ensure_ascii=False)
        try:
            saida = subprocess.run(["node", "-e", codigo, os.path.join(apoio.RAIZ, "web", "demo", "backend-demo.js"), f.name],
                                   capture_output=True, text=True, timeout=60, check=True).stdout
        finally:
            os.unlink(f.name)
        js = json.loads(saida)
        self.assertEqual(js["tem"], [sensivel.tem_sensivel(t) for t in textos])
        self.assertEqual(js["texto"], [list(sensivel.limpar_texto(t)) for t in textos])
        self.assertEqual(js["conteudo"], list(sensivel.limpar_conteudo(copy.deepcopy(IA_COM_SENSIVEL))))


if __name__ == "__main__":
    unittest.main()


class TestAvisoAoDigitar(unittest.TestCase):
    """Usuária de teste (24/12): na revisão da reunião, nada avisava da parte pessoal antes de gravar."""

    def test_diz_so_se_tem_parte_pessoal(self):
        p = apoio.painel()
        self.assertEqual(chamar(p, "POST", "/api/pessoal", {"texto": "Ligar depois da cirurgia dela."}), (200, {"pessoal": True}))
        self.assertEqual(chamar(p, "POST", "/api/pessoal", {"texto": "Ligar na terça para fechar o pedido."}), (200, {"pessoal": False}))
        self.assertEqual(chamar(p, "POST", "/api/pessoal", {"texto": ""}), (200, {"pessoal": False}))

    def test_recusa_o_que_nao_e_texto_ou_e_grande_demais(self):
        p = apoio.painel()
        self.assertEqual(chamar(p, "POST", "/api/pessoal", {"texto": ["cirurgia"]})[0], 400)
        self.assertEqual(chamar(p, "POST", "/api/pessoal", {"texto": "a" * 10001})[0], 400)

    def test_nao_guarda_nada(self):
        p = apoio.painel()
        from servidor.registro import TABELAS
        antes = {t: p.reg.todos(t) for t in TABELAS}
        chamar(p, "POST", "/api/pessoal", {"texto": "Ela está internada."})
        self.assertEqual({t: p.reg.todos(t) for t in TABELAS}, antes)
