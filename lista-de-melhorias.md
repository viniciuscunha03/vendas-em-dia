# Lista de melhorias

O Vini define a ordem. A sessão de construção pega de cima para baixo. Propostas da descoberta só entram nesta lista depois do "sim" do Vini.

Estados: a fazer, em construção, em revisão, esperando o Vini, travada, entregue.

## Ritmo

Horário de Brasília. Fábrica nova desde 11/12 às 12h51 (decisão do Vini): uma sessão longa constrói, e o revisor, o usuário de teste e o auditor conferem. Formato antigo de 8 agentes e rodadas de 50 minutos em `arquivo/`.

| Sessão | Tipo | Janela | Fecha o dia? |
|---|---|---|---|
| 04h03 | Construção | até 07h45 | Sim: auditoria e boletim até 8h |
| até 09h | O Vini aprova ou devolve pela Sala de comando (main parado desde 09/12 às 10h36) | | |
| 10h03 | Ajustes (primeiro o que o Vini devolveu) | até 11h50 | Boletim curto até 12h |

| Agente | Situação |
|---|---|
| sessao | ativa |
| revisor | ativo |
| usuario-de-teste | ativo |
| auditor | ativo |

## Tarefas

### 15. Base de clientes que simula o CRM
- Origem: frente A, decisão do Vini em 10/12 às 12h47
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: em construção. Mudanças até as 11h de 11/12 aprovadas pelo Vini em 11/12 às 13h11. Nenhuma sobra aberta; a última (frase da base passa pelo filtro de dado sensível) foi feita em 11/12 às 11h. (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md)
- Objetivo: como não temos CRM, uma base de dados fictícia e rica, dentro do projeto, que o sistema lê como leria um CRM de verdade. Hoje 18 dos 25 clientes aparecem com "nenhum contato ainda, sem próximo passo", e os testes ficam rasos.
- O que tem: uns 30 clientes da Serra Clara, coerentes entre si, em arquivos de planilha (CSV, uma linha por cliente) em `agente-de-vendas/painel-do-vendedor/dados/crm/`: `clientes.csv` (loja, pessoa, cargo, quem decide, cidade, telefone e e-mail fictícios, segmento, porte, etapa no funil, valor em aberto), `relacionamento.csv` (o que o cliente contou e quer que lembremos: aniversário, filhos, time, hobby, data de abertura da loja, assunto a retomar; nada de dado sensível), `historico.csv` (contatos, reuniões, pedidos com data, produto, quantidade em unidades e valor) e `proximos-passos.csv` (o que fazer, quando, quem). Variedade de propósito: clientes fiéis, sumidos, novos, com reclamação, com proposta parada.
- Regras: só dados fictícios (telefone (00) 90000-xxxx, e-mail .example); o sistema e a demonstração passam a ler daí; o gerente publica uma cópia em planilha para o Vini ver e editar.
- Etapas:
  1. Estrutura dos 4 arquivos e LEIA-ME em `agente-de-vendas/painel-do-vendedor/dados/crm/` (feito 10/12)
  2. Os 30 clientes com histórico e relacionamento (feito 10/12)
  3. Servidor e demonstração leem a base; testes em `agente-de-vendas/painel-do-vendedor/testes/test_crm_planilhas.py` (feito 10/12)
  4. Revisor confere coerência, privacidade e se as telas ficaram mais vivas (feito 11/12 às 06h26: 30 clientes, nenhuma ligação quebrada, histórico até 07/12, só fictício; telas vivas a confirmar pelo Vini)

### 16. Teste de reunião com gabarito
- Origem: frente B, decisão do Vini em 10/12 às 12h47
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 15/12 às 16h02, recado na Sala; histórico no diário)
- Objetivo: testar de ponta a ponta o que acontece depois de uma reunião: transcrição, resumo, o que vai para a ficha do cliente, o lado pessoal que o cliente contou, tarefas, agenda e follow-up, comparando com um gabarito.
- Etapas:
  1. Três transcrições novas com clientes da base em `agente-de-vendas/painel-do-vendedor/reunioes/entrada/` (uma com assunto de saúde, uma bagunçada com combinado vago) (feito)
  2. Gabaritos em `cenarios/gabaritos/` (feito)
  3. Teste de verdade da usuária nas três, comparando com o gabarito (feito 11/12: Ateliê 4, Cantina 4, Boa Mesa 3)
  4. Construir o que faltou: lado pessoal a confirmar, combinado sem data vira pergunta, registrar conversa da pasta, e-mail em branco não trava (feito 11/12)
  5. Sobras: telefone e assunto a retomar na ficha; etapa sugerida para cliente sem negócio (feito 12/12)
  6. Sobras de 12/12: Pietro como segundo contato com telefone e Ligar (feito 12/12 às 10h55); prazo vencido com selo (feito); tarefa do estoque como "Nós" fica como está (decisão de 12/12: os combinados têm dois lados, Nós e Cliente, e o texto já diz "estoque")
  7. Sobras da usuária de teste em 12/12, 11h (feito 13/12, commits d893fc8 e 4a6d48a): a busca não acha o Pietro; "Combinar a entrega com o Pietro" fica até 04/12, o gabarito diz de 04/12 a 08/12; dois botões Levar para a ficha e um Confirmar tudo confundem; teste de navegador do não chamar com segundo contato e da marca limpa ao analisar de novo

### 14. Redesenho do Vendas em Dia
- Origem: pedido do Vini em 08/12 às 18h49
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 11/12 às 16h28, recado na Sala) (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md). Sobras de 28/12, sessão das 04h, esperando o Vini (aprovadas pelo revisor; usuária nota 4 no celular, 2 antes): na conferência da reunião, conversa colada sem horários diz "Não dá para conferir com a conversa colada" (a proteção fica; antes dizia "não bate, 0 de 9"), o quadro cabe no celular e cada item se lê inteiro; todas as janelinhas de opções cabem no celular, com o nome numa linha. Sobras de tela de 26/12, sessão das 10h, esperando o Vini (aprovadas pelo revisor; usuária nota 4): na revisão da reunião, "Pronto" virou "Fechar sem gravar" e "Confirmar só este" ficou em destaque; em 320 px os campos dos combinados cabem na tela.
- Objetivo: o painel inteiro com o design system novo (bloco DESIGN SYSTEM de `agente-de-vendas/painel-do-vendedor/web/estilo.css`, explicado em `agente-de-vendas/painel-do-vendedor/web/css/LEIA-ME-design.md`), tema claro e escuro, celular primeiro.
- Telas aprovadas pelo Vini em 17/12: Início, Tarefas (desde 18/12), Caixa de entrada (desde 18/12), Agenda (desde 15/12), Reuniões (desde 18/12), Clientes (desde 18/12), Funil (desde 11/12), Bem-estar (desde 15/12), Números do mês, Conexões (desde 11/12).
- Telas com mudança nova esperando o Vini: Propostas, Funil, Caixa de entrada, Tarefas, Clientes, Início, Reuniões (21/12: folha da pasta).

### 17. Descoberta de 16/12: Envio de Proposta
- Origem: pedido do Vini em 15/12 às 16h08
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (descoberta sem código, aprovada pelo revisor em 16/12 às 04h30). O Vini disse sim aos 8 itens em 17/12 às 15h44: viraram a tarefa 18.
- Objetivo: `descoberta/2026-12-16/proposta.md`, com o que construir, em ordem, e as 3 perguntas ao Vini.

### 0. Descoberta de 08/12: o que construir no painel
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (o Vini aprovou os 8 itens às 14h20 e disse não, por agora, ao estudo do WhatsApp oficial)
- Objetivo: seguir `.claude/skills/descoberta/SKILL.md` e entregar `descoberta/2026-12-08/proposta.md`, com as ideias da seção 8 do `documento-do-produto.md` como ponto de partida. O resumo da proposta vai para o Vini no fim da rodada.

Aprovadas pelo Vini em 08/12, às 14h20, na ordem da proposta (`descoberta/2026-12-08/proposta.md`).

### 7. Reunião certa
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 1 da proposta. A demonstração avisa quando a análise é de exemplo; a revisão mostra data, falantes e trechos da conversa colada; se não bater, "Confirmar tudo" fica desligado. Meta: no máximo 6 toques no celular, colando o texto.

### 8. Filtro de dado sensível no código
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 11/12 às 16h28, recado na Sala) (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md)
- Objetivo: item 2 da proposta. Descartar saúde, religião, política e afins antes de gravar a transcrição e antes de enviar à IA, e conferir de novo o que volta. Filtro em `painel/servidor/sensivel.py`, igual na demonstração; testes em `painel/testes/test_filtro_sensivel.py`.

### 9. Cliente escreveu e Respondeu? em um toque
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 3 da proposta. Marcar em um toque que o cliente escreveu (marca "à mão") e, depois do envio, "Respondeu? Sim / Não / Depois". Promessa vaga ("te retorno", "vou verificar", "estamos verificando") vira combinado com prazo.

### 10. Quem está esperando vem primeiro
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 15/12 às 16h02, recado na Sala: etapas 5 a 8 e o Abrir a próxima; etapas 1 a 4 já aprovadas em 11/12 às 16h28)
- Objetivo: item 4 da proposta. Caixa e cartão Agora ordenados pela espera em horas de expediente, mensagens seguidas num item só, número visível só para a vendedora. Primeiro configurar o horário de trabalho; alerta de atraso só depois disso. Espera marcada à mão aparece como "aproximado".
- Etapas:
  1. Conta da espera em horas de expediente, sem noite, almoço e fim de semana, servidor e demonstração iguais (feito antes de 11/12: servidor/espera.py, test_espera.py)
  2. Caixa mostra primeiro quem espera há mais tempo (feito; ordena pela mensagem sem resposta mais antiga; a tela mostra o tempo de relógio desde a tarefa 14)
  3. Mensagens seguidas num item só, "N mensagens seguidas" (feito, test_espera.py)
  4. Cartão Agora e Tarefas ordenados pela espera, com o tempo na linha (feito 11/12, sessão das 13h30)
  5. Configurar o horário de trabalho na tela (feito 12/12: Bem-estar, Mudar meu horário; testes test_horario.py e navegador_horario.py)
  6. Alerta de atraso, só depois do horário configurado (feito 12/12: quem espera 4 h ou mais do horário dela vira urgente em Tarefas; em Bem-estar, Confirmar meu horário liga o aviso; test_alerta_atraso.py)
  7. Espera marcada à mão aparece como "aproximado" (feito 12/12: em Tarefas, "Espera há cerca de 2 h" ou "menos de 1 h"; test_espera_aproximada.py)
  8. Decidir com a usuária de teste: tela mostra tempo de relógio ou horas de expediente (feito 12/12: ela escolheu os dois, "Espera há 2 dias, 2 h do seu horário", na Caixa e em Tarefas, só com o horário confirmado; Caixa marca Urgente quem passou do limite). Teste de que só a vendedora vê a espera: test_espera_so_da_vendedora.py (feito 12/12)
- Fora das etapas, aprovado pelo Vini em 15/12 às 16h02: depois do Enviar na Caixa fica a conversa enviada, com "Resposta enviada para X" e o botão "Abrir a próxima: nome", que só abre; dois toques seguidos não mandam mais o e-mail errado; o aviso com Desfazer diz de quem é. Custa um toque a mais para ir à próxima, por segurança (decisão da sessão). Revisor aprovou ad75bed e 153a3c1; usuária de teste nota 4.

### 11. Nota baixa e problema aberto viram item no Hoje
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: aprovada pelo Vini (consertos de 18/12 em 18/12 às 13h34, o resto em 17/12 às 15h45, recados na Sala); a ida ao main espera, porque o main está parado.
- Objetivo: item 5 da proposta. Nota de 0 a 6 e problema aberto viram item no Hoje com o motivo do cliente e prazo de 2 dias úteis (decisão do Vini em 15/12; antes, 48 horas de expediente). Pesquisa de nota travada no código enquanto houver problema aberto e nunca enviada sem o sim da vendedora.
- Etapas:
  1. Problema aberto vira item em Tarefas, com prazo (feito 12/12; o prazo é o da etapa 7)
  2. Nota de 0 a 6 registrada na ficha vira item com prazo (feito 12/12; o prazo é o da etapa 7)
  3. Pesquisa de nota travada no código enquanto houver problema aberto (feito 12/12, test_pesquisa_nota.py)
  4. Pesquisa de nota nunca sai sem o sim da vendedora (feito 12/12: só registra no Mandei)
  5. Teste de verdade da usuária com o cenário do detrator (cenarios/consumidor/2026-12-08-detrator-sem-resposta.md) (feito 13/12, nota 3; corrigidos na mesma sessão a ligação pela ficha e a nota baixa em Por que falar hoje; três pontos seguem nas sobras)
  6. Pedir a nota poucos dias depois da entrega (feito 13/12: de 3 a 7 dias depois do pedido atendido; data de entrega no Bling a confirmar)
  7. Prazo do problema aberto e da nota baixa em 2 dias úteis, no lugar de 48 horas de expediente (decisão do Vini em 15/12 às 16h01; feito 16/12: o dia do registro não conta, vale o dia inteiro, urgente no dia do prazo; feriado não é descontado; a ficha também diz o prazo)
- Decisões de 12/12 (sessão, o Vini pode mudar): a nota registrada à mão também conta nos 90 dias; registrar a nota não conta como último contato (a ligação feita conta); a nota não se liga sozinha a uma reclamação, porque o painel não sabe qual é.
- Feito em 17/12: Só anotar não conta como contato; a tela separa tentativa de feito; Fechar o dia diz quem ficou sem próximo passo, quais itens ficam e por quê; confirmar a reunião não apaga o próximo passo que ela não resolveu, nem dá baixa nele; Tirar, foi engano; próximo passo sem data avisa antes de salvar; depois de responder, resolver ou cumprir, a tela pergunta se aquilo resolve o próximo passo; o retorno de hoje aparece depois do problema resolvido.
- Feito em 17/12, sessão das 10h (aprovado pelo revisor): o e-mail da reunião que falta a Bia mandar diz isso, e Abrir rascunho leva à conversa do cliente certo; rascunho de outro dia avisa quais palavras de data acertar; Fechar o dia avisa à vista do que volta atrasado, não repete os urgentes e diz o item que não estava na lista; a linha do atrasado mostra o que fazer no celular; a reunião confirmada aos poucos mostra tudo o que criou, sem o aviso cobrir o botão.
- Decisão de 17/12 (sessão, o Vini pode mudar): "Montar a tabela" e "Enviar tabela" seguem como duas tarefas, porque uma reserva tempo na agenda e a outra é o envio.
- Feito em 18/12, sessão das 04h (aprovado pelo revisor): o rascunho diz quando foi a reunião ("A reunião foi ontem, 07/12") e o aviso some quando ela acerta o texto; com um campo gravado, a frase e o botão dizem Confirmar o resto, e desfazer o último campo não esquece o primeiro; no Fechar o dia cada cliente aparece uma vez só, com o nome em destaque e o que fica de cada item, sem corte no celular, abre pelo começo e conta clientes com urgente; na Caixa, a conversa com e-mail por mandar mostra o rascunho e o dia dele.

### 6. Placar do vendedor
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 15/12 às 16h02, recado na Sala). Decisão dele no mesmo recado: o tempo de resposta fica só com e-mail até o painel ler o WhatsApp. As sobras abertas abaixo seguem no ESTADO.md.
- Objetivo: item 6 da proposta de 08/12. Decisão do Vini em 08/12. O placar é do vendedor, não do dono: tempo de resposta, retornos em dia e positivação (quantos clientes da carteira compraram no mês), com a evolução por quinzena e por mês. Tirar do painel qualquer texto que diga que o dono vê os números.
- Etapas (escritas pela sessão em 13/12):
  1. Tirar do painel texto que diga que o dono vê os números (conferido 13/12: nenhum texto assim nas telas)
  2. Positivação junto de "Compraram no mês": dos clientes ativos, quantos compraram no mês, com a do mesmo período do mês passado (feito 13/12, aprovado pelo revisor)
  3. Retornos em dia: cartão "a de b" com tarefas e retornos dos clientes que venceram no mês, feitos até a data; o retorno que sai da ficha fica guardado (feito 13/12, sessão das 10h; aprovado pelo revisor depois de duas devoluções; usuária de teste nota 3)
  4. Tempo de resposta: cartão com o tempo do meio das respostas do mês, só e-mails de clientes, só no horário de trabalho (feito 13/12, sessão das 10h; aprovado pelo revisor depois de uma devolução; usuária de teste nota 3)
  5. Evolução por quinzena e por mês, na tela Números (feito 14/12: bloco "Como evoluiu", com positivação, retornos em dia e tempo de resposta; quinzena atual e 3 anteriores, mês atual e 2 anteriores; usuária de teste nota 3 antes das correções)
  6. Teste de verdade da usuária e revisão (feito 14/12: usuária de teste nota 3, depois 4; revisor aprovou a tarefa inteira; fora das etapas, a lista "Ainda não compraram no mês", sobra de 13/12)
- Regras da equipe (08/12): "cliente ativo" com uma regra só no painel e no agente; espera marcada à mão fica fora da conta do tempo de resposta.
- Decisões de 13/12 (sessão, o Vini pode mudar): a positivação usa como base os clientes ativos; o retorno do cliente conta em dia com contato no dia combinado, como em Tarefas; remarcar antes do dia não conta; tempo de resposta pela mediana ("o tempo do meio"), só e-mails de clientes. Divergência com o documento do produto: o WhatsApp não entra no tempo de resposta (o painel não lê as mensagens); o Vini decidiu em 15/12 que fica assim até o painel ler o WhatsApp.
- Decisões de 14/12 (sessão, o Vini pode mudar): a positivação de cada período usa os clientes ativos no último dia dele; os retornos de cliente de antes de 13/12 (quando começaram a ser guardados) não entram (a confirmar com dado real); sem mensagem para medir, a tela diz "Nenhuma mensagem".
- Sobras abertas (14/12): na demonstração, o tempo de resposta não tem histórico (mexer nas conversas muda a Caixa); a quinzena em curso, mais curta, ainda parece queda na tabela (a frase e a explicação ajudam; usuária nota 4); Números fica no menu Mais no celular (decisão da sessão: a barra de baixo já tem 7 abas; fica); contatos da base que simula o CRM não contam em Contatos registrados; a positivação é uma linha dentro de Compraram no mês, sem cartão próprio; as de 15/12 foram fechadas em 17/12.
- Fechadas em 14/12 (aprovadas pelo revisor): "Ver quais entraram" em Retornos em dia, com o atrasado feito depois marcado e cada um abrindo a ficha; "Ainda não compraram no mês" em Compraram no mês, a um toque da ficha; frase pronta de melhor ou pior em Como evoluiu; tarefas fictícias de outubro e novembro para o histórico de retornos.

### 12. Ficha antes de ligar
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini. De 28/12 (sessão das 04h, aprovados pelo revisor): marcar "Sem resposta" diz quando tentar de novo, em Tarefas e pela ficha (cliente parado: "Pode voltar para Tarefas a partir de DD/MM"; o resto: "Fica em Tarefas amanhã"). De 28/12, sessão das 10h (aprovado pelo revisor): a caixa do cliente na lista de Tarefas abre Respondeu ou Sem resposta, cada um com sua explicação, e quem não respondeu fica com um relógio na caixa (usuária nota 4 nas duas telas; Respondeu pela lista passou de 1 para 2 toques, porque antes gravava Respondeu sem perguntar). Sobra: a caixa vazia não mostra que ali tem o Sem resposta. Antes: esperando o Vini na sobra de 26/12, sessão das 10h (aprovada pelo revisor; usuária nota 4): depois de registrar, a tela leva ao contato novo na linha do tempo, marcado; se o registro abriu uma pergunta no alto (resolve o problema?), ela vem antes. Sobra: no computador a lista da esquerda desce junto. Nas sobras de 26/12, sessão das 04h (aprovadas pelo revisor; usuária nota 4): na ficha, a linha do tempo diz o tipo uma vez só ("Ligação" e "Você"), diz o resultado ("Ligação, respondeu", "Ligação, sem resposta") e Hoje e Ontem em vez da data; no computador a ficha não pula para outro cliente depois de registrar. Nas sobras de 24/12, sessão das 10h (aprovada pelo revisor; usuária nota 4): o Respondeu em Tarefas diz qual retorno foi cumprido e o aviso fica o tempo de ler. E nas da sessão das 04h (aprovadas pelo revisor): ao trocar o retorno, o aviso diz "Retorno de agora: X" e fica o tempo de um aviso longo; "contas" (de pagar) não conta mais como palavra de toda tarefa, só a família de contato. Antes: sobras de 23/12 e 22/12 esperando o Vini; aprovada pelo Vini em 21/12 às 14h46; a ida ao main espera (main parado). Falta a etapa 8 (Bling real).
- Objetivo: item 7 da proposta. Último pedido e giro, último combinado e problema aberto, e o que a pessoa contou (só com o sim da vendedora, com Desfazer, só como lembrete, nunca mensagem pronta).
- Regra do giro (em `agente-de-vendas/painel-do-vendedor/servidor/giro.py` e igual na demonstração): soma das quantidades do produto nos pedidos dos últimos 365 dias, dividida pelos meses de histórico (do primeiro pedido na janela até hoje, entre 1 e 12, meses sem compra contam zero). Arredonda para o inteiro; só há giro com 2 pedidos ou mais do produto.
- Etapas:
  1. Itens com quantidade no Bling simulado (feito 08/12)
  2. Dados fictícios coerentes com os cenários (feito 08/12)
  3. Último pedido com itens e giro na ficha (feito 08/12)
  4. Último combinado e problema aberto na ficha (feito 08/12)
  5. Para lembrar na conversa: o que a pessoa contou, só com o sim da vendedora (feito 11/12)
  6. Bloco Antes de ligar no topo da ficha (feito)
  7. Testes no navegador em 390 e 1280 px (feito 11/12)
  8. Ler os itens do Bling real uma vez, na implantação, contra servidor falso local (falta; depende da tarefa 1)
  9. Item antigo só com nome não quebra o giro (feito 08/12)
  10. Ajustes do Antes de ligar (feito 08/12)
  11. Pedido sem itens e quantidade "1.000" (feito 08/12)
  12. Botão Resolvido no problema aberto (feito 08/12)
  13. Combinado da Marta e data do estoque (feito 08/12)

### 13. Fechar o dia mostrando o que foi resolvido
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 8 da proposta. O fechamento mostra o que a vendedora resolveu no dia; de manhã o Hoje mostra uma primeira coisa só.

### 5. Cenários fictícios dos clientes
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (08/12, 16h: três cenários de cada; o terceiro da Marta é `cenarios/lojista/2026-12-08-pedido-acima-do-giro.md` e o do consumidor `cenarios/consumidor/2026-12-08-detrator-sem-resposta.md`; só cenário, não vai ao main sozinho)
- Objetivo: pelo menos três cenários de cada um em `cenarios/`, com as armadilhas (dado sensível dito de passagem, combinado com prazo, pedido acima do giro, detrator, mensagens sem resposta). Servem de base para testar as próximas tarefas.

### 2. Reuniões na barra de baixo do celular
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: "Reuniões" acessível em um toque no celular, sem piorar as outras abas.

### 4. Sala de comando: melhoria contínua
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini nas etapas 37 e 36. Etapa 37 (28/12, sessão das 04h, aprovada pelo revisor na segunda revisão; Sala atualizada): a falha conhecida do ambiente (uma só) não pinta o selo de vermelho e aparece à parte em Testes hoje. Etapa 36 (27/12, sessão das 04h, aprovada pelo revisor depois de duas devoluções; Sala atualizada): tarefa em construção com uma parte esperando você ganha o cartão "Aprovar a parte pronta", que diz o que está pronto ("Etapas 8 e 4") e grava um recado próprio, que não vale para a tarefa inteira; a nota da usuária de teste vem também do registro; na aba Tarefas, essa tarefa fica em Esperando você. Esperando o Vini na etapa 35 (26/12, sessão das 10h, aprovada pelo revisor; Sala atualizada às 10h25): trabalho sem número de tarefa não aparece mais como a tarefa 0; aprovação do revisor sem tarefa vira aviso no topo; recados lidos dos mais novos (ordem no banco real a confirmar). Esperando o Vini na etapa 29 (26/12, sessão das 04h, aprovada pelo revisor; Sala atualizada às 04h56): o cartão Aprovar de cada tarefa diz quantas mudanças o revisor aprovou desde o seu último sim e de quando. Esperando o Vini na sobra de 23/12 (sessão das 04h, aprovada pelo revisor; Sala atualizada às 06h20): semana sem commit diz "nenhum commit nos últimos 7 dias" em vez de "não consegui ler". Esperando o Vini na etapa 23 (22/12, sessão das 04h, aprovada pelo revisor; Sala atualizada às 06h00): a Gestão marca a conferir a tela cujo arquivo mudou num commit da semana, e o rodapé diz de onde leu. Antes: aprovada pelo Vini em 21/12 às 14h47 (etapas 1 a 22, 24, 26 e sobras da 20); a ida ao main espera, porque o main está parado. A confirmar no navegador do Vini: o conector GitHub dele tem get_commit. 25, 27, 28, 30 a 34, 37 e 38 a fazer.
- Objetivo: a Sala de comando (`sala-de-comando/`, ver o LEIA-ME de lá) é o painel do Vini: o que espera por ele, o que cada um está fazendo, quanto falta, com pouco texto e sempre verdade. O revisor acrescenta aqui as etapas que sugerir.
- Decisões que valem: visual com carinhas dos agentes só com pedido do Vini (maquete com 2 estilos); registro não é dividido por dia (as tarefas agendadas gravam em `diario/registro.jsonl`).
- Etapas:
  1. Gestão, Telas do produto: ler a situação das telas de uma linha fixa na tarefa 14 e testar com a lista real (feito 12/12)
  2. Plano de rodada anterior diz de quando é, ou some (feito 12/12: vem do Próximo objetivo do ESTADO.md, com a hora)
  3. Trocar "58 entregas hoje" por algo verdadeiro, que não conte trechos (feito 12/12: saiu)
  4. Uma linha do revisor no registro por revisão entregue (sugestão do revisor em 12/12, 07h05) (feito: regra da skill sessao-de-construcao desde 13/12; conferido no registro de 14/12)
  5. A Sala marcar como "a conferir" uma hora do ESTADO.md que esteja no futuro (sugestão do revisor em 12/12, 07h05) (feito 14/12, teste_sala.py)
  6. Esperando você mostrar também a etapa esperando o Vini de tarefa em construção, como a tarefa 6 etapa 2 (sugestão do revisor em 13/12, 06h40) (feito 14/12 pela regra de escrita: a Sala lê o primeiro estado escrito, então tarefa com etapa esperando o Vini começa o Estado por "esperando o Vini nas etapas ...", como as tarefas 4 e 10)
  7. Gestão, Telas do produto: marcar como mudança nova a tela de tarefa esperando o Vini, pelo campo tela do registro (Tarefas, Clientes, Reuniões e Números do mês em 13/12) (sugestão do revisor em 13/12, 06h40) (feito 14/12 pela linha fixa "Telas com mudança nova esperando o Vini" da tarefa 14, que a Sala já lê; a sessão atualiza a linha quando muda tela)
  8. Cartão do agente avisar "sem anotação desde HH:MM" quando houver commit mais novo que a última linha dele no registro (sugestão do revisor em 13/12, 06h40) (feito 14/12, só no cartão da sessão, que é quem faz commit; teste_sala.py)
  9. Gestão conferir a linha "Telas com mudança nova esperando o Vini" contra o campo tela do registro e marcar a diferença, para a Sala não mentir se a sessão esquecer a linha (sugestão do revisor em 14/12, 05h17) (feito 14/12: tela mexida pela sessão depois da aprovação e fora da linha fica "fora da lista: a conferir"; teste_sala.py)
  10. Esperando você ler também as "Perguntas ao Vini" do ESTADO.md (sugestão do revisor em 14/12, 06h38) (feito 14/12, teste_sala.py)
  11. Minutos do registro contarem só o trabalho do agente em cada chamada, não a espera pela correção; a Sala marcar "a conferir" trecho do revisor acima de 10 minutos (sugestão do revisor em 14/12, 06h38) (feito 15/12: marca o trecho que passa por cima de uma devolução, e não todo trecho acima de 10 minutos, porque revisão de verdade passou disso; teste_sala.py)
  12. A Sala marcar "a conferir" quando o registro de hoje tiver linha sem número de tarefa (sugestão do revisor em 14/12, 06h38) (feito 14/12, só para a sessão, ao lado de "tarefas andaram"; teste_sala.py)
  13. A Sala avisar quando uma linha de nota da usuária no diário não foi entendida (sugestão do revisor em 15/12, 07h36) (feito 15/12, teste_sala.py; avisa também nome de tela que não conhece)
  14. A Sala ler a data de aprovação de cada tela, como em "Funil (desde 11/12)" (sugestão do revisor em 16/12, 04h40) (feito 16/12, teste_sala.py)
  15. Pergunta com três opções virar três botões, e pergunta já respondida não voltar (sugestão do revisor em 16/12, 04h40) (feito 16/12, teste_sala.py: só a proposta mais nova pergunta, então pergunta antiga ainda aberta precisa estar no ESTADO.md)
  16. Teste que falhou e passou depois, na mesma tarefa, não aparecer como falhando (sugestão do revisor em 17/12, 07h31) (feito 17/12, teste_sala.py)
  17. Tirar a barra 0% de quem não tem etapas (sugestão do revisor em 17/12, 07h31) (feito 17/12, teste_sala.py)
  18. Avisar minuto negativo e nome de agente que não existe no registro (sugestão do revisor em 17/12, 07h31) (feito 17/12, teste_sala.py)
  19. Pergunta respondida por recado na Sala sai de Esperando você, mesmo que o diário não marque a resposta (sugestão do revisor em 18/12, 07h01) (feito 18/12: conferido com os 42 recados reais, as duas perguntas respondidas já não aparecem; sem mudança de código; a confirmar no navegador do Vini)
  20. Fora de rodada aberta, o topo diz "Rodada fechada às HH:MM", e não "em andamento" (sugestão do revisor em 18/12, 07h01) (feito 18/12, 547ded3: commit "Fechamento" depois do começo da rodada viva muda o topo para "Rodada fechada às HH:MM". Sobras fechadas em 19/12, bca5426, aprovado às 06h30: fechada, a linha de baixo diz a próxima rodada e o botão vira Ver a sessão; os cartões não ficam Trabalhando, porque a linha de fechamento tem fim)
  21. O andamento da tarefa vem das etapas marcadas na lista, e não do número que o agente escreveu no registro (sugestão do revisor em 18/12, 07h01) (feito 18/12, d0b3dc0: conta "feito", "feita", "pronto" ou [x], e não conta etapa com "Falta"; sem marca, vale o registro; a janela marca a etapa onde está, com a data; "Etapas (...)" com parênteses passou a ser lido. Ponto fraco do revisor: a etapa feita mostra a data, não mais quem fez)
  22. A Gestão lista a tela Propostas (feito 19/12, d080544, aprovado pelo revisor às 05h55; Sala atualizada às 05h56)
  23. Marcar "a conferir" quando um commit do dia muda os arquivos de uma tela, e não só pelo campo tela do registro (sugestão do revisor em 19/12, 05h55) (feito 22/12, 347926a, 5ce43a6 e 15599bd, aprovado pelo revisor às 06h00: o Vini disse sim em 21/12; get_commit declarado; lê até 150 commits da semana e diz de onde leu)
  24. Avisar no cartão do agente quando ele não gravou as etapas no dia, em vez de não mostrar barra (sugestão do revisor em 19/12, 05h55) (feito 19/12, 261b82e, aprovado às 06h50: "Trabalhou nesta rodada, sem etapas no registro"; Sala atualizada às 06h50)
  25. Nas capturas de teste, trocar "Dados reais do repositório" por "Dados de teste" (sugestão do revisor em 19/12, 05h55)
  26. Rodada fechada e sem próxima agendada: a linha de baixo volta a dizer "Começou às"; escrever "Sem rodada agendada" (sugestão do revisor em 19/12, 06h30) (feito 19/12, eb0fb71, aprovado às 06h45; Sala atualizada às 06h44)
  27. Esperando você mostra toda tarefa que o ESTADO.md lista em "Esperando o Vini", mesmo que o Estado na lista comece por outra coisa; lista e ESTADO diferentes viram "a conferir" (sugestão do revisor na supervisão de 20/12)
  28. Com mais de 3 perguntas, ficar com as 3 mais novas e tirar as da descoberta que o Vini já decidiu (sugestão do revisor, 20/12)
  29. No cartão Aprovar de cada tarefa, uma linha com o que é novo e de qual sessão ("3 mudanças de 20/12, 2 de 19/12") (sugestão do revisor, 20/12) (feito 26/12, 439f0d4 e beec302, aprovado pelo revisor às 04h56; Sala atualizada às 04h56)
  30. Na Gestão, a nota da vendedora de cada tela vem também do registro (campo tela e "nota N" da usuária de teste), para não ficar a nota velha quando o diário não tem a seção de notas: hoje Tarefas mostra 2 de 18/12 e a nota de 21/12 foi 4 (sugestão do revisor na supervisão de 21/12)
  31. Visão geral mostra o que o Vini aprovou e não foi feito (lido do ESTADO.md, como a fábrica nova no main), com os dias de espera (sugestão do revisor na supervisão de 22/12)
  32. Ler os commits da semana pelo filtro de data, ou subir o teto, para o aviso "o resto, só pelo registro" só aparecer quando faltar commit de verdade (sugestão do revisor, 22/12)
  33. Mostrar ao lado de cada sobra a data em que foi escrita, para a sobra velha ou já feita aparecer (sugestão do revisor, 22/12)
  34. Quando o ESTADO.md for mais velho que a última linha do registro, o topo diz "Resumo do ESTADO de DD/MM, há trabalho mais novo" (sugestão do revisor na supervisão de 25/12)
  35. Linha do registro sem tarefa não vira a tarefa 0; aprovação do revisor sem tarefa aparece como aviso no cartão; os recados da Sala são lidos do mais novo para o mais antigo (hoje pega os 300 mais antigos) (sugestão do revisor na supervisão de 26/12) (feito 26/12, 687b7c4 e fe80a0c, aprovado pelo revisor às 10h25; Sala atualizada às 10h25)
  36. Tarefa em construção com parte esperando o Vini (como a 1) ganha cartão em Esperando você; as notas da usuária de teste vêm também do registro (sugestão do revisor na supervisão de 26/12) (feito 27/12: 4b7424e, c4b0fe5, b5fd070, 7da49e8; o sim da parte tem recado próprio, "Aprovado pelo Vini: parte pronta da tarefa N")
  37. (feita 28/12, esperando o Vini) O selo Testes falhando separa a falha do ambiente (a do [workbook-note] no agente-de-vendas) da falha de verdade (sugestão do revisor na supervisão de 27/12)
  38. Nas capturas do teste da Sala, a faixa diz Dados de teste, e não Dados reais (sugestão do revisor na supervisão de 27/12)
  39. Linha do registro sem etapas: o cartão do agente diz "sem etapas gravadas" no lugar da barra vazia, e o topo diz quem não gravou (sugestão do revisor na supervisão de 28/12)
  40. "Trabalhando" só quando a última linha do agente tem menos de 30 minutos; depois, "Parado desde HH:MM" (sugestão do revisor, 28/12)
  41. Devolução escrita dentro de uma linha de resposta ("Aprovei X; devolvi Y") também conta nas Devoluções (sugestão do revisor, 28/12)

### 18. Envio de Proposta
- Origem: descoberta de 16/12 (`descoberta/2026-12-16/proposta.md`); o Vini disse sim aos 8 itens em 17/12 às 15h44 (recado na Sala)
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini. De 29/12 (sessão das 04h, aprovado pelo revisor na terceira volta; usuária nota 4 no celular e no computador): mudar as datas pelo teclado não tira mais o cursor do campo; 31 de fevereiro volta a data de antes e a frase diz qual; a Vale até além de 60 dias avisa junto da data, com o último dia aceito; o erro dos 60 dias marca o campo; mudar a data tira o verde de guardado; frete todo marcado não perde a marca quando a conta se refaz. De 28/12 (sessão das 04h, aprovados pelo revisor; usuária nota 4 a 5): a janelinha de Propostas cabe no celular e "Ver a resposta" fica numa linha; "Rascunho guardado. Nada foi enviado." aparece no pé, em verde, e não cobre a data; data impossível diz o campo ("Vale até: data inválida.") e não some ao guardar. Sobras: (1) datas em mm/dd/aaaa no navegador de teste (a confirmar no celular); (0) a data que voltou depois de 31/02 fica com borda e frase vermelhas mesmo estando certa; a frase vermelha fica no pé, longe da data. De 27/12 (sessão das 10h, aprovados pelo revisor; usuária nota 4): tocar no pé sem guardar refaz o total na hora; em Propostas, quem respondeu diz quando ("Respondeu ontem, 19:02", numa linha no celular) e a janelinha ganha Ver a resposta, que abre o e-mail na Caixa (ler a resposta: de 4 para 2 toques). De 27/12 (sessão das 04h, aprovados pelo revisor; usuária nota 4 no celular e no computador): Enter na quantidade e no frete deixa o número como a conta entendeu (007 vira 7, 45 vira 45,00); o erro ao guardar aparece no pé, à vista no celular, diz o produto (ou "Frete inválido"), e o campo recusado fica marcado com o cursor nele; corrigir tira a marca na hora. De 26/12 (sessão das 04h, aprovados pelo revisor): o topo de Propostas conta só propostas ("3 propostas: 1 para terminar, 2 com resposta do cliente"; usuária nota 4). De 25/12 (sessão das 04h, aprovados pelo revisor): frete muda o total ao digitar; um toque em Guardar já guarda com o cursor em qualquer campo; tocar de um campo no outro não perde o que ela digita; produto acrescentado já põe o cursor na quantidade; reaberta diz quando saiu ("enviada e aceita em 07/12"); Funil diz "Nesta etapa desde hoje"; ficha diz "Você" no que ela registrou. Antes: sobras de 24/12, 23/12 e 22/12 esperando o Vini (histórico no diário); aprovada pelo Vini em 21/12 (etapas 1 a 7), ida ao main espera (main parado). Falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono na fila). Sobras: (3) aviso de pedido mínimo ainda aparece ao acrescentar; (0) a linha não diz por onde o cliente respondeu; no computador, depois de "Você mudou a proposta", a caixa do frete fica atrás da barra do Total até rolar. Lugar na lista: antes da tarefa 1 (decisão do Vini em 18/12).
- Objetivo: a Bia monta, envia e acompanha a proposta dentro do painel, e o painel sabe o que foi enviado.
- Limites aceitos pela sessão (21/12, com o revisor): "Pix 7d9f abcd" no pagamento passa (é pedaço de chave: 7d9fabcd tem só 2 números, a regra pede 3); com negócio de valor zero e cliente com dois negócios, o teto do valor final pode vir da última proposta do outro negócio.
- Decisões do Vini (17/12, recados na Sala): a proposta é montada no painel, não no Bling; a Bia pode dar desconto até um teto do dono, e acima dele o dono decide.
- Etapas (os 8 itens da proposta, na ordem dela):
  1. Montar a proposta na ficha: itens, quantidade, preço da tabela fictícia com data, frete, total, chegada, pagamento e validade, com rascunho; nada sai sem o sim dela (grande, em 3 partes). Parte 1 feita em 18/12: a conta (`painel/servidor/proposta.py`, tabela de preços no Bling simulado, pedido mínimo fictício de R$ 300,00, test_proposta.py). Parte 2 feita em 18/12: botão Montar proposta na ficha (Continuar a proposta quando há rascunho), tela `#/proposta/N`, rascunho guardado, servidor e demonstração iguais, navegador_proposta.py. Parte 3 feita em 18/12: chegada, pagamento (sem documento, telefone, e-mail ou chave Pix) e validade de até 60 dias (decisão da sessão, aceita pelo revisor); o texto do cliente aparece só com tudo certo, e proposta vencida pede revisão. Levar para o e-mail feito em 18/12: conversa nova "Proposta Serra Clara" na Caixa, como rascunho; levar de novo troca o texto que não saiu; Desfazer tira. Falta: WhatsApp; desconto até o teto do dono (pergunta ao Vini); o rascunho entrar no pedido de exclusão do cliente quando o painel tiver um. Sobras de 18/12 fechadas em 19/12 (edcb572, aprovado pelo revisor às 05h00): frete em branco fica A definir e trava, 0 diz grátis; validade antes da chegada avisa junto das datas. O texto lembrar a entrega atrasada da Aurora passa para a etapa 7 (decisão da sessão). Sobra da usuária fechada em 19/12 (970ace9, 6c7d443, 19e1978, aprovado às 05h49): a proposta começa pelo último pedido (Rita: 2 produtos, não 10), e o aviso de giro não aparece para quantidade que o cliente já comprou de uma vez. Pagamento recusa chave Pix aleatória inteira ou em pedaço (18/12, 8c8511c, aprovado pelo revisor às 11h11); sobra fechada em 19/12 às 11h (f07524e, esperando o Vini): "abcdef12-3456" e a chave em pedaços separados por espaço também travam; prazos como "30dd 60dd 90dd" e "1a parcela" passam
  2. Enviou, o painel sabe: entra no Funil com o valor certo e quem já respondeu nunca aparece como cobrar (feito 18/12: negócio aberto, ou um novo, vai para Proposta enviada com o total do e-mail que saiu; a ficha diz "Proposta de R$ X enviada em DD/MM"; a Caixa não pergunta do próximo passo; Desfazer volta tudo. O "quem já respondeu" fica com a etapa 3. Sobra fechada em 19/12: guardar depois de levar ao e-mail conta como proposta nova, mesmo no mesmo minuto, e a Caixa avisa para levar de novo. Sobra fechada em 19/12 às 10h, esperando o Vini: o texto mudado à mão na Caixa fica guardado, e ao levar de novo a frase inteira dela volta num toque)
  3. Acompanhamento com limite: feito 18/12 em três partes (esperando o Vini). Quem respondeu depois da proposta não é cobrado; lembra aos 7 dias da proposta ou da última cobrança, ou uma vez até 2 dias antes de vencer; no máximo 3 cobranças (uma por dia), a segunda e a terceira pedindo uma novidade; depois pergunta "Encerrar a proposta?" (Encerrar ou Esperar mais, que volta em 7 dias); vencida só Rever ou Encerrar. A caixa de toda linha de proposta abre as saídas, nunca marca sozinha (51b6adc, b30a20c, 78d832a; aprovado pelo revisor às 10h36 na terceira revisão; usuária de teste nota 4). Decisões da sessão: Respondeu pela caixa passou de 1 para 2 toques, porque 1 toque fazia a proposta sumir sem querer; a tela diz "uma semana" com o prazo padrão. A ficha diz "enviada em DD/MM, encerrada em DD/MM" (60a78ca, 719ae33; aprovado às 11h20). Sobra fechada em 19/12 (686d813, 3f1b039, aprovado às 06h21): enviada, a ficha diz Proposta enviada e não Parado; quem já compra ou está em retomada não muda. Limite conhecido: a ficha segue dizendo Nenhum próximo passo depois do envio (a cobrança vem sozinha em Tarefas aos 7 dias). Sobras: encerrar não conta no Feito do dia (fechada em 19/12: conta); com dois negócios do mesmo cliente, a ficha pode deixar de dizer encerrada (revisor); o roteiro de navegador não toca na caixa da linha juntada (revisor); resposta no mesmo dia, antes do envio, não conta mais (19/12); test_proposta_cobrar depende dos números 12 e 13 dos dados
  4. Propostas em aberto numa lista só (feito 19/12, esperando o Vini; 04d92cd, 97c9623, fe7c15e, aprovado pelo revisor às 04h35 na terceira revisão). Decisão do Vini (18/12, 14h29): tela Propostas no menu (lateral do computador; no celular, no Mais) com Nova proposta (busca o cliente pelo nome) e as em aberto em três grupos: para terminar, o cliente respondeu, esperando o cliente; Enviar proposta no Funil (Novo contato e Em conversa); Montar proposta na Caixa quando o cliente pede orçamento, e a proposta enviada tira esse e-mail de Responder. A montagem volta para a tela de onde veio. Sobra: quem ainda não é cliente (Compras Loja Flor) não recebe proposta; pergunta ao Vini.
  5. Quantidade pelo giro: só avisa, nunca muda o número (feito 18/12: acima de 3 vezes o giro mensal, decisão da sessão; "1.000 é 10 vezes o que o cliente gira: 100 por mês")
  6. Aceita ou recusada, com motivo em um toque e valor final (feito 19/12, esperando o Vini; 84b70b8, 802535b, b1191e0, aprovado pelo revisor às 05h36 na segunda revisão). Em Propostas, tocar na proposta enviada abre Aceitou, Recusou e Ver a ficha (a ficha passou de 1 para 2 toques, em troca de resolver sem sair da tela); na lista do dia, a cobrança tem Aceitou e Recusou. Aceita: valor final (em branco, o da proposta; até 3 vezes o valor dela). Recusada: Preço, Prazo de entrega, Comprou de outro, Não precisa agora ou Sem resposta. A ficha diz o resultado; a etapa do cliente acompanha; o passo de cobrar a proposta sai; conta no Feito do dia. Limites conhecidos (revisor): negócio de valor zero fica sem teto; recusada põe Parado mesmo quem nunca comprou; passo com a palavra tabela, proposta ou orçamento sai; linha do dia dividida com outro motivo fica toda feita.
  7. Mensagem pronta que lê a história do cliente (feito 19/12, esperando o Vini; ece4db1, 773ad32, aprovado pelo revisor às 06h14 na segunda revisão). Sem sugestão do assistente, a mensagem do WhatsApp com problema aberto pede desculpa e propõe resolver, sem copiar a nota da vendedora (a nota aparece inteira só como base); com proposta sem resposta, lembra a proposta pela oferta (ajustar quantidade, prazo ou frete) e até quando vale, e muda da segunda cobrança em diante. Limites: "pedido" mesmo quando o problema é de outro tipo; a terceira cobrança repete a segunda.
     Esperando o Vini (20/12, sessão das 10h, aprovado pelo revisor): no WhatsApp não há como marcar "sem resposta" na cobrança da proposta, e não precisa. Ao tocar em Mandei, o aviso diz qual cobrança foi e o que acontece se o cliente não responder (Tarefas lembra de cobrar no dia certo, pergunta se encerra depois da terceira ou pede para rever a vencida). Nenhum botão novo. Usuária de teste: nota 4.
  8. Preço e estoque do Bling, só leitura (depende da tarefa 1 e da conta de teste)

### 1. Juntar o painel ao agente de vendas com a trava do modo protegido
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: em construção. Etapa 8 esperando o Vini (21/12, sessão das 04h, aprovada pelo revisor): a conversa crua das reuniões fica em `privado/reunioes-entrada/`, dentro da trava; a folha diz onde fica a pasta no computador, com Copiar o caminho (usuária de teste: nota 4). Etapa 4 esperando o Vini (20/12, sessão das 10h, aprovada pelo revisor). Etapas 1, 2, 7 e a primeira parte da 5 aprovadas pelo Vini (17/12 e 18/12; a ida ao main espera). Etapa 3 decidida pelo Vini em 18/12 (tela Tarefas). O resto da 5 travado num settings.json que a sessão não pode tocar. A 6 não começou.
- Objetivo: o `painel/` passa a fazer parte do `agente-de-vendas/` como uma coisa só, e o agente de IA fica proibido de ler o banco local e a pasta privada do painel (mesma trava do modo protegido).
- Etapas (escritas pela sessão em 17/12, sem mudar nenhum settings.json):
  1. O registro e as transcrições já ligadas moram em `painel/privado/`; a trava do agente só cobre essa pasta quando o painel estiver dentro dele (etapa 4); o da versão antiga muda de lugar sozinho (feito 17/12, test_protegido.py)
  2. O nome, o telefone e o e-mail do cliente que o painel reconhece saem do pedido de análise antes de ir para o assistente, e voltam aqui no computador; também o telefone falado de dois em dois ou com pontos e o nome curto em minúsculas (feito 17/12, test_protegido.py)
  3. Decidir qual tela do dia fica (feito: o Vini escolheu a tela Tarefas do painel em 18/12, recado na Sala)
  4. Mudar a pasta `painel/` para dentro do `agente-de-vendas/` e ajustar caminhos, testes, Sala e demonstração (feito 20/12: `agente-de-vendas/painel-do-vendedor/`, esperando o Vini). Resumo para a aprovação: o painel do vendedor agora fica dentro da pasta do agente de vendas, e a trava que impede o assistente de ler a pasta privada passa a proteger o registro e as conversas do painel. A conversa crua ainda não ligada a uma reunião fica fora da trava (etapa 8). Quem já usava o painel move a pasta antiga `painel/privado/` uma vez. Todos os testes passam.
  5. O agente responde aos pedidos de análise do painel (skill pos-reuniao e leitor-de-reunioes), usando as marcas no lugar dos nomes (primeira parte feita 18/12: `agente-de-vendas/scripts/painel_analise.py` confere e só grava resposta certa, test_painel_analise.py e teste de ponta a ponta em test_protegido.py. Falta: liberar o programa no `.claude/settings.json` do agente, pergunta ao Vini, e citar na skill pos-reuniao; depende também da etapa 4)
  6. O painel lê os pedidos que o agente já baixa do Bling em modo protegido (`dados/pedidos/`), no lugar dos simulados; liga com a etapa 8 da tarefa 12
  7. Um número só para cliente ativo: ativo há menos de 60 dias, parado há 60 ou mais, no painel e no agente (feito 17/12, test_cliente_ativo.py)
  8. (feito 21/12, esperando o Vini; 8700c04, 64c0dac, 74bae6e) Levar a pasta de entrada das conversas (`reunioes/entrada/`) para dentro de `privado/`, para a conversa crua também ficar na trava (limite achado pelo revisor em 20/12). Plano: as 5 conversas fictícias de teste saem da entrada para uma pasta de exemplos fora de `privado/` (que não vai ao Git) e os testes e a demonstração leem de lá; o servidor (`servidor/reunioes.py`) e a tela ("Já está na pasta") passam a usar `privado/reunioes-entrada/`; a pasta antiga muda de lugar sozinha, como em `servidor/locais.py`; depois, tirar a frase de limite do `agente-de-vendas/CLAUDE.md` e do `privado/LEIA-ME.md`

### 3. Conectar o Google em conta de teste (Agenda primeiro, depois envio de e-mail)
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1; o primeiro uso real depende do Vini seguir agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md)
- Objetivo: adaptador real de Google Agenda e de envio pelo Gmail, testado contra servidor falso, com o passo a passo de autorização para o Vini fazer numa conta de teste.
- Resposta do Vini (08/12, 14h14): usar a conta boletobom.boletopago@gmail.com. É Gmail comum, não Workspace: o app fica como "Externo" em modo de teste, e a autorização expira a cada 7 dias (ver painel/docs/conexoes.md). Quem autoriza é o Vini; nenhuma senha ou token entra no repositório.

### 19. Texto livre sem dado sensível
- Origem: achado do revisor em 22/12, sessão das 04h (limite 8 do agente-de-vendas/CLAUDE.md: dado pessoal sensível de cliente não é gravado). Lugar na lista: o Vini decide; por ser de privacidade, a sessão seguiu nela no mesmo dia.
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini. De 28/12, sessão das 10h (aprovado pelo revisor; usuária nota 4 em 390x667 e 5 em 844): no topo da conversa do celular o "Espera há" fica na linha do assunto, com os selos separados, e em tela baixa o pedido da cliente volta a caber acima da caixa da resposta (o teste do e-mail pessoal falhava em 390x667 desde a sessão das 04h). De 28/12 (sessão das 04h, aprovados pelo revisor): o filtro tira a frase de parente no hospital, UTI, UPA ou emergência ("a mãe dela no hospital"; sobra de idade 4 fechada), sem tirar entrega, venda ou profissão no hospital; na Caixa do celular, o assunto e o "Espera há" ficam no topo fixo e as abas cabem em 320 px, com 44 px ou mais (sobra de idade 3 fechada; usuária nota 5 em 390x844, 4 em 667). De 27/12 (sessão das 10h, aprovado pelo revisor): os testes da mensagem alta e do Abrir a próxima conferem que o Enviar envia depois, com um toque. De 27/12 (sessão das 04h, aprovados pelo revisor; usuária nota 4): na Caixa no computador, depois do Enviar, o aviso fica na conversa e não cobre o Abrir a próxima; o foco vai para a conversa enviada, com nome para o leitor de tela; o pulo ao abrir uma conversa era do clique automático do teste, não da tela. De 26/12 (sessão das 04h, aprovado pelo revisor na segunda revisão; usuária nota 4): na Caixa, em celular de tela baixa, a caixa da resposta mostra pelo menos 5 linhas inteiras da sugestão. De 25/12 (sessão das 10h, aprovado pelo revisor na quarta revisão, 2f31e5f; usuária de teste nota 4): na revisão da reunião, enquanto ela digita, o painel avisa junto do campo que há parte pessoal: no resumo, no que o cliente quer e nas objeções "sai ao gravar"; no combinado e na próxima tarefa "tire antes de gravar"; com a recusa na tela fica um recado só; no celular o aviso fica acima do pé fixo. De 25/12 (sessão das 04h): Caixa com mensagem longa e Enviar à vista em tela baixa; resumo corrigido entra como dela. Antes: etapas 1 a 6, 8 e 9 e partes da 7 esperando o Vini (histórico no diário). Travada na 7: "clientes diabéticos" e cortar só a parte pessoal da frase afrouxam o filtro: perguntas ao Vini no ESTADO. Sobras: (0) abaixo de 580 px de altura o Enviar pode ficar fora da tela (decisão: ler o pedido vem primeiro); cada erro ao gravar refaz uma conferência por campo (aceitável com conectores simulados).
- Objetivo: o que ela escreve sobre o cliente e o painel guarda passa pelo filtro de dado sensível que já existe; a mensagem que ela envia ao cliente segue inteira, só a cópia guardada perde a parte pessoal, e ela é avisada.
- Etapas:
  1. Registrar contato e Anotar a conversa tiram a parte pessoal e avisam (feito 22/12, 2f35e23)
  2. Próximo passo e nome da tarefa com dado sensível são recusados, com o pedido de tirar a parte pessoal (feito 22/12, f1c2a3d)
  3. Mandei no WhatsApp: a cópia guardada na ficha perde a parte pessoal (feito 22/12, 87dc1c9)
  4. Pedido da nota e e-mail (feito 22/12, 35e06cb e 3ea8ecc): o e-mail sai e fica inteiro no Gmail; a cópia do painel (Caixa e ficha) perde a parte pessoal; o pedido de orçamento é visto no e-mail inteiro; a Caixa avisa que o inteiro está no Gmail. Sobras fechadas em 23/12, sessão das 10h (56077c6, 33c26c5, e37b6fa, 2a00bef, dfc6458, aprovados): o registro de e-mail guardado inteiro perde a parte pessoal na leitura seguinte, também com mais de 60 dias; o e-mail da Camila na demonstração mostra o caso; a linha vira "Aviso do painel", antes do texto da cliente, e no celular a mensagem dela abre à vista (usuária de teste: nota 4)
  5. Título e local de evento na Agenda (feito 22/12, b62af38, 449baab, 9916c20): criar ou mudar com parte pessoal é recusado, e o aviso aparece junto do campo; evento da Agenda dela fica inteiro lá e a cópia perde a parte pessoal ("Compromisso pessoal" quando era todo pessoal); convite não sai com parte pessoal no título ou no local
  6. Combinados e tarefas criados de reunião ou sugestão (feito 23/12, 4b609b3, 75835f5, adb36ea): o que volta da IA já era filtrado; o que ela edita também passa: resumo, o que quer e objeções perdem só a frase, e a tela Reunião registrada diz; combinado (vira tarefa e evento) e próxima tarefa com parte pessoal são recusados, com o número do combinado marcado e com foco (usuária de teste: nota 3, depois 4)
  7. Calibrar o filtro (parte da promessa feita 23/12, a9cbfe7: a promessa é vista no texto inteiro e o combinado fica "o que prometeu no WhatsApp" quando a frase é pessoal): "clientes diabéticos" (linha diet) é negócio e hoje sai; "O filho dela está internado, ligar semana que vem" perde o "ligar semana que vem" (cortar só a parte pessoal da frase); promessa dita numa frase com termo sensível não vira mais combinado, no WhatsApp e no e-mail; dois e-mails que só mudam na parte pessoal são barrados como iguais (auditor e revisor, 22/12)
  8. Telefone do cliente novo que forma um CPF é recusado; com o DDD entre parênteses no começo passa (feito 22/12, bdee93c, f9f957c, 86aebaf). Sobra da usuária de teste fechada em 23/12 (987498e, 31f1485, aprovados; nota 4): o aviso fica logo abaixo do Telefone, marcado e com foco
  9. CPF e CNPJ em texto livre (feito 23/12, 6492240, d285619): o que ela digita já era recusado; o que chega de fora (e-mail e assunto, conversa de reunião, Agenda, resposta da IA) troca o número por "[documento descartado]" e mantém o resto, com a regra do agente (inclusive "CPF" escrito ao lado) e parece_cpf para 11 números seguidos. Limites aceitos: código de produto de 14 números vira a marca; depois da palavra CPF, um número logo em seguida também sai
