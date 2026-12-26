# Estado da fábrica: Vendas em Dia

Última atualização: 26/12/2026, no fechamento da sessão das 10h (às 11h36). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 26/12 (todos aprovados pelo revisor; usuária de teste nota 4 em cada tela):
  - Tarefa 4, etapa 35: a Sala não mostra mais trabalho sem número como a tarefa 0; aprovação do revisor sem tarefa vira aviso no topo; recados lidos dos mais novos.
  - Tarefa 12 (ficha): depois de registrar, a tela leva ao contato novo, marcado; se apareceu uma pergunta no alto (resolve o problema?), ela vem antes.
  - Tarefa 14 (sobras de tela da reunião): "Fechar sem gravar" no lugar de "Pronto", "Confirmar só este" em destaque; em 320 px os combinados cabem na tela.
- Da sessão das 04h de 26/12: tarefas 18 (topo de Propostas), 19 (caixa da resposta com 5 linhas), 12 (linha do tempo da ficha) e 4 (etapa 29, cartão Aprovar).
- Das sessões de 25/12, 24/12, 23/12 e 22/12: tarefas 18, 19, 12, 4 (etapa 23) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 34 e 36 a fazer.
- Demonstração atualizada às 11h32 de 26/12 (versão 1798295515-d8e8). Sala atualizada às 10h25 de 26/12 (versão 1798291535-fb0b).

## Sobras abertas (idade em sessões)

- Usuária de teste (3): no computador a tela sobe um pouco ao abrir cada conversa; o aviso "E-mail enviado" cobre parte do Abrir a próxima em tela baixa; o total demora um segundo ao tocar no pé. (2): "mãe dela no hospital" passa sem aviso no combinado (caso de teste da etapa 7). (1): "O cliente respondeu depois" sem a data da resposta; no celular o aviso de rascunho guardado cobre o campo de data; o registro vem marcado em WhatsApp; contatos da base dizem só "Contato"; "sem resposta" não diz quando tentar de novo; no computador a caixa da resposta do Bistrô mostra 4 linhas com espaço sobrando; em 667 px o assunto e o "Espera há" ficam acima, fora da tela. (0): no computador, ao levar ao contato novo, a lista da esquerda desce junto; "Fechar sem gravar" pode soar como jogar fora (falta "mudado, ainda não gravado" perto do campo); no celular Fechar sem gravar parece o Acrescentar combinado logo acima; hora "03:30" sem PM em campo estreito (a confirmar em aparelho real).
- Revisor (3): erro ao guardar a proposta sem teste no navegador; Enter na quantidade deixa o texto sem o formato do servidor; sugestão com mais de 3000 letras conta como corrigida; o teste da mensagem alta e o do Abrir a próxima não conferem o Enviar depois; teclado e telas baixas de verdade a confirmar no navegador do Vini. Sala: linhas do registro sem etapas. (2): leitor de tela lendo o aviso da parte pessoal, a confirmar. (1): ficha que fica usa marca de "mesma tela" (raro); teste da ficha que fica registra pela conexão interna. (0): botão cheio desligado com contraste fraco (1,98 no claro); ordem "mais novos" dos recados a confirmar no navegador do Vini.
- Fechadas nesta sessão: linha do tempo exige rolar e Pronto ao lado de Confirmar só este (idade 2, usuária); tarefa vazia virando a 0 e recados mais antigos (Sala, revisor); campo Fim passando da borda em 320 px (achado de hoje).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 3 da usuária de teste, começando por "a tela sobe ao abrir cada conversa" e "E-mail enviado cobre o Abrir a próxima".
3. Sobras de idade 3 do revisor: teste no navegador do erro ao guardar a proposta e o Enter na quantidade.
4. Sala: etapa 36 (tarefa 1 com parte esperando ganha cartão; notas da usuária vindas do registro).
5. "O cliente respondeu depois" com a data da resposta, em Propostas.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora antes de anotar); uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar"; depois de registrar, pergunta no alto da ficha vem antes do contato novo.
