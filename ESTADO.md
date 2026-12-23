# Estado da fábrica: Vendas em Dia

Última atualização: 23/12/2026, no fechamento da sessão das 10h (às 11h35). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 23/12 (tudo aprovado pelo revisor; usuária de teste nota 4):
  - Tarefa 19, sobras da etapa 4: o registro na ficha de e-mail guardado inteiro antes de 22/12 perde a parte pessoal na leitura seguinte (também com mais de 60 dias); a demonstração tem um e-mail com parte pessoal (Camila).
  - Caixa: a linha do e-mail com parte pessoal virou "Aviso do painel: o trecho pessoal descartado não aparece aqui. O e-mail inteiro está no seu Gmail.", antes do texto da cliente; no celular, ao abrir a conversa, a mensagem dela fica à vista (em tela baixa, a caixa da resposta fica menor).
- Da sessão das 04h de 23/12 (tudo aprovado pelo revisor):
  - Tarefa 19 (privacidade): etapa 6 (o que ela edita na revisão da reunião passa pelo filtro; combinado e próxima tarefa com parte pessoal são recusados, com a linha marcada; a tela diz quando uma parte pessoal saiu do resumo); etapa 9 (CPF e CNPJ que chegam de fora, no e-mail, no assunto, na reunião e na Agenda, viram "[documento descartado]"); etapa 7, parte da promessa (promessa numa frase pessoal vira combinado sem a frase).
  - Tarefa 12: data anotada na conversa vira "Marcar retorno" (ou "Trocar o retorno") no aviso; o Desfazer do Cumpri diz que o problema segue resolvido; palavra de toda tarefa sozinha não leva a tarefa para a pergunta.
  - Tarefa 18: em Propostas a cobrada vem antes da antiga, que diz "Esta não é cobrada"; o pedido da nota não conta como cobrança.
  - Tarefa 19, etapa 8: no cliente novo, o aviso do número que parece CPF fica logo abaixo do Telefone, marcado e com foco (usuária de teste: nota 4).
  - Tarefa 4: a Sala diz "nenhum commit nos últimos 7 dias" quando a semana não teve commit.
- De 22/12: tarefa 19, etapas 1 a 5 e 8; tarefa 18 (cliente novo na proposta, Recomeçar); tarefa 12 (Cumpri os três, Copiar, Anotar a conversa); tarefa 4, etapa 23; tarefa 1, etapas 4 e 8.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Tarefa 19, etapa 7, a fazer: "clientes diabéticos" (afrouxa o filtro, pergunta abaixo); cortar só a parte pessoal da frase ("O filho dela está internado, ligar semana que vem"); dois e-mails que só mudam na parte pessoal são barrados como iguais.
- Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27 a 30 a fazer.
- Demonstração atualizada às 11h23 (1798035805-2b1d); Sala às 06h20 (1798017639-653e), sem mudança nesta sessão.

## Sobras abertas (idade em sessões)

- Usuária de teste (2): o nome buscado no cliente novo cai no campo Loja (decisão de 22/12: fica); ela quer guardar "voltou da cirurgia" (só muda com decisão do Vini). (1, ditas às 04h de 23/12): no celular, Propostas fica escondida no menu; o exemplo "(00)" de DDD soa estranho; o aviso de cliente cadastrado tapa o frete por alguns segundos; a frase "Uma parte pessoal saiu" da reunião não diz de qual campo e fica miúda; as duas propostas do mesmo cliente podem dizer a mesma data de envio; a edição dos campos da reunião não se mostra editável. (0, sessão das 10h): na Caixa, quer um atalho para abrir o e-mail inteiro no Gmail; em tela baixa a sugestão do assistente fica cortada na caixa menor; depois de enviar, três avisos juntos ("cumpre o próximo passo?", "Abrir a próxima", "E-mail enviado").
- Revisor (1): "Trocar o retorno" não mostra na tela qual passo sai; "contas" cai como palavra de toda tarefa; o Esperar mais de hoje contaria como cobrança na linha só da proposta; resposta a pergunta pessoal ("Deu PT? Sim, te retorno amanhã.") vira combinado com a frase; a pergunta "o cliente respondeu?" lê a cópia filtrada. (0, sessão das 10h): a limpeza do registro de e-mail relê todo o histórico a cada leitura (no Gmail real, virar limpeza única); em 390x568 o alto do Aviso fica sob o topo; o teste não confere o fim da mensagem acima da caixa nem a mensagem mais alta que o espaço; a página da Caixa rola 181 px ao abrir em 1280x600 (a confirmar de onde vem).
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras da usuária de teste de idade 1 acima (Propostas no menu do celular, aviso da reunião sem o campo, edição da reunião que não parece editável, "(00)", aviso que tapa o frete, mesma data de envio): passam da idade 2 na próxima sessão.
3. Sobras do revisor de idade 1. Sala: sugestões do revisor no diário de 23/12, sessão das 04h.
4. Tarefa 19, etapa 7: cortar só a parte pessoal da frase e os e-mails iguais; "diabéticos" só com o sim do Vini.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento".
