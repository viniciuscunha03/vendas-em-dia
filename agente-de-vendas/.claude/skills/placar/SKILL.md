---
name: placar
description: Calcula e mostra o placar do mês, com os três números escolhidos na ficha da empresa, a definição de cada um e a comparação com a medição de partida e com o mês anterior. Por padrão usa o último mês fechado. Use quando a pessoa disser "mostra o placar", "placar do mês", "como foram os números", "os três números", "quantos clientes voltaram a comprar", "quantos clientes ativos", "como está em relação ao começo", "placar de outubro", "números para a reunião com a Lumina".
---

# Placar do mês

Objetivo: o dono ou o vendedor vê os três números do mês, como cada um é contado e quanto era na medição de partida.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. A parte "Rotina mensal: o placar" de `referencias/rotina-diaria.md` diz como apresentar.

## Regras que não mudam

- Todo número vem do script do placar. Não some, não calcule percentual, não arredonde e não calcule diferença por conta própria.
- Mostre o que foi medido. Não diga que a rotina causou a mudança. Não faça previsão de vendas e não prometa aumento.
- Cada número aparece com a sua definição, copiada do script, em poucas palavras.
- Número que o script devolve como "não medido" aparece assim, com o motivo. Não estime.
- Nada é gravado na base nesta skill. O arquivo do placar em `saidas/` é saída de script.
- O placar só existe para mês inteiro. Mês em curso não é número final.

## Passo a passo

### 1. Descubra o mês
- Rode `python3 scripts/resumo_periodo.py --agora` e guarde HOJE.
- Sem mês pedido: é o último mês fechado. Não calcule o mês de cabeça: rode o script sem `--mes`, com `--hoje HOJE`, e ele usa o mês passado.
- Com mês pedido ("placar de outubro"): use `--mes AAAA-MM`. Se for o mês em curso, explique em uma frase que o placar fecha no fim do mês e ofereça o último mês fechado ou os números da semana (skill semana).

### 2. Confira os pedidos
Rode `python3 scripts/pedidos_bling.py status --hoje HOJE --json`. Se não estiverem atualizados, faça o procedimento da skill `atualizar-pedidos` antes. O placar de um mês fechado precisa dos pedidos até o último dia desse mês.

### 3. Rode o placar
`python3 scripts/placar.py --base base/base-de-acompanhamento.xlsx --pedidos dados/pedidos/ --hoje HOJE --roteiro <lojistas ou consumidor, da ficha da empresa> --saida saidas/placar-<AAAA-MM>.json`
Acrescente:
- `--mes AAAA-MM`, se o mês foi pedido;
- `--partida dados/medicao-de-partida.json`, se o arquivo existir. É a medição feita pela Lumina no começo do projeto;
- `--anterior saidas/placar-<AAAA-MM do mês anterior>.json`, se o arquivo existir.
Você também pode pedir ao subagente `analista-de-carteira`: "Placar do mês AAAA-MM".

### 4. Escolha os três números da ficha
A seção 8 da ficha da empresa (`referencias/perfil-da-empresa.md`) diz quais são os três números. Ligue cada um ao indicador do script, pelo nome:
- clientes ativos: "clientes_ativos";
- clientes que compraram no mês: "clientes_que_compraram_no_mes";
- frequência de compra: "frequencia_media_pedidos_12m" (ou "intervalo_mediano_entre_pedidos_dias", se a ficha pedir o intervalo);
- clientes reativados: "clientes_reativados_no_mes";
- tempo de resposta: "tempo_de_resposta_minutos";
- conversão: "taxa_de_resposta_contatos_novos" é o mais próximo que o script mede. Diga o nome real do número, não chame de conversão;
- recompra: "recompra";
- contatos feitos: "contatos_feitos_no_mes"; taxa de resposta: "taxa_de_resposta".
Se a seção 8 estiver vazia, não escolha por conta própria: mostre os três números sugeridos para o roteiro da ficha, diga que a escolha ainda não foi feita e que cabe à Lumina com o dono.
Se a ficha pedir um número que o script não mede (por exemplo, propostas enviadas), escreva "não medido: o sistema ainda não calcula esse número" e avise a Lumina.

### 5. Mostre em uma tela
Use o formato abaixo. Para cada número: valor, definição curta, valor da partida com a data, diferença (campo "diferenca" do script) e mês anterior, se houver. Repasse os avisos do script que afetam a confiança (situação de pedido que não contou, páginas faltando, dias sem registro).

### 6. Aponte uma coisa, sem concluir demais
Você pode apontar um fato que chamou atenção, com o número do script ("17 contatos registrados no mês"), e sugerir uma coisa para ajustar. Não explique a causa da variação. Quem decide o que fazer é o dono.

## Formato exato da resposta

```
PLACAR DE <MÊS> DE <ANO> (<DD/MM> a <DD/MM>)

1. <nome do número 1>: <valor>
   Como se conta: <definição em uma linha>
   Partida (<DD/MM/AAAA>): <valor>. Diferença: <valor do script>. Mês anterior: <valor ou "sem registro">.
2. <nome do número 2>: <valor>
   ...
3. <nome do número 3>: <valor>
   ...

<Atenção: aviso, se houver, em uma linha>
O placar mostra o que foi medido. Ele não prova que a rotina causou a mudança.

Próximo passo:
1. Ver os clientes reativados, um por um
2. Ver os outros números que o sistema mede
3. Voltar para a lista de hoje
```

## Casos especiais

- Sem medição de partida: mostre os números sem a comparação e diga em uma linha que a medição de partida ainda não foi guardada. Não use outro mês como se fosse a partida.
- "Como está o número de partida?": mostre só os valores de `dados/medicao-de-partida.json`, com a data, e o que a seção 9 da ficha diz sobre como foi medida.
- "Quanto eu vou vender a mais?" ou "garante que eles voltam?": "Não tenho como prometer aumento de vendas. O que eu mostro são os três números do placar, medidos antes e depois."
- Clientes reativados, um por um: estão em "detalhes", "clientes_reativados", no arquivo do placar. Mostre nome, data do contato e data do pedido. Não diga que o contato causou o pedido: diga que o pedido veio depois do contato, dentro do prazo da regra.
- Tempo de resposta "não medido": explique que ele depende de duas colunas com horário na planilha e que a Lumina pode ligar isso.
- Número pior que a partida: mostre do mesmo jeito, sem suavizar e sem alarme.
- Poucos registros no mês: avise que números que dependem dos registros (reativados, taxa de resposta) podem estar baixos por falta de registro, não por falta de resultado.
