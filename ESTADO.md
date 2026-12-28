# Estado da fábrica: Vendas em Dia

Última atualização: 28/12/2026, no fechamento da sessão das 10h (às 11h33). A próxima sessão reescreve este arquivo inteiro no fim, em no máximo uma página.

## Esperando o Vini (aprovar ou devolver na Sala)

- Da sessão das 10h de 28/12 (todos aprovados pelo revisor):
  - Tarefa 12 (Tarefas): a caixa do cliente na lista abre Respondeu ou Sem resposta, cada um com sua explicação; quem não respondeu fica com um relógio na caixa. Usuária de teste: nota 2 de manhã, agora 4 no celular e no computador. Respondeu pela lista passou de 1 para 2 toques (antes gravava Respondeu sem perguntar).
  - Tarefa 19 (Caixa no celular): o "Espera há" fica na linha do assunto, com os selos separados; em tela baixa o pedido da cliente volta a caber acima da caixa da resposta (o teste do e-mail pessoal falhava em 390x667 desde a sessão das 04h). Usuária: 4 em 390x667, 5 em 390x844.
- Da sessão das 04h de 28/12 (todos aprovados pelo revisor; usuária de teste: Propostas 5, Caixa 5 e 4, guardado 4; conversa colada e data impossível tiveram nota 2 e foram corrigidas sem nota nova; onde marcar Sem resposta, nota 2, resolvido na sessão das 10h):
  - Tarefa 18 (Propostas e proposta): a janelinha cabe no celular, com "Ver a resposta" numa linha; "Rascunho guardado. Nada foi enviado." fica no pé, em verde, sem cobrir a data; data impossível diz o campo e não some ao guardar.
  - Tarefa 19: o filtro tira "a mãe dela no hospital" (parente no hospital, UTI, UPA, emergência), sem tirar entrega ou profissão; na Caixa do celular, assunto e "Espera há" ficam no topo fixo; as abas cabem em 320 px, todas com 44 px ou mais.
  - Tarefa 12: "Sem resposta" diz quando tentar de novo (Tarefas e ficha).
  - Tarefa 14 (Reuniões): conversa colada sem horários diz "Não dá para conferir" em vez de "não bate, 0 de 9"; todas as janelinhas de opções cabem no celular.
  - Tarefa 4, etapa 37: a falha conhecida do ambiente não pinta o selo de Testes de vermelho.
- Da sessão das 10h de 27/12: tarefa 18 (total na hora; Ver a resposta) e tarefa 19 (testes do Enviar).
- Da sessão das 04h de 27/12: tarefa 19 (aviso depois do Enviar no computador), tarefa 18 (Enter e erro no pé) e tarefa 4, etapa 36.
- Das sessões de 22/12 a 26/12: tarefas 18, 19, 12, 14, 4 (etapas 23, 29 e 35) e 1 (etapas 4 e 8), como no diário.
- Já aprovado por você e fora do main (main parado): tarefas 11, 12, 18 e 4 até 21/12, e 1 (etapas 1, 2, 7 e parte da 5).
- Fábrica nova no main: você disse sim em 15/12, mas não foi feito (a tarefa agendada proíbe enviar ao main). Combinar numa conversa.

## Em andamento e onde parou

- Proposta, data pelo teclado (sobra do revisor): feito no ramo `sessao-data-teclado` (commits 9229dca e cffac3e, aprovados pelo revisor), mas a usuária deu nota 2: ao digitar de novo o mês ou o dia, o cursor sai do campo. Achado às 11h29: com o roteiro dela (ut/r4/tecla4.py, clicar no campo e digitar "0" no mês), o campo é trocado por outro logo depois da mudança com data incompleta; a causa ainda não foi achada (os dois "return" do change parecem certos; procurar outro ouvinte ou um refazer pendente do blur anterior). Por isso ficou fora do homologacao.
- Tarefa 19, etapa 7: travada nas perguntas 2 e 3. Tarefa 1: etapa 5 travada no settings.json; etapa 6 a fazer. Tarefas 12 e 18: falta a etapa 8 (Bling real). Tarefa 4: 25, 27, 28, 30 a 34 e 38 a fazer.
- Demonstração atualizada às 11h29 de 28/12 (versão 1798468193-2430), com tudo desta sessão. Sala atualizada às 06h07 (versão 1798448823-a5eb).

## Sobras abertas (idade em sessões)

- Usuária de teste (5): registro vem marcado em WhatsApp (decisão: com Ligar ou Copiar já vem Ligação; ligou fora do painel, ela troca); contatos da base dizem só "Contato" (a base fictícia não tem o canal; entra quando o CRM real tiver). (4): no computador a caixa do Bistrô com espaço sobrando. (3): lista da esquerda desce junto ao levar ao contato novo; "Fechar sem gravar" pode soar como jogar fora; hora "03:30" sem PM (a confirmar). (2): Desfazer logo depois do Enviar não pega (de propósito); "Desfeito" encostado no Enviar; com 2,5 na tela a linha mostra o valor antigo; pedaços de frase no alto da proposta no celular; datas em mm/dd/aaaa no navegador de teste. (1): "Daqui a 30 min" com tudo adiado volta o mesmo item; depois do Enviar, buraco onde estava o "Espera há"; em 320x568 a caixa da resposta cobre parte da mensagem; "Acrescentar combinado" só dentro de Editar; o aviso de parte pessoal não sugere outra frase.
- Revisor (6): teclado e telas baixas de verdade a confirmar no navegador do Vini; Sala: linhas do registro sem etapas. (5): leitor de tela no aviso da parte pessoal, a confirmar. (4): ficha que fica usa marca de "mesma tela"; teste da ficha que fica registra pela conexão interna. (3): botão cheio desligado com contraste fraco; ordem "mais novos" dos recados a confirmar. (2) de antes: conversa curta rolada até o fim faz subir; Clientes volta ao topo sem teste; número errado só marca ao sair; item repetido não marca campo; recado sem hora conta como 23:59; Sala: ts.travada e t.travada em dois lugares; toque no pé no Safari do iPhone a confirmar; teste do arrastar não mede os 0,4 s; teste da resposta de hoje troca o texto. (1): editar pelo teclado um campo de data preenchido tira o cursor (em andamento, acima); filtro: sem parente na frase, "ela está no hospital" passa (limite anotado).
- Novas (0): Tarefas: a caixa vazia não mostra que ali tem o Sem resposta; o aviso do Respondeu cobre a linha; no celular a frase "Tentou contato" no alto empurra a lista; o selo do topo da Caixa é discreto. Revisor (0): leitor de tela não diz que tocar no relógio devolve o item; navegador_frete_guardar falhou uma vez em paralelo.
- Fechadas na sessão das 10h: "Sem resposta" só no cartão Agora (idade 0); teste do e-mail pessoal falhando em 390x667. Fechadas na sessão das 04h: "mãe dela no hospital" (idade 4); assunto fora da tela em 667 e 320 px (idade 3); aviso de rascunho cobrindo a data (idade 3); "sem resposta" sem quando tentar de novo (idade 3); janelinha de Propostas na borda (idade 0); selo de Testes com a falha do ambiente (etapa 37); teste navegador_aviso_guardado que falhava sem ninguém ver.
- Ambiente: no agente-de-vendas, test_erros_pela_linha_de_comando falha só aqui (o Python do ambiente escreve "[workbook-note]" no stderr).

## Próximo objetivo

1. Recados do Vini na Sala (devolução primeiro).
2. Data da proposta pelo teclado: achar por que o campo é trocado (ramo `sessao-data-teclado`), rodar o roteiro da usuária como teste e só então trazer ao homologacao.
3. Teste navegador_frete_guardar falhou uma vez rodando junto com outros (passou 3 vezes sozinho): achar a causa.
4. Sobras de idade 4 da usuária e Sala, etapas 30 a 34.

## Perguntas ao Vini

1. A tarefa 19 (privacidade) fica antes da tarefa 1? Opções: A sim ou B depois. Recomendamos: A, porque guarda dado sensível hoje.
2. "Clientes diabéticos" (linha diet) pode passar no filtro? Opções: A sim ou B não. Recomendamos: B, porque cortar a mais é seguro.
3. Guardar o resto da frase pessoal ("ligar semana que vem")? Opções: A sim ou B não. Recomendamos: A, porque o combinado de negócio não se perde.

Na fila: o teto de desconto do dono na proposta (até lá, sem desconto). Sem pressa: autorizar a conta Google de teste (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`); liberar no settings.json do agente o programa que confere a análise.

Regras que seguem: painel em `agente-de-vendas/painel-do-vendedor/`; enviar ao GitHub só o commit aprovado; commit só com testes passando; sem hora futura no registro (veja a hora com date antes de anotar; nesta sessão escrevi duas vezes hora à frente e corrigi); uma linha no registro a cada troca de tarefa; navegador_todos numa cópia à parte; gerar_demo.py no mesmo commit; web/app.js vem de web/js/ (ferramentas/montar_web.py); mexeu na lista, rode o teste da Sala; a usuária de teste roda pelo agente general-purpose com `.claude/agents/usuario-de-teste.md` e clica como o mouse; número para teste, calcule em Python; fechamento com commit que começa com "Fechamento"; aviso que depende de resposta do painel precisa de teste de "confirmar antes da resposta chegar"; o sim de uma parte muda só aquela parte; filtro de dado sensível: regra nova sempre com frases de pedido que não podem sair.
