# Caderno do gerente do Vendas em Dia

Este caderno é para o Claude que faz o papel de **gerente do projeto** numa conversa com o Vini (fora das rodadas). Os 8 agentes não precisam ler. Quem gerencia lê inteiro antes de responder e atualiza no fim de cada mudança (seção "Decisões" e "Pendências" sempre).

Última atualização: 11/12/2026, 13h17.

## Quem é o Vini e como falar com ele

- Vini (Vinícius Cunha), diretor da Lumina, dono do produto. Não é programador: está aprendendo a criar agentes.
- Responder direto, começando pela resposta, sem introdução nem resumo repetido. Português simples, sem jargão.
- Nunca usar travessão (— ou –) nem emoji.
- Contas sempre em Python, nunca de cabeça.
- Só levar ao Vini decisão crítica, curta (no máximo 3 linhas por decisão, com recomendação). O resto os agentes resolvem.
- Antes de qualquer comando novo para os agentes (rodada nova, mudança de prioridade, regra), falar com o Vini e esperar o sim. Executar só o que ele aprovou.
- Antes de produzir um entregável grande (documento, apresentação), alinhar formato com ele.

## Como a operação funciona

Fábrica nova desde 11/12 às 12h51 (decisão do Vini, depois da revisão da arquitetura com o que a Anthropic publica: equipes divididas por cargo gastam de 3 a 10 vezes mais e perdem contexto a cada passagem; o que vale é o avaliador independente). Formato antigo (8 agentes, rodadas de 50 minutos) em `arquivo/`.

- **Repositório:** github.com/viniciuscunha03/vendas-em-dia (privado). Ramo `homologacao` = todo o trabalho. Ramo `main` = PARADO desde 09/12, 10h36 (última foto aprovada: pedido #2).
- **Fábrica (em `.claude/`, sem nada de vendas, molde para o Financeiro em Dia e os próximos):** skills `sessao-de-construcao` (o método), `desenvolvimento`, `seguranca`, `design-usabilidade`, `regras-lumina`, `cenarios-de-teste`, `gerente`. Agentes só de conferência: `revisor` (cada entrega: código, segurança, usabilidade), `usuario-de-teste` (veste `produto/persona.md`, a Bia), `auditor` (uma vez por dia). Quem constrói é a própria sessão.
- **Produto:** `documento-do-produto.md`, `produto/persona.md`, `produto/clientes-ficticios.md`, `ESTADO.md` (passagem de bastão de uma página, reescrita no fim de cada sessão), `lista-de-melhorias.md` (estado curto por tarefa; histórico em `arquivo/lista-de-melhorias-ate-2026-12-11.md`), `agente-de-vendas/painel-do-vendedor/`, `agente-de-vendas/`.
- **Diário:** `diario/AAAA-MM-DD.md`. Registro para a Sala: `diario/registro.jsonl` e `diario/conversas.jsonl`; `agente` agora é sessao, revisor, usuario-de-teste ou auditor.
- **Linguagens:** Python puro no servidor, HTML, CSS e JavaScript sem framework nas telas, dados em CSV e JSON. Para produto real (decisão futura do Vini, antes do primeiro cliente): Django com PostgreSQL. Vale também para os próximos sistemas.
- **Sessões** são tarefas agendadas na nuvem (Claude Code), em Opus 5.5. Cada uma clona o repositório e segue a skill `sessao-de-construcao`.

### Tarefas agendadas ativas (horário de Brasília)

| Nome | ID | Quando | Aviso no celular |
| --- | --- | --- | --- |
| Sessão de construção da madrugada | trig_01HEsAtzZcKcUCfnnJXTJobm | 4h03 a 7h45 todo dia (fecha o dia: auditoria e boletim) | sim |
| Sessão de ajustes da manhã | trig_018gWigztSDrtWijSCWmxx62 | 10h03 a 11h50 todo dia | sim |

Primeira sessão da fábrica nova, uma vez só: 11/12 das 13h30 às 16h45, trig_01JkQAFc9wZh2yYLmEu6pQiq, com auditoria e boletim no celular (pedido do Vini às 13h04).

Pausadas em 11/12 às 13h (formato antigo, não religar): madrugada 4h a 6h trig_015iFB4uVxcW9CX77vDTUGgj, 7h com boletim trig_01FSSt6d4rXwp9uFgc6G8YUe, ajustes 10h e 11h trig_0165kwtTpyo9HLkgNVhm5uC7.

### Histórico de agendamentos (formato antigo)

Rodadas extras de 09/12 (pedido do Vini às 11h56), uma vez só, janela de :03 a :55, seguindo a ordem da tarefa 14 (Sala, Clientes, passada de usabilidade com Agenda primeiro); só a das 21h faz auditoria e boletim, com aviso no celular:
15h trig_019p5BDVe4LQXj7bwuiMbogD, 16h trig_01SvULhNbwYAXTRkUoqzA498, 17h trig_01P8LJDs8e6yej14PoHqukfZ, 18h trig_01N8tDyX7isuRiBfwNcADvwK, 19h trig_017USHDG9TNmfsbvKLybPTeM, 20h trig_01HkZZNA2FMY5YWNfNfGGK7X, 21h trig_01LktFiF8ktZDc3AfQHt94oh.

Rodadas extras de 10/12 (3 frentes em paralelo), janela :03 a :55, boletim só às 18h com aviso no celular: 14h trig_01C1UyWQAsxKJ6E5nByrEcrx, 15h trig_012HPENUKz8tNDvgrpMnX3E3, 16h trig_014kcPDEM7T9yfqiTpFvkrfF, 17h trig_012kP3J8Gd2Xatuuz7t46rNN, 18h trig_01MfEbVSeFsQjC1xXV1b8oXi. Rodada do construtor 12h08 trig_01TRP8K5pmurC4kBicpEsY4B. Conferência do gerente às 13h05 (send_later trig_015gp8AxbJagAJAi1eJhgSJB).

Ritmo combinado (desde 11/12): uma sessão de construção das 4h03 às 7h45, o Vini aprova até 9h, uma sessão de ajustes das 10h03 às 11h50. Rodadas extras só com pedido do Vini, como agendamento de uma vez só (`run_once_at`) com a janela escrita no texto. Ao disparar fora de hora, NÃO usar o disparo manual da tarefa da madrugada com texto extra (em 08/12 o agente ignorou o texto e disparou duas rodadas em paralelo): crie um agendamento único com o texto completo.

### Sala de comando (painel do Vini)

- Link: https://claude.ai/artifact/DJgvfeoHWcU48xwAWnjZyb (artefato, slug `63a5e9af-dc89-4576-9a8a-0f58c4b3eb12`).
- Código: `sala-de-comando/index.html` (um arquivo). Teste: `python3 sala-de-comando/testes/teste_sala.py` (Playwright, conexões simuladas; falha se houver erro de script). Como mudar e publicar: `sala-de-comando/LEIA-ME.md`.
- Lê ao vivo pela conexão do Vini: GitHub (`get_file_contents`, `list_pull_requests`, `list_commits`) e tarefas agendadas (`list_triggers`). Atualiza a cada 60 s.
- Grava no **armazenamento da própria Sala** (coleção `recados`, campos `quando`, `para`, `texto`, `estado`; estado começa "a ler"). A conexão do GitHub não grava (dá 403).
- Botões do Vini: Aprovar e Devolver pedidos de aprovação e tarefas, decisões em formato "Pergunta? Opções: A ou B. Recomendamos: A", recados aos agentes.
- Cartão de cada agente: status, barra de quanto falta na rodada, linha "Agora (HH:MM): ..." vinda do `agora` do registro. Ao abrir o agente: "O que fez hoje".
- Para ler os recados de fora: ferramenta de dados de artefato `db_query` (slug acima, coleção `recados`).
- Antes de publicar, confira se a versão viva é a mesma da última publicação (outra sessão pode ter publicado). Publique com `publish_files` usando a versão atual como base.

### Demonstração do Vendas em Dia

- Link: https://claude.ai/artifact/1MevRyFFHUfVXf6an5yP4S (slug `02e23ec4-161b-4824-a4bd-f473e13c80bf`). A Sala abre pelo botão "Abrir o Vendas em Dia".
- Os agentes regeneram com `python3 agente-de-vendas/painel-do-vendedor/ferramentas/gerar_demo.py`, preparam com `python3 agente-de-vendas/painel-do-vendedor/ferramentas/preparar_publicacao_demo.py` e publicam `/tmp/vendas-demo/index.html` nesse slug.

### Aprovação e o main

- Desde 09/12, 10h36 (decisão do Vini): o main fica parado. Ninguém junta nada ao main, ninguém abre pedido de aprovação. Tudo fica no homologacao até o Vini dizer que está "perfeito"; aí combinar com ele como levar ao main.
- O Vini aprova ou devolve tarefas pela Sala (recado "Aprovado pelo Vini: tarefa N"); a aprovação só muda o estado da tarefa na lista.
- Com o main parado, as regras novas ficam só no homologacao. Em 09/12, 10h40, o envio das regras ao main foi barrado pela trava de segurança (contraria "main parado"). Risco que sobra: o main ainda tem a regra antiga (juntar ao main o pedido aprovado na Sala). Fechado em 09/12, 10h39 (Vini disse A): o texto das 3 tarefas agendadas agora diz "main parado, sem pedido de aprovação e sem merge" e manda ler as regras do homologacao, que valem acima das do main.

### Travas de segurança (guardrails)

- `.claude/settings.json`: libera WebFetch e WebSearch; PROÍBE os conectores com dados reais do Vini (Bling_MCP, Google_Drive, Google_Docs, Google_Sheets, Google_Slides, n8n, Canva, Figma, Miro, Perplexity_Computer, Consensus, Tavily, Claude_Docs) e a edição do próprio arquivo. Testado em 08/12 às 18h40: Bling recusado, GitHub funcionando.
- As tarefas agendadas carregam todos os conectores da conta, e a tela de edição não deixa tirar; por isso a trava fica no repositório.
- Dados sempre fictícios. Google real só pela conta de teste boletobom.boletopago@gmail.com (Gmail comum, app externo em teste, autorização vence a cada 7 dias), ligada pelo código, com o Vini autorizando uma vez (`agente-de-vendas/painel-do-vendedor/docs/conectar-google-teste.md`). Bling real, no futuro, só por conta de teste do Bling.
- Trancar o main no GitHub: não faz sentido hoje (os agentes usam a conta do Vini; a trava barraria ou não protegeria). Só com login próprio para os agentes, quando entrar dado real.

## Decisões do Vini (não reabrir)

- 08/12: documento do produto inclui bem-estar do vendedor (vendedor solo), captura do que é pessoal do cliente nas transcrições (aniversário, hobbies, gostos), atendimento humanizado, processos colaborativos (Axelrod, teoria dos jogos). Teto acima de R$ 2 milhões não é foco agora. Garantia fica para depois.
- 08/12: o placar é do vendedor, não do dono, com evolução quinzenal e mensal.
- 08/12: equipe de 8 agentes (clientes num só; revisor supervisiona a Sala; designer é dono dela).
- 08/12: pesquisa e leitura na web liberadas para os agentes.
- 08/12, 18h35: conectores com dados reais proibidos (ver travas). Sem conector de Gmail.
- 08/12, 18h49: tarefa 14, redesenho com padrão visual próprio (dashboard inicial, módulos com formato próprio, sem carrossel estilo Netflix, design system antes das telas, documentado para o Fábio ajustar depois com o designer). Substitui o sistema visual antigo.
- 09/12, 10h02: pedido #2 (redesenho da madrugada) aprovado e no main. Orquestrador liberado para juntar ao main o que o Vini aprovar na Sala.
- 09/12, 10h36: main parado; só homologacao até ficar perfeito. Sem pedidos de aprovação nem merge. Pendência "trancar o main" saiu.
- 09/12, 11h14: correção da Sala (tarefa 4, etapas 3 e 4) vem antes do módulo Agenda. O sim chegou com a rodada das 11h já em andamento: recado na Sala e prioridade na lista.
- 09/12, 11h33: módulo Clientes devolvido pelo Vini (bagunçado). Dono: designer, vendedora valida, revisor confere. Roteiro na tarefa 14 da lista; o roteiro é o mínimo, os agentes devem fazer melhor. Vem depois da correção da Sala.
- 09/12, 11h36: revisor ganha olhar de usabilidade (UI e UX); um "não" devolve a tela mesmo com testes passando. Designer confere a mesma lista antes de entregar.
- 09/12, 11h52: Agenda devolvida (dicas ocupam espaço demais) e passada de usabilidade em todas as telas, uma por uma, Agenda primeiro. Ordem: Sala, Clientes, depois as telas. Os agentes decidem o como; foco em funcionalidade e disposição.
- 09/12, 11h56: 7 rodadas extras hoje, 15h a 21h, na ordem da tarefa 14; boletim só às 21h.
- 09/12, 12h26: rodadas da madrugada (4h a 7h) pausadas, no lugar delas as extras de hoje (15h a 21h). Ajustes das 10h e 11h seguem ativos. Religar só com pedido do Vini (enabled true nos dois IDs).
- 10/12, 12h04: Vini disse A (agora) a chamar o construtor para as sobras do servidor. Rodada extra única 12h08 a 12h58, trig_01TRP8K5pmurC4kBicpEsY4B: contador do servidor, teste da Agenda instável, "Compraram no mês" no mesmo período, Conexões com estado e última leitura; tema escuro se sobrar tempo. O texto da rodada diz que a madrugada pausada não é erro (os agentes perguntaram).
- 10/12, 12h10: três mudanças nas regras (Vini disse A): sobras vão ao dono sem perguntar e não ficam mais de duas rodadas paradas (regra 11); vendedora faz teste de verdade (tarefa real, celular e computador, nota de 1 a 5, "ajudou" sozinho não vale); orquestrador enxuto (só distribui, media e registra; agentes em paralelo; não repete pergunta). Valem a partir da rodada seguinte à do construtor das 12h08.
- 10/12, 12h47: plano em 3 frentes paralelas aprovado. A: base de clientes simulando CRM, dentro do projeto (tarefa 15, `agente-de-vendas/painel-do-vendedor/dados/crm/`); o gerente publica uma cópia em planilha (tipo Sheets) para o Vini ver e editar. B: teste de reunião com gabarito (tarefa 16). C: Sala, na ordem C1 tirar o que é falso, C2 Bastidores (`diario/conversas.jsonl`), C3 tela de Gestão e aprovação tela por tela (tarefa 4). Visual com carinhas DEPOIS, só com pedido dele, como maquete com 2 estilos. Rodadas extras hoje 14h a 18h, boletim às 18h.
- 10/12, 12h56: uma das 3 reuniões do teste (tarefa 16) será bagunçada de propósito, para a homologação cobrar parte do que a vida real cobra. Homologação é o primeiro filtro; depois, teste com reunião gravada de verdade (sugerido ao Vini).
- 10/12, 13h05: rodada do construtor entregou as 4 sobras e mais "Contatos registrados" (revisor aprovou, 1 devolução em Conexões). Teste de verdade da vendedora já funcionou: nota 3 em Números do mês e em Conexões. Sobras novas (tema escuro, menu lateral claro sobre claro, Conexões dizer "funciona", valor vendido em reais) vão às rodadas das 14h pela regra 11, sem rodada a mais. Vini aprovou as tarefas 4 e 14 pela Sala antes das 12h10 (marcadas, main parado).
- 10/12, 18h09: Vini escolheu testar o Figma antes de criar um agente externo. Teste feito pelo gerente (não pelos agentes; regra 13 mantida): arquivo "Vendas em Dia - teste de tela Clientes" https://www.figma.com/design/g28jw9nyoLxIQFO6EYq5Gq , tela Clientes em 1280 e ficha no celular 390, dados fictícios, com bloco novo "O que ela contou". Conta Figma: plano starter, assento de visualização; criar arquivo em rascunho funcionou. Esperando a avaliação do Vini para decidir o agente externo.
- 10/12, 20h14: Vini religou as rodadas da madrugada (4h, 5h, 6h e 7h com boletim), todo dia. Elas seguem a lista (frentes A, B e C) e as regras novas pelo homologacao.
- 11/12, 12h51: fábrica nova no Vendas em Dia: 7 skills, 3 agentes de conferência, 2 sessões longas por dia em Opus 5.5, ESTADO.md como passagem de bastão. Primeiro a fábrica amadurece no Vendas em Dia; depois vira molde para o Financeiro em Dia. Na Sala: equipe nova e caixa Gerente no canto (lê skill, caderno, ESTADO, lista e diário; só grava recado com clique em "Mandar como recado"). Teste de uma noite: comparar em 12/12 às 8h entrega, custo e qualidade com 08 a 11/12 (orquestrador era 45% dos minutos).
- 11/12, 13h12: Vini devolveu a tela Tarefas da Sala (desorganizada). Gerente encurtou os títulos das tarefas 14, 15 e 16 e corrigiu o estado da 14; o resto (aprovação em dois lugares, cartões sem padrão, Entregue longa, idade das tarefas) é o primeiro trabalho da sessão das 13h30. Corrigido também às 13h09: aprovação antiga já lida aparecia como aprovação da mudança nova.
- 09/12: a Sala tem que mostrar o que cada agente faz em cada momento, com pouco texto (status, barra, uma linha "Agora").

## Pendências

- Piloto com cliente em janeiro de 2027 (reunião de 08/12 com o Fábio): checklist, ajustes de dashboard para o Fábio e roteiro da demonstração no Claude Doc "Vendas em Dia: pronto para o piloto de janeiro" (https://claude.ai/artifact/Q5pPSJ6A2mN5Sr4g2rTdge), feito em 10/12 às 18h45. Em aberto com o Vini: data e cliente do piloto, congelar uma cópia da demonstração uma semana antes, religar ou não a madrugada até lá. Nada mudou nas rodadas.
- Tarefa 14 em construção: ordem Sala, Clientes (devolvido), passada de usabilidade em todas as telas (Agenda primeiro, devolvida), com Funil em colunas e Tarefas em duas colunas.
- Tarefas 8 (filtro de dado sensível) e 12 (ficha antes de ligar) voltam depois da 14. Também a fazer: 10, 11, 6, 1.
- Tarefa 3 (Google de verdade): falta o Vini fazer a autorização da conta de teste uma vez (uns 10 minutos, guiado).
- Avaliação de consumo: semana em 16% às 18h53 de 08/12 (sessão 29%). Rodadas duram em média 41 min. Avaliar modelo mais leve para vendedora, clientes e auditor quando houver mais dados.
- Código das tarefas 8 e 12, pela metade, já está no main (veio nos pedidos #1 e #2, escondido da tela). Antes de qualquer ida futura ao main, separar o pronto do não pronto.
- Pendente do gerente: publicar a cópia em planilha da base de clientes (tarefa 15) quando a etapa 2 ficar pronta.
- Pendente: visual da Sala com carinhas dos agentes, maquete com 2 estilos, quando o Vini pedir.
- 12/12 às 8h: comparar a primeira noite da fábrica nova com 08 a 11/12 (entregas, minutos, devoluções do revisor, notas da usuária de teste) e levar ao Vini.
- Decisão do Vini pendente: os conectores Gmail e Google Calendar entraram na conta em 10/12 e aparecem nas sessões agendadas, mas não estão na lista de bloqueio do `.claude/settings.json`. Propor bloquear (regra 9).
- Quando a fábrica estiver estável: subir as skills de `.claude/` para a conta do Vini e montar o Financeiro em Dia a partir delas.

## Erros que já aconteceram (não repetir)

- Refazer a Sala com outro desenho sem combinar: o Vini aprovou um desenho e ele deve ser mantido.
- Disparar rodada extra duas vezes (disparo manual com texto extra e agendamento ao mesmo tempo): rodadas em paralelo.
- Criar muitos agendamentos de uma vez sem o Vini pedir: ele interrompeu. Criar só o que ele pediu.
- Mandar o Vini aprovar no GitHub: ele não consegue. Tudo pela Sala.
- Agentes que só gravam no fim da rodada: a Sala fica parada. A regra 4a obriga gravar a cada atividade.
- Módulo Clientes aprovado pelo revisor e pela vendedora ("ajudou") e mesmo assim bagunçado aos olhos do Vini: a conferência olha toques e regras, não clareza. Corrigido em 09/12, 11h36 (Vini disse A): lista "Olhar de usabilidade (UI e UX)" no passo 3b do revisor; o designer passa pela mesma lista antes de entregar.
- Rodada com janela "até os :55 desta hora" disparada perto do fim da hora encerra na hora: escrever a janela exata.

## Como retomar numa conversa nova

1. Garanta o repositório na sessão (add_repo viniciuscunha03/vendas-em-dia, acesso push), clone e entre no ramo `homologacao`.
2. Leia este caderno, o `ESTADO.md`, o `CLAUDE.md` e o diário de hoje.
3. Veja as tarefas agendadas (`list_triggers` com `include_completed`) e os recados da Sala (`db_query`).
4. Responda ao Vini. Ao mudar qualquer coisa, atualize este caderno (decisões, pendências, IDs) e envie ao `homologacao`.

## 11/12, 16h42: caixa Gerente da Sala com ações

- Decisão do Vini: opção 2. A caixa propõe uma ação por resposta e só executa com o toque em Confirmar.
- Ações: chamar sessão sob demanda (`trig_01PvrZfSt5dgyRoZF4Cahpuh`, até 2h, pedido no texto), pausar ou religar madrugada (`trig_01HEsAtzZcKcUCfnnJXTJobm`) e manhã (`trig_018gWigztSDrtWijSCWmxx62`), aprovar, devolver, ordem, recado.
- Cada ação grava recado de registro para a sessão. Regras, skills, agentes, horários e dinheiro continuam só na conversa com o gerente.
- Sala publicada na versão 1797018326-6bf9 com as permissões update_trigger e fire_trigger.

## 12/12, 08h10: primeira noite da fábrica nova (sessão 04h03 a 07h07)

- Entregou: tarefa 10 inteira (etapas 5 a 8), tarefa 11 etapas 1 e 2, sobras da 16, Gestão da Sala. 14 entregas revisadas, 4 devoluções corrigidas na mesma sessão. Travou: nada.
- Consumo: cerca de 216 minutos (sessão 184). Dias inteiros antes: 08/12 534, 09/12 1887, 10/12 952, 11/12 632 (números do auditor). Comparação justa só depois da sessão das 10h03.
- Usuária de teste: média 3,6 em 8 notas (11/12: 3,8). Telas ainda pedem procura.
- Falha: aprovações do revisor anotadas só no fechamento e sem minutos. Ajuste feito na skill sessao-de-construcao: anotar na hora, com início e fim.
- Esperando o Vini: 16 (sobras), 10 (inteira), 11 (etapas 1 e 2), 4 (Sala).

## 30/12, 13h26: sessões pausadas pelo Vini

- Madrugada, manhã e sob demanda desligadas. Últimas rodadas: madrugada e manhã de 30/12. Para voltar: religar pela caixa Gerente da Sala ou pedir ao gerente.
- 30/12, 13h29: Vini mandou tirar Gmail e Google Agenda. Feito: proibição no texto das sessões da madrugada e da manhã (a sob demanda já tinha) e bloqueio no .claude/settings.json do homologacao. Os conectores seguem ligados às tarefas agendadas na plataforma: só o Vini tira, nas configurações de cada tarefa.
