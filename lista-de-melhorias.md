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
- O que tem: uns 30 clientes da Serra Clara, coerentes entre si, em arquivos de planilha (CSV, uma linha por cliente) em `painel/dados/crm/`: `clientes.csv` (loja, pessoa, cargo, quem decide, cidade, telefone e e-mail fictícios, segmento, porte, etapa no funil, valor em aberto), `relacionamento.csv` (o que o cliente contou e quer que lembremos: aniversário, filhos, time, hobby, data de abertura da loja, assunto a retomar; nada de dado sensível), `historico.csv` (contatos, reuniões, pedidos com data, produto, quantidade em unidades e valor) e `proximos-passos.csv` (o que fazer, quando, quem). Variedade de propósito: clientes fiéis, sumidos, novos, com reclamação, com proposta parada.
- Regras: só dados fictícios (telefone (00) 90000-xxxx, e-mail .example); o sistema e a demonstração passam a ler daí; o gerente publica uma cópia em planilha para o Vini ver e editar.
- Etapas:
  1. Estrutura dos 4 arquivos e LEIA-ME em `painel/dados/crm/` (feito 10/12)
  2. Os 30 clientes com histórico e relacionamento (feito 10/12)
  3. Servidor e demonstração leem a base; testes em `painel/testes/test_crm_planilhas.py` (feito 10/12)
  4. Revisor confere coerência, privacidade e se as telas ficaram mais vivas (feito 11/12 às 06h26: 30 clientes, nenhuma ligação quebrada, histórico até 07/12, só fictício; telas vivas a confirmar pelo Vini)

### 16. Teste de reunião com gabarito
- Origem: frente B, decisão do Vini em 10/12 às 12h47
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini (todas as etapas feitas; etapa 7 aprovada pelo revisor em 13/12 às 04h38 e 04h55). Resumo para o Vini: na revisão da reunião, Confirmar tudo leva à ficha o que está marcado (o lado pessoal só se marcado) e ficou um botão só de Levar para a ficha; a busca de Clientes acha a loja pelo segundo contato (o Pietro) e diz por quê; combinar a entrega com o Pietro vale até 08/12, como na conversa. Como ver: demonstração, Reuniões, Registrar conversa da pasta, Cantina, marcar o lado pessoal, Confirmar tudo, Ver ficha; depois Clientes, buscar Pietro. Usuária de teste: nota 4 no celular, 3 no computador antes da correção da busca. Sobras de 12/12 em esperando o Vini também (histórico no diário).
- Objetivo: testar de ponta a ponta o que acontece depois de uma reunião: transcrição, resumo, o que vai para a ficha do cliente, o lado pessoal que o cliente contou, tarefas, agenda e follow-up, comparando com um gabarito.
- Etapas:
  1. Três transcrições novas com clientes da base em `painel/reunioes/entrada/` (uma com assunto de saúde, uma bagunçada com combinado vago) (feito)
  2. Gabaritos em `cenarios/gabaritos/` (feito)
  3. Teste de verdade da usuária nas três, comparando com o gabarito (feito 11/12: Ateliê 4, Cantina 4, Boa Mesa 3)
  4. Construir o que faltou: lado pessoal a confirmar, combinado sem data vira pergunta, registrar conversa da pasta, e-mail em branco não trava (feito 11/12)
  5. Sobras: telefone e assunto a retomar na ficha; etapa sugerida para cliente sem negócio (feito 12/12)
  6. Sobras de 12/12: Pietro como segundo contato com telefone e Ligar (feito 12/12 às 10h55); prazo vencido com selo (feito); tarefa do estoque como "Nós" fica como está (decisão de 12/12: os combinados têm dois lados, Nós e Cliente, e o texto já diz "estoque")
  7. Sobras da usuária de teste em 12/12, 11h (feito 13/12, commits d893fc8 e 4a6d48a): a busca não acha o Pietro; "Combinar a entrega com o Pietro" fica até 04/12, o gabarito diz de 04/12 a 08/12; dois botões Levar para a ficha e um Confirmar tudo confundem; teste de navegador do não chamar com segundo contato e da marca limpa ao analisar de novo

### 14. Redesenho do Vendas em Dia
- Origem: pedido do Vini em 08/12 às 18h49
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 11/12 às 16h28, recado na Sala) (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md)
- Objetivo: o painel inteiro com o design system novo (bloco DESIGN SYSTEM de `painel/web/estilo.css`, explicado em `painel/web/css/LEIA-ME-design.md`), tema claro e escuro, celular primeiro.
- Telas aprovadas pelo Vini em 11/12: Início, Tarefas, Caixa de entrada, Agenda, Reuniões, Clientes, Funil, Bem-estar, Números do mês, Conexões.
- Telas com mudança nova esperando o Vini: Início, Tarefas, Caixa de entrada, Agenda, Reuniões, Clientes, Bem-estar, Números do mês (tarefas 6, 10, 11 e 16, de 12/12 a 15/12).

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
- Estado: esperando o Vini nas etapas 5 a 8, tarefa pronta (Revisor 12/12: APROVADOS 099062d, 15f80ca, ac6be67 e 59920a0, depois de duas devoluções. Resumo para o Vini: a Bia confirma o horário de trabalho dela em Bem-estar; daí em diante a espera de cada cliente mostra o tempo total e o tempo dentro do horário dela, e quem espera 4 h ou mais do horário fica vermelho em Tarefas e na Caixa. Quem ela marca à mão como "Cliente escreveu" entra na mesma fila, com o tempo aproximado ("cerca de 2 h"). Só ela vê esses tempos, e eles nunca vão nas mensagens aos clientes. Como ver: demonstração, Bem-estar, Confirmar meu horário; depois Tarefas e Caixa. Usuária de teste: horário nota 4, espera nota 3 antes dos dois tempos.) Etapas 1 a 4 aprovadas pelo Vini em 11/12 às 16h28.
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
- Fora das etapas, esperando o Vini (14/12): depois do Enviar na Caixa fica a conversa enviada, com "Resposta enviada para X" e o botão "Abrir a próxima: nome", que só abre; dois toques seguidos não mandam mais o e-mail errado; o aviso com Desfazer diz de quem é. Custa um toque a mais para ir à próxima, por segurança (decisão da sessão). Revisor aprovou ad75bed e 153a3c1; usuária de teste nota 4.

### 11. Nota baixa e problema aberto viram item no Hoje
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini (todas as etapas e as sobras de 15/12, das sessões das 04h e das 10h; tudo aprovado pelo revisor, a última às 11h27; usuária de teste: Clientes 4, Tarefas 4). Resumo para o Vini: quem pediu para não ser chamado fica protegido também no servidor; a ficha abre com o que você deve ao cliente e com o problema aberto, pergunta se o combinado também foi cumprido e sugere o próximo passo que já estava anotado; Registrar contato não dá baixa num retorno sem você escolher o resultado; o que você faz pela ficha conta no dia, e o Fechar o dia conta certo quem fica para amanhã; Clientes tem o grupo Sem próximo passo; nota baixa vem logo depois dos urgentes; o painel cabe em celular pequeno. Como ver: demonstração, Clientes, Empório Aurora, Registrar contato, Respondeu, Salvar; depois Tarefas, Fechar o dia. As etapas 1 a 6 e as sobras de 13/12 e 14/12 também esperam o Vini (histórico no diário).
- Objetivo: item 5 da proposta. Nota de 0 a 6 e problema aberto viram item no Hoje com o motivo do cliente e prazo de 48 horas de expediente. Pesquisa de nota travada no código enquanto houver problema aberto e nunca enviada sem o sim da vendedora.
- Etapas:
  1. Problema aberto vira item em Tarefas, com prazo de 48 horas de expediente (feito 12/12)
  2. Nota de 0 a 6 registrada na ficha vira item com prazo de 48 horas de expediente (feito 12/12)
  3. Pesquisa de nota travada no código enquanto houver problema aberto (feito 12/12, test_pesquisa_nota.py)
  4. Pesquisa de nota nunca sai sem o sim da vendedora (feito 12/12: só registra no Mandei)
  5. Teste de verdade da usuária com o cenário do detrator (cenarios/consumidor/2026-12-08-detrator-sem-resposta.md) (feito 13/12, nota 3; corrigidos na mesma sessão a ligação pela ficha e a nota baixa em Por que falar hoje; três pontos seguem nas sobras)
  6. Pedir a nota poucos dias depois da entrega (feito 13/12: de 3 a 7 dias depois do pedido atendido; data de entrega no Bling a confirmar)
- Decisões de 12/12 (sessão, o Vini pode mudar): a nota registrada à mão também conta nos 90 dias; registrar a nota não conta como último contato (a ligação feita conta); a nota não se liga sozinha a uma reclamação, porque o painel não sabe qual é.
- Sobras abertas (15/12, 11h30): e-mail esperando de quem ela acabou de ligar (Quitanda) não é avisado no Fechar o dia; contato registrado pela ficha e devolvido à lista fica pendente citando um retorno que a ficha já não tem; Resolvido e Cumpri são dois toques para a mesma entrega; o topo de Tarefas conta a tentativa como feito; passo sugerido e tirado à mão volta no dia seguinte; resolvido o problema, o prazo de 48 horas de expediente segue uma semana à frente (pergunta 3 ao Vini).

### 6. Placar do vendedor
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: esperando o Vini (todas as etapas; revisão da tarefa inteira pelo revisor em 14/12 às 05h10; usuária de teste nota 4 na tela inteira). Resumo para o Vini: desde 15/12, Números começa dizendo quanto você vendeu a mais ou a menos que nos mesmos dias do mês passado e quantos clientes ativos ainda não compraram; a palavra Positivação saiu da tela, a conta não mudou, e a página ficou mais curta no celular (revisor aprovou 31215bf; usuária de teste nota 4, era 2). Números mostra o seu placar: quantos clientes ativos compraram, quantos retornos você fez em dia e quanto tempo leva para responder, cada um contra o mesmo período do mês passado, com uma frase dizendo se melhorou ou piorou e uma tabela por quinzena e por mês. Em Compraram no mês, a lista de quem ainda não comprou leva à ficha para ligar. Na demonstração, positivação e retornos em dia têm histórico; o tempo de resposta, não, e conta só e-mail até você decidir sobre o WhatsApp. Fora das etapas, esperando o Vini: marcar um retorno em Tarefas avisa "Feito: cliente", não mais "Respondeu" (revisor aprovou b08d99a; usuária de teste nota 5).
- Objetivo: item 6 da proposta de 08/12. Decisão do Vini em 08/12. O placar é do vendedor, não do dono: tempo de resposta, retornos em dia e positivação (quantos clientes da carteira compraram no mês), com a evolução por quinzena e por mês. Tirar do painel qualquer texto que diga que o dono vê os números.
- Etapas (escritas pela sessão em 13/12):
  1. Tirar do painel texto que diga que o dono vê os números (conferido 13/12: nenhum texto assim nas telas)
  2. Positivação junto de "Compraram no mês": dos clientes ativos, quantos compraram no mês, com a do mesmo período do mês passado (feito 13/12, aprovado pelo revisor)
  3. Retornos em dia: cartão "a de b" com tarefas e retornos dos clientes que venceram no mês, feitos até a data; o retorno que sai da ficha fica guardado (feito 13/12, sessão das 10h; aprovado pelo revisor depois de duas devoluções; usuária de teste nota 3)
  4. Tempo de resposta: cartão com o tempo do meio das respostas do mês, só e-mails de clientes, só no horário de trabalho (feito 13/12, sessão das 10h; aprovado pelo revisor depois de uma devolução; usuária de teste nota 3)
  5. Evolução por quinzena e por mês, na tela Números (feito 14/12: bloco "Como evoluiu", com positivação, retornos em dia e tempo de resposta; quinzena atual e 3 anteriores, mês atual e 2 anteriores; usuária de teste nota 3 antes das correções)
  6. Teste de verdade da usuária e revisão (feito 14/12: usuária de teste nota 3, depois 4; revisor aprovou a tarefa inteira; fora das etapas, a lista "Ainda não compraram no mês", sobra de 13/12)
- Regras da equipe (08/12): "cliente ativo" com uma regra só no painel e no agente; espera marcada à mão fica fora da conta do tempo de resposta.
- Decisões de 13/12 (sessão, o Vini pode mudar): a positivação usa como base os clientes ativos; o retorno do cliente conta em dia com contato no dia combinado, como em Tarefas; remarcar antes do dia não conta; tempo de resposta pela mediana ("o tempo do meio"), só e-mails de clientes. Divergência com o documento do produto: o WhatsApp não entra no tempo de resposta (o painel não lê as mensagens); pergunta ao Vini no ESTADO.
- Decisões de 14/12 (sessão, o Vini pode mudar): a positivação de cada período usa os clientes ativos no último dia dele; os retornos de cliente de antes de 13/12 (quando começaram a ser guardados) não entram (a confirmar com dado real); sem mensagem para medir, a tela diz "Nenhuma mensagem".
- Sobras abertas (14/12): na demonstração, o tempo de resposta não tem histórico (mexer nas conversas muda a Caixa); a quinzena em curso, mais curta, ainda parece queda na tabela (a frase e a explicação ajudam; usuária nota 4); Números fica no menu Mais no celular (decisão da sessão: a barra de baixo já tem 7 abas; fica); contatos da base que simula o CRM não contam em Contatos registrados; a positivação é uma linha dentro de Compraram no mês, sem cartão próprio; de 15/12: Só anotar conta como retorno em dia, e a ficha diz que segue esperando; a frase de retornos em Como evoluiu ainda foi lida duas vezes.
- Fechadas em 14/12 (aprovadas pelo revisor): "Ver quais entraram" em Retornos em dia, com o atrasado feito depois marcado e cada um abrindo a ficha; "Ainda não compraram no mês" em Compraram no mês, a um toque da ficha; frase pronta de melhor ou pior em Como evoluiu; tarefas fictícias de outubro e novembro para o histórico de retornos.

### 12. Ficha antes de ligar
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: em construção. Etapas 1 a 7 e 9 a 13 aprovadas pelo Vini (as últimas em 11/12 às 16h28). Falta a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste) (a sobra do aviso "Confirmado na ficha" foi fechada em 12/12: nenhum caminho cria mais lado pessoal a confirmar, porque o que ela marca já entra confirmado). (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md)
- Objetivo: item 7 da proposta. Último pedido e giro, último combinado e problema aberto, e o que a pessoa contou (só com o sim da vendedora, com Desfazer, só como lembrete, nunca mensagem pronta).
- Regra do giro (em `painel/servidor/giro.py` e igual na demonstração): soma das quantidades do produto nos pedidos dos últimos 365 dias, dividida pelos meses de histórico (do primeiro pedido na janela até hoje, entre 1 e 12, meses sem compra contam zero). Arredonda para o inteiro; só há giro com 2 pedidos ou mais do produto.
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
- Estado: esperando o Vini (etapas 1 a 13, todas feitas; a 13 aprovada pelo revisor em 15/12, commits 368152e e 78ebd27). Resumo para o Vini: na Sala, a Gestão mostra as 10 telas aprovadas por você em 11/12 e, à parte, as que mudaram depois; o Próximo objetivo diz quando foi escrito; o cartão da sessão avisa commit sem anotação; e a Visão geral avisa quando os minutos do revisor trazem dentro a espera por uma correção; e a Gestão avisa quando uma nota do diário ou um nome de tela não foi entendido. Como ver: abrir a Sala, Visão geral e Gestão. Tela Tarefas refeita e Sala rápida aprovadas pelo Vini em 11/12 às 16h28. (histórico em arquivo/lista-de-melhorias-ate-2026-12-12.md)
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

### 1. Juntar o painel ao agente de vendas com a trava do modo protegido
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: a fazer
- Objetivo: o `painel/` passa a fazer parte do `agente-de-vendas/` como uma coisa só, e o agente de IA fica proibido de ler o banco local e a pasta privada do painel (mesma trava do modo protegido).
- Etapas: (o agente escreve ao começar)

### 3. Conectar o Google em conta de teste (Agenda primeiro, depois envio de e-mail)
- Agente: sessao (conferido por revisor e usuario-de-teste)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1; o primeiro uso real depende do Vini seguir painel/docs/conectar-google-teste.md)
- Objetivo: adaptador real de Google Agenda e de envio pelo Gmail, testado contra servidor falso, com o passo a passo de autorização para o Vini fazer numa conta de teste.
- Resposta do Vini (08/12, 14h14): usar a conta boletobom.boletopago@gmail.com. É Gmail comum, não Workspace: o app fica como "Externo" em modo de teste, e a autorização expira a cada 7 dias (ver painel/docs/conexoes.md). Quem autoriza é o Vini; nenhuma senha ou token entra no repositório.
