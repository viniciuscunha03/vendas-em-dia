# Lista de melhorias

O Vini define a ordem. Os agentes pegam de cima para baixo a primeira tarefa deles. Propostas da descoberta só entram nesta lista depois do "sim" do Vini.

Estados: a fazer, em construção, em revisão, esperando o Vini, travada, entregue.

## Ritmo

Horário de Brasília.

**Hoje, 08/12 (decisão do Vini às 13h29):**
| Rodada | Tipo | Janela | Fecha o bloco? |
|---|---|---|---|
| 13h45 | Descoberta (tarefa 0) | até 14h55 | Não, mas a proposta vai no resumo final |
| 15h00 | Construção | até 15h55 | Não |
| 16h00 | Construção | até 16h55 | Sim: auditoria e boletim até 17h |

**A partir de 09/12, todos os dias:**
| Rodada | Tipo | Janela | Fecha o bloco? |
|---|---|---|---|
| 04h, 05h, 06h, 07h | Construção | cada uma até :55 | A das 07h: auditoria e boletim até 8h |
| até 09h | O Vini aprova ou devolve as tarefas pela Sala de comando (o main está parado desde 09/12 às 10h36) | | |
| 10h, 11h | Ajustes (primeiro o que o Vini devolveu) | cada uma até :55 | A das 11h: boletim dos ajustes até 12h |

| Agente | Situação |
|---|---|
| orquestrador | ativo |
| vendedora | ativa |
| clientes | ativo (só cenários e descoberta) |
| construtor | ativo |
| designer | ativo |
| integracoes | ativo |
| revisor | ativo |
| auditor | ativo |

## Tarefas

### 14. Redesenho do Vendas em Dia (PRIORIDADE MÁXIMA, pedido do Vini em 08/12 às 18h49)
- Agente: orquestrador conduz; designer é dono do design system; construtor, integracoes, vendedora e revisor juntos
- Estado: em construção (a parte da madrugada foi aprovada pelo Vini e entrou no main às 10h02 de 09/12, pedido #2). Clientes (10h) e Agenda (11h) foram feitos no homologacao, mas o Vini devolveu os dois em 09/12 (Clientes às 11h33, Agenda às 11h52). Rodada das 15h: (1) Sala feita e (2) Clientes refeito, esperando o Vini. Rodada das 16h: item (3), Agenda pronta e esperando o Vini; Rodada das 17h: Início pronto e esperando o Vini (revisor aprovou às 17h31); a próxima rodada continua em Tarefas. Ordem decidida pelo Vini: (1) correção da Sala, tarefa 4 etapas 3 e 4; (2) refazer Clientes; (3) passada de usabilidade em todas as telas, Agenda primeiro, incluindo Funil em colunas e Tarefas em duas colunas
- Rodada das 16h de 09/12 (designer, item 8b, em construção; revisor às 16h32: a etapa 2, dica em faixa no computador, pode entrar no homologacao; o Início segue em construção pelas sobras da etapa 3): passada de usabilidade do Início. Etapas: (1) 7 perguntas em 1280 e 390 px (feito: dois "não", espaço da dica e repetição); (2) no computador a dica virou uma faixa de uma linha, com Pular dicas e Entendi à direita, de cerca de 100 px para 52 px (feito, vale para toda tela que mostra dica); (3) para a próxima rodada: o cartão Seu dia repete os números do cartão Tarefas; o cartão Agenda do Início mostra blocos de tarefas, não compromissos; no celular a dica ainda ocupa 3 linhas. Sobra do revisor: entre 900 e cerca de 1000 px a dica mais longa (Dica 3) volta a ter 4 linhas e cerca de 100 px; encurtar o texto dela. Testes: painel OK, navegador.py OK (toques iguais).
- Rodada das 17h de 09/12 (designer, item 8b, esperando o Vini: APROVADO pelo revisor às 17h31, depois de duas devoluções, às 17h16 e 17h25): fim da passada do Início. Etapas: (1) Seu dia sem os quatro números; urgentes e se der tempo ficam só no cartão Tarefas, numa linha de texto (feito); (2) cartão Agenda mostra os compromissos de hoje (reuniões e eventos), Sem registro primeiro e levando ao registro; blocos de tarefa saíram (feito); (3) dica no celular em duas faixas (texto; Dica 1 de 3 com os botões), de 123 para 98 px; Dica 3 mais curta, entre 900 e 1000 px de cerca de 100 para 78 px (feito); (4) testes e demonstração (feito: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py OK). O que corrigir: (1) no computador (1280 e 960 px) o cartão Seu dia ficou com cerca de 60% em branco; não esticar ou usar o espaço com algo útil sem repetir números; (2) as contas não fecham: "0 de 19" no Seu dia, 17 no selo de Tarefas e "3 urgentes, 3 se der tempo" sem os 13 para hoje; mostrar as três partes ou alinhar selo e barra. Sobras: tema escuro não conferido; navegador_agenda.py falhou 1 vez em 4 por tempo esgotado (instável). Correção (etapas 5 e 6): (5) contas que fecham: selo de Tarefas 19 = 3 urgentes, 13 para hoje, 3 se der tempo, e Seu dia 0 de 19 feitos; Seu dia da altura do conteúdo no computador (feito); (6) no celular, com reunião sem registro, o cartão Agenda sobe para logo depois de Seu dia; ordem do computador igual (feito). Testes: painel 246 OK, navegador.py OK (toques iguais), navegador_agenda.py OK.  Reconferência do revisor (17h25): Seu dia sem branco e contas do Início fechando (19 = 3 urgentes, 13 para hoje, 3 se der tempo) estão certos; testes OK. Falta: o menu Tarefas (lateral e barra de baixo) diz 17 e o cartão Tarefas diz 19, na mesma tela. Corrigir: os dois números saem da mesma conta (o construtor ajusta o contador do servidor para incluir os "se der tempo", ou o painel calcula o número do menu como o do cartão). Devolvido de novo às 17h25 (menu Tarefas 17, cartão 19); correção (etapa 7): o número do menu agora sai da mesma conta do cartão e da tela Tarefas, no painel (urgentes, para hoje e se der tempo, sem o Fechar o dia): menu 19, cartão 19, depois de um Feito 18 e 18 (feito). Testes: painel 246 OK, navegador.py OK, navegador_agenda.py OK. Resumo para aprovação: o que mudou: o Início não repete mais números (Seu dia mostra só "0 de 19 feitos"; o cartão Tarefas diz "3 urgentes, 13 para hoje, 3 se der tempo"); o cartão Agenda mostra os compromissos de hoje e a reunião sem registro abre o registro em 1 toque; no celular essa reunião sobe para logo depois do Seu dia; a dica ocupa menos espaço; o número de Tarefas é o mesmo no menu e no Início (19, e 18 depois de um Feito). Como ver: abrir a demonstração na tela Início, no computador e no celular. Testado: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py OK. 7 perguntas antes: 2 não (espaço da dica e números repetidos); depois: 7 sim. Sobras: tema escuro não conferido; navegador_agenda.py falhou 1 vez em 6 por tempo esgotado (instável, para o construtor).
- Rodada das 18h de 09/12 (designer, item 8b, esperando o Vini: revisor devolveu às 18h21 e aprovou a correção às 18h27): passada de usabilidade da tela Tarefas. Etapas: (1) 7 perguntas em 1280 e 390 px (feito: 4 não, ordem no computador, nome repetido, cortes, "Faltam" sem unidade); (2) duas colunas no computador na ordem do celular: à esquerda cartão Agora, avisos e ficha curta; à direita a agenda do dia; entre 900 e 1199 px colunas 5 para 6 e Faltam em cima do Fechar o dia (feito); (3) linha do bloco de agora sem repetir o nome da tarefa, selos descem em vez de cortar, "Faltam 2 h 03 de tarefas", "Se der tempo" em uma linha no celular (feito); (4) testes e demonstração (feito: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py instável, 2 de 5, igual sem as mudanças). 7 perguntas depois: todas sim. Sobras: tema escuro não conferido; bloco chamado "Tarefas" igual ao nome da tela (servidor). Próxima tela: Caixa de entrada. Revisão (18h21): testes OK (painel 246, navegador.py com toques iguais, navegador_agenda.py 2 de 3, instável de antes); 6 perguntas sim, pergunta 2 não. O que corrigir: (a) o horário 16:30 aparece duas vezes seguidas (fim do Alinhamento com o dono e início de Livre até 17:30); mostrar uma vez só; (b) "Tarefas" aparece como nome da tela, rótulo do cartão Agora e nome do primeiro bloco; dar ao bloco um nome que diga o que é ou esconder o rótulo quando repetir o nome da tela (se depender do servidor, pedir ao construtor). Correção (etapas 5 e 6): (5) a hora 16:30 aparece uma vez só (a faixa Livre que começa no fim de um compromisso não repete a hora) e o bloco "Tarefas" aparece como "Tarefas avulsas", feito no painel sem mexer no servidor (feito); (6) no celular, linha com o telefone e Copiar número do cliente do cartão Agora (feito). Testes: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py OK. Reconferência (18h27): APROVADO. Testes: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py OK; 7 perguntas sim em 1280 e 390 px. Resumo para aprovação: o que mudou: no computador, Tarefas em duas colunas, com o que fazer agora (cartão Agora, avisos, ficha curta) à esquerda e a agenda do dia à direita; a linha do bloco não repete o nome da tarefa nem corta; o bloco se chama "Tarefas avulsas"; o topo diz "Faltam 2 h 03 de tarefas"; horário repetido saiu; no celular, telefone e Copiar número logo abaixo do Agora. Como ver: abrir a demonstração na tela Tarefas, no computador e no celular. Testado: painel 246 OK, navegador.py OK com toques iguais, navegador_agenda.py OK. Sobras: telefone no celular depois de "1 aviso" e sem dizer de quem é; tema escuro não conferido.
- Rodada das 16h de 09/12 (designer, item 8a, esperando o Vini: revisor devolveu às 16h20 e aprovou a correção às 16h27): passada de usabilidade da Agenda. Etapas: (1) dica de uso fora da Agenda, volta na tela seguinte (feito); (2) reunião que passou sem registro em cartão próprio antes do próximo, com selo Sem registro na lista (feito); (3) botão Abrir do cartão vira Ver detalhes (feito); (4) no computador, horas vazias seguidas viram faixa Livre de 36 px (feito); (5) teste navegador_agenda.py ampliado, demonstração regenerada (feito). Toques iguais. Correção após devolução do revisor (16h20): cartões tirados, cada compromisso uma vez só; selo na linha do título; "Acabou há ... com ..."; Preparar a reunião na linha do próximo; contador "2 para registrar"; lista do celular acima da barra; teste confere todos os eventos pela régua (feito). Testes: painel 246 OK, navegador.py OK, navegador_agenda.py OK.
- Rodada das 11h de 09/12 (designer, no homologacao, esperando o Vini: devolvida pelo revisor às 11h19, corrigida e aprovada pelo revisor às 11h27): módulo Agenda com cara de agenda. No computador, visão Dia em linha do tempo por hora (réguas de hora, linha vermelha de Agora, eventos na altura da hora) e cartão do compromisso de agora ou do próximo à direita, com Preparar a reunião e Abrir; no celular, o mesmo cartão no topo e a lista do dia em ordem de hora, sem rolar de lado. Selo com texto Agora ou Próximo no evento. Nenhuma ação perdida (Dia, Semana, anterior, próximo, Novo evento, Reuniões, abrir e remarcar, Registrar reunião). Teste novo `painel/testes/navegador_agenda.py`. Próximo (pedido da vendedora às 11h17): Agenda destacar reunião ainda sem registro antes do próximo compromisso, botão Abrir com nome claro, encolher o vazio do meio do dia no computador; depois Funil em colunas e Tarefas em duas colunas.
  - Resumo do revisor para aprovação (11h27): a Agenda do computador virou uma linha do tempo por hora, e cada evento tem a altura da sua duração real. O compromisso de agora ou o próximo aparece num cartão com Abrir e, se for reunião com cliente, Preparar a reunião. No celular fica uma lista em ordem de hora. Nenhuma ação sumiu e os toques não mudaram. Testes: painel 246 OK, navegador.py OK, navegador_agenda.py OK (inclui dois eventos seguidos, um embaixo do outro).
- Rodada das 10h de 09/12 (ajustes, no homologacao, revisor aprovou com ressalva): módulo Clientes com lista e ficha lado a lado no computador, começando por quem tem retorno atrasado, ficha do mais atrasado já aberta, texto do atraso inteiro em até 2 linhas; Caixa com resposta e Enviar visíveis sem rolar também em celular pequeno (667 px); testes de navegador novos para a Caixa sem rolar e para o Clientes. Próximo: módulo Agenda; depois Funil em colunas e Tarefas em duas colunas.
- Feito na rodada das 19h de 08/12 (no homologacao, revisor aprovou): design system novo em variáveis num lugar só (topo de `painel/web/estilo.css`) com LEIA-ME novo; tela inicial com resumo das 5 áreas em cartões, na ordem da vendedora; demonstração republicada.
- Rodada das 19h30 de 08/12 (o Vini achou a primeira versão fraca e escolheu: tela inicial só com painel de resumo, cara de sistema de gestão, acabamento nível Linear ou Notion): tela Início nova com widgets por área, barra lateral escura, Hoje passa a se chamar Tarefas. No homologacao.
- Próximo passo (atualizado 19h40): lado pessoal do cliente no widget Clientes (aniversário, assunto a retomar) e meta do mês no topo, se os dados fictícios tiverem; depois os módulos: Caixa (cara de e-mail), Clientes, Agenda, Funil.
- Rodada das 3h de 09/12 (no homologacao, revisor aprovou): plano da madrugada no diário de 09/12; Início ajustado (duas colunas entre 900 e 1199 px, Seu dia curto no celular, barra lateral até o fim, nome da loja sem corte, textos mais claros no Seu dia, Retomar e Funil). Lado pessoal e meta do mês saíram do redesenho e foram para a lista de ideias (dados não existem; é funcionalidade nova). Próximo: aba Bem-estar (rodada das 4h).
- Rodada das 4h de 09/12 (no homologacao, revisor aprovou, privacidade conferida): aba Bem-estar (fim do dia e fechamento, aviso de dia que não cabe contado da hora atual, almoço protegido, dica do dia que se desliga, lembrete de conversa a cada 15 dias); no celular pelo botão Mais do topo. Próximo (5h): Bem-estar mais fácil de achar no celular e janela Fechar o dia começando pelo que ela resolveu; depois módulos Tarefas e Caixa.
- Rodada das 5h de 09/12 (no homologacao, revisor aprovou duas vezes): Bem-estar com 1 toque no celular (linha no fim do cartão Seu dia, no Início; barra de baixo segue com 7 abas); janela Fechar o dia de Tarefas começa pelo que ela resolveu, mesma frase da Bem-estar; botão Fechar o dia no topo de Tarefas, sem rolar. Próximo (6h): módulos Tarefas e Caixa; depois Clientes e Agenda.
- Rodada das 6h de 09/12 (no homologacao, revisor aprovou): Caixa com cara de e-mail (lista e conversa lado a lado no computador, conversa em tela cheia no celular, nenhuma ação perdida); botão Fechar o dia do topo de Tarefas com cara de botão. Próximo (7h): tempo de espera real na Caixa e ordem por quem espera há mais tempo (a vendedora travou aí); depois Clientes e Agenda; conferência, auditoria, boletim e pedido de aprovação.
- Rodada das 7h de 09/12 (no homologacao, revisor aprovou com ressalvas): Caixa mostra o tempo de espera real ("Espera há 2 dias") e começa por quem espera há mais tempo; no celular, resposta e Enviar sem rolar (mensagens anteriores a 1 toque). Pedido de aprovação #2 aberto. Próximo: módulos Clientes e Agenda; teste automático do Enviar sem rolar; na lista da Caixa, mostrar quem já é cliente com pedido andando e quem tem prazo (pedido da vendedora).
- Pedidos do Vini às 19h50 de 08/12 (entram na madrugada, dentro desta tarefa):
  1. Janela de dicas cobrindo a tela: corrigido às 19h51 (a dica agora fica no alto da página, sem cobrir nada).
  2. Aba Bem-estar, nova: na barra lateral e na barra de baixo. Segue o princípio 12 e o item 22 do `documento-do-produto.md`: começo e fim do dia, pausa protegida, conquistas reconhecidas, aviso de dia que não cabe. O que estiver ali é só do vendedor e nunca aparece para o dono. Nada de dado de saúde guardado (sem humor, sono ou sintoma). A vendedora diz o que entra; o designer usa o design system; o revisor confere a privacidade antes de entregar.
  3. "O que mais poderia ser implementado": em cada rodada da madrugada, os agentes (vendedora, clientes, designer, construtor, integracoes e revisor) anotam ideias em `descoberta/2026-12-09-ideias.md`, uma linha por ideia, com quem pediu e por quê. O orquestrador junta tudo numa lista curta em ordem de prioridade e manda no boletim das 7h. Só entra na lista de tarefas com o sim do Vini.
- Ordem na madrugada: ajustes pedidos pela vendedora no Início, aba Bem-estar, depois os módulos (Caixa, Clientes, Agenda, Funil). As ideias são anotadas junto, sem parar a construção.
- Próximo passo anterior: ajustes do dashboard (tirar a repetição entre a faixa de contadores e o cartão Tarefas; cartão de "gente", como aniversário e assunto pessoal a retomar), depois os módulos na ordem da vendedora: Caixa (e-mail), Clientes, Agenda, Funil.
- Rodadas: extras à 0h, 1h, 2h e 3h de 09/12 (aprovadas pelo Vini às 18h53) mais as das 4h, 5h, 6h e 7h. As tarefas 8, 10 e 12 só voltam depois desta.
- Decisão já tomada (não reabrir): o Vendas em Dia terá um padrão visual próprio, sem copiar a cara de Gmail, RD Station ou HubSpot. Cada módulo segue o jeito que aquele tipo de ferramenta costuma funcionar (agenda com cara de agenda, e-mail com cara de e-mail), mas sempre dentro do mesmo design system. Este pedido SUBSTITUI o sistema visual aprovado antes (`painel/web/css/LEIA-ME-design.md`, regra 6 do CLAUDE.md): não é pergunta para o Vini.
- O que mudar:
  1. Hoje a interface parece uma caixa de e-mail. Ela precisa ter cara de sistema profissional.
  2. Tela inicial em formato de dashboard: um resumo de cada área (e-mail, agenda, clientes, funil, tarefas) e as notificações.
  3. Ao clicar em um bloco, abre o módulo completo, com o formato próprio daquele módulo.
  4. Destacar o que o vendedor mais usa no dia a dia. A prioridade dele define a hierarquia da tela (a vendedora diz qual é).
  5. Não usar blocos rolando no estilo Netflix.
  6. Antes de mexer nas telas, definir o design system: cores, tipografia, botões, cards e estados.
  7. REFEITO NA RODADA DAS 15h DE 09/12, ESPERANDO O VINI (revisor devolveu uma vez e aprovou a correção às 15h33). Resumo do revisor: a ficha do cliente agora é uma coluna só, de cima para baixo: quem é, com telefone e botão Ligar, por que falar hoje com os botões numa linha, o que comprou e o histórico. Nada se repete e nada rola à parte. Para ver: demonstração pela Sala, menu Clientes, Casa Pimenta. Testes: painel 246 OK, navegador.py, navegador_clientes.py OK, agente-de-vendas 384 OK (1 pulado). Sobras para a passada de usabilidade: tirar "há 17 dias nesta etapa" do cabeçalho (confunde com o último contato); no celular, "Antes de ligar" fica abaixo dos botões; lado pessoal do cliente segue na lista de ideias. Texto original da devolução: DEVOLVIDO PELO VINI em 09/12 às 11h33: módulo Clientes "bagunçado, complicado de entender". Dono: designer; vendedora valida; revisor confere. Vem logo depois da correção da Sala (tarefa 4, etapas 3 e 4). Problemas que o Vini viu: três colunas rolando cada uma por conta própria, com topo cortado; a mesma informação repetida (último pedido 3 vezes, "Em retomada" 2 vezes, atraso 2 vezes); nome e telefone escondidos na coluna da direita; botões espremidos ("Registrar contato" em duas linhas, "E- mail"); números sem sentido ("Costuma pedir: Só 1 pedido", quantidades sem unidade). Roteiro mínimo (o designer pode e deve fazer melhor): lista à esquerda; ficha numa coluna só, de cima para baixo: cabeçalho (loja, pessoa, telefone, etapa, valor em aberto), "Por que falar hoje" (próximo passo, atraso e botões numa linha), "Antes de ligar" (último pedido e o que costuma comprar, juntando com Pedidos), linha do tempo. Nada aparece duas vezes; vermelho só no atraso. Conferir em 1280 px e 390 px, sem nada cortado.
  8. PEDIDO DO VINI em 09/12 às 11h52: passar TODAS as telas pelo "Olhar de usabilidade (UI e UX)" (passo 3b do revisor), uma por uma, e ajustar a disposição e as funcionalidades de cada uma. Os agentes decidem o como (regra 11); o Vini quer telas claras e úteis. Ordem: (a) Agenda primeiro: as dicas ocupam espaço demais, achar um jeito de ajudar sem tomar a tela; (b) depois Início, Tarefas, Caixa de entrada, Reuniões, Funil, Bem-estar, Números do mês e Conexões. Funil em colunas e Tarefas em duas colunas entram nessa passada. O revisor registra na tarefa, para cada tela, o resultado das 7 perguntas antes e depois. Vem depois da correção da Sala e do módulo Clientes.
     (a) Agenda: ESPERANDO O VINI. Revisor devolveu uma vez às 16h20 e aprovou a correção às 16h27. Resumo para aprovação: a Agenda mostra o dia numa lista só, cada compromisso uma vez. A reunião que já passou sem registro diz há quanto tempo acabou e com quem, com o botão Registrar reunião na própria linha. A dica de uso saiu da Agenda e, no computador, as horas vazias viraram uma faixa curta, então o dia cabe na tela. Para ver: demonstração pela Sala, menu Agenda. Testes: painel 246 OK, navegador.py OK (toques iguais), navegador_agenda.py OK (confere todos os eventos pela régua), agente-de-vendas 384 OK (1 pulado). Sete perguntas, antes e depois: 1 o mais importante em cima: não, sim; 2 nada repetido: não, sim; 3 nada cortado: não, sim; 4 ordem clara: não, sim; 5 números dizem o que são: sim, sim; 6 cor de alerta só em alerta: sim, sim; 7 acabamento: não, sim. Sobras para a próxima passada: o contador "2 para registrar" da Agenda soma todos os dias (hoje só uma está na tela) e usa vermelho, enquanto o mesmo número no menu é cinza; no computador, a reunião de 45 min deixa um vazio abaixo do texto.
- O orquestrador decide: a ordem entre redesenho e homologação (preferência do Vini: visual primeiro e testar em cima dele) e como garantir que o redesenho não quebre o que já funciona: integração com o Google, registro de contato, sugestão de WhatsApp, criação de tarefa e busca (os testes atuais dessas partes continuam passando a cada entrega).
- Escopo até 7h de 09/12: design system, dashboard e os 5 módulos (e-mail, agenda, clientes, funil, tarefas). Ordem: design system, dashboard, depois os módulos na ordem de uso da vendedora. Se não couber tudo, entregue completo o que ficou pronto e diga o que falta; nada pela metade na tela.
- Entrega até 7h: a versão nova publicada no mesmo link da demonstração que o Vini abre pela Sala de comando (a antiga fica no histórico do link); lista curta do que mudou; só decisões críticas ao Vini, no máximo três linhas cada.
- Contexto: mais adiante o Fábio vai trabalhar com o designer, orientando a experiência do usuário e a identidade visual. O design system tem que ficar organizado, documentado (um LEIA-ME novo em `painel/web/css/`) e fácil de ajustar, em variáveis num lugar só, para o designer aplicar as orientações dele sem refazer as telas.

### 0. Descoberta de 08/12: o que construir no painel
- Agente: orquestrador (com todos)
- Estado: entregue (o Vini aprovou os 8 itens às 14h20 e disse não, por agora, ao estudo do WhatsApp oficial)
- Objetivo: seguir `.claude/skills/descoberta/SKILL.md` e entregar `descoberta/2026-12-08/proposta.md`, com as ideias da seção 8 do `documento-do-produto.md` como ponto de partida. O resumo da proposta vai para o Vini no fim da rodada.

Aprovadas pelo Vini em 08/12, às 14h20, na ordem da proposta (`descoberta/2026-12-08/proposta.md`). Cada uma segue as decisões da equipe registradas lá.

### 7. Reunião certa
- Agente: construtor (com o designer na tela)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 1 da proposta. A demonstração avisa quando a análise é de exemplo; a revisão mostra data, falantes e trechos da conversa colada; se não bater, "Confirmar tudo" fica desligado. Meta: no máximo 6 toques no celular, colando o texto.
- Etapas:
  1. Servidor e demonstração conferem a análise com a conversa (data no cabeçalho, cliente entre os falantes, trechos que aparecem) e devolvem o resultado na revisão, igual em Python e JavaScript (feito 08/12)
  2. Se não bater, o servidor recusa "Confirmar tudo"; confirmar campo por campo continua (feito 08/12)
  3. Tela da revisão: aviso "Análise de exemplo" na demonstração, data, falantes, até 3 trechos com link para a conversa e o motivo escrito; "Confirmar tudo" desligado com o motivo ao lado (feito 08/12)
  4. Celular: campo de colar já aberto, "Guardar e analisar" num toque (com o aviso de privacidade antes) e a revisão abre sozinha quando a análise chega (feito 08/12)
  5. Testes novos: `painel/testes/test_reuniao_certa.py` (8 testes, inclui paridade Python e JavaScript) e `painel/testes/navegador_reuniao_certa.py` (Chromium, 390 px: bloqueio com motivo e 6 toques da lista até registrada) (feito 08/12)
  6. Demonstração regenerada e todos os testes do painel passando (feito 08/12)
  7. Ajuste da vendedora: "Falam" mostra só os nomes, sem a hora colada ("Bia (10h05)") e sem repetir, juntos com "e" ("Bia e Marta"); título de cabeçalho ("Reunião de fim de ano") não conta como gente (feito 08/12)
  8. Ajuste da vendedora: a data vale no cabeçalho ou no corpo da conversa; se for outra, aparece "Na conversa: 08/12/2026, não bate" e conta como não bate; sem data, a tela diz "A conversa não diz a data" (feito 08/12)
  9. Ajuste da vendedora: quando não bate, o rascunho de e-mail fica desligado na tela e no servidor, com o mesmo motivo escrito (feito 08/12)
  10. Testes: 7 novos em `test_reuniao_certa.py` (nomes, título, data no cabeçalho e no corpo, sem data, e-mail desligado e liberado, paridade com o texto do cenário de 08/12) e 2 cenários novos em `navegador_reuniao_certa.py`; demonstração regenerada (feito 08/12)
  11. Correção do revisor: a data da conversa vem só do cabeçalho (linhas sem falante ou com título, antes da primeira fala de gente); data dita no corpo, como "A entrega fica para 15/12/2026", não muda o "bate" (substitui a parte "ou no corpo" da etapa 8). Igual na demonstração. Testes em `test_reuniao_certa.py`: o antigo de data no corpo agora espera que ela não conte, mais 2 novos (conversa certa sem cabeçalho com data de entrega no meio bate; com cabeçalho, vale a data do cabeçalho) e a conversa com entrega entrou na paridade; o cenário de 08/12 com cabeçalho continua dando "Na conversa: 08/12/2026, não bate"; demonstração regenerada; 169 testes do painel e o de navegador passando (feito 08/12)

### 8. Filtro de dado sensível no código
- Agente: construtor (conferido pelo revisor)
- Estado: em revisão (rodada extra das 18h de 08/12: "sangue de dragão" e "Deu PT? Não, deu certo." passam sem abrir os furos das 16h32; "tirar sangue" e "tirei sangue" passam a ser pegas)
- Objetivo: item 2 da proposta. Descartar saúde, religião, política e afins antes de gravar a transcrição e antes de enviar à IA, e conferir de novo o que volta. Lista de palavras ampliada e testes novos (arquivo novo) com as frases dos cenários de 08/12. Não mexer nos testes de regras fixas.
- Etapas:
  1. Filtro no código, `painel/servidor/sensivel.py`: lista ampliada (saúde, religião, política, sindicato, vida sexual, origem racial, genético), a partir da lista do agente de vendas, sem pegar "obrigada de coração", "política de preço" ou "chegou partido"; a frase sensível sai e fica a marca "[trecho pessoal descartado]" (feito 08/12)
  2. Servidor: filtra antes de gravar a transcrição, de novo antes de mandar o texto à IA (vale para transcrição antiga) e confere o que volta da IA antes de gravar a sugestão; item com termo sensível sai inteiro, no resumo e no e-mail sai só a frase (feito 08/12)
  3. Demonstração (`web/demo/backend-demo.js`) com a mesma lista e as mesmas regras, resultado igual ao Python (feito 08/12)
  4. Tela da reunião mostra "N trechos pessoais descartados (saúde, religião, política e afins)" no cartão da transcrição; nota no `sugestoes/LEIA-ME.md` (feito 08/12)
  5. Testes novos em `painel/testes/test_filtro_sensivel.py` (11 testes) com as frases da Marta e do Rafael: lista, frases do dia a dia que passam, gravação, texto para a IA, resposta da IA, lista igual e paridade Python e JavaScript (feito 08/12)
  6. Demonstração regenerada e todos os testes do painel passando (feito 08/12)
  7. Arquivo vindo da pasta de reuniões: com frase sensível, o que fica em `reunioes/processadas/` é só a versão filtrada (em texto, `.txt`, uma fala por linha) e o original sai da entrada; sem frase sensível, o arquivo fica como veio. Igual na demonstração (feito 08/12)
  8. O Desfazer devolve à entrada o texto já filtrado, nunca o original (feito 08/12)
  9. Testes: 5 novos em `test_filtro_sensivel.py` (arquivo guardado sem a frase, relido igual ao registro, Desfazer devolve filtrado e nada na pasta guarda a frase, arquivo limpo fica como veio, texto igual na demonstração) (feito 08/12)
  10. Correção do revisor, falsos positivos: igreja, hospital, missa, padre, crente, exame, remédio, UTI, voto, votar e eleição não entram mais soltas, só em expressão sobre a pessoa ("vou à igreja", "fiz exame", "tomo remédio", "está no hospital", "votei em"); "médica" saiu (por "equipe médica"). As 15 frases do revisor (igreja, hospital, missa, voto, remédio da vitrine e afins) e mais 2 (sindicato como cliente, lula grelhada) entraram na lista NEUTRAS e passam. Igual na demonstração (feito 08/12)
  11. Correção do revisor, cobertura: partido (PT, PSOL, PL, MDB e afins, "sou filiado"), Lula, "esse governo", campanha e candidato, "sou do sindicato"; operação, rivotril, enxaqueca, lúpus, burnout, dengue, alcoólatra, Assembleia de Deus, testemunha de Jeová, adventista, Ramadã, "ele é negro", "descendente de". 25 frases novas em SENSIVEIS_NOVAS, todas pegas. Limite conhecido, anotado no `sugestoes/LEIA-ME.md` e com teste: "Minha namorada e eu moramos juntas" passa (orientação sexual só pelo contexto) (feito 08/12)
  12. Correção do revisor, título do evento: passa pelo mesmo filtro antes de ir à IA, no servidor (`reunioes.py`) e na demonstração; 3 testes novos (limite, título filtrado, título no pedido à IA); demonstração regenerada; 149 testes do painel e os 2 de navegador passando (feito 08/12)
  13. Correção do revisor das 15h26: passam a ser pegas licença médica, asma, pneumonia, calmante, cristã, "ela é trans" e afins (sem pegar transporte, transferência nem gordura trans) e "vou votar nele"; lista de exceções apagada antes da busca, e passam "é crente que", "exame no lote", "bairro Ramada", "PT do caminhão" e "candidato do cargo". Igual na demonstração; 19 frases novas e 1 teste novo; 172 testes do painel e os de navegador passando (feito 08/12)
  14. Correção do revisor das 16h18: a exceção não apaga mais a expressão inteira, só o termo ambíguo, e o resto da frase continua conferido. Passam a ser pegas "é crente que nem/que só/que vai pro céu", "deu PT" sem veículo por perto, "segundo turno", "de sangue", "urina", "votamos nele", "votarei"; passam "escola cristã", "crista do bolo", "vou votar no modelo azul", "Saúde!" de brinde, "Colégio Adventista" e "Hotel Ramada" ("cristã" só em "sou cristã", "ela é cristã"). Igual na demonstração; 26 frases novas nos testes; 186 testes do painel e os de navegador passando (feito 08/12)
  15. Correção do revisor das 16h30 e 16h35: passam "sangue de dragão" (sabor ou planta, menos "chá de" e "tomo") e "Deu PT? Não, deu certo." (só com resposta "não, deu certo", "chegou inteiro" ou "tudo bem", acabando ali; a resposta é lida junto com a pergunta); continuam pegas "sangue na urina", "infecção de urina" e "Deu PT? Sim, ganhou a eleição", agora com a resposta saindo junto (pergunta sensível leva a resposta da mesma linha); passam a ser pegas "tirar/tirei/doei sangue", hemorragia, transfusão, gastrite, úlcera. Igual na demonstração; 26 frases novas e 3 testes novos (195 testes do painel e os 3 de navegador passando); falso positivo aceito anotado no `sugestoes/LEIA-ME.md` com teste (feito 08/12)

### 9. Cliente escreveu e Respondeu? em um toque
- Agente: construtor (com o designer na tela)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 3 da proposta. Marcar em um toque que o cliente escreveu (marca "à mão") e, depois do envio, "Respondeu? Sim / Não / Depois". Promessa vaga ("te retorno", "vou verificar", "estamos verificando") vira combinado com prazo.
- Etapas:
  1. Achar promessa no texto enviado (`painel/servidor/promessas.py` e o mesmo na demonstração): "te retorno", "vou verificar", "estamos verificando" e afins; prazo dito (hoje, amanhã, dia da semana, dd/mm) ou, se vago, o dia útil seguinte (a confirmar com o Vini) (feito 08/12)
  2. Ao tocar em "Mandei" no WhatsApp, a promessa vira combinado "Nós" com prazo e tarefa no Hoje; a mensagem diz "Promessa virou combinado até dd/mm"; o Desfazer tira tudo; igual na demonstração; 8 testes em `painel/testes/test_promessas.py` com as frases dos cenários de 08/12 e paridade (feito 08/12)
  3. Servidor: marcar "Cliente escreveu" em um toque na ficha (canal e hora), entrando na fila de quem está esperando resposta (feito 08/12: `POST /api/clientes/<id>/escreveu`, tarefa "Responder a" para hoje no Hoje, marca "Marcado à mão" e hora; na Caixa fica para a tarefa 10)
  4. Servidor: depois do "Mandei", gravar "Respondeu? Sim / Não / Depois" (Depois volta a perguntar no dia seguinte), igual na demonstração (feito 08/12: `POST /api/clientes/<id>/respondeu`; promessa como "estamos verificando" não conta como resposta e o Sim é recusado)
  5. Tela (com o designer): botão "Cliente escreveu" na ficha e a pergunta "Respondeu?" logo depois do "Mandei", no máximo 1 toque cada, em 390 px (feito 08/12: a pergunta aparece na ficha depois do Mandei, sem toque a mais no fluxo do WhatsApp)
  6. Tela: mostrar na ficha o combinado que veio da promessa, com a frase de origem (feito 08/12: "Promessa não é resposta" com a frase e o prazo no bloco de espera)
  7. Testes de navegador (390 px) e demonstração regenerada, todos os testes do painel passando (feito 08/12: `painel/testes/test_cliente_escreveu.py` e `painel/testes/navegador_cliente_escreveu.py`)

### 10. Quem está esperando vem primeiro
- Agente: construtor (com o designer na tela)
- Estado: a fazer
- Objetivo: item 4 da proposta. Caixa e cartão Agora ordenados pela espera em horas de expediente, mensagens seguidas num item só, número visível só para a vendedora. Primeiro configurar o horário de trabalho; alerta de atraso só depois disso. Espera marcada à mão aparece como "aproximado".
- Etapas: (o agente escreve ao começar)

### 11. Nota baixa e problema aberto viram item no Hoje
- Agente: construtor (com o designer na tela)
- Estado: a fazer
- Objetivo: item 5 da proposta. Nota de 0 a 6 e problema aberto viram item no Hoje com o motivo do cliente e prazo de 48 horas de expediente. Pesquisa de nota travada no código enquanto houver problema aberto e nunca enviada sem o sim da vendedora.
- Etapas: (o agente escreve ao começar)

### 6. Placar do vendedor
- Agente: construtor (com o designer na tela)
- Estado: a fazer
- Objetivo: item 6 da proposta de 08/12. Decisão do Vini em 08/12. O placar é do vendedor, não do dono: tempo de resposta, retornos em dia e positivação (quantos clientes da carteira compraram no mês), com a evolução por quinzena e por mês. Tirar do painel qualquer texto que diga que o dono vê os números.
- Etapas: (o agente escreve ao começar)
- Regras da equipe (08/12): "cliente ativo" com uma regra só no painel e no agente; espera marcada à mão fica fora da conta do tempo de resposta.

### 12. Ficha antes de ligar
- Agente: construtor, designer e integracoes
- Estado: em construção (etapas 4, 6 em parte, 9, 10 e 11 aprovadas pelo revisor às 16h30; 12 e 13 feitas às 18h, esperam revisão; faltam 5, 7 e 8)
- Objetivo: item 7 da proposta, só depois da tarefa 8. Último pedido e giro, último combinado e problema aberto, e o que a pessoa contou (só com o sim da vendedora, com Desfazer, só como lembrete, nunca mensagem pronta).
- Regra do giro (em `painel/servidor/giro.py` e igual na demonstração): soma das quantidades do produto nos pedidos dos últimos 365 dias, dividida pelos meses de histórico. Meses sem compra contam como zero (quem leva 200 a cada dois meses gira 100 por mês). Meses de histórico vão do primeiro pedido do cliente na janela até hoje, para cima, entre 1 e 12, para cliente novo não parecer girar menos. Arredonda para o inteiro mais próximo; só há giro com 2 pedidos ou mais do produto.
- Etapas:
  1. Integracoes: itens com quantidade no Bling simulado e na forma do Bling real (`painel/conectores/`, sem rede e sem conta; campos do Bling v3 "a confirmar" em https://developer.bling.com.br/referencia) (feito 08/12)
  2. Integracoes: dados fictícios coerentes com os cenários de 08/12 (Marta: 300 sacolas, 100 caixas, 500 sacos por mês; Natal passado 250 caixas; giro das caixas 100 por mês) (feito 08/12)
  3. Integracoes: servidor e demonstração devolvem na ficha o último pedido com itens e o giro por produto (`pedidos.ultimo.itens` e `pedidos.giro`), com testes em `painel/testes/test_giro.py` (feito 08/12)
  4. Construtor: último combinado e problema aberto na ficha, pelo servidor e pela demonstração (feito 08/12: a ficha traz `ultimo_combinado` (o aberto mais recente, quem deve e prazo) e `problema_aberto` (o que é e desde quando), servidor e demonstração iguais; problema fictício da Marta desde 27/11, do cenário de 08/12; testes em `painel/testes/test_ficha_combinado.py`)
  5. Construtor: "o que a pessoa contou", só depois da tarefa 8 aprovada: só com o sim da vendedora, com Desfazer, só como lembrete, nunca mensagem pronta, passando pelo filtro de dado sensível
  6. Designer: bloco "Antes de ligar" no topo da ficha: último pedido com itens, giro ao lado ("1.500 caixas" contra "100 por mês"), último combinado, problema aberto e o que a pessoa contou; celular primeiro (feito em parte 08/12: último pedido e giro; combinado, problema e o que a pessoa contou esperam as etapas 4 e 5)
  7. Construtor e designer: testes no navegador (390 e 1280 px) e demonstração regenerada
  8. Integracoes (depois, com a proposta 1 da descoberta): ler os itens do Bling real pedido a pedido uma vez, na implantação, contra servidor falso local
  9. Integracoes: correção do revisor, item antigo só com nome não quebra o giro, servidor e demonstração, com testes (feito 08/12)
  10. Designer: ajustes do revisor e da vendedora no Antes de ligar: só avisa acima de 2 vezes de verdade, sem tabela quando o pedido não tem item válido, item nulo ignorado, "Costuma pedir" no lugar de "Gira", aviso neutro "Bem acima do normal (N vezes). Vale perguntar se é para estoque ou para uma ocasião.", e "Deve precisar de novo por volta de dd/mm" quando há média; testes em `painel/testes/test_antes_de_ligar.py` (feito 08/12)
  11. Integracoes: pedido sem itens e quantidade "1.000" no jeito brasileiro, servidor e demonstração, com testes (feito 08/12)
  12. Construtor: botão "Resolvido" no problema aberto da ficha, com Desfazer (decisão da equipe em 08/12, regra 11: hoje o problema só sai mexendo nos dados) (feito 08/12: botão "Resolvido" ao lado do problema aberto, aviso com Desfazer; `POST /api/problemas/N` no servidor e na demonstração, iguais; testes em `test_ficha_combinado.py`)
  13. Construtor e designer, pedidos da vendedora às 16h28: a Marta não mostra último combinado (os combinados só nascem de reunião registrada; usar o combinado do cenário dela); com pedido muito acima do normal, "deve precisar de novo por volta de 22/04" fica longe demais (limitar ou trocar por lembrete de contato); a dica "1 de 3" cobre o "Próximo passo" da ficha (feito 08/12: combinado da Marta de 27/11, "verificar e dar retorno", sem prazo, nos dados fictícios do servidor e da demonstração; pedido mais de 2 vezes acima do normal troca a data longe por "Vale confirmar como está o estoque por volta de dd/mm (30 dias depois do pedido)"; a dica não aparece na ficha e volta na tela seguinte sem contar como vista; testes em 390 e 1280 px em `test_antes_de_ligar.py`)

### 13. Fechar o dia mostrando o que foi resolvido
- Agente: designer (com o construtor)
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: item 8 da proposta. O fechamento mostra o que a vendedora resolveu no dia; de manhã o Hoje mostra uma primeira coisa só.
- Etapas:
  1. A folha "Fechar o dia" mostra "Você resolveu N itens hoje" e a lista do que foi feito ou tentado (selo "Feito" ou "Tentou contato"), sem "Faltam". (feito 08/12)
  2. Uma ação só na folha: "Fechar o dia" fecha e passa o que falta para amanhã, com Desfazer. Continua em 2 toques. (feito 08/12)
  3. Depois de fechar, o cartão do topo mostra "Dia fechado às HH:MM", o que foi resolvido (até 5, "e mais N") e quantos ficaram para amanhã; a linha "Faltam" do topo vira "Dia fechado às". (feito 08/12)
  4. Uma primeira coisa só de manhã: "prioridades sugeridas" sai do topo do Hoje e fica em Reorganizar; o bloco da agenda que contém o item do cartão Agora ganha o selo escrito "Agora" e o nome do item. (feito 08/12)
  5. O contador "Feito de N" não conta mais o próprio "Fechar o dia"; o motivo do item passa a ser "Ver o que você resolveu hoje" (servidor e demonstração). (feito 08/12)
  6. Testes novos em `painel/testes/test_fechar_dia.py`, demonstração regenerada, testes do painel e do navegador passando. (feito 08/12)
  7. Ajuste da vendedora: "Dia fechado às HH:MM" aparece uma vez só, na linha do topo; o cartão passa a dizer "Resumo do dia". (feito 08/12)
  8. Ajuste da vendedora: depois de fechar, o contador não vira mais "1 de 1"; mostra só quantos foram feitos, com o rótulo "Feito hoje". (feito 08/12)
  9. Ajuste da vendedora: antes de confirmar, a folha mostra em destaque os urgentes que ficam para amanhã, com o nome e "esperando há N dias" (tarefa diz também de qual cliente), sem bloquear o fechamento e sem culpa no texto. Continua em 2 toques. (feito 08/12)
  10. Ajuste da vendedora: cada urgente que fica para amanhã diz o que espera, não só o nome ("e-mail sem resposta", "retorno combinado" ou de qual cliente é a tarefa), sem culpa no texto. (feito 08/12)
  11. Ajuste da vendedora: a soma do topo fecha. O que não é urgente nem de hoje ganha o contador "Se der tempo" (aparece só quando existe e filtra como os outros), então Urgente + Hoje + Se der tempo + Feito dá o total. Nenhuma tarefa ganhou toque. (feito 08/12)

### 5. Cenários fictícios dos clientes
- Agente: clientes
- Estado: entregue (08/12, 16h: três cenários de cada; o terceiro da Marta é `cenarios/lojista/2026-12-08-pedido-acima-do-giro.md` e o do consumidor `cenarios/consumidor/2026-12-08-detrator-sem-resposta.md`; só cenário, não vai ao main sozinho)
- Objetivo: pelo menos três cenários de cada um em `cenarios/`, com as armadilhas (dado sensível dito de passagem, combinado com prazo, pedido acima do giro, detrator, mensagens sem resposta). Servem de base para testar as próximas tarefas.

### 2. Reuniões na barra de baixo do celular
- Agente: designer
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1)
- Objetivo: "Reuniões" acessível em um toque no celular, sem piorar as outras abas.
- Etapas:
  1. "Reuniões" vira a quarta aba da barra de baixo (Hoje, Caixa, Agenda, Reuniões, Clientes, Funil), com o número de reuniões para registrar nela, como já é no computador; a Agenda fica sem esse número. (feito 08/12)
  2. Barra com seis abas cabe sem cortar rótulo: 390 px no tamanho normal; de 360 px para baixo o rótulo cai para 12 px, conferido também em 320 px; toque continua com 44 px ou mais. (feito 08/12)
  3. "Reuniões" sai da folha Mais, que fica com Números do mês, Conexões, Tema e o resto. (feito 08/12)
  4. Teste do navegador usa a aba nova; nenhuma tarefa ganhou toque, "adicionar transcrição colando o texto" no celular caiu de 7 para 6. Demonstração e capturas regeneradas. (feito 08/12)

### 4. Sala de comando: melhoria contínua
- Agente: designer (dono), com o revisor testando e sugerindo
- Estado: em construção (contínua). Etapas 3 e 4 feitas na rodada das 15h de 09/12 (prioridade do Vini das 11h14), aprovadas pelo revisor e publicadas na Sala. Próximas: etapas 5 a 7
- Objetivo: a Sala de comando (`sala-de-comando/`, ver o LEIA-ME de lá) é o painel do Vini: status de cada agente, quanto falta em cada rodada, o que espera por ele, com pouco texto e sempre verdade. Desde 08/12 ela lê o repositório ao vivo. O revisor acrescenta aqui as etapas que sugerir; o designer faz, testa e publica.
- Etapas: (o revisor acrescenta)
  1. Sugestão do revisor em 08/12, 16h30: mostrar a rodada pelo horário agendado (o registro chama a rodada das 15h de "14h26")
  2. Sugestão do revisor em 08/12, 16h30: um bloco só "Espera por você" com pedidos de aprovação, tarefas esperando o Vini e perguntas
  3. [feita 09/12 15h] Sugestão do revisor em 09/12, 7h: estado da tarefa lido pela primeira palavra ("esperando o Vini" antes de "revisor") e perguntas do diário já respondidas, encerradas ou de pedido fechado saem do "Espera por você" (hoje mostra 3 perguntas que não valem mais)
  4. [feita 09/12 15h] Sugestão do revisor em 09/12, 7h: minutos contados pela última linha de cada agente em cada rodada (hoje soma a mais) e rótulos da régua do celular sem ficar um em cima do outro
  5. Sugestão do revisor em 09/12, 11h: "Trabalhando" só para quem tem linha no registro desta rodada ainda sem fim; quem ainda não começou aparece como "Na fila desta rodada" (hoje orquestrador, revisor e vendedora ficam "Trabalhando" com 0% só porque há rodada viva, e o título pode dizer "Sem rodada agendada" ao mesmo tempo)
  6. Sugestão do revisor em 09/12, 11h: o título da tarefa no cartão do agente vem do número da tarefa da última linha do registro (no teste, o designer mostra "Sala de comando" com o Agora falando da Agenda)
  7. Sugestão do revisor em 09/12, 11h: atualizar `sala-de-comando/testes/teste_sala.py` com um registro de hoje parecido com o real (várias linhas por agente, rodada 11h) e conferir de verdade a aprovação de tarefa e o título da demonstração (hoje só imprime, não confere)

### 1. Juntar o painel ao agente de vendas com a trava do modo protegido
- Agente: construtor
- Estado: a fazer
- Objetivo: o `painel/` passa a fazer parte do `agente-de-vendas/` como uma coisa só, e o agente de IA fica proibido de ler o banco local e a pasta privada do painel (mesma trava do modo protegido).
- Etapas: (o agente escreve ao começar)

### 3. Conectar o Google em conta de teste (Agenda primeiro, depois envio de e-mail)
- Agente: integracoes
- Estado: entregue (aprovada pelo Vini em 08/12 às 17h37, pedido de aprovação #1; o primeiro uso real depende do Vini seguir painel/docs/conectar-google-teste.md)
- Objetivo: adaptador real de Google Agenda e de envio pelo Gmail, testado contra servidor falso, com o passo a passo de autorização para o Vini fazer numa conta de teste.
- Resposta do Vini (08/12, 14h14): usar a conta boletobom.boletopago@gmail.com. É Gmail comum, não Workspace: o app fica como "Externo" em modo de teste, e a autorização expira a cada 7 dias (ver painel/docs/conexoes.md). Quem autoriza é o Vini; nenhuma senha ou token entra no repositório.
- Etapas:
  1. Cliente Google comum em `conectores/_google.py`: só HTTPS com certificado verificado, sem seguir redirecionamento, renova o token uma vez, espera e desiste em 429, erro vira aviso simples. (feito 08/12)
  2. `conectores/google_agenda.py` real: listar, criar (sem convidar ninguém), mudar e apagar evento na agenda principal, no formato do simulado. (feito 08/12)
  3. Servidor falso do Google em `testes/google_falso.py` (127.0.0.1, HTTPS com certificado de teste) e testes novos em `testes/test_google_real.py`; o simulado continua passando. (feito 08/12)
  4. `conectores/gmail.py` real: enviar só depois do clique, segurando alguns segundos para o Desfazer; leitura fica para depois (escopo restrito). (feito 08/12)
  5. `ferramentas/conectar_google.py`: a pessoa autoriza no navegador (PKCE, retorno em 127.0.0.1) e as credenciais vão para `privado/google-credenciais.json` (0600). (feito 08/12)
  6. Passo a passo para o Vini autorizar a conta de teste em `docs/conectar-google-teste.md`, com o que está "a confirmar". (feito 08/12)
  7. Nada de e-mail ou convite em dobro: em erro do servidor do Google (5xx), envio de e-mail, criação de evento e qualquer gravação têm uma tentativa só; só leitura e renovação do token repetem. 429 continua esperando e tentando poucas vezes. Testes com 503 no envio e na criação de evento confirmam 1 tentativa. (feito 08/12)
  8. E-mail que não saiu vira aviso no Hoje: "O e-mail para (nome) não saiu. Tente de novo.", pelo mesmo caminho dos outros avisos do dia. Some quando um e-mail para o mesmo endereço sai. Sem mudança de tela. (feito 08/12)
