# Crítica de design do painel (antes da revisão)

Base: as capturas em `capturas/` (390 e 1280 px, claro e escuro) da versão aprovada. Ordem de impacto dentro de cada tela. Cada item traz a correção.

## Geral (vale para todas as telas)

1. **Tudo é caixa com contorno.** Cartões, horas, contadores, avisos, seções da ficha, colunas do funil e até o almoço têm borda de 1,5 px; muitos ainda levam uma barra lateral de 5 ou 6 px. O olho não sabe onde parar. *Correção:* separar por espaço e por fundo (página cinza clara, superfície branca), borda só em campo de formulário e em separador fino de lista.
2. **Hierarquia tipográfica achatada.** 14 tamanhos diferentes (12 a 36 px) e quase tudo em peso 700 ou 800. Título, rótulo, botão e metadado brigam. *Correção:* escala de 5 tamanhos (13, 16, 18, 22, 28) e três pesos (400, 600, 750), com o peso forte reservado a títulos e números.
3. **A cor de destaque não guia.** O verde azulado aparece em barras laterais de quase todo bloco, em contadores, em links sublinhados e no botão principal, então deixa de apontar para a ação. *Correção:* destaque só na ação principal, no item de navegação ativo e no foco.
4. **Ação principal e secundárias pesam igual.** "Depois", "Reorganizar", "Confirmar" de cada campo e "Copiar número" são botões contornados de 48 px, iguais ao principal em tudo menos a cor. *Correção:* secundárias viram botões quietos (texto com fundo só no toque), mantendo os 44 px de alvo.
5. **Topo com linha preta de 2 px** em toda tela e faixa de protótipo com o mesmo peso do conteúdo. *Correção:* topo sem linha, separado pelo fundo; faixa menor e mais clara.
6. **Estados soltos.** Carregamento não aparece (a tela só troca), erro é um parágrafo sem saída, vazios têm textos e formatos diferentes. *Correção:* um padrão para vazio (título curto mais uma frase), barra fina de carregamento depois de 200 ms, erro com "Tentar de novo".
7. **Movimento sem origem.** O cartão Agora sobe do nada; a baixa não mostra para onde o item foi. *Correção:* o cartão sai para a esquerda e o próximo entra pela direita (160 a 220 ms), desligado com reduzir movimento.

## Hoje

1. **O Agora não é o herói no computador.** Ele divide a coluna direita com dois avisos tracejados e a ficha do cliente, todos com peso parecido. *Correção:* Agora como única superfície elevada; avisos e prioridades viram uma linha discreta de dois links; ficha vira bloco recolhível, sem caixa, abaixo.
2. **As horas da agenda parecem botões.** Cada hora está numa caixa com borda tão forte quanto o cartão. *Correção:* hora em texto leve alinhado à direita, sem caixa; o toque (mudar horário) continua com 44 px e ganha fundo só ao passar ou focar.
3. **Contadores do topo como cartões.** Três caixas com barra colorida, muito espaço para três números. *Correção:* faixa de filtros sem borda, número grande e rótulo pequeno; urgente em vermelho com ícone; ativo em fundo escuro.
4. **Compromisso fixo preto e "segunda rodada" tracejada destoam.** O bloco preto grita mais que o urgente; o pontilhado do "se der tempo" parece erro de desenho. *Correção:* compromisso fixo em fundo neutro tingido com ícone de agenda; "se der tempo" sem superfície, texto suave e selo.
5. **Livre e almoço em caixas tracejadas e hachuradas.** Ocupam o mesmo espaço visual que tarefas. *Correção:* só texto suave na linha do tempo.
6. **Barra lateral colorida em todos os blocos.** Urgente vermelho e o resto verde azulado: a cor não diferencia nada além de urgente. *Correção:* barra só no urgente; os demais sem barra.
7. **Celular: o Agora fica abaixo de 3 contadores grandes**, e os dois avisos empurram a agenda para fora da tela. *Correção:* contadores mais baixos; avisos numa linha só.

## Registrar reunião (o diferencial)

1. **Não dá para ver a sugestão de relance.** Cada campo é uma área de texto alta, com texto cortado e alça de redimensionar; no celular cabem dois campos. *Correção:* cartão de revisão único com os campos em texto corrido (rótulo pequeno, valor legível, até 3 linhas); tocar no campo abre a edição ali mesmo.
2. **Sete botões "Confirmar" competem com o "Confirmar tudo".** *Correção:* "Confirmar tudo" é a única ação cheia, fixa no pé; confirmar campo a campo vira link discreto dentro da edição de cada campo.
3. **A caixa de origem ocupa 4 linhas** e repete "Nada foi gravado". *Correção:* uma linha com ícone, que abre por inteiro ao toque.
4. **Linha de contexto solta** ("Marta Lins, Empório Aurora. Negócio...") sem hierarquia, e subtítulo do topo repetindo. *Correção:* cliente e negócio dentro do subtítulo do topo.
5. **No computador o pé fixo cobre o formulário** e a largura de 870 px para texto deixa linhas longas demais. *Correção:* conteúdo com largura máxima de 720 px; pé fixo do mesmo tamanho.
6. **Edições se perdem** quando se confirma um campo só (a tela volta à sugestão original nos demais). *Correção:* guardar o que já foi editado na tela até sair dela.

## Caixa de entrada

1. **Metade da tela vazia no computador** com "Escolha uma conversa". *Correção:* a primeira conversa do grupo já vem aberta, com a resposta sugerida pronta e Enviar visível.
2. **Abas parecem botões soltos** (três pílulas contornadas, a ativa preta). *Correção:* controle segmentado único, com fundo compartilhado e a ativa em superfície branca.
3. **Resposta enterrada:** origem da sugestão em 2 linhas, nota de simulação, Criar tarefa e cliente com o mesmo peso de Enviar. *Correção:* origem em uma linha, Enviar cheio, secundárias quietas na mesma linha.
4. **Selo "Sem cliente" tracejado** parece botão desativado. *Correção:* selo neutro com fundo.

## Ficha do cliente

1. **Quatro botões de ação com peso parecido**, três contornados. *Correção:* "Registrar contato" cheio; WhatsApp, E-mail e Tarefa quietos com ícone.
2. **Atrasado compete com o título.** O "Próximo passo" é o que importa e está numa caixa igual às outras. *Correção:* próximo passo logo abaixo do nome, sem caixa, com o atraso em vermelho e ícone.
3. **Seis caixas com borda**. *Correção:* seções em superfície branca sem borda, títulos de seção menores.

## Funil

1. **Contorno duplo**: coluna com borda e cartão com borda e barra. Parado em tracejado vermelho grosso. *Correção:* coluna em faixa de fundo, cartão branco sem borda; parado com barra vermelha sólida, ícone e texto.
2. **Instrução em texto** ("Arraste pela alça...") ocupa a primeira dobra. *Correção:* mantida, mas no tom de metadado, junto às abas.

## Agenda

1. **Eventos com barra preta ou verde** sem legenda; passado e futuro parecidos. *Correção:* evento de cliente com ícone e cor só no botão "Registrar reunião"; passado com texto suave.
2. **"Nada marcado."** com ponto final e tom solto. *Correção:* mesmo padrão de vazio.

## Números do mês

1. **Barra lateral em cada número** e "Como se conta" com o mesmo peso do número. *Correção:* número grande, nome, comparação; "Como se conta" como link pequeno.

## Conexões

1. **Parágrafo de introdução longo** no celular empurra os cartões. *Correção:* frase curta com o link.
2. **Selo de estado contornado** pesa como botão; "Conectar" contornado em cada cartão. *Correção:* selo com fundo e ícone; Conectar quieto.

## Tema escuro

1. **Botão principal verde água claro com texto escuro** parece desativado; compromisso fixo vira bloco quase branco. *Correção:* tons do escuro recalculados com o mesmo papel de cada token, verificados a 4,5:1.
