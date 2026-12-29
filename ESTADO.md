# Estado da fábrica: Vendas em Dia

Última atualização: 29/12/2026, no fechamento da sessão das 10h (às 11h29). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 29/12 (todos aprovados pelo revisor):
  - Tarefa 4 (Sala), etapas 39, 40, 25, 38 e 41: cartão sem etapas diz "Sem etapas gravadas nesta rodada" e o topo diz quem não gravou; sem anotação nova há mais de 30 minutos, o selo diz "Parado desde HH:MM"; capturas dos testes dizem Dados de teste; resposta do revisor com "devolvi" dentro conta nas Devoluções. Sala atualizada.
  - Tarefa 14 (Reunião): "Fechar sem gravar" virou "Confirmar depois"; fechado depois de mudar, o campo diz "Mudado, falta confirmar". Usuária: nota 3 no celular, 4 no computador.
- Da sessão das 04h de 29/12: tarefa 18 (datas da proposta pelo teclado, aviso dos 60 dias, calendário só com datas aceitas) e tarefa 19 (caixa da resposta sem linhas vazias).
- Das sessões de 22/12 a 28/12: tarefas 18, 19, 12, 14, 4 (etapas 23, 29, 35, 36 e 37) e 1 (etapas 4 e 8), como nos diários.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Nada pela metade: tudo desta sessão está no homologacao (último commit de código ebb159c).
- Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 27, 28 e 30 a 34 a fazer.
- Demonstração atualizada às 11h07 de 29/12 (versão 1798553250-69ba). Sala atualizada às 11h27 de 29/12 (versão 1798554458-e6a4).
- Ramo sessao-data-teclado já entrou e pode ser apagado.

## Sobras abertas (idade em sessões)

- Usuária de teste (7): registro vem marcado em WhatsApp (decisão tomada); contatos da base dizem só "Contato". (5): lista da esquerda desce junto ao levar ao contato novo; hora "03:30" sem PM (a confirmar). (4): Desfazer logo depois do Enviar não pega (de propósito); "Desfeito" encostado no Enviar; com 2,5 na tela a linha mostra o valor antigo; pedaços de frase no alto da proposta no celular; datas em mm/dd/aaaa no navegador de teste (a confirmar num celular em português). (3): "Daqui a 30 min" com tudo adiado volta o mesmo item; buraco depois do Enviar; em 320x568 a caixa da resposta cobre parte da mensagem; "Acrescentar combinado" só dentro de Editar; aviso de parte pessoal sem outra frase. (2): Tarefas: caixa vazia sem o Sem resposta; aviso do Respondeu cobre a linha; "Tentou contato" empurra a lista no celular; selo do topo da Caixa discreto. (1): frase vermelha da proposta no pé, longe da data; Caixa em 1280x600 com duas linhas. (0, novas da reunião): no celular o "Confirmar depois" fica atrás da faixa de baixo até rolar mais (esconder a faixa com o campo aberto conflita com o teste que pede o que falta visível no pé); Combinados abre um formulário comprido para mudar uma data; três botões com "Confirmar"; o aviso não diz qual combinado mudou; a tela final não diz que as mudanças entraram.
- Revisor (8): teclado e telas baixas de verdade a confirmar no navegador do Vini. (7): leitor de tela no aviso da parte pessoal. (6): ficha que fica usa marca de "mesma tela"; teste da ficha registra pela conexão interna. (5): botão cheio desligado com contraste fraco; ordem "mais novos" dos recados. (4): os da lista de 28/12. (2): leitor de tela e o relógio; filtro "ela está no hospital". (1): página da proposta aberta de um dia para o outro. (0): teste_projetos.py da Sala falha 1 em 5 na troca para Vendas em Dia (linha 78), também com a página antiga e o diário de hoje; precisa de tarefa própria. Sugestões de 29/12 ainda abertas: aviso de commit citado que não está no homologacao; aprovação do revisor sem tarefa em destaque.
- Auditor: a conexão com accounts.google.com nos testes é do próprio Chromium (aparece junto com redirector.gvt1.com, atualização de componentes; a página diz "sem rede para fora"). Fechada. navegador.py falhou uma vez em reuniões rodando junto com os outros (1).
- Fechadas nesta sessão: barras vazias da Sala (idade 7); "Fechar sem gravar" (idade 4); falta de "mudado, ainda não gravado" perto do campo (idade 4); faixa de dados reais nas capturas; origem da conexão com o Google.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui ([workbook-note] no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Estabilizar teste_projetos.py da Sala (achar a causa da troca que não acontece em 10 s).
3. Sala (tarefa 4): aviso de commit citado fora do homologacao; aprovação sem tarefa em destaque; etapas 30 a 34.
4. Reunião no celular: "Confirmar depois" atrás da faixa de baixo; sobras de idade 5 da usuária.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora com date antes de anotar; nesta sessão duas linhas saíram com hora à frente e foram corrigidas por programa); corrigir linha do registro só por programa que confere data e agente; nunca "git stash" na pasta principal; uma linha no registro a cada troca de tarefa; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` e clica como o mouse; a Sala é a tela do Vini: o revisor faz o olhar de usabilidade dela; teste da Sala que depende da hora usa relógio parado (page.clock.set_fixed_time); teste_projetos.py lê o diário real: para comparar versões, use o diário de agora; fechamento com commit que começa com "Fechamento".
