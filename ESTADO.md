# Estado da fábrica: Vendas em Dia

Última atualização: 27/12/2026, no fechamento da sessão das 10h (às 11h35). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 27/12 (todos aprovados pelo revisor; usuária de teste nota 4):
  - Tarefa 18 (Proposta): tocar no pé sem guardar refaz o total na hora (antes, quase um segundo).
  - Tarefa 18 (Propostas): quem respondeu diz quando ("Respondeu ontem, 19:02", numa linha no celular; a hora desempata) e a janelinha ganha Ver a resposta, que abre o e-mail na Caixa (ler a resposta: de 4 para 2 toques).
  - Tarefa 19 (Caixa): os testes da mensagem alta e do Abrir a próxima agora conferem que o Enviar envia depois.
- Da sessão das 04h de 27/12: tarefa 19 (aviso depois do Enviar no computador), tarefa 18 (Enter e erro ao guardar no pé) e tarefa 4, etapa 36 (cartão "Aprovar a parte pronta").
- Das sessões de 22/12 a 26/12: tarefas 18, 19, 12, 14, 4 (etapas 23, 29 e 35) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade. Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 34, 37 e 38 a fazer.
- Demonstração atualizada às 11h30 de 27/12 (versão 1798381852-754c), já com o Ver a resposta. Sala sem mudança nesta sessão (versão 1798365954-9a7f).

## Sobras abertas (idade em sessões)

- Usuária de teste (4): "mãe dela no hospital" passa sem aviso no combinado (caso de teste da etapa 7). (3): registro vem marcado em WhatsApp; contatos da base dizem só "Contato"; "sem resposta" não diz quando tentar de novo; no computador a caixa do Bistrô com espaço sobrando; em 667 px o assunto fica fora da tela; aviso de rascunho cobre o campo de data no celular. (2): lista da esquerda desce junto ao levar ao contato novo; "Fechar sem gravar" pode soar como jogar fora e parece o Acrescentar combinado no celular; hora "03:30" sem PM (a confirmar). (1): Desfazer logo depois do Enviar não pega (de propósito); "Desfeito" encostado no Enviar; com 2,5 na tela a linha mostra o valor antigo; pedaços de frase no alto da proposta no celular; "Chega até" em mm/dd/aaaa no navegador de teste. (0): no computador, depois de "Você mudou a proposta", a caixa do frete fica atrás da barra do Total; no celular a janelinha de Propostas passa uns 9 px da borda e "Ver a resposta" quebra em duas linhas; a linha de Propostas não diz por onde o cliente respondeu.
- Revisor (4): teclado e telas baixas de verdade a confirmar no navegador do Vini; Sala: linhas do registro sem etapas. (3): leitor de tela no aviso da parte pessoal, a confirmar. (2): ficha que fica usa marca de "mesma tela"; teste da ficha que fica registra pela conexão interna. (1): botão cheio desligado com contraste fraco; ordem "mais novos" dos recados a confirmar. (0) de antes: conversa curta com a página rolada até o fim faz subir; Clientes sempre volta ao topo sem teste; número errado sem sair do campo só marca ao sair; item repetido não marca campo; recado sem hora conta como 23:59; Sala: ts.travada e t.travada em dois lugares; selo Testes falhando assusta com a falha do ambiente (etapa 37). (0) novas: toque no pé no Safari do iPhone a confirmar; teste do arrastar para fora não mede os 0,4 s; teste da resposta de hoje troca o texto na tela.
- Fechadas nesta sessão: o total que demorava um segundo (idade 4, usuária); sugestão com mais de 3000 letras (idade 4, revisor: fechada sem mudança, texto cortado por ela é dela); o Enviar depois da mensagem alta e do Abrir a próxima sem teste (idade 4, revisor); "O cliente respondeu depois" sem a data (idade 2, usuária); "dele" na cliente mulher.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Janelinha de Propostas no celular: passa da borda e "Ver a resposta" quebra (idade 0, pequena).
3. Sobra de idade 4 da usuária: caso de teste da "mãe dela no hospital" (sem afrouxar o filtro; depende da etapa 7).
4. Sala: etapa 37 (selo Testes falhando sem a falha do ambiente) e etapas 30 a 34.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora antes de anotar, também a que o revisor escreve); uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` e clica como o mouse; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar"; o sim de uma parte ("parte pronta da tarefa N") muda só aquela parte.
