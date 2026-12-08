# Designer: o uso, tela a tela

Base: demonstração `painel/demo/painel-demo.html` aberta em 390 px (celular) e 1280 px (computador), relógio da demonstração em seg, 7 dez, 10h40; os 4 cenários de 08/12; seções 4, 7 e 8 do documento do produto; `critica-de-design.md`. Toque contado do aviso no painel até a tarefa concluída (seção 7).

## Hoje
- Funciona: o cartão Agora é a única superfície elevada, com Feito cheio e Depois quieto; urgente tem triângulo e palavra, não só cor; "Faltam 2 h 18" dá o senso de tempo; fixo com ícone de agenda.
- Atrapalha: o Agora mostra "Separar amostras de papel kraft" (tarefa interna) enquanto há cliente esperando há 3 dias (Quitanda do Ipê) escondido dentro do bloco "Responder e-mails", às 11h. Isso fere o princípio 3 (primeiro quem espera).
- Atrapalha: três números diferentes no topo e na navegação (14 Hoje, 0 de 20 Feito, selo 17 no Hoje). Em 20 segundos a Bia não sabe qual é o dia dela.
- Atrapalha: nenhum item mostra há quanto tempo o cliente espera (ideia 1 da seção 8). "Urgente, 6 pendentes" não diz quem está mais atrasado.
- Celular: a dica 1 de 3 cobre a agenda; o Agora cabe na primeira dobra, a agenda não.

## Caixa de entrada
- Funciona: no computador a primeira conversa já vem aberta com a resposta sugerida e Enviar cheio; controle segmentado claro; Enviar em 1 toque, sem passos extras.
- Atrapalha: ordem pela mensagem mais recente (Loja Flor, 08h05, no topo; Loja Ninho, 04/12, por último). Deveria ser por espera mais longa.
- Atrapalha: só e-mail. Rafael e Cecília escrevem por WhatsApp e o painel não lê WhatsApp (Conexões: "Lê: Nada"). Os dois cenários de consumidor ficam invisíveis.
- Atrapalha: várias mensagens seguidas do mesmo cliente não têm contagem nem "desde quando" (armadilha 2 do Rafael).
- Atrapalha: "Estamos verificando internamente" conta como resposta; nada marca a pergunta da Marta (02/12, 16h05) como ainda sem resposta.

## Agenda
- Funciona: lista curta, "Registrar reunião" junto do evento do cliente, passado e futuro separados.
- Atrapalha: pouco. Falta o próximo contato combinado ("Marta: 16 ou 17/12, não no dia 18") aparecer como janela, e não como data única.

## Reuniões
- Funciona: aviso de 2 transcrições novas; estado com palavra ("Sem transcrição"); consentimento obrigatório antes de analisar.
- Atrapalha: não existe hoje a separação "pessoal, a confirmar" nem o descarte do dado de saúde (ideia 15). No cenário da Marta, café, loja de 2015, formatura da Laura e Campos do Jordão não têm lugar; exames do coração não têm regra visível de descarte.
- Atrapalha: o pedido de 1.500 caixas (15 vezes o giro) não traz o giro ao lado (ideia 18).

## Clientes e ficha
- Funciona: lista ordenada por atraso, com "Atrasado 6 dias" em texto; na ficha, próximo passo logo abaixo do nome, Registrar contato cheio, WhatsApp, E-mail e Tarefa quietos.
- Atrapalha: a ficha não tem as três linhas de "antes de ligar" (ideia 4): último pedido está no fim, depois de contato e linha do tempo. No celular são cerca de 2 telas de rolagem até "Pedidos".
- Atrapalha: não há bloco "o que ela contou" (ideias 15 a 17) nem problema aberto (entrega incompleta da Marta) em destaque.
- Atrapalha: 14 dos 25 clientes "Sem próximo passo" ocupam a lista inteira no celular (2.363 px).

## Funil
- Funciona: colunas em faixa, cartão branco, "Sem movimento há 13 dias" escrito; instrução em tom de metadado.
- Atrapalha: no celular as colunas exigem rolagem lateral; a Bia não vê "parado" de relance. A revisão de sexta (ideia 12) ainda não existe como tela curta de "seguir, adiar ou encerrar".

## Números do mês
- Funciona: número grande, comparação com novembro, "Como se conta" pequeno, frase de honestidade ("não provam que a rotina causou").
- Atrapalha: não mostra o placar decidido em 08/12 (tempo de resposta, retornos em dia, positivação por quinzena). "Compraram no mês: 1" não é clicável para ver quem falta (ideia 9). Metade da tela é o funil em valores repetido, com muitos R$ 0,00.

## Conexões
- Funciona: cada conexão diz em linguagem simples o que lê, o que grava e o que passa pela IA; estado "Simulado" com palavra.
- Atrapalha: 2.028 px no celular; a Bia não volta aqui no dia a dia, tudo bem ser longa. "Como vai funcionar" tem 16 px de altura, abaixo do alvo de 44 px (único alvo pequeno achado).

## Celular e computador
- Computador: três colunas boas; o Agora fica à direita e a agenda é o que o olho pega primeiro.
- Celular: abas com 5 destinos e "Mais" para o resto; todos os alvos medidos com 44 px ou mais, exceto o link acima. O toast de dica cobre conteúdo nas duas larguras.

## Toques por tarefa dos cenários (contados na demonstração)
| Tarefa | Hoje | Observação |
|---|---|---|
| Responder e-mail da Marta (07/12) a partir do Hoje, celular | 3 (abrir bloco, abrir conversa, Enviar) | bom, mas ela não é a primeira da lista |
| Responder Rafael (WhatsApp, 4 mensagens) | não dá | o painel não vê a conversa; a Bia precisa lembrar sozinha |
| Registrar reunião da Marta com transcrição | 6 (Registrar reunião, Adicionar transcrição, Escolher arquivo, consentimento, Analisar, Confirmar tudo) | aceitável para o diferencial; memória pessoal fica de fora |
| Ver que o retorno à Cecília venceu | 2 (abrir "Retornos atrasados" às 11h30) | só se o combinado tiver sido registrado à mão |
| Ligar para detratora (Cecília nota 3, Marta nota 4) | não dá | não há NPS nem tarefa de 48 horas |
| Marcar combinado cumprido | 1 | já é um toque, na marca de 44 px |

## Propostas
1. **Quem espera vem primeiro, com relógio.** O Agora e a Caixa passam a ordenar por espera em horas de expediente, com "esperando há 3 h" escrito e triângulo depois de 1 hora; mensagens seguidas viram um item só. Resolve: Quitanda escondida às 11h, Rafael com 4 mensagens. Evidência: tela Hoje e Caixa; cenários Rafael e silêncio da Marta; princípio 3; ideias 1 e 2.
2. **Conversa de WhatsApp registrada em um toque.** Como o painel não lê WhatsApp, um botão "Cliente escreveu no WhatsApp" na ficha e na busca cria o item de espera com hora; depois de enviar pelo aplicativo, pergunta "Respondeu? Sim / Não / Depois". Resolve: Rafael e Cecília invisíveis. Evidência: Conexões ("Lê: Nada"); cenários de consumidor; ideia 7; decisão do WhatsApp na seção 5.
3. **Ficha "antes de ligar" em três linhas e o que ele contou.** No topo da ficha: último pedido e giro, último combinado e problema aberto, última coisa pessoal confirmada; abaixo, sugestões pessoais "a confirmar" vindas da reunião, sem dado de saúde. Resolve: Marta repetindo tudo, 1.500 caixas sem giro, formatura da Laura. Evidência: ficha da Empório Aurora; cenário da reunião; ideias 4, 15, 17 e 18; princípio 10.
4. **Detrator vira item no Hoje com o motivo escrito.** Nota 0 a 6 cria "Ligar até quinta, 20h" com a frase do cliente e o retorno vencido ao lado; nunca alerta fora do expediente; bloqueia nova pesquisa com problema aberto. Resolve: Cecília e Marta sem ligação. Evidência: dois cenários com NPS enviado com problema aberto; ideias 10, 11 e 19.
5. **Um número só para o dia e o placar da Bia.** Topo do Hoje com um contador (faltam X de Y) e Números com tempo de resposta, retornos em dia e positivação por quinzena, com a lista de quem ainda não comprou clicável. Resolve: 14, 20 e 17 que confundem; placar decidido em 08/12 ausente. Evidência: telas Hoje e Números; seção 7 (placar do vendedor); princípio 9; ideia 9.

## Resposta aos colegas

**Reunião com o resumo de outra.** É o problema mais grave do dia: quebra a confiança e põe dado errado na ficha com um toque em "Confirmar tudo". Antes de qualquer tela nova, o construtor acha a causa. Do meu lado, a tela Revisar passa a mostrar no topo a data, a hora e dois trechos da conversa colada ("Você colou: ...") e o número de falantes; com 0 falantes ou data diferente, "Confirmar tudo" fica desligado e aparece "Esta análise não bate com a conversa". Isso entra como minha nova proposta 1.

**O painel não lê WhatsApp.** Concordo com o integracoes e já partia disso. Junto minha proposta 2 com a dele (2) e a do construtor (5): um botão "Cliente escreveu" que grava a hora, "Respondeu? Sim / Não / Depois" depois do Mandei, e a frase "te retorno quinta" vira combinado "Nós" com prazo, como pede o revisor (5). A tela diz que a espera é aproximada. Ler o WhatsApp de verdade fica para o estudo de custo, decisão do Vini.

**Juntar painel e agente antes do placar.** Concordo que três versões do placar seria pior, e que "cliente ativo" precisa de uma definição só. Discordo de fazer a junção inteira primeiro: é grande e nenhum cliente de hoje sente diferença. Proposta: unificar só as definições do placar agora e deixar o placar para depois das propostas abaixo. Por isso tiro o placar das minhas 5; o "um número só no topo do Hoje" vira detalhe da proposta 2.

**Revisor.** Concordo com tudo: relógio só em horas de expediente e só visível para o vendedor; filtro de saúde no código antes de gravar e antes da IA. Minha ficha "antes de ligar" com memória pessoal só entra depois desse filtro, por isso desce.

**Clientes.** Marta e Cecília pedem o mesmo que a Bia: promessa sem data não some e "estamos verificando" não conta como resposta. Isso fica na proposta 3.

**Nova ordem:**
1. Reunião certa: Revisar mostra data, falantes e trechos da conversa colada; sem bater, não confirma.
2. Quem espera vem primeiro, com relógio em horas de expediente e um número só no topo do Hoje.
3. "Cliente escreveu" e "Respondeu?" em um toque; promessa vaga vira combinado com prazo.
4. Problema aberto e nota baixa viram item no Hoje com o motivo; pesquisa travada com problema aberto.
5. Ficha "antes de ligar" e o que a pessoa contou, só depois do filtro de dado sensível no código.
