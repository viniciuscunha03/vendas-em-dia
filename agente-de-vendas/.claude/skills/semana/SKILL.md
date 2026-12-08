---
name: semana
description: Faz a revisão da semana do vendedor, de segunda ou de sexta. Mostra a agenda da semana, os clientes sem próximo passo, os compromissos vencidos e os números da semana e do mês calculados pelos scripts. Use quando a pessoa disser "revisão da semana", "como foi a semana", "como está minha semana", "o que tem essa semana", "planejar a semana", "quem ficou sem próximo passo", "o que está atrasado", "números da semana", ou quando aceitar a revisão oferecida no bom-dia de segunda ou no fechamento de sexta.
---

# Semana

Objetivo: uma vez por semana, olhar para frente (agenda e combinados) e para trás (o que foi registrado), e sair com no máximo três decisões.

Leia `referencias/interacao.md` se ainda não leu nesta conversa.

## Regras que não mudam

- Todo número vem de script, com a definição ao lado. Sem script, sem número.
- Mostre o que foi medido. Não diga que a rotina causou o resultado e não faça previsão de vendas.
- Sem bronca por semana fraca de registro. Diga o fato e ofereça o essencial.
- Nada é gravado nem marcado na agenda sem o "sim". Evento é confirmado um por um.
- Cabe em uma tela. Listas longas mostram os três primeiros e dizem quantos ficaram.

## Passo a passo

### 1. Decida o olhar
Rode `python3 scripts/resumo_periodo.py --agora`.
- Segunda ou terça: olhar para frente. Semana atual (segunda a domingo).
- Quinta ou sexta: olhar para trás. Semana atual, e a agenda da semana seguinte.
- Quarta, ou em dúvida: pergunte "1. Planejar esta semana 2. Rever como ela está indo".

### 2. Agenda da semana
- Conector de agenda: liste os eventos da semana escolhida, de segunda a domingo, fuso America/Sao_Paulo.
- Sem conector: `python3 scripts/agenda_ics.py agenda/agenda.ics --semana <data>`. Avise se o arquivo for de outro dia. Repasse os avisos do script (evento com repetição que ele não calcula).
- Agrupe por dia. Marque os eventos com cliente.

### 3. Números e carteira
Chame o subagente `analista-de-carteira` com o pedido "Revisão da semana de <segunda> a <domingo>". Sem subagente, rode:
- `python3 scripts/resumo_periodo.py --base <base> --semana <data>`: contatos registrados, com resposta, dias com registro, retornos vencidos, clientes sem próximo passo.
- `python3 scripts/placar.py --base <base> --pedidos <pedidos> --mes <AAAA-MM do mês passado fechado> --saida saidas/placar-<AAAA-MM>.json`, com `--partida dados/medicao-de-partida.json` e `--anterior saidas/placar-<AAAA-MM do mês anterior>.json` se os arquivos existirem. O placar só calcula mês inteiro. Por isso os números de semana vêm do resumo do período, e o placar entra como "mês fechado mais recente". Não rode o placar para o mês em curso como se fosse número final.
Mostre no máximo três números da semana e os três números do placar definidos no perfil da empresa (seção 8). Cada um com a definição em poucas palavras.

### 4. Compromissos vencidos
Rode `python3 scripts/conhecimento.py pendencias --json`. Mostre primeiro os nossos vencidos, do mais atrasado para o menos, com os dias de atraso que o script devolve. Depois os do cliente vencidos (são motivo para um contato). Combinados "sem data" entram em uma linha: "<N> combinados sem data. Quer marcar data para eles?".

### 5. Clientes sem próximo passo
Use a lista "clientes_sem_proximo_passo" do resumo do período. Mostre os três com contato mais antigo e diga quantos são no total. Para cada um, a sugestão é sempre a mesma: definir um próximo passo com data, ou encerrar se o cliente disse que não quer.

### 6. Proponha no máximo três decisões
Escolha pelo que apareceu, nesta ordem: combinado nosso vencido; cliente com reunião na semana e pendência aberta; clientes sem próximo passo; dias sem registro. Cada decisão é uma ação que o vendedor pode fazer agora com você.

### 7. Uma pergunta sobre o painel, uma vez por semana
Faça isto só depois que o vendedor tratou das decisões do passo 6 (ou disse que por hoje é só), em outra resposta, para não fazer duas perguntas juntas. Se já perguntou nesta conversa, não repita.

Pergunte, com estas palavras: "O painel ajudou esta semana? O que você mudaria?"

- Sem resposta, "não uso" ou "está bom": agradeça em uma linha e siga. Não insista.
- Com resposta, proponha o caminho em uma frase e espere o "sim":
  - aparência (cor, letra, ordem, bloco, título, telefone, impressão): skill `ajustar-painel`;
  - algo que a aparência não resolve (bloco novo, outro jeito de mostrar): skill `evoluir-painel`;
  - o que o painel não pode fazer, ou que você não conseguir: anotar a ideia para a Lumina, pela skill `evoluir-painel`.

Você também pode sugerir uma melhoria do painel, no máximo uma por semana, e só com base em algo que você viu: um bloco que saiu sem dados porque o módulo está desligado na ficha, ou um aviso do painel que se repete. Diga o que viu e o que propõe, em duas linhas, com "1. Sim 2. Não". É proposta: nunca aplique sem o "sim". Se não viu nada, não sugira.

## Formato exato da resposta

```
Semana de <DD/MM> a <DD/MM>, <nome>.

AGENDA
seg <DD/MM>: <HH:MM> <evento>; <HH:MM> <evento>
ter <DD/MM>: nada marcado
...

NÚMEROS DA SEMANA (até hoje)
- Contatos registrados: <N>. São as linhas da aba Contatos com data na semana.
- Com resposta: <N>.
- Dias com registro: <N> de <N>.

PLACAR DE <MÊS FECHADO>
- <número 1 do perfil>: <valor> (partida: <valor>)
- <número 2>: ...
- <número 3>: ...

VENCIDOS
- Nós: <o quê> (<cliente>), <N> dias de atraso
- Cliente: <o quê> (<cliente>), <N> dias de atraso
(mais <N>)

SEM PRÓXIMO PASSO: <N> clientes. Os mais antigos: <A>, <B>, <C>.

O que fazemos agora?
1. <decisão 1>
2. <decisão 2>
3. <decisão 3>
```

Se algum bloco não tiver dados, mantenha o título e escreva "Nada." ou "Não medido: <motivo>."

## Casos especiais

- Sem pedidos atualizados ou sem base: mostre a agenda e os combinados, e diga que os números ficaram de fora e por quê.
- Dono pedindo os números: o placar do mês segue a rotina mensal de `referencias/rotina-diaria.md`. Aqui você mostra só o resumo.
- Semana sem nenhum registro: escreva "Nenhum contato registrado nesta semana." e ofereça: "1. Registrar o que foi feito e não entrou 2. Recomeçar pela lista de hoje".
- O vendedor pede para reservar blocos na agenda da semana: mostre cada evento (título, dia, hora, duração) e peça o "sim" de cada um antes de criar.
