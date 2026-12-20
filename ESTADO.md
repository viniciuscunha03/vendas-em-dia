# Estado da fábrica: Vendas em Dia

Última atualização: 20/12/2026, no fechamento da sessão das 10h (às 11h10). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 20/12 (tudo aprovado pelo revisor):
  - Tarefa 1, etapa 4: o painel do vendedor mudou para dentro do agente (`agente-de-vendas/painel-do-vendedor/`); a trava do agente passa a proteger o registro e as conversas ligadas. Quem já usava o painel move `painel/privado/` uma vez.
  - Tarefa 18 (Clientes): no Mandei da cobrança, o aviso diz que sem resposta não precisa marcar e quando Tarefas lembra de cobrar. Usuária de teste: nota 4.
  - Tarefa 12 (Clientes): depois do "Resolvi tudo", a lista mostra a mesma sugestão de passo da ficha, em duas linhas (nota 4); o botão do aviso do Mandei diz "Desfazer o Mandei" (nota 4).
- Da sessão das 04h de 20/12: tarefa 18 (ficha e lista esperam a proposta; cobranças do WhatsApp mais naturais; mensagem do problema com o pedido; sobras da etapa 6 e da chave Pix); tarefa 12 (pergunta única e "Resolvi tudo").
- Das sessões de 19/12: tarefa 18, etapas 4, 6 e 7 e texto mudado à mão; tarefa 12, "Passo feito"; tarefa 4, etapas 22, 24, 26 e sobras da 20.
- Já aprovado por você e ainda fora do main (main parado): tarefas 11, 18 (etapas 1, 2, 3 e 5), 4 (etapas 1 a 21) e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12 às 16h01, mas NÃO foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 1: etapa 8 nova (levar a pasta de entrada das conversas para dentro de `privado/`), com plano escrito na lista; até lá a conversa crua fica fora da trava, e o agente é orientado a não ler. Etapa 5 travada no settings.json; 6 a fazer.
- Tarefa 18: falta a etapa 8 (Bling real) e, na etapa 1, o envio pelo WhatsApp e o desconto (teto do dono). Tarefa 12: falta a etapa 8. Tarefa 4: etapa 23 travada numa pergunta abaixo; 25, 27, 28 e 29 a fazer.
- Sala e demonstração atualizadas hoje (Sala 1797773304-535b, já no caminho novo da demonstração, a confirmar no navegador do Vini; demonstração 1797775742-39bd).
- O ramo antigo `proposta-esperando-ficha` segue no GitHub sem uso.

## Sobras abertas (idade em sessões)

- Logo depois de um Mandei comum, o "Resolvi tudo" da pergunta única tem destaque, e "Ainda não" é o mais provável (0; usuária de teste). Atenção: a pergunta pode vir de mensagem, e-mail ou registro; achar de onde antes de mudar o destaque.
- Tarefas: a linha da cobrança da proposta corta no celular ("como prazo ou...") e o bloco "Propostas em aberto" vem fechado (0; usuária de teste).
- Ficha: "Lembrar em 11/12" parece alarme, e a linha do tempo diz "Problema resolvido" com a data do problema (0; usuária de teste).
- Revisor, pequenas: com duas propostas abertas do mesmo cliente, a contagem da cobrança e o dia da próxima podem falar de propostas diferentes (0); pedido feito no mesmo dia do problema entra na mensagem; teto pode vir da proposta do outro negócio; "Mandar tabela depois ligar" sai inteiro; resposta na conversa da proposta conta como envio do dia; "Pix 7d9f abcd" passa; testes da lista com proposta só em 1280 px; recuo de 140 px da pergunta única depende do topo (1).
- Conversas de proposta de antes de 19/12 não guardam o texto de origem (2, dado antigo). Campos de data mês antes do dia no navegador de teste: a confirmar no celular do Vini (5).
- Fechadas hoje: "sem resposta" no WhatsApp; lista sem o passo sugerido; Desfazer sem dizer o quê.

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Tarefa 1, etapa 8 (segurança: conversa crua dentro da trava), seguindo o plano da lista.
3. Sobras de idade 0 acima, com a usuária de teste nos dois tamanhos.

## Perguntas ao Vini

1. Quem ainda não é cliente pode receber proposta? Opções: A cadastrar no painel ou B só depois do Bling. Recomendamos: A, porque o orçamento chega antes do pedido.
2. A Sala pode ler os arquivos de cada commit? Opções: A sim ou B não. Recomendamos: A, porque acha tela mudada sem aviso.

Na fila, quando abrir vaga: qual é o teto de desconto do dono na proposta (até lá, sem desconto).

Pendente dele, sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: o painel agora está em `agente-de-vendas/painel-do-vendedor/` (dentro do agente, `painel/` é a outra pasta, do painel do mês); enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou (o revisor gravou horas à frente hoje; peça a hora real no pedido); gravar etapas_total e etapas_concluidas em toda linha do registro; antes de entregar tela, rodar testes/navegador_todos.py numa cópia à parte (git worktree); rode ferramentas/gerar_demo.py e grave a demonstração no mesmo commit; o web/app.js é montado de web/js/ (mude lá); mexeu na lista, rodar de novo o teste da Sala; o topo da Sala reconhece o fechamento pelo commit que começa com "Fechamento". Mudou caminho que a Sala lê: atualizar a Sala no mesmo minuto do envio. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
