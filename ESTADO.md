# Estado da fábrica: Vendas em Dia

Última atualização: 21/12/2026, no fechamento da sessão das 04h. A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 21/12 (tudo aprovado pelo revisor):
  - Tarefa 1, etapa 8: a conversa da reunião, antes de ser ligada a um cliente, fica na pasta privada, que o assistente não lê; o que estava na pasta antiga muda sozinho ao abrir o painel. A folha da transcrição diz onde salvar no computador, com Copiar o caminho (usuária de teste: nota 4).
  - Tarefa 18 (Tarefas): a cobrança da proposta cabe inteira no celular e diz "Cobrança 2 de 3" com a dica da mensagem; tocar nela abre a mensagem pronta do WhatsApp; a ficha tem Ver em Tarefas, que abre o bloco (nota 4).
  - Tarefa 12 (Clientes): botão "Marcar para 11/12" no passo sugerido; a linha do tempo põe o problema resolvido no dia em que resolveu; depois do Resolvido, uma pergunta só com Cumpri os dois (2 toques onde eram 3); depois de mensagem, a pergunta destaca Ainda não (nota 4).
- Da sessão das 10h de 20/12: tarefa 1, etapa 4 (painel dentro do agente); tarefa 18, aviso do Mandei na cobrança; tarefa 12, sugestão de passo na lista e "Desfazer o Mandei".
- Da sessão das 04h de 20/12 e das sessões de 19/12: tarefas 18, 12 e 4 (detalhe na lista).
- Já aprovado por você e ainda fora do main (main parado): tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer (painel lê os pedidos que o agente baixa do Bling).
- Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono). Tarefa 12: falta a etapa 8. Tarefa 4: etapa 23 travada numa pergunta abaixo; 25, 27, 28 e 29 a fazer.
- Demonstração atualizada hoje (1797844077-fee9). A Sala não mudou nesta sessão.

## Sobras abertas (idade em sessões)

- Revisor, de 19 e 20/12 (2, no limite: começar por elas): pedido feito no mesmo dia do problema entra na mensagem; teto pode vir da proposta do outro negócio; "Mandar tabela depois ligar" sai inteiro; resposta na conversa da proposta conta como envio do dia; "Pix 7d9f abcd" passa; recuo de 140 px da pergunta única depende do topo; com duas propostas abertas do mesmo cliente, a contagem da cobrança e o dia da próxima podem falar de propostas diferentes (1).
- Usuária de teste, de hoje (0): a tarefa "Conferir prazo de entrega com o dono", do mesmo problema, fica fora do Cumpri os dois; depois do Mandei em Tarefas a linha some e só o aviso conta que cobrou; no Registrar contato o "Como foi" vem em WhatsApp quando ela ligou; teste de seFalhar (sem telefone) em Tarefas.
- A confirmar no celular do Vini: o aviso cobrindo o Marcar para (não reproduzido aqui); copiar o caminho pelo menu; campos de data mês antes do dia (6).
- Conversas de proposta de antes de 19/12 não guardam o texto de origem (3, dado antigo).
- Fechadas hoje: conversa crua fora da trava; linha da cobrança cortada; bloco Propostas fechado; "Lembrar em" parecendo alarme; "Problema resolvido" com a data do problema; destaque do Resolvi tudo depois do Mandei; testes da lista com proposta só em 1280 px; teste do Bem-estar que falhava às vezes.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 2 acima (revisor), uma a uma, com teste que falha sem a mudança.
3. Sobras de idade 0 da usuária de teste; depois, tarefa 1, etapa 6.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: o painel está em `agente-de-vendas/painel-do-vendedor/`; a conversa crua fica em `privado/reunioes-entrada/` e as conversas de teste em `testes/conversas-de-exemplo/` (apoio.EXEMPLOS); enviar ao GitHub só depois da resposta do revisor; commit só com os testes passando (&&); nada de hora que ainda não chegou; gravar etapas_total e etapas_concluidas em toda linha do registro; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree); para conferir que um teste de navegador falha sem a mudança, gere a demonstração de novo (alguns testes não geram); rode ferramentas/gerar_demo.py e grave a demonstração no mesmo commit; o web/app.js é montado de web/js/ (mude lá); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
