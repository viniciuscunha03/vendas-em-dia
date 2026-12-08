# Meu dia: a tela principal do vendedor

Material da Lumina. Não use na conversa com o vendedor.

## Como está integrado (versão 0.3, 04/12/2026)

| Peça | O que faz |
|---|---|
| `scripts/plano_do_dia.py montar` | Junta lista do dia, resumo do dia (retornos), agenda, combinados das fichas, mensagens, "para saber hoje" e placar, com a jornada da ficha, e grava o plano em `saidas/` (plano-do-dia-AAAA-MM-DD.json). As regras de encaixe e de prioridade das seções 3 e 4 abaixo estão aqui, em Python. Não lê a base nem a pasta privado |
| `scripts/plano_do_dia.py traduzir` | Liga os números do resumo que a tela copia ("Feitos: 1, 3.") aos clientes do plano guardado, confere data e hora do plano e diz o que preparar. Não grava nada |
| `scripts/meu_dia.py` | Troca só o objeto entre as marcas /*PLANO*/ e /*FIM-PLANO*/ do modelo pelo plano. No modo protegido, põe nome, telefone, cidade e o {nome} das mensagens só na memória e grava a tela cifrada com a senha do painel (mesmo mecanismo do `painel_protegido.py`). No modo simples, grava sem senha |
| `scripts/meu_dia_modelo.html` | O protótipo aprovado (v3), com quatro mudanças: política de segurança de conteúdo (nenhuma conexão), marcas em volta do objeto do plano, o estado guardado com a referência do item no lugar do título (o título é o nome do cliente) e a chave de teste do armazenamento com o prefixo |
| `testes/test_meu_dia_regras.py` e `testes/test_meu_dia_mutacao.py` | Regras fixas da tela, nos dois modos e no navegador, e o teste de mutação. Protegidos no `.claude/settings.json` |

A tela não está ligada à configuração de aparência do painel (`painel/config.json`), salvo mostrar telefone e mostrar cidade. A evolução pelo agente (skill evoluir-painel) vale só para o painel do mês.

Detalhes do encaixe no gerador: o plano sai sem nada cruzado, e a tela, ao abrir na hora do plano, reproduz os mesmos horários (há teste no navegador). Bloco que não cabe vai para o fim da jornada, e a tela mostra em "Não coube hoje". "Preparar" só existe para compromisso que começa depois da hora do plano. "Registrar a reunião" só depois de reunião (ligação não tem). Evento da agenda com "com_cliente": false não ganha preparar nem registrar. O "para saber hoje" vai para a ficha do cliente ligado a ele ou, sem cliente, para o primeiro compromisso do dia.

## Especificação aprovada (v3)

Protótipo: `meu-dia.html` (um arquivo, sem recurso externo). Esta é a versão 3, depois da revisão de uso (`revisao-de-uso.md`). **O formato do JSON não mudou**: nenhum campo novo. O que mudou está marcado com "v3" e resumido na seção 8. Este documento diz o que o sistema precisa gerar, como encaixar as tarefas nos horários e o que muda nas regras fixas do painel.

## 1. Como a tela recebe os dados

A tela lê UM objeto, `PLANO`, na primeira linha útil do script. A integração é trocar esse objeto. Sugestão: um script novo (`plano_do_dia.py`) monta o plano a partir do que já existe (lista do dia, resumo do período, agenda, prioridades e "para saber" do bom-dia, mensagens redigidas, placar) e grava `saidas/plano-do-dia-HOJE.json`; o `painel.py` embute esse JSON no HTML.

Cuidados ao embutir: gerar com `json.dumps(..., ensure_ascii=False)` e trocar `<` por `<` e os separadores U+2028 e U+2029 pelos escapes, para o dado nunca fechar a tag de script. A tela monta tudo com `textContent`; não há `innerHTML`.

O agente guarda o mesmo JSON: é por ele que o número de cada ação (`n`) do "resumo do dia" vira cliente e registro.

## 2. Formato do JSON

### Raiz

| Campo | Tipo | Obrigatório | O que é |
|---|---|---|---|
| `versao` | inteiro | sim | Hoje 1. |
| `empresa`, `vendedor` | texto | sim | Entram na chave do estado guardado e no resumo. |
| `data` | texto `AAAA-MM-DD` | sim | Dia do plano. |
| `gerado_em` | texto `HH:MM` | sim | Hora em que o plano foi gerado. Aparece na faixa e identifica o plano. |
| `agora` | objeto | sim | `{"modo": "relogio"}` em produção. `{"modo": "fixo", "hora": "10:40"}` para teste e captura. |
| `jornada` | objeto | sim | `inicio`, `fim` (`HH:MM`) e `almoco` opcional `{inicio, fim}`. Vem da ficha da empresa. |
| `blocos` | lista | sim | Compromissos fixos e sugestões. Pode vir vazia. |
| `avisos` | lista de `{titulo, detalhe}` | não | Avisos dos scripts. Título com até 6 palavras. |
| `numeros_do_mes` | objeto | não | `titulo`, `periodo`, `numeros`: lista de `{nome, valor, unidade, comparacao, definicao}`. Valores já formatados, como vieram do placar. |

### Bloco

| Campo | Tipo | Obrigatório | O que é |
|---|---|---|---|
| `id` | texto | sim | Estável durante o dia (o estado guardado usa). |
| `tipo` | `"fixo"` ou `"sugestao"` | sim | Fixo vem da agenda e nunca se move. |
| `categoria` | texto | sim | `reuniao`, `ligacao`, `retorno_vencido`, `retorno_hoje`, `proposta_aberta`, `cliente_parado`, `preparar_reuniao`, `pos_reuniao`, `fechar_dia`, `contato`. |
| `titulo` | texto | sim | Até 5 palavras. |
| `inicio` | `HH:MM` | sim | Fixo: hora da agenda. Sugestão: horário pedido (a tela nunca coloca antes dele, nem antes de agora). |
| `fim` | `HH:MM` | só fixo | Fim do compromisso. |
| `ate` | `HH:MM` | não | Prazo (por exemplo, preparar a reunião até a hora dela). Reservado: a tela ainda não usa. |
| `itens` | lista | não | Contatos do bloco. Sem `itens`, o bloco é uma ação só e usa os campos abaixo no próprio bloco. |
| `n`, `motivo`, `selo`, `prioridade`, `duracao_min`, `estado`, `detalhe`, `mensagem` | | bloco sem itens | Iguais aos do item. |

### Item (uma ação)

| Campo | Tipo | Obrigatório | O que é |
|---|---|---|---|
| `id` | texto | sim | Estável no dia. Sugestão: `contato_id` com prefixo. Nunca documento. |
| `n` | inteiro | sim | Número da ação no dia, de 1 em diante, único. É o que sai no resumo. |
| `titulo` | texto | sim | Nome do cliente ou da ação. Uma linha. |
| `motivo` | texto | não | UMA linha, até 6 palavras, com o fato ("Sem pedido há 91 dias"). O número vem do script. |
| `selo` | texto | não | Só para urgente: "2 dias de atraso". Vem pronto do script. |
| `prioridade` | `urgente`, `hoje`, `se_der_tempo` | sim | Ver seção 4. |
| `duracao_min` | inteiro | sim | Ver tabela da seção 3. |
| `estado` | `pendente`, `feito`, `sem_resposta`, `amanha` | não | Padrão `pendente`. Use `feito` para o que já está registrado na base quando o plano é gerado de novo no meio do dia. |
| `detalhe` | objeto | não | Fica atrás de um toque: `combinado`, `historico`, `telefone`, `cidade`, `local`, `para_saber`. Segue `mostrar_telefone` e `mostrar_cidade` da configuração. |
| `mensagem` | `{texto}` | não | Mensagem já redigida e mostrada na conversa. A tela só copia. |

### Exemplo mínimo

```json
{
  "versao": 1, "empresa": "Serra Clara", "vendedor": "Bia",
  "data": "2026-12-03", "gerado_em": "08:40",
  "agora": { "modo": "relogio" },
  "jornada": { "inicio": "08:00", "fim": "18:00", "almoco": { "inicio": "12:00", "fim": "13:00" } },
  "blocos": [
    { "id": "b-atrasados", "tipo": "sugestao", "categoria": "retorno_vencido", "titulo": "Retornos atrasados", "inicio": "09:00",
      "itens": [
        { "id": "c-093", "n": 1, "titulo": "Casa Pimenta", "motivo": "Retorno combinado para 01/12", "selo": "2 dias de atraso",
          "prioridade": "urgente", "duracao_min": 5,
          "detalhe": { "combinado": "Chamar no começo de dezembro", "historico": "Último pedido em 16/06, R$ 2.061,85.", "telefone": "(00) 90000-0102", "cidade": "Cidade B" },
          "mensagem": { "texto": "Oi, tudo bem? Aqui é a Bia..." } }
      ] },
    { "id": "b-prep", "tipo": "sugestao", "categoria": "preparar_reuniao", "titulo": "Preparar reunião das 10:00", "inicio": "09:30",
      "n": 2, "duracao_min": 15, "prioridade": "hoje", "motivo": "Marta fecha as compras na segunda", "ate": "10:00" },
    { "id": "f-aurora", "tipo": "fixo", "categoria": "reuniao", "titulo": "Reunião Empório Aurora", "inicio": "10:00", "fim": "10:30",
      "n": 3, "prioridade": "hoje", "motivo": "Marta, por videochamada", "detalhe": { "local": "Videochamada" } }
  ],
  "avisos": [ { "titulo": "Pedidos do Bling são de 02/12", "detalhe": "Peça ao agente para atualizar os pedidos." } ]
}
```

O exemplo completo, com 19 ações, está dentro do `meu-dia.html`.

## 3. Regras de encaixe

Valem para o gerador (plano inicial) e para a tela (reencaixe depois de cada mudança). A tela já implementa.

**Jornada.** Padrão 08:00 às 18:00, almoço 12:00 às 13:00, lidos da ficha da empresa. Horários em passos de 5 minutos.

**O que é fixo.** Evento da agenda (`tipo: fixo`) e o almoço. Nunca mudam na tela. Compromisso fixo só muda na agenda, e aí o agente gera plano novo.

**O que pode mover.** Toda sugestão do sistema, o bloco inteiro ou um item sozinho.

**Duração padrão**

| Categoria | Duração | Onde encaixar no plano inicial |
|---|---|---|
| `retorno_vencido` | 5 min por contato | Primeiro horário livre do dia. |
| `retorno_hoje` | 10 min por contato | Depois dos vencidos, de manhã. |
| `preparar_reuniao` | 15 min (reunião), 10 min (ligação) | Termina até 15 min antes do compromisso; `ate` = hora do compromisso. |
| `pos_reuniao` | 10 min | Começa no fim do compromisso. |
| `proposta_aberta` | 10 min por proposta | Primeiro horário livre depois dos retornos. |
| `cliente_parado` | 6 min por contato, em blocos de até 5 contatos (30 min) | Horários livres restantes. A segunda rodada em diante entra como `se_der_tempo`. |
| `fechar_dia` | 15 min | 30 min antes do fim da jornada. |
| `reuniao`, `ligacao` (fixos) | a da agenda | Hora da agenda. |

**Algoritmo de encaixe**

1. Ocupam horário: almoço e todo fixo ainda pendente.
2. Base = hora do último encaixe, arredondada para cima em 5 min (nunca antes do início da jornada). **v3:** o primeiro encaixe é feito quando a tela abre pela primeira vez no dia e fica guardado; depois disso os horários só andam quando a pessoa pede. Se a hora passa do início da primeira sugestão pendente em 10 min ou mais, a tela mostra uma linha "Atrasou N min" com o botão "Reencaixar", que refaz o encaixe a partir de agora em um toque (com Desfazer). No gerador (plano inicial) a base continua sendo a hora da geração.
3. A duração de um bloco é a soma dos itens ainda pendentes, arredondada para cima em 5 min. O bloco encolhe conforme o vendedor marca.
4. Fila das sugestões pendentes: primeiro a que o vendedor moveu por último; depois por horário pedido (ou a base, se já passou); empate por prioridade (urgente, hoje, se der tempo).
5. Cada uma vai para o primeiro intervalo livre a partir do horário pedido em que cabe inteira, sem cruzar almoço, fixo ou sugestão já colocada. Bloco não é dividido.
6. O que terminaria depois do fim da jornada vai para "Não coube hoje", com contador no topo e botão "Deixar para amanhã".
7. Bloco todo resolvido não ocupa mais tempo. **v3:** o que já foi resolvido e ficou para trás sai da agenda na tela (continua na impressão e no filtro "Feito" do topo); o resolvido que está mais adiante fica no horário, riscado.
8. Intervalo livre de 30 min ou mais aparece como "Livre" e serve de alvo para arrastar.

**Movimentos**

- Arrastar bloco para um horário livre: horário pedido = início do livre. Sobre outra sugestão: toma o horário dela e ela se reencaixa. Sobre fixo ou almoço: vai para logo depois.
- Arrastar item para outro bloco de contatos: entra nele. Para um horário livre: vira bloco próprio.
- **v3**, sem arrastar: tocar na hora do bloco (ou em "Mudar horário do bloco", dentro dele) abre "30 min mais tarde", "30 min mais cedo", "Depois do almoço", "Amanhã" e os horários livres. Para um item, "Depois" abre "Daqui a 30 min", "Hoje à tarde", "Amanhã" e "Outro horário" (junto de outro bloco de contatos ou em um horário livre). Saiu a troca de posição do item dentro do bloco: não mudava horário e qualquer item do bloco pode receber baixa direto.
- **v3**, arrastando: enquanto arrasta, o rótulo junto do dedo diz onde vai cair ("Vai para 13:00", "Logo depois, às 15:00", "Entra em Proposta em aberto"). Nada cai antes de agora.
- Em "Reorganizar": "Empurrar tudo 30 min" (toda sugestão pendente passa a pedir o horário atual, ou agora se já passou, mais 30 min; conta como reencaixe). "Contatos só à tarde": blocos de contato da manhã passam a pedir o fim do almoço. "Só o essencial hoje": todo item `se_der_tempo` pendente vai para amanhã, e o botão diz quantos são antes do toque.
- "Desfazer" guarda os 20 últimos estados.

**Dia sem agenda.** Sem fixos, o encaixe é o mesmo, só com o almoço como barreira. Se o módulo de agenda estiver desligado ou sem acesso, o gerador manda um aviso ("Sem acesso à agenda") e não cria `preparar_reuniao` nem `pos_reuniao`.

**Dia lotado.** O gerador encaixa por prioridade: urgentes, combinados nossos, retornos de hoje, propostas, parados. O que não couber entra mesmo assim, como `se_der_tempo`, para o vendedor decidir; a tela mostra "Não coube hoje". Com fixos tomando o dia quase todo, o gerador reduz o primeiro bloco de parados para o que cabe e avisa quantos ficaram fora.

**Dia vazio (v3).** Sem nada pendente, o cartão "Agora" diz "Tudo visto por hoje" com um botão só, "Fechar o dia". Depois de copiado o resumo, diz "Dia fechado", com a hora da cópia e "Copiar de novo"; qualquer mudança posterior desfaz o "fechado". Plano sem nenhum bloco: "Nada no plano de hoje". Só sobrou o que não cabe: "O que falta não cabe hoje", com "Passar para amanhã".

## 4. Critérios de prioridade

Tudo sai de dados que o sistema já calcula. Nenhuma conta nova na tela.

| Situação (fonte) | Prioridade | Selo |
|---|---|---|
| Retorno vencido (resumo do período: data de próximo contato anterior a hoje) | `urgente` | "N dias de atraso", número do script |
| Combinado nosso vencido ou que vence hoje (pendências da ficha) | `urgente` se vencido, `hoje` se vence hoje | "N dias de atraso" quando vencido |
| Reunião ou ligação do dia (agenda) | `hoje`, bloco fixo | |
| Preparar reunião | `hoje` | |
| Retorno combinado para hoje (resumo do período) | `hoje` | |
| Proposta em aberto fora do prazo (lista do dia) | `hoje` | |
| Cliente parado, dentro do limite de contatos do dia (lista do dia, na ordem do script) | `hoje` para o primeiro bloco, `se_der_tempo` para os demais | |
| Fechar o dia | `hoje` | |

"Hora marcada chegando": a tela trata sozinha, porque o compromisso fixo em andamento ou o próximo da fila vira o cartão "Agora". Sugestão para a próxima versão: marcar como urgente o `preparar_reuniao` que ficou a menos de 15 min do `ate`.

Na tela, prioridade nunca depende só de cor: urgente tem triângulo e selo com texto, "se der tempo" tem borda pontilhada e selo com texto, e os leitores de tela ouvem a palavra.

Contadores do topo: Urgente e Hoje contam itens pendentes de cada prioridade, sem repetir. **v3:** cada contador é um botão de filtro: um toque mostra só aqueles itens em lista corrida (com a hora de cada um), outro toque volta à agenda. O filtro "Feito" lista o que já foi visto e deixa voltar um item para a lista. Feito conta `feito` mais `sem_resposta` (tentativa feita), sobre o total do dia sem os adiados para amanhã. "Faltam" soma a duração dos itens pendentes.

## 5. Ponte com o agente

A tela não grava na base e não envia nada. "Fechar o dia" (v3: era "Resumo") copia, no mesmo formato de antes:

```
Resumo do meu dia, 03/12, plano das 08:40, Bia.
Feitos: 1, 2, 4, 5.
Sem resposta: 10.
Adiados para amanhã: 9, 16, 17, 18.
Ainda pendentes: 3, 6, 7, 8, 11, 12, 13, 14, 15, 19.
```

O agente (skills `registrar` e `fechar-o-dia`) precisa: reconhecer esse texto; conferir data e hora do plano com o `plano-do-dia` guardado (se não bater, dizer e pedir resumo novo); traduzir cada número em cliente; mostrar os registros que vai fazer e pedir o "sim", como hoje. "Adiado para amanhã" vira proposta de data de próximo contato, também com "sim".

**v3: resultados em um toque e o que cada um vira no resumo.** Os estados são os mesmos quatro. Em contato (categorias de contato): "Respondeu" e "Mandei" (depois de copiar a mensagem pronta) gravam `feito`; "Sem resposta" grava `sem_resposta`. Em ação que não é contato (preparar, enviar, reunião, fechar): "Feito" grava `feito`. "Amanhã" grava `amanha`. "Depois" não muda estado, só horário. Ponto em aberto para o dono do produto: "mandei a mensagem e ainda não responderam" hoje sai como `feito`; se o agente precisar distinguir, é um quinto estado e uma linha a mais no resumo (muda o contrato com as skills `registrar` e `fechar-o-dia`).

Na folha "Fechar o dia", com pendências, há "Passar o que falta para amanhã": marca tudo como `amanha` e copia o resumo de novo.

## 6. O que muda nas regras fixas do painel

| Regra de hoje | Como fica |
|---|---|
| Só leitura; o JavaScript não grava nada. | O JavaScript pode guardar o **estado do dia** no `localStorage` do navegador, e nada além disso. Duas chaves, `vendas-em-dia:meu-dia:<empresa>:<vendedor>:<data>` e a mesma com `:desfazer`. Conteúdo: ordem e horário dos blocos, estado de cada item (pelo `id`) e histórico do desfazer. **v3:** o estado ganhou `ref` (minutos da hora do último encaixe) e `fechado` (`HH:MM` da cópia do resumo, ou nulo), e passa a ser gravado já na primeira abertura do dia. Há uma terceira chave, `vendas-em-dia:meu-dia:preferencias`, com `{v, dicas, atalhos}`: quantas das três dicas a pessoa já dispensou e se os atalhos de teclado estão ligados. Não é dado do dia nem de cliente; "Recomeçar o dia" não a apaga. Nenhum nome, telefone ou texto de cliente além do título de item que virou bloco próprio. |
| O único botão é "Copiar". | Passam a existir botões que mudam só a tela (resultado, depois, mudar horário, reorganizar, reencaixar, filtrar, desfazer, recomeçar). Copiar continua sendo a única saída de dado, para a área de transferência. **v3:** copia três coisas: a mensagem pronta, o resumo do dia e o número de telefone (só o número, como texto; sem link de ligar nem de abrir conversa). |
| Não grava na base, não envia mensagem, sem formulário, sem campo, sem link de envio. | **Não muda.** Sem `form`, `input`, `textarea`, `select`, link de WhatsApp, e-mail ou telefone. |
| Sem rede, sem recurso externo, funciona por `file://`. | **Não muda.** A única ocorrência de endereço no arquivo é o nome técnico do SVG usado para desenhar os ícones (não é acessado). Sem `sessionStorage`, cookies, IndexedDB ou qualquer outro armazenamento. |
| Todo texto de dado passa por escape; nenhum CPF ou CNPJ. | **Não muda.** A limpeza de documento continua no gerador, antes de montar o JSON. |
| O painel não se atualiza sozinho. | Os dados continuam os da hora da geração (faixa "Plano 08:40"). O relógio e o reencaixe a partir de "agora" passam a andar sozinhos. |
| Nenhum número é calculado no painel. | Números de negócio continuam vindo prontos. A tela só soma minutos e conta itens marcados do próprio plano. |
| Placar em bloco próprio. | Sai da tela do dia e vira "Números do mês", recolhido no fim. Definições atrás de "Como se conta". |
| Avisos no fim da página, com texto inteiro. | Uma linha com contador; o texto abre em um toque. Sempre visível quando há aviso. **v3:** no celular a linha vem logo depois do cartão "Agora" (a ação primeiro), ainda na primeira tela. |
| Histórico de pedidos, telefone e cidade em cada cartão. | **v3:** na ficha do item. No celular é uma folha que sobe de baixo ao tocar no nome (no cartão "Agora" ou na linha da agenda). No computador é a coluna ao lado, sem repetir o que a agenda já mostra. |

Regras novas

- Armazenamento indisponível (modo privado, política do navegador): a tela funciona em memória e acrescenta o aviso "Este navegador não guarda o dia".
- Estado guardado inválido é descartado. Estado de plano com outra hora de geração: mantém só as marcações dos itens cujo `id` ainda existe; horários voltam ao plano novo.
- "Recomeçar o dia" apaga as duas chaves, com confirmação.
- A cada desenho a tela confere se alguma sugestão cruza fixo, almoço ou outra sugestão e escreve erro no console se cruzar.

Testes fixos a ajustar (`test_painel_regras.py`): `test_javascript_sem_rede_e_sem_gravacao` passa a permitir `localStorage` apenas com o prefixo `vendas-em-dia:meu-dia:` (v3: três chaves, a do dia, a do desfazer e a de preferências) e segue proibindo rede e os outros armazenamentos; `test_sem_formulario_nem_campo` e `test_sem_link_de_envio` ficam como estão; entra teste novo de "nenhum encaixe sobre fixo" e de "dado não entra em script" para o JSON embutido. A configuração de aparência (`painel/config.json`: cor, letra, blocos) ainda não foi ligada a esta tela.

## 7. Acessibilidade e impressão

Alvos de toque de 44 px ou mais; foco visível; ordem de leitura igual à visual (topo, agora, avisos, agenda); nome para leitor de tela em toda alça, caixa de marcar e ícone; avisos de mudança em região `status`, que também diz qual é a próxima ação; diálogo nativo com Esc e retorno de foco; respeito a "reduzir movimento"; tema claro e escuro automáticos; contraste de texto de 4,5:1 ou mais.

Nada depende só de gesto: arrastar tem "toque na hora" e "Mudar horário do bloco"; deslizar no item (direita dá baixa, esquerda manda para amanhã, só no toque) tem a caixa de marcar e a ficha. Nada depende só de cor: urgente tem triângulo e selo, atraso tem texto ("Atrasou N min" e "atrasado" no nome da hora), filtro ligado tem título ("Só urgentes: 2") e `aria-pressed`.

Teclado: Enter na hora abre "Mudar"; Ctrl+Z desfaz sempre. No computador, letras soltas agem sobre o cartão "Agora" (R resultado, S sem resposta, D depois, M mensagem, U só urgentes, Z desfazer, ? lista). Aparecem discretas nos botões, não agem com folha aberta e podem ser desligadas em "Atalhos do teclado" (exigência para atalho de uma tecla só).

Impressão: uma folha A4 com a agenda inteira do dia (mesmo com filtro ligado na tela), itens de cada bloco e caixinhas para marcar à mão.

## 8. O que mudou na v3, em uma página

| Antes (v2) | Agora (v3) | Por quê |
|---|---|---|
| Avisos acima do cartão "Agora". | Cartão primeiro, avisos logo depois. | A ação sobe 59 px e os avisos seguem na primeira tela. |
| "Feito", "Adiar", "Mensagem". | "Respondeu", "Sem resposta", "Depois" (contato) ou "Feito", "Depois" (o resto), mais "Mensagem pronta". | "Sem resposta" estava escondido dentro de "Adiar". |
| Copiar a mensagem e depois fechar a folha e tocar em "Feito". | Depois de copiar, a folha oferece "Mandei". | Um toque a menos e nenhum passo para lembrar. |
| Três pontos em cada linha. | Tocar no nome abre a ficha; a caixa dá baixa. | Alvo maior, sem ícone a decifrar. Telefone com "Copiar número". |
| Horários andavam sozinhos com o relógio. | Só andam a pedido; "Atrasou N min" e "Reencaixar". | O atraso era invisível. |
| Contadores só informavam. | São filtros de um toque. | Responder "quais são os urgentes" sem abrir bloco. |
| Quatro botões no pé de cada bloco aberto. | Toque na hora, ou um botão "Mudar horário do bloco". | O atalho existia, mas ninguém descobria. |
| "Replanejar", "Resumo". | "Reorganizar", "Fechar o dia". | Palavras de quem vende. |
| Nada na primeira vez. | Três dicas, uma por vez, que não voltam. | |
| No computador, a coluna ao lado repetia a lista do bloco. | Blocos abrem na própria agenda; ao lado fica a ficha. | |

O gerador (`plano_do_dia.py`) não precisa mudar nada para a v3.
