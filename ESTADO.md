# Estado da fábrica: Vendas em Dia

Última atualização: 15/12/2026, 11h32, no fechamento da sessão das 10h (ajustes; não fecha o dia). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Tarefa 11, mudanças de hoje (04h e 10h): quem pediu para não ser chamado fica protegido também no servidor; a ficha abre com o que você deve e com o problema aberto, pergunta se o combinado também foi cumprido e sugere o próximo passo já anotado; Registrar contato não dá baixa sem você escolher o resultado; Fechar o dia conta certo quem fica para amanhã. Usuária de teste: Clientes 4, Tarefas 4. Como ver: demonstração, Clientes, Empório Aurora, Registrar contato, Respondeu, Salvar; depois Tarefas, Fechar o dia.
- Tarefa 6 (placar) inteira, com Números do mês começando por quanto vendeu a mais ou a menos e quantos faltam comprar (usuária de teste: 4, era 2).
- Tarefa 4 (Sala), etapas 1 a 13.
- De antes: tarefa 16 inteira; tarefa 10, etapas 5 a 8 e o Abrir a próxima.
- Telas com mudança nova: Início, Tarefas, Caixa de entrada, Agenda, Reuniões, Clientes, Bem-estar, Números do mês.
- Demonstração (versão 1797345110-90f5) e Sala (versão 1797345101-7c24) publicadas às 11h31, iguais ao repositório.

## Em andamento e onde parou

- Nada pela metade. Tarefa 12: falta só a etapa 8 (Bling real, depende da tarefa 1 e da conta de teste).

## Sobras abertas (idade em sessões)

- Prazo do problema aberto cai uma semana à frente (pergunta 3 ao Vini; 5).
- Placar: tempo de resposta sem histórico na demonstração; contatos da base não contam (3, passar à frente ou decidir que ficam).
- Contato registrado pela ficha e devolvido à lista fica pendente citando um retorno que a ficha já não tem (revisor, 1).
- E-mail esperando de quem ela acabou de ligar (Quitanda do Ipê): o Fechar o dia não avisa (revisor e usuária, 1).
- Caixa da resposta da Caixa corta a última linha à vista (usuária, 1). Barra de abas apertada em 320 px (revisor, 1). Teste do Ver ficha à vista em 390 quando falta levar algo (revisor, 2, fazer logo).
- Só anotar conta como retorno em dia no placar, e a ficha diz que segue esperando (revisor, 0; muda a conta).
- Ficha da Aurora: Resolvido e Cumpri são dois toques para a mesma entrega (usuária, 0). Passo sugerido e tirado à mão volta no dia seguinte (revisor, 0).
- Topo de Tarefas conta a tentativa como feito, diferente do Fechar o dia (usuária, 0).
- Números: "retornos em dia pior (0% contra 100%)" ela leu duas vezes; prefere "Nenhum dos 3 foi feito no prazo" (usuária, 0).
- Antes do Gmail real: normalizar hora e endereço e conferir o remetente, para a trava de quem pediu para não ser chamado (revisor, 0; tarefa 3).
- Teste do Último combinado com dois combinados abertos (revisor, 0). Registrar contato em 320 x 568: a frase "fica feito" abre atrás do Salvar (revisor, 0).

## Próximo objetivo

0. Pedido do Vini (15/12, 16h08): a sessão das 04h03 de 16/12 é de descoberta, com Envio de Proposta como tema obrigatório (recado na Sala). Aplicar antes as aprovações dos recados; não mudar código.

1. Recados do Vini na Sala (devolução primeiro).
2. Sobras com 2 sessões ou mais e o "Só anotar" no placar.
3. Tarefa 1 (juntar o painel ao agente de vendas). Ler antes agente-de-vendas/.claude/settings.json, que não pode mudar sem o Vini.

## Perguntas ao Vini

1. Levar ao main só a fábrica nova (.claude e CLAUDE.md), para os agentes certos rodarem? Opções: A sim ou B esperar. Recomendamos: A, porque a usuária de teste roda improvisada.
2. Tempo de resposta sem WhatsApp, só e-mail, até ler o WhatsApp? Opções: A sim ou B esperar. Recomendamos: A, porque o painel ainda não lê WhatsApp.
3. Prazo do problema aberto: 48 horas de expediente (uma semana) ou 2 dias úteis? Opções: A 2 dias úteis ou B manter. Recomendamos: A, porque o documento fala em 48 horas.

Pendente dele, sem pressa: autorizar a conta Google de teste (`painel/docs/conectar-google-teste.md`).

Regras que seguem: enviar ao GitHub só depois da resposta do revisor; nada de hora que ainda não chegou; antes de entregar tela, rodar testes/navegador_todos.py (4 minutos) numa cópia à parte (git worktree), para revisor e testes não disputarem a pasta; mexeu na lista, rodar de novo o teste da Sala. Publicar exige copiar o arquivo para a pasta de rascunho da sessão.
