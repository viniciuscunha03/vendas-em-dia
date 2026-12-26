# Estado da fábrica: Vendas em Dia

Última atualização: 26/12/2026, no fechamento da sessão das 04h (às 07h25). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 26/12 (todos aprovados pelo revisor; usuária de teste nota 4 em cada tela):
  - Tarefa 18: o topo de Propostas conta só propostas ("3 propostas: 1 para terminar, 2 com resposta do cliente").
  - Tarefa 19: na Caixa, em celular de tela baixa, a caixa da resposta mostra pelo menos 5 linhas inteiras da sugestão.
  - Tarefa 12 (ficha): a linha do tempo diz o tipo uma vez só, diz o resultado ("Ligação, respondeu", "Ligação, sem resposta") e "Hoje" e "Ontem" em vez da data; no computador a ficha não pula para outro cliente depois de registrar.
  - Tarefa 4, etapa 29: o cartão Aprovar da Sala diz quantas mudanças o revisor aprovou desde o seu último sim e de quando.
- Das sessões de 25/12, 24/12, 23/12 e 22/12: tarefas 18, 19, 12, 4 (etapa 23) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 36 a fazer (35: a Sala pode estar lendo os 300 recados mais antigos, e não os mais novos; a confirmar e corrigir primeiro).
- Demonstração atualizada às 07h05 de 26/12 (versão 1798279530-1d58). Sala atualizada às 04h56 de 26/12 (versão 1798271794-ae77).

## Sobras abertas (idade em sessões)

- Usuária de teste (2): no computador a tela sobe um pouco ao abrir cada conversa; o aviso "E-mail enviado" cobre parte do Abrir a próxima em tela baixa; depois de registrar, a linha do tempo exige rolar; "Pronto" e "Confirmar só este" lado a lado na revisão da reunião; o total demora um segundo ao tocar no pé. (1): "mãe dela no hospital" passa sem aviso no combinado (caso de teste da etapa 7). (0): "O cliente respondeu depois" sem a data da resposta; no celular o aviso de rascunho guardado cobre o campo de data; o registro vem marcado em WhatsApp e ela quase salvou a ligação como WhatsApp; contatos da base dizem só "Contato" (não dizem se foi WhatsApp, ligação ou e-mail); "sem resposta" não diz quando tentar de novo; no computador a caixa da resposta do Bistrô mostra 4 linhas com espaço sobrando; em 667 px o assunto e o "Espera há" ficam acima, fora da tela.
- Revisor (2): erro ao guardar a proposta sem teste no navegador; Enter na quantidade deixa o texto sem o formato do servidor; sugestão com mais de 3000 letras conta como corrigida; o teste da mensagem alta e o do Abrir a próxima não conferem o Enviar depois; teclado e telas baixas de verdade a confirmar no navegador do Vini. Sala: linhas do registro sem etapas. (1): leitor de tela lendo o aviso da parte pessoal, a confirmar. (0): a ficha que fica depois de registrar usa uma marca de "mesma tela" que, numa troca de tela no meio do redesenho, pode manter a ficha antiga (raro); o teste da ficha que fica registra pela conexão interna, não pelo botão.
- Fechadas nesta sessão: topo de Propostas misturando clientes e propostas (idade 1); caixa da resposta com duas linhas (idade 1); "Ligação" duas vezes na linha do tempo (idade 1); cartão Aprovar da Sala sem o que traz (idade 1, do revisor); ficha que pulava para outro cliente e linha do tempo sem resultado e sem "Hoje" (achados de hoje).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sala: etapa 35 da tarefa 4 (recados mais novos primeiro; tarefa vazia não vira a 0).
3. Sobras de idade 2 da usuária de teste, começando por "depois de registrar, a linha do tempo exige rolar" e "Pronto e Confirmar só este lado a lado".
4. Sobras de idade 2 do revisor: teste no navegador do erro ao guardar a proposta e o Enter na quantidade.
5. "O cliente respondeu depois" com a data da resposta, em Propostas.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora antes de anotar); uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar".
