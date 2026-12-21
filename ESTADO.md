# Estado da fábrica: Vendas em Dia

Última atualização: 21/12/2026, no fechamento da sessão das 04h (às 07h07). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 21/12 (tudo aprovado pelo revisor):
  - Tarefa 1, etapa 8: a conversa da reunião, antes de ser ligada a um cliente, fica na pasta privada, que o assistente não lê; a pasta antiga muda sozinha. A folha diz onde salvar no computador, com Copiar o caminho (usuária de teste: nota 4).
  - Tarefa 18 (Tarefas): a cobrança da proposta cabe inteira no celular ("Cobrança 2 de 3" com a dica da mensagem); tocar nela abre a mensagem pronta; a ficha tem Ver em Tarefas (nota 4). Sobras antigas fechadas: a cliente que respondeu na conversa da proposta não é mais cobrada aos 7 dias; mensagem do problema sem o pedido do mesmo dia; passo com "depois" não sai ao resolver a proposta.
  - Tarefa 12 (Clientes): "Marcar para 11/12"; o problema resolvido fica na linha do tempo no dia em que resolveu; depois do Resolvido, Cumpri os dois (2 toques onde eram 3); depois de mensagem, a pergunta destaca Ainda não (nota 4).
- De 19 e 20/12: tarefas 1 (etapa 4), 18, 12 e 4 (detalhe na lista).
- Já aprovado por você e ainda fora do main (main parado): tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto. Tarefa 12: falta a etapa 8. Tarefa 4: etapa 23 travada; 25, 27, 28, 29 e 30 (nova, do revisor) a fazer.
- Demonstração atualizada hoje (1797847664-deb6). A Sala não mudou; na supervisão de hoje, a tarefa 1 aparece em construção sem Aprovar e a primeira pergunta é uma de 16/12 já decidida (etapas 27 e 28 da tarefa 4).

## Sobras abertas (idade em sessões)

- Revisor (1): com duas propostas abertas do mesmo cliente, a contagem da cobrança e o dia da próxima podem falar de propostas diferentes.
- Usuária de teste e revisor (0): a tarefa do mesmo problema fica fora do Cumpri os dois; depois do Mandei em Tarefas só o aviso conta que cobrou; no Registrar contato o "Como foi" vem em WhatsApp quando ela ligou; teste de seFalhar (sem telefone) e de "Proposta 2/visita" e "entao".
- A confirmar no celular do Vini: aviso cobrindo o Marcar para (não reproduzido aqui); copiar o caminho pelo menu; campos de data (6).
- Limites aceitos hoje (na lista, tarefa 18): "Pix 7d9f abcd"; teto vindo do outro negócio.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 1 e 0, com teste que falha sem a mudança.
3. Tarefa 1, etapa 6.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; conversa crua em `privado/reunioes-entrada/`, conversas de teste em `testes/conversas-de-exemplo/`; enviar ao GitHub só depois da resposta do revisor (hoje falhou duas vezes: envie só o commit aprovado); commit só com testes passando (&&); sem hora futura; uma linha no registro a cada troca de tarefa; tela: navegador_todos numa cópia à parte (git worktree), sem trocar o commit da cópia enquanto ele roda; para ver um teste de navegador falhar sem a mudança, gere a demonstração de novo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/; mexeu na lista, rode o teste da Sala; fechamento com commit que começa com "Fechamento".
