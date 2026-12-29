# Estado da fábrica: Vendas em Dia

Última atualização: 29/12/2026, no fechamento da sessão das 04h (às 07h00), que fechou o dia. A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 29/12 (todos aprovados pelo revisor; usuária de teste: de nota 2 para 4 no celular e no computador):
  - Tarefa 18 (Propostas): mudar as datas pelo teclado não tira mais o cursor do campo; 31 de fevereiro volta a data de antes, sem vermelho, e a frase diz qual data voltou; o aviso das datas espera uma pausa e nunca mostra data que ela não escreveu; a Vale até além de 60 dias avisa junto da data, com o último dia aceito, e o calendário não oferece dia passado nem mais de 60 dias; o erro dos 60 dias marca o campo; mudar a data tira o verde de guardado; frete todo marcado não perde a marca quando a conta se refaz (era a causa do teste que falhava às vezes).
  - Tarefa 19 (Caixa no computador): a caixa da resposta fica da altura do texto, sem linhas vazias (sobra de idade 4 fechada). Usuária: 4 em 1280x800, 2 em 1280x600 (limite que já existia, abaixo).
- Da sessão das 10h de 28/12: tarefa 12 (Respondeu ou Sem resposta na caixa da lista, relógio) e tarefa 19 ("Espera há" na linha do assunto).
- Da sessão das 04h de 28/12: tarefas 18, 19, 12, 14 e 4 (etapa 37), como no diário de 28/12.
- Das sessões de 22/12 a 27/12: tarefas 18, 19, 12, 14, 4 (etapas 23, 29, 35 e 36) e 1 (etapas 4 e 8), como nos diários.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade: tudo desta sessão está no homologacao (último commit de código 66bd9c2). O ramo sessao-data-teclado já entrou e pode ser apagado.
- Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 34 e 38 a fazer.
- Demonstração atualizada às 06h56 de 29/12 (versão 1798538154-5964). Sala atualizada às 06h07 de 28/12 (versão 1798448823-a5eb).

## Sobras abertas (idade em sessões)

- Usuária de teste (6): registro vem marcado em WhatsApp (decisão tomada); contatos da base dizem só "Contato" (falta o canal na base fictícia). (4): lista da esquerda desce junto ao levar ao contato novo; "Fechar sem gravar" pode soar como jogar fora; hora "03:30" sem PM (a confirmar). (3): Desfazer logo depois do Enviar não pega (de propósito); "Desfeito" encostado no Enviar; com 2,5 na tela a linha mostra o valor antigo; pedaços de frase no alto da proposta no celular; datas em mm/dd/aaaa no navegador de teste (a confirmar num celular em português). (2): "Daqui a 30 min" com tudo adiado volta o mesmo item; buraco depois do Enviar; em 320x568 a caixa da resposta cobre parte da mensagem; "Acrescentar combinado" só dentro de Editar; aviso de parte pessoal sem outra frase. (1): Tarefas: caixa vazia não mostra o Sem resposta; aviso do Respondeu cobre a linha; "Tentou contato" empurra a lista no celular; selo do topo da Caixa discreto. (0): na proposta a frase vermelha fica no pé, longe da data; Caixa em 1280x600 com duas linhas, assinatura escondida (limite para o Enviar ficar à vista; nota 2).
- Revisor (7): teclado e telas baixas de verdade a confirmar no navegador do Vini; Sala: linhas do registro sem etapas, barras vazias. (6): leitor de tela no aviso da parte pessoal. (5): ficha que fica usa marca de "mesma tela"; teste da ficha registra pela conexão interna. (4): botão cheio desligado com contraste fraco; ordem "mais novos" dos recados. (3): os da lista de 28/12 (conversa curta faz subir; Clientes volta ao topo sem teste; número errado só marca ao sair; item repetido não marca campo; recado sem hora conta como 23:59; ts.travada e t.travada; toque no pé no Safari; teste do arrastar; teste da resposta de hoje). (1): leitor de tela não diz que tocar no relógio devolve o item; filtro: "ela está no hospital" sem parente passa (limite anotado). (0): página da proposta aberta de um dia para o outro mantém o mínimo de ontem no calendário (servidor recusa).
- Auditor (0): tentativa de conexão com accounts.google.com durante os testes rodando juntos, barrada pela rede; achar a origem (talvez o próprio Chromium). navegador.py falhou uma vez em reuniões rodando junto com os outros e passou sozinho.
- Fechadas nesta sessão: data da proposta pelo teclado (idade 2); navegador_frete_guardar falhando às vezes; caixa do Bistrô com espaço sobrando (idade 4); limite de 60 dias só ao guardar.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sala (tarefa 4), sugestões do revisor: "sem andamento anotado" no lugar da barra vazia; aviso de commit citado que não está no homologacao; aprovação sem tarefa em destaque. Depois, etapas 30 a 34.
3. Sobras de idade 4 da usuária (lista da esquerda que desce; "Fechar sem gravar").
4. Origem da conexão com accounts.google.com nos testes.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora com date antes de anotar); corrigir linha do registro só por programa que confere data e agente, nunca por troca de texto solta (nesta sessão uma troca caiu numa linha de 23/12 e foi desfeita); nunca "git stash" na pasta principal com o registro aberto; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte; gerar_demo.py no mesmo commit (os testes de navegador avulsos não regeram a demonstração; rode gerar_demo antes); web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` e clica como o mouse; teste de tela com corrida de tempo: provoque a corrida no teste (conta refeita de propósito, resposta atrasada), não dependa do relógio; no Chrome, o aviso de mudança de uma data pode chegar com o cursor "fora" do campo: use a marca do próprio campo (data-cursor); fechamento com commit que começa com "Fechamento".
