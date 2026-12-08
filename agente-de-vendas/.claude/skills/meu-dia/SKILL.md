---
name: meu-dia
description: Monta a tela Meu dia, a tela principal do vendedor, com a agenda, os contatos e as ações do dia em horários, a ação do momento e as mensagens prontas para copiar, e diz em uma linha como abrir. Também responde o que fazer agora pelo plano do dia. Use quando a pessoa disser "abre meu dia", "meu dia", "minha agenda", "o que eu faço agora", "qual o próximo", "atualiza meu dia", "quero ver o dia na tela", "refaz o plano", ou quando aceitar o Meu dia oferecido no bom-dia.
---

# Meu dia: o dia do vendedor em uma tela

Objetivo: o vendedor abre um arquivo e vê o dia em horários, com a ação do momento em cima. Ele marca o que fez na própria tela e, no fim, cola o resumo na conversa para você preparar os registros.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. Os caminhos padrão estão no CLAUDE.md.

## Regras que não mudam

- A tela não grava na base e não envia nada. Ela guarda as marcações do dia só no navegador do vendedor, e o único jeito de o dado sair é o botão Copiar. Registro continua sendo pela conversa, com o "sim".
- Horários, prioridades e contagens vêm dos scripts. Não encaixe, não some e não reordene nada de cabeça.
- No plano só entra o que já foi mostrado ao vendedor ou calculado pelos scripts. Não redija mensagem nova só para encher a tela.
- No modo protegido, o plano tem só códigos (C0042) e o {nome} nas mensagens. O nome e o telefone entram na tela no computador, com a senha do painel. Nunca troque pelo modo simples no modo protegido, e nunca peça nem digite a senha.
- Não mostre ao vendedor nome de script, comando nem o conteúdo do plano.
- Guarde o caminho do plano do dia: é por ele que os números do resumo da tela viram clientes, nas skills fechar-o-dia e registrar.

## Passo a passo

### 1. Descubra o dia e a hora
Rode `python3 scripts/resumo_periodo.py --agora`. Guarde a data como HOJE (AAAA-MM-DD) e a hora como HORA.

### 2. Junte o que já existe
Use os mesmos arquivos de apoio da skill `painel` (passo 2 dela): lista do dia, resumo do dia, agenda, mensagens redigidas e "para saber hoje", em `saidas/`, com o nome do dia. O que faltar fica de fora, e a tela avisa.
- Combinados das fichas, se o módulo de conhecimento estiver ligado: rode `python3 scripts/conhecimento.py pendencias --data HOJE --json` e grave a saída, sem mexer, em saidas/pendencias-HOJE.json.
- Agenda desligada na ficha (seção 11) ou sem acesso: use a opção `--sem-agenda` no passo 3.

### 3. Monte o plano
Pegue na ficha da empresa (seção 2) o horário de trabalho e o almoço, e o nome do vendedor. Se o horário estiver com "PREENCHER", tire `--jornada` e `--almoco`: o plano usa 08:00 às 18:00 com almoço das 12:00 às 13:00 e avisa.

`python3 scripts/plano_do_dia.py montar --empresa "<nome da empresa>" --vendedor "<nome>" --hoje HOJE --hora HORA --jornada <HH:MM-HH:MM> --almoco <HH:MM-HH:MM> --lista saidas/lista-do-dia-HOJE.json --resumo saidas/resumo-HOJE.json --agenda saidas/agenda-HOJE.json --pendencias saidas/pendencias-HOJE.json --mensagens saidas/mensagens-HOJE.json --para-saber saidas/para-saber-HOJE.json --placar saidas/placar-<AAAA-MM>.json --numeros <três nomes separados por vírgula>`

Tire a opção de cada arquivo que não existe. Se os pedidos estiverem desatualizados, acrescente `--aviso "Pedidos do Bling são de DD/MM|Peça ao agente para atualizar os pedidos."`. O plano vai para `saidas/plano-do-dia-HOJE.json`.

Leia o que o script respondeu: ações por prioridade, a ação de agora e a seguinte, o que não coube e os avisos.

### 4. Gere a tela
`python3 scripts/meu_dia.py --plano saidas/plano-do-dia-HOJE.json`

O modo (protegido ou simples) vem da base. No modo protegido a tela sai cifrada, com a mesma senha do painel. Se o script disser que a senha não foi definida, diga à pessoa para rodar, no terminal dela, `python3 scripts/painel_senha.py` (no Windows, `py scripts/painel_senha.py`). Se faltar a biblioteca de criptografia, repita a explicação do script.

### 5. Diga como abrir e o que fazer agora
Use o formato abaixo. A ação de agora é a que o script do passo 3 respondeu em "Agora". No modo protegido, fale do cliente pelo número da ação e pelo código: "ação 3, cliente C0042 (o nome está na tela)".

## Formato exato da resposta

```
Seu dia está pronto, <nome>: abra a pasta saidas e dê dois cliques em meu-dia.html<, com a sua senha do painel>.

Agora: <ação de agora, em uma linha, com a hora>.
Depois: <a seguinte>.
<Atenção: aviso, se houver, em uma linha>

Na tela, marque o que fez. No fim do dia, toque em "Fechar o dia" e cole o resumo aqui: eu preparo os registros.
```

## Casos especiais

- "O que eu faço agora?" com o Meu dia já montado hoje e nada registrado depois: rode só o passo 3 de novo com a hora de agora, para saber a ação do momento, e responda as duas linhas "Agora" e "Depois". Avise que a tela aberta continua valendo e que as marcações dela estão no navegador.
- Registro feito depois do plano, agenda mudada ou mensagens novas ("atualiza meu dia"): faça do passo 1 ao 4. O plano novo traz como feito o que já está registrado na base. Na tela, as marcações dos itens que continuam no plano ficam; os horários voltam aos do plano novo.
- Compromisso que mudou de hora: a tela não move compromisso fixo. Mude na agenda e refaça o plano.
- O vendedor quer o placar e os números na tela: a tela traz os números do mês recolhidos no fim. O painel do mês, com o placar completo, é a skill `painel`.
- O vendedor quer mudar a tela Meu dia (outra cor, outro bloco): ela ainda não tem ajustes. Ofereça anotar a ideia para a Lumina, pela skill `evoluir-painel`.
- O vendedor colou o resumo da tela ("Feitos: 1, 3. Sem resposta: 4."): use a skill `registrar`, ou a `fechar-o-dia` se for o fim do dia.
- A tela diz "Este navegador não guarda o dia": as marcações se perdem ao fechar. Peça para copiar o resumo antes de fechar.
