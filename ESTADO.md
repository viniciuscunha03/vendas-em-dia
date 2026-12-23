# Estado da fábrica: Vendas em Dia

Última atualização: 23/12/2026, no fechamento da sessão das 04h (às 07h02). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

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
- Demonstração atualizada às 06h58 (1798019906-aa06); Sala às 06h20 (1798017639-653e).

## Sobras abertas (idade em sessões)

- Usuária de teste (1): no cliente novo, o nome buscado cai no campo Loja (decisão de 22/12: a maioria é loja; fica); a marca "[trecho pessoal descartado]" soa como se a frase não tivesse saído; ela quer guardar "voltou da cirurgia" (só muda com decisão do Vini). (0, ditas por ela às 04h24, 05h47, 06h00 e 06h58): no celular, Propostas fica escondida no menu; o exemplo "(00)" de DDD soa estranho; o aviso de cliente cadastrado tapa o frete por alguns segundos; a frase "Uma parte pessoal saiu" não diz de qual campo e fica miúda; as duas propostas do mesmo cliente podem dizer a mesma data de envio; a edição dos campos da reunião não se mostra editável.
- Revisor (0): "Trocar o retorno" não mostra na tela qual passo sai (a confirmar com a usuária de teste, que não viu essa versão); "contas" cai como palavra de toda tarefa; o Esperar mais de hoje contaria como cobrança na linha só da proposta (sem caso hoje); resposta a pergunta pessoal ("Deu PT? Sim, te retorno amanhã.") vira combinado com a frase; a pergunta "o cliente respondeu?" lê a cópia filtrada e não vê a promessa da frase pessoal. Revisor (1): o registro na ficha de antes de 22/12 segue inteiro (e-mail); a linha nova da Caixa não tem caso na demonstração.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras de idade 1 acima. Sala: sugestões do revisor no diário de 23/12 (pendências do ESTADO que a Sala não mostra; o que cada aprovação traz).
3. Tarefa 19, etapa 7: cortar só a parte pessoal da frase e os e-mails iguais; "diabéticos" só com o sim do Vini.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro; uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte, sem outros testes pesados ao mesmo tempo; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md`; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento".
