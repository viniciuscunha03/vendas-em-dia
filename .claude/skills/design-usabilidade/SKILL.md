---
name: design-usabilidade
description: Design de telas e usabilidade (UI e UX) da fábrica de sistemas da Lumina. Use sempre que criar ou mudar uma tela, um texto de tela ou o padrão visual, e para conferir uma tela antes de entregar.
---
# Design e usabilidade

Quem usa os sistemas da Lumina é gente ocupada, no celular, entre um atendimento e outro, com 20 a 30 segundos de atenção. A tela tem que dizer em 5 segundos o que fazer agora e por quê.

## Padrão visual

- Use só as variáveis do bloco DESIGN SYSTEM do projeto (no Vendas em Dia, o topo de `agente-de-vendas/painel-do-vendedor/web/estilo.css`, explicado em `agente-de-vendas/painel-do-vendedor/web/css/LEIA-ME-design.md`). Nenhuma cor, tamanho ou espaçamento escrito à mão na tela.
- Nível de acabamento combinado com o Vini: Linear ou Notion, sem copiar. Alinhado, espaçado, sem ruído.
- Tema claro e escuro: toda tela nova funciona nos dois.

## Como montar uma tela

1. Comece pela pergunta da pessoa: o que ela veio fazer aqui? Isso vai em cima, com o botão principal.
2. Uma coluna principal de leitura. Lista e detalhe lado a lado só no computador; no celular, uma coisa por vez.
3. Cada informação aparece uma vez só.
4. Número sempre com o que é e de quando ("9 clientes", "1 a 7 de novembro"). Número que não ajuda a decidir sai.
5. Vermelho só para atraso ou risco de verdade.
6. Texto curto, do jeito que a pessoa fala, sem termo técnico. Português sem travessão e sem emoji.
7. Ajuda e dicas não tomam a tela: aparecem só onde explicam algo, uma vez, e somem.

## Celular e acessibilidade

- Alvo de toque com no mínimo 44 px. Ação principal ao alcance do polegar.
- Texto de corpo com 16 px (evita zoom no celular). Contraste mínimo 4,5 para 1.
- Nada cortado, espremido ou quebrando linha sem querer em 390 px e 320 px.
- Funciona pelo teclado, com foco visível. Tudo respeita "reduzir movimento".

## As 7 perguntas (olhar de usabilidade)

Antes de entregar, olhe a tela em 1280 px e em 390 px como se fosse a primeira vez:

1. Em 5 segundos dá para dizer quem é, o que fazer agora e por quê?
2. Alguma informação aparece duas vezes?
3. Alguma coisa está cortada, espremida ou quebrando linha sem querer?
4. Há uma ordem clara de leitura, ou várias áreas disputam a atenção e rolam separadas?
5. Todo número diz o que é e ajuda a decidir?
6. A cor de alerta aparece só onde há alerta de verdade?
7. O acabamento está no nível combinado?

Um "não" é motivo para refazer antes de chamar o revisor. O revisor faz as mesmas perguntas e devolve no primeiro "não".

## Número de toques

Conte os toques da tarefa principal da tela antes e depois. Mudança que aumenta toques precisa de motivo escrito e do teste de verdade do usuário.
