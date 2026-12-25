# Estado da fábrica: Vendas em Dia

Última atualização: 25/12/2026, no fechamento da sessão das 04h (às 07h23). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 25/12 (tudo aprovado pelo revisor; usuária de teste notas 4 e 5 no fim):
  - Tarefa 18: o total muda enquanto ela digita o frete; um toque em Guardar já guarda, com o cursor em qualquer campo; tocar de um campo no outro não perde o que ela digita; produto acrescentado já põe o cursor na quantidade; proposta vazia diz "nenhum item" uma vez; a reaberta diz quando saiu ("enviada e aceita em 07/12"); Funil diz "Nesta etapa desde hoje"; a ficha diz "Você" no que ela mesma registrou.
  - Tarefa 19: mensagem da cliente maior que a tela sobe com o começo à vista; no computador de tela baixa o Enviar aparece ao abrir a conversa (também pelo Abrir a próxima), sem esconder a mensagem; resumo da reunião que ela corrigiu entra como dela.
- Das sessões de 24/12, 23/12 e 22/12: tarefas 18, 19, 12, 4 (etapa 23) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 e 34 (nova, do revisor) a fazer.
- Demonstração atualizada às 07h21 de 25/12 (versão 1798194088-523c). Sala sem mudança desde 23/12.

## Sobras abertas (idade em sessões)

- Usuária de teste (0): o topo de Propostas mistura clientes e propostas (era 1, segue); na Caixa a caixa da resposta mostra só duas linhas da sugestão antes de enviar; no computador a tela inteira sobe um pouco ao abrir cada conversa; o aviso "E-mail enviado" cobre parte do Abrir a próxima em tela baixa; "Ligação" aparece duas vezes na linha do tempo ("Ligação, Você"); depois de registrar, a ficha fica no topo e a linha do tempo exige rolar; "Pronto" e "Confirmar só este" lado a lado na revisão da reunião; Guardar rascunho ativo com proposta vazia; o total demora um segundo ao tocar no pé. (1): nada avisa da parte pessoal antes de gravar a reunião.
- Revisor (0): erro ao guardar a proposta sem teste no navegador; Enter na quantidade deixa o texto sem o formato do servidor; sugestão com mais de 3000 letras conta como corrigida; o teste da mensagem alta e o do Abrir a próxima medem o texto e não conferem o Enviar depois; teclado e telas baixas de verdade a confirmar no navegador do Vini. Sala: cartão de aprovação sem o que traz e desde quando (etapa 29 da tarefa 4, recomendada primeiro); linhas do registro sem etapas.
- Fechadas nesta sessão: teste da mensagem alta na Caixa (revisor, idade 2); três avisos juntos depois de enviar no celular (idade 2, fechada como decisão: a usuária disse que gostou e esconder somava um toque); frete ao vivo, data do envio original, "Assistente" no resumo editado, Enviar abaixo da dobra em 1280x600, "nenhum item" duas vezes, quantidade do produto acrescentado.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr). Auditor sugere uma tarefa para isso.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobra de idade 1: avisar da parte pessoal antes de gravar a reunião.
3. Sala: etapa 29 da tarefa 4 (cada cartão de aprovação diz o que traz e desde quando), recomendada pelo revisor.
4. Sobras de idade 0 da usuária de teste, começando pelo topo de Propostas e pela caixa da resposta de duas linhas.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento".
