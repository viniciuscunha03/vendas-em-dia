# Estado da fábrica: Vendas em Dia

Última atualização: 21/12/2026, no fechamento da sessão das 10h (às 11h35). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 21/12 (tudo aprovado pelo revisor):
  - Tarefa 18: com duas propostas do mesmo cliente, Tarefas mostra uma linha só e cobra a mais nova; ficha, aviso e mensagem pronta falam dela.
  - Tarefa 12: copiar o número também faz o Registrar contato vir em Ligação; em Tarefas, depois de ligar ou copiar, Respondeu e Sem resposta gravam Ligação, e o aviso diz isso (usuária de teste: nota 4). Se o envio falhar, o segundo toque ainda grava Ligação, e a falha fica só no aviso.
- Da sessão das 04h de 21/12: tarefa 1 (etapa 8, conversa crua na pasta privada), 18 (cobrança no celular) e 12 (Cumpri os dois).
- De 19 e 20/12: tarefas 1 (etapa 4), 18, 12 e 4 (detalhe na lista).
- Já aprovado por você e ainda fora do main (main parado): tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto. Tarefa 12: falta a etapa 8. Tarefa 4: etapa 23 travada; 25, 27, 28, 29 e 30 a fazer.
- Demonstração atualizada hoje às 11h30 (1797863448-3c94). A Sala não mudou.

## Sobras abertas (idade em sessões)

- Usuária de teste e revisor (1): a tarefa do mesmo problema fica fora do Cumpri os dois; depois do Mandei em Tarefas só o aviso conta que cobrou; teste de seFalhar (sem telefone) e de "Proposta 2/visita" e "entao"; botões da pergunta única que mudam de lugar.
- Revisor (0): tela Propostas mostra as duas propostas do mesmo cliente como esperando; a antiga reaberta em outro dia usa a validade da outra; o Mandei no WhatsApp liga ao primeiro negócio aberto; falta teste de Ligar na ficha e Respondeu em Tarefas; copiar outro número enquanto o envio volta perde a marca nova; o cartão Agora sem teste de falha no envio (some antes da resposta).
- Usuária de teste (0): o atalho Respondeu do cartão Agora não pede o que conversaram; Copiar da lista de Clientes e Copiar número parecem coisas diferentes no celular.
- A confirmar no celular do Vini: aviso cobrindo o Marcar para; copiar o caminho pelo menu; campos de data.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 1, com teste que falha sem a mudança.
3. Tarefa 1, etapa 6.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado (git push origin COMMIT:homologacao); commit só com testes passando; sem hora futura no registro (veja a hora antes de gravar); uma linha no registro a cada troca de tarefa, com etapas; navegador_todos numa cópia à parte (git worktree); gerar_demo.py no mesmo commit; web/app.js vem de web/js/; mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` (o tipo próprio não existe nas sessões); fechamento com commit que começa com "Fechamento".
