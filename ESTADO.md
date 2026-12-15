# Estado da fábrica: Vendas em Dia

Última atualização: 15/12/2026, 07h40, no fechamento da sessão das 4h (fecha o dia). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 11, mudanças de hoje: a ficha abre com o que você deve ao cliente e está atrasado ou vence hoje, e com o problema aberto; registrar que o cliente respondeu encerra o retorno vencido; o que é feito pela ficha conta no dia e no Fechar o dia; Clientes tem o grupo Sem próximo passo; nota baixa vem logo depois dos urgentes; o painel cabe em celular pequeno. Usuária de teste: Clientes 5, Tarefas 4, Caixa 4. Como ver: demonstração, Clientes, Casa Pimenta, Registrar contato, depois Tarefas, Fechar o dia.
- Tarefa 4 (Sala), etapas 1 a 12.
- De antes: tarefa 6 (placar) inteira; tarefa 16 inteira; tarefa 11 inteira; tarefa 10, etapas 5 a 8 e o Abrir a próxima.
- Telas com mudança nova: Início, Tarefas, Caixa de entrada, Agenda, Reuniões, Clientes, Bem-estar, Números do mês.
- Demonstração (versão 1797331223-adc2) e Sala (versão 1797331221-9a7d) publicadas às 07h40, iguais ao repositório.

## Em andamento e onde parou

- Fechar o dia separa resolvido de tentativa (53c4b78): revisor aprovou; a usuária de teste ainda não viu. Começar por esse teste.
- Tarefa 4: etapa 13 a fazer (Sala avisar nota do diário que não entendeu).
- Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).

## Sobras abertas (idade em sessões)

- Prazo do problema aberto cai uma semana à frente (pergunta 3 ao Vini; 4).
- Contato registrado pela ficha e devolvido à lista fica pendente citando um retorno que a ficha já não tem (revisor, 0).
- Tentativa sem resposta para quem tem e-mail esperando (Quitanda do Ipê) não aparece no dia (revisor, 0).
- Ficha da Aurora repete a mesma entrega em quatro lugares; caixa da resposta da Caixa corta a última linha à vista (usuária, 0).
- Números do mês em celular pequeno: título cortado, tela comprida, "Positivação" não é palavra dela (usuária, nota 3, 0).
- Quem pediu para não ser chamado: o servidor aceita gravar próximo passo e o Mandei do WhatsApp; não aciona contato (auditor, 0; segurança, fazer logo).
- Fechar o dia: com Só anotar ou WhatsApp, o atrasado não aparece nos urgentes que ficam (revisor, 0).
- Quando falta levar algo para a ficha, o teste não confere o Ver ficha à vista em 390 (revisor, 1).
- Barra de abas apertada em 320 px (revisor, 0).
- Placar: tempo de resposta sem histórico na demonstração; positivação sem cartão próprio; contatos da base não contam (2).
- Revisor: nome de tela do registro fora da lista é ignorado sem aviso; paridade do "não chamar" no aviso da nota baixa sem teste (2, passar à frente).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. A trava de quem pediu para não ser chamado no servidor e as duas sobras do revisor com 2 sessões.
3. Números do mês no celular (nota 3) e a repetição na ficha da Aurora.
4. Depois: tarefa 1 (juntar o painel ao agente de vendas). Ler antes agente-de-vendas/.claude/settings.json, que não pode mudar sem o Vini.

## Perguntas ao Vini

1. Levar ao main só a fábrica nova (.claude e CLAUDE.md), para os agentes certos rodarem? Opções: A sim ou B esperar. Recomendamos: A, porque a usuária de teste roda improvisada.
2. Tempo de resposta sem WhatsApp, só e-mail, até ler o WhatsApp? Opções: A sim ou B esperar. Recomendamos: A, porque o painel ainda não lê WhatsApp.
3. Prazo do problema aberto: 48 horas de expediente (uma semana) ou 2 dias úteis? Opções: A 2 dias úteis ou B manter. Recomendamos: A, porque o documento fala em 48 horas.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; antes de entregar tela, rodar testes/navegador_todos.py (4 minutos); mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
