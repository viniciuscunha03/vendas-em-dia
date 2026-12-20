# Estado da fábrica: Vendas em Dia

Última atualização: 20/12/2026, no fechamento da sessão das 04h (às 07h13). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 04h de 20/12 (tudo aprovado pelo revisor; tela Clientes, salvo onde diz):
  - Tarefa 18: depois de enviar a proposta, a ficha e a lista dizem "Esperando a proposta" e o dia em que Tarefas vai cobrar, rever a vencida ou perguntar se encerra; no dia, onde fica em Tarefas. Com passo marcado, a ficha e a lista também lembram a proposta sem resposta.
  - Tarefa 18: cobranças mais naturais (WhatsApp): da segunda em diante não se apresenta de novo; a base diz qual cobrança é; o Mandei diz "cobrança 2 de 3"; perto de vencer, o dia da semana; no dia do envio, só avisa que saiu (se o e-mail saiu). Usuária de teste: nota 5 (antes 3).
  - Tarefa 18: mensagem do problema diz qual pedido; recusada só põe "Parado" em quem já comprou; passo com outra coisa junto não some; teto do valor final para negócio de valor zero; chave Pix com grupo de letras no meio trava. Na Caixa, o aviso do rascunho não corta mais em 320 px.
  - Tarefa 12: na ficha com problema aberto, uma pergunta só, com o que fecha junto; "Resolvi tudo" fecha problema, passo e combinado num toque, com Desfazer. Usuária de teste: nota 4.
- Da sessão das 10h de 19/12: tarefa 18, texto mudado à mão na Caixa fica guardado; tarefa 12, "Passo feito" no lugar de "Resolve" (Clientes, Caixa, Tarefas; a nota que apontava o Resolvido e o "Ver o problema" saíram hoje com a pergunta única); chave Pix em pedaços.
- Da sessão das 04h de 19/12: tarefa 18, etapas 4, 6 e 7; tarefa 4, etapas 22, 24, 26 e sobras da 20.
- Já aprovado por você e ainda fora do main (main parado): tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono).
- Tarefa 1: etapa 4 (mudar a pasta `painel/` para dentro do `agente-de-vendas/`) não começou. Atenção: já existe `agente-de-vendas/painel/` (alteracoes.md, ideias.md, versoes); a mudança precisa decidir onde ficam esses arquivos. O resto da 5 está travado (settings.json). A 6 não começou.
- Tarefa 4: etapa 23 travada numa pergunta abaixo; etapa 25 a fazer. Tarefa 12: falta a etapa 8 (Bling real).
- Demonstração atualizada no fechamento (versão 1797761610-ca0b, inclui e6c0127). Sala sem mudança de código; sugestões do revisor são as etapas 27 a 29 da tarefa 4.
- O ramo antigo `proposta-esperando-ficha` segue no GitHub sem uso (apagar ramo foi bloqueado nesta sessão).

## Sobras abertas (idade em sessões)

- Depois do "Resolvi tudo", a lista põe o cliente em "Sem próximo passo" enquanto a ficha sugere um passo (0).
- Logo depois do Mandei, o aviso "Mensagem registrada" com Desfazer aparece junto da pergunta única, e não fica claro o que desfaz (0).
- WhatsApp: não há como marcar "sem resposta" na folha; o Mandei já conta como cobrança (0).
- Revisor, pequenas (0): pedido feito no mesmo dia do problema entra na mensagem; com dois negócios, o teto pode vir da proposta do outro; "Mandar tabela depois ligar" sai inteiro; uma resposta dela na conversa da proposta conta como envio do dia; "Pix 7d9f abcd" (grupo de letras no fim) passa; os testes de navegador da lista com a proposta são só em 1280 px; o recuo de 140 px da pergunta única depende da altura do topo.
- Conversas de proposta de antes de 19/12 não guardam o texto de origem (1, pequeno; dado antigo).
- Campos de data mês antes do dia no navegador de teste: a confirmar no celular do Vini (4).
- Fechadas hoje: ficha depois da proposta; pergunta única; mensagem do problema; limites da etapa 6; chave Pix "abcd"; 320 px do rascunho; relógio do menu (conferido, funciona pelo menu).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Tarefa 1, etapa 4: primeiro decidir, por escrito no diário, o nome da pasta (conflito com `agente-de-vendas/painel/`), depois mudar em pedaços com os testes. Não mexer em nenhum settings.json.
3. Sobras de idade 0 acima, a começar pelo "sem resposta" no WhatsApp, com a usuária de teste.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise (a sessão não pode mexer nesse arquivo).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou (confira com `TZ=America/Sao_Paulo date` antes de gravar; hoje escapou em seis commits, até 6 minutos, corrigido no fechamento); gravar etapas_total e etapas_concluidas em toda linha do registro; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree); rode ferramentas/gerar_demo.py e grave a demonstração no mesmo commit; o web/app.js é montado de web/js/ (mude lá); a paridade com a demonstração acha defeitos de verdade (hoje achou um); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
