# Estado da fábrica: Vendas em Dia

Última atualização: 25/12/2026, no fechamento da sessão das 10h (às 11h22). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 25/12 (aprovado pelo revisor; usuária de teste nota 4):
  - Tarefa 19: na revisão da reunião, enquanto ela digita, o painel avisa junto do campo que há parte pessoal ("sai ao gravar" no resumo, no que o cliente quer e nas objeções; "tire antes de gravar" no combinado e na próxima tarefa). Com a recusa na tela fica um recado só; no celular o aviso fica acima do pé fixo.
- Da sessão das 04h de 25/12: tarefa 18 (frete ao vivo, Guardar no primeiro toque, cursor na quantidade, reaberta diz quando saiu, "Você" na ficha) e tarefa 19 (mensagem longa na Caixa, Enviar à vista em tela baixa, resumo corrigido é dela).
- Das sessões de 24/12, 23/12 e 22/12: tarefas 18, 19, 12, 4 (etapa 23) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 e 34 a fazer.
- Demonstração atualizada às 11h10 de 25/12 (versão 1798207835-6ddd). Sala sem mudança desde 23/12.

## Sobras abertas (idade em sessões)

- Usuária de teste (1): o topo de Propostas mistura clientes e propostas (era 2, segue: passa à frente na próxima); na Caixa a caixa da resposta mostra só duas linhas da sugestão; no computador a tela sobe um pouco ao abrir cada conversa; o aviso "E-mail enviado" cobre parte do Abrir a próxima em tela baixa; "Ligação" duas vezes na linha do tempo; depois de registrar, a linha do tempo exige rolar; "Pronto" e "Confirmar só este" lado a lado na revisão da reunião; o total demora um segundo ao tocar no pé. (0): "Ligar para saber como está a mãe dela no hospital" passa sem aviso no combinado (caso de teste da etapa 7 da tarefa 19, depende das perguntas ao Vini sobre o filtro).
- Revisor (1): erro ao guardar a proposta sem teste no navegador; Enter na quantidade deixa o texto sem o formato do servidor; sugestão com mais de 3000 letras conta como corrigida; o teste da mensagem alta e o do Abrir a próxima não conferem o Enviar depois; teclado e telas baixas de verdade a confirmar no navegador do Vini. Sala: cartão de aprovação sem o que traz e desde quando (etapa 29 da tarefa 4); linhas do registro sem etapas. (0): leitor de tela lendo o aviso da parte pessoal, a confirmar.
- Fechadas nesta sessão: nada avisava da parte pessoal antes de gravar a reunião (idade 1); duas sobras do revisor sobre o aviso depois de outro erro; Guardar rascunho ativo com proposta vazia (decisão: o rascunho vazio é o lembrete "para terminar" da tela Propostas, testado desde 18/12).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Topo de Propostas sem misturar clientes e propostas (sobra de idade 1, a mais velha).
3. Sala: etapa 29 da tarefa 4 (cada cartão de aprovação diz o que traz e desde quando), recomendada pelo revisor.
4. Sobras de idade 1 da usuária de teste, começando pela caixa da resposta de duas linhas.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar".
