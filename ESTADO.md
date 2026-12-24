# Estado da fábrica: Vendas em Dia

Última atualização: 24/12/2026, no fechamento da sessão das 10h (às 11h25). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 24/12 (aprovado pelo revisor; usuária de teste nota 4 em tudo):
  - Tarefa 18: proposta nova para quem já tem outra em aberto avisa na montagem e no envio que fica no lugar da antiga; o passo de cobrar a antiga vira "Acompanhar a proposta de DD/MM"; reaberta e enviada no mesmo minuto diz Enviada.
  - Tarefa 12: o Respondeu em Tarefas diz qual retorno foi cumprido, e o aviso fica o tempo de ler.
  - Tarefa 19: na Caixa, a sugestão que não cabe na caixa da resposta abre inteira em "Ver inteiro".
- Da sessão das 04h de 24/12: tarefa 18 (Propostas a um toque no celular, aviso do cadastro sem tapar o frete, "DDD e número", Reaberta e Marcada como enviada, duas do mesmo cliente, topo conta propostas, Esperar mais); tarefa 19 (reunião com Editar e aviso do campo; promessa depois de parte pessoal; e-mail que só muda na parte pessoal); tarefa 12 (aviso do Trocar o retorno; "contas" não é contato).
- Das sessões de 23/12 e 22/12: tarefa 19 (etapas 1 a 6, 8, 9 e partes da 7); tarefa 18 (Propostas, cliente novo, Recomeçar); tarefa 12 (Marcar retorno, Cumpri, Copiar); tarefa 4 (etapa 23); tarefa 1 (etapas 4 e 8).
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 19, etapa 7: travada em duas decisões suas (perguntas 2 e 3). O resto da 7 está feito.
- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 a fazer.
- Demonstração atualizada no fechamento de 24/12 às 11h (com o Ver inteiro); Sala às 06h20 de 23/12, sem mudança.

## Sobras abertas (idade em sessões)

- Usuária de teste (0, ditas às 10h25 e 11h08 de 24/12): no computador com 600 px de altura, o Enviar fica abaixo da dobra ao abrir a conversa; no celular, com o Ver inteiro à vista, a linha da sugestão corta a hora (quebrar a linha fazia a caixa cobrir o pedido da cliente); proposta vazia diz "nenhum item" duas vezes; produto acrescentado entra com 1 e o aviso de pedido mínimo vem antes da quantidade; o Respondeu só existe no cartão Agora (tocar na linha abre a ficha). (1): o total da proposta só muda ao sair do campo do frete; não aparece a data do envio original da reaberta; o topo de Propostas mistura clientes e propostas; nada avisa da parte pessoal antes de gravar a reunião; a ficha mostra o resumo editado como "Assistente"; depois de enviar, no celular, pergunta do passo, Abrir a próxima e aviso juntos (2: decidir na próxima sessão ou fechar como decisão). (ficam por decisão): o nome buscado no cliente novo cai no campo Loja; guardar "voltou da cirurgia"; atalho para o Gmail na Caixa (endereço de fora é proibido no painel).
- Revisor (2): o teste da Caixa não confere a mensagem mais alta que o espaço. (1): o roteiro do ligar e falha não passa pelo Trocar o retorno; o Respondeu? liga o envio ao combinado pelo minuto; "Votou no PT? Claro. Te retorno amanhã." mostra a frase e não o combinado; e-mail da sincronização na linha apagada pelo Desfazer. (0): passo de cobrança com outra coisa junto ("Cobrar a proposta e ligar sexta") fica falando da antiga (aceito, regra de 19/12).
- Fechadas por decisão nesta sessão: reabrir pelo Funil começa espera nova; limpeza do registro de e-mail segue a cada leitura (revisitar com o Gmail real).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 2: teste da mensagem alta na Caixa (revisor); três avisos juntos depois de enviar no celular (decidir).
3. Sobras de idade 1 da usuária de teste (frete ao vivo, data do envio original, topo de Propostas, aviso antes de gravar a reunião, "Assistente" no resumo editado) e o Enviar abaixo da dobra em tela baixa no computador.
4. Sala: sugestão do revisor de 23/12 (cada cartão de aprovação diz o que traz e desde quando).

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento".
