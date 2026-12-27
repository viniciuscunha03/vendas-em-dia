# Estado da fábrica: Vendas em Dia

Última atualização: 27/12/2026, no fechamento da sessão das 04h (às 07h08). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 27/12 (todos aprovados pelo revisor; usuária de teste nota 4):
  - Tarefa 19 (Caixa no computador): depois do Enviar, o aviso fica na conversa e não cobre o Abrir a próxima; o foco vai para a conversa enviada, com nome para o leitor de tela. O pulo ao abrir uma conversa era do clique automático do teste, não da tela.
  - Tarefa 18 (Proposta): Enter na quantidade e no frete deixa o número como a conta entendeu; o erro ao guardar aparece no pé, à vista no celular, diz o produto ou "Frete inválido", e o campo errado fica marcado até ser corrigido.
  - Tarefa 4, etapa 36 (Sala): tarefa com uma parte pronta ganha o cartão "Aprovar a parte pronta", que diz o que está pronto e vale só para aquela parte (a tarefa 1 aparece assim agora, também na aba Tarefas, em Esperando você); a nota da usuária vem também do registro.
- Da sessão das 10h de 26/12: tarefa 4 (etapa 35), tarefa 12 (contato novo marcado depois de registrar) e tarefa 14 (Fechar sem gravar, combinados em 320 px).
- Das sessões de 22/12 a 26/12: tarefas 18, 19, 12, 4 (etapas 23 e 29) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 34, 37 e 38 a fazer.
- Demonstração atualizada às 06h55 de 27/12 (versão 1798365355-3e67). Sala atualizada às 07h05 de 27/12 (versão 1798365954-9a7f).

## Sobras abertas (idade em sessões)

- Usuária de teste (4): o total demora um segundo ao tocar no pé (a conferir se ainda vale). (3): "mãe dela no hospital" passa sem aviso no combinado (caso de teste da etapa 7). (2): "O cliente respondeu depois" sem a data; aviso de rascunho cobre o campo de data no celular; registro vem marcado em WhatsApp; contatos da base dizem só "Contato"; "sem resposta" não diz quando tentar de novo; no computador a caixa do Bistrô com espaço sobrando; em 667 px o assunto fica fora da tela. (1): lista da esquerda desce junto ao levar ao contato novo; "Fechar sem gravar" pode soar como jogar fora; Fechar sem gravar parece o Acrescentar combinado no celular; hora "03:30" sem PM (a confirmar). (0): Desfazer logo depois do Enviar não pega (descanso de toque de propósito); "Desfeito" flutua encostado no Enviar; na proposta, com 2,5 na tela, a linha mostra o valor antigo; pedaços de frase no alto da proposta no celular; "Chega até" em mm/dd/aaaa no navegador de teste.
- Revisor (4): sugestão com mais de 3000 letras conta como corrigida; o teste da mensagem alta e o do Abrir a próxima não conferem o Enviar depois; teclado e telas baixas de verdade a confirmar no navegador do Vini; Sala: linhas do registro sem etapas. (3): leitor de tela lendo o aviso da parte pessoal, a confirmar. (2): ficha que fica usa marca de "mesma tela"; teste da ficha que fica registra pela conexão interna. (1): botão cheio desligado com contraste fraco; ordem "mais novos" dos recados a confirmar. (0): com a página rolada até o fim, conversa curta faz a página subir; Clientes sempre volta ao topo sem teste; leitor de tela no aviso novo a confirmar; com o aviso de erro escondido, o pé fica sem o lembrete; número errado de novo sem sair do campo só marca ao sair; item repetido não marca campo; recado sem hora conta como 23:59; Sala: ts.travada e t.travada em dois lugares; selo Testes falhando assusta com a falha do ambiente (etapa 37).
- Fechadas nesta sessão: a tela que sobe ao abrir a conversa e o "E-mail enviado" cobrindo o Abrir a próxima (idade 3, usuária); Enter na quantidade e erro ao guardar sem teste no navegador (idade 3, revisor); foco perdido depois do Enviar; frete que não tirava a marca.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobra de idade 4 da usuária: o total que demora um segundo ao tocar no pé (conferir se ainda vale).
3. Sobras de idade 4 do revisor: sugestão com mais de 3000 letras e o teste do Enviar depois do Abrir a próxima.
4. "O cliente respondeu depois" com a data da resposta, em Propostas (idade 2).
5. Sala: etapa 37 (selo Testes falhando sem a falha do ambiente) e etapas 30 a 34.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora antes de anotar, também a que o revisor escreve); uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` e clica como o mouse; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar"; o sim de uma parte ("parte pronta da tarefa N") muda só aquela parte.
