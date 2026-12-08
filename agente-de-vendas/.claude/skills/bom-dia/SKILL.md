---
name: bom-dia
description: Abre o dia de trabalho do vendedor com um plano curto, em uma tela. Junta a agenda de hoje, os retornos combinados que vencem hoje, a lista de quem contatar e a ficha dos clientes com reunião, e entrega blocos de horário, no máximo três prioridades com o porquê, um item "para saber hoje" e a tela Meu dia pronta para abrir. Use quando a pessoa disser "bom dia", "oi", "vamos começar", "o que eu tenho hoje", "como está meu dia", "me organiza o dia", "por onde eu começo", "o que é prioridade hoje", ou quando abrir a conversa pela primeira vez no dia sem pedir outra coisa.
---

# Bom dia: abrir o dia do vendedor

Objetivo: em uma tela, o vendedor sabe o que tem hoje, por onde começar e por quê.

Antes de tudo, leia `referencias/interacao.md` (como conversar) e siga os caminhos de arquivos indicados no CLAUDE.md do projeto. Os caminhos padrão são: base em `base/base-de-acompanhamento.xlsx`, pedidos em `dados/pedidos/`, arquivo de agenda em `agenda/agenda.ics`. Nos comandos abaixo, `<base>` e `<pedidos>` são esses dois caminhos.

Veja na seção 11 da ficha da empresa (`referencias/perfil-da-empresa.md`) quais módulos estão ligados. Com a agenda desligada, pule o passo 2 e a seção AGENDA. Com reuniões ou conhecimento desligados, pule os passos 3, 5 e 7 e as seções que dependem deles.

## Regras que não mudam

- Não envie mensagem, não crie evento, não grave nada nesta skill. A única exceção é o registro do "para saber hoje" mostrado (passo 7).
- Toda contagem e toda data vêm dos scripts. Não conte dias nem some nada de cabeça.
- O que não foi encontrado é dito como "não sei" ou "não encontrei", com o lugar onde você procurou.
- A resposta final cabe em uma tela: no máximo 25 linhas.
- No modo protegido, os clientes aparecem pelo código (C0042). Diga uma vez "os nomes estão na tela Meu dia" e não tente descobrir nomes.

## Passo a passo

### 1. Descubra que dia é hoje
Rode `python3 scripts/resumo_periodo.py --agora`. Use a data, o dia da semana e a hora que ele devolver. Guarde a data como HOJE.

### 2. Leia a agenda de hoje
Tente nesta ordem e pare na primeira que funcionar:
1. Conector de agenda (Google Agenda é o padrão). Liste os eventos de HOJE, do começo ao fim do dia, no fuso America/Sao_Paulo. Só leia. Ignore eventos cancelados.
2. Arquivo exportado: `python3 scripts/agenda_ics.py agenda/agenda.ics --dia HOJE`. Se o arquivo foi exportado em outro dia, avise em uma linha: "A agenda é a do arquivo exportado em DD/MM. Pode estar desatualizada."
3. Sem conector e sem arquivo: escreva "AGENDA: não tenho acesso à sua agenda" e siga. Não pergunte os compromissos um por um. Ofereça no fim: "Se quiser, me diga os compromissos de hoje em uma linha."

### 3. Ligue os compromissos aos clientes
Rode `python3 scripts/conhecimento.py listar clientes --json`. Para cada evento, compare o título e os participantes com os nomes das fichas e da aba Clientes da base.
- No modo protegido, as fichas e a base têm só códigos: para ligar o título do evento a um cliente, use `python3 scripts/buscar_cliente.py procurar --nome "<trecho do título>"`.
- Bateu com um cliente só: use o contato_id dele.
- Dúvida entre dois, ou não bateu: não chute. Trate o evento como compromisso sem ficha.
Guarde a lista de contato_id com reunião hoje.

### 4. Peça os números da carteira
Chame o subagente `analista-de-carteira` com este pedido: "Lista do dia e resumo do dia para HOJE". Ele roda `lista_diaria.py` e `resumo_periodo.py` e devolve só:
- se os pedidos estão atualizados (ele roda `python3 scripts/pedidos_bling.py status --hoje HOJE`);
- quantos nomes há na lista, por motivo (retorno combinado, proposta em aberto, cliente parado), e quantos ficaram de fora pelo recorte;
- os retornos combinados de hoje e os vencidos, com os dias de atraso;
- os três primeiros nomes da lista, com a frase do motivo;
- os avisos (base desatualizada, páginas de pedidos faltando).
Se o subagente não estiver disponível, rode você mesmo:
`python3 scripts/lista_diaria.py --pedidos <pedidos> --base <base> --hoje HOJE --saida saidas/lista-do-dia-HOJE.json`
`python3 scripts/resumo_periodo.py --base <base> --dia HOJE`
Se der erro, diga o que aconteceu em linguagem simples e siga com o que tiver.
Se os pedidos não estiverem atualizados, não atualize aqui. Avise em uma linha ("Atenção: os pedidos do Bling são de DD/MM.") e ofereça a atualização como opção na pergunta final. A atualização é o procedimento da skill atualizar-pedidos.

### 5. Veja os combinados e as fichas do dia
- Rode `python3 scripts/conhecimento.py pendencias --data HOJE --json`. Separe os combinados em que quem deve somos nós e que estão vencidos ou vencem hoje.
- Para cada cliente com reunião hoje, rode `python3 scripts/conhecimento.py ver --contato-id <id>`. Tire dali um fato útil para a conversa (uma pendência aberta, uma objeção, como decide). Se não houver ficha, diga "sem ficha ainda".

### 6. Escolha as prioridades (no máximo três)
Use esta ordem e pare em três:
1. Combinado nosso vencido ou que vence hoje (ficha).
2. Reunião de hoje com cliente (agenda).
3. Retorno combinado vencido ou de hoje (base).
4. Proposta em aberto fora do prazo (lista).
5. Rotina de contatos com clientes parados (lista).
Cada prioridade tem uma linha de "Por quê", com o fato e a fonte entre parênteses: (agenda), (base), (ficha), (reunião de DD/MM), (Bling). Se houver mais itens do mesmo peso, mostre os três e diga quantos ficaram: "Há mais 2 retornos atrasados."
Se não houver nada em algum grupo, não invente prioridade. Um dia com uma prioridade só é um dia com uma prioridade só.

### 7. Escolha o "para saber hoje"
Rode `python3 scripts/conhecimento.py para-saber --data HOJE --clientes-do-dia <ids separados por vírgula> --json`. Se nenhum cliente tem reunião hoje, tire a opção `--clientes-do-dia` do comando.
- Use o primeiro candidato. Escreva em duas ou três linhas, com a origem.
- Se for objeção com resposta, mostre a objeção e a resposta que funcionou.
- Se não houver candidato, use uma novidade do perfil da empresa (lançamento ou oferta autorizada, seção 6 do perfil) que não esteja em "nao_repetir_da_vespera". Se também não houver, escreva: "Hoje não tenho item novo para você."
- Depois de montar a resposta, registre o que mostrou: `python3 scripts/conhecimento.py marcar-para-saber --data HOJE --chave "<chave do candidato>" --resumo "<três palavras>"`. Para item do perfil, use a chave "perfil: <nome do lançamento ou da oferta>".

### 8. Monte os blocos do dia
- Os horários fixos são os eventos da agenda.
- O bloco da rotina de contatos fica no "melhor horário para a rotina" do perfil. O bloco "Fechar o dia" fica no fim do "horário de trabalho" do perfil. Se esse horário bater com um evento, coloque a rotina antes do primeiro evento e avise.
- Antes de cada reunião com cliente, um bloco "Preparar a reunião". Depois dela, um bloco "Registrar a reunião".
- No fim do expediente, "Fechar o dia".
- Não calcule durações. Mostre só o horário de início de cada bloco, tirado da agenda ou do perfil. Se não souber o horário, mostre o bloco sem hora, na ordem.
- Os blocos são uma sugestão em texto. Não crie evento na agenda. Se a pessoa pedir para reservar um bloco na agenda, peça confirmação de cada evento, um por um.
- Na resposta, os blocos são só os horários da agenda e da ficha. O encaixe completo, com cada contato no horário, é o da tela Meu dia (passo 9).

### 9. Gere a tela Meu dia
Grave os arquivos de apoio com o que você mostrou (agenda, resumo do dia, prioridades e "para saber hoje", mensagens, se houver), como no passo 2 da skill `painel`, e faça os passos 3 e 4 da skill `meu-dia` (arquivo `.claude/skills/meu-dia/SKILL.md`). Os arquivos de apoio e o plano são saída de trabalho e não pedem "sim". Se a tela não puder ser gerada (senha do painel não definida, biblioteca faltando), troque a linha do Meu dia na resposta por uma linha com o motivo, em linguagem simples.

## Formato exato da resposta

```
Bom dia, <nome>. Hoje é <dia da semana>, <DD/MM>.

AGENDA
<HH:MM> a <HH:MM>  <título do evento>
(ou: Nenhum compromisso na agenda de hoje.)

SEU DIA EM BLOCOS
<HH:MM>  Rotina de contatos: <N> nomes na lista (<quantos por motivo>)
<HH:MM>  Preparar a reunião das <HH:MM>
<HH:MM>  Registrar a reunião da <cliente>
<HH:MM>  Fechar o dia

<N> PRIORIDADES
1. <o que fazer>. Por quê: <fato> (<fonte>).
2. ...
3. ...

PARA SABER HOJE
<item em duas ou três linhas>. Origem: <origem>.

Seu dia na tela: abra a pasta saidas e dê dois cliques em meu-dia.html<, com a sua senha do painel>.

Por onde começamos?
1. <primeira prioridade em poucas palavras>
2. Lista de contatos
3. <outra opção útil, por exemplo preparar a reunião das HH:MM>
```

Avisos (base desatualizada, agenda de arquivo antigo, pedidos incompletos) entram em uma linha só, logo depois da saudação, começando com "Atenção:".

## Casos especiais

- Primeiro uso, sem pedidos lidos (a situação dos pedidos é "nunca_atualizado"): ainda não existe lista. Escreva "Atenção: os pedidos do Bling ainda não foram lidos neste computador.", mostre o bloco da rotina sem a contagem de nomes e ponha como primeira opção da pergunta final "Ler os pedidos do Bling (leva alguns minutos)".
- Segunda-feira: acrescente, antes da pergunta final, a linha "Hoje é segunda. Quer a revisão da semana depois da lista?".
- A pessoa ficou dias sem usar: não comente. Comece pelo essencial. A primeira opção da pergunta final vira "Registrar as respostas que chegaram".
- Dia sem tempo ("só tenho 10 minutos"): pule os blocos e entregue a versão mínima da rotina (`referencias/rotina-diaria.md`, "Se o dia apertar"): registrar respostas pendentes, lista, cinco primeiras mensagens. Cite só os compromissos com hora marcada.
- Segunda vez no mesmo dia: não repita tudo. Mostre só o que mudou e o que falta: "Faltam: reunião das 14:30 e 5 contatos da lista." Se houve registro desde o plano, gere o Meu dia de novo (passo 9).
- O vendedor colou o resumo da tela Meu dia: use a skill `registrar` (ou `fechar-o-dia`, no fim do dia).
- Perfil sem nome do responsável: pergunte uma vez como a pessoa quer ser chamada e siga.
