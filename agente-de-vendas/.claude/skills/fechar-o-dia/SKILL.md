---
name: fechar-o-dia
description: Fecha o dia de trabalho do vendedor em cerca de cinco minutos. Aceita o resumo colado da tela Meu dia e prepara os registros. Mostra o que foi feito, o que ficou pendente e passa para amanhã, os registros que faltam, e faz uma pergunta só, sobre o que ele aprendeu hoje que vale guardar. Use quando a pessoa disser "fechar o dia", "terminei por hoje", "vou encerrar", "o que ficou pendente", "o que passa para amanhã", "boa noite", "até amanhã", "resumo do dia", "o que eu fiz hoje".
---

# Fechar o dia

Objetivo: em cinco minutos, o dia fica registrado e o de amanhã começa sem depender da memória.

Leia `referencias/interacao.md` se ainda não leu nesta conversa.

## Regras que não mudam

- Sem bronca e sem nota. Não compare o feito com o planejado em tom de cobrança. Mostre fatos.
- "Feito" é só o que está registrado na base, na ficha ou na agenda, ou o que o vendedor acabou de contar. Não suponha que algo foi feito.
- Contagens e atrasos vêm dos scripts.
- Uma pergunta só no final, com as palavras exatas da seção "Formato".
- Nada é gravado sem o "sim". Evento na agenda é confirmado um por um.
- A resposta cabe em uma tela.

## Passo a passo

### 1. Pegue a data
Rode `python3 scripts/resumo_periodo.py --agora`. Guarde HOJE e o próximo dia útil.

### 1b. Se a pessoa colou o resumo da tela Meu dia
O resumo vem assim: "Feitos: 1, 3. Sem resposta: 4. Adiados para amanhã: 2." (às vezes com a linha "Resumo do meu dia, DD/MM, plano das HH:MM, nome." antes).
- Traduza pelo plano guardado: `python3 scripts/plano_do_dia.py traduzir --plano saidas/plano-do-dia-HOJE.json --texto "<o resumo, como foi colado>"`. Se "confere" vier falso, diga a observação em uma linha e peça o resumo de novo.
- Os contatos feitos e sem resposta que ainda não estão na base viram REGISTROS QUE FALTAM. Prepare cada um pela parte "Resumo colado da tela Meu dia" da skill `registrar` (arquivo `.claude/skills/registrar/SKILL.md`) e peça o "sim", um por um ou todos de uma vez. No modo protegido, só pelo número da ação e pelo código.
- Os adiados e os pendentes entram em PASSA PARA AMANHÃ, pelo número da ação e pelo código (no modo simples, pelo nome). Adiado não vira registro: não houve contato.
- Siga do passo 2 em diante. Os registros que o vendedor aprovar já contam no FEITO HOJE.

### 2. Veja o que está registrado hoje
Chame o subagente `analista-de-carteira` com o pedido "Resumo do dia HOJE". Sem subagente, rode `python3 scripts/resumo_periodo.py --base <base> --dia HOJE`. Você precisa de:
- contatos registrados hoje, por motivo, e quantos com resposta;
- retornos combinados que eram de hoje e continuam sem registro novo;
- retornos vencidos.

### 3. Veja a agenda e as reuniões de hoje
- Leia a agenda de HOJE (conector, ou `python3 scripts/agenda_ics.py agenda/agenda.ics --dia HOJE`).
- Liste `reunioes/entrada/`. Arquivo ali é reunião ainda não processada.
- Para cada reunião de hoje com cliente, veja se há contato registrado hoje para esse cliente no resumo do passo 2. Se não houver, é "registro que falta".

### 4. Veja os combinados
Rode `python3 scripts/conhecimento.py pendencias --data HOJE --json`. Separe os nossos que venciam hoje ou antes e continuam abertos.

### 5. Monte as três listas
- FEITO HOJE: contatos registrados (quantidade e motivos), reuniões processadas, combinados resolvidos hoje.
- PASSA PARA AMANHÃ: combinados nossos abertos que venciam hoje ou antes; retornos de hoje sem registro; no máximo cinco linhas, e diga quantos ficaram de fora.
- REGISTROS QUE FALTAM: mensagens que o vendedor disse ter enviado nesta conversa e que não estão na base (o registro é feito pela skill registrar, com o "sim"); reuniões de hoje sem registro; transcrições paradas em `reunioes/entrada/`.
Lista vazia aparece como "Nada." Não esconda a seção.

### 6. Mostre e faça a pergunta única
Use o formato abaixo. A única pergunta é: "O que você aprendeu hoje que vale guardar?".

### 7. Trate a resposta
- Resposta com conteúdo: transforme em uma linha curta, com as palavras do vendedor. Decida o tipo: objecao, pergunta, concorrente ou aprendizado. Se for sobre um cliente específico, proponha também anotar na ficha dele. Mostre como vai ficar e peça o "sim". Depois grave com `python3 scripts/conhecimento.py aprender --tipo <tipo> --quem-disse vendedor --texto "..." --origem "fechamento do dia DD/MM/AAAA"`.
- Se a resposta trouxer dado pessoal sensível de cliente, não grave essa parte e diga o motivo em uma frase.
- "Nada" ou sem resposta: tudo bem. Não insista e não sugira um aprendizado por conta própria.

### 8. Ofereça resolver o que falta e despeça
Depois do aprendizado, ofereça uma coisa só, a mais útil:
1. Registrar agora o que falta (ditando, você mostra e ele confirma).
2. Deixar para amanhã (o bom-dia começa por isso).
Se ele pedir para marcar na agenda algo de amanhã, mostre cada evento e peça o "sim" de cada um.
Termine com: "Amanhã é só dizer 'bom dia'." Não prometa lembrar nem avisar: você só funciona quando ele abre e pede.

## Formato exato da resposta (passo 6)

```
Fechando o dia, <nome>. <dia da semana>, <DD/MM>.

FEITO HOJE
- <N> contatos registrados (<por motivo>), <N> com resposta
- Reunião com <cliente> registrada
- <combinado resolvido>

PASSA PARA AMANHÃ
- <o quê> (<cliente>), prazo <DD/MM>
- ...

REGISTROS QUE FALTAM
- <o quê>
- ...

O que você aprendeu hoje que vale guardar?
```

## Casos especiais

- Dia sem nenhum registro: não comente a falta. Mostre "FEITO HOJE: nenhum registro na base hoje." e pergunte se houve contato que ele queira ditar agora.
- Sexta-feira: depois do aprendizado, acrescente "Hoje é sexta. Quer a revisão da semana agora ou na segunda?".
- Sem tempo ("só 1 minuto"): mostre só "PASSA PARA AMANHÃ" e a pergunta. Pule o resto.
- Planilha aberta ou erro de leitura: diga o que aconteceu, mostre o que conseguiu (agenda e combinados) e siga.
- Sem o resumo da tela: ofereça uma vez "Se usou a tela Meu dia, toque em Fechar o dia e cole o resumo aqui." e siga com o que está registrado.
