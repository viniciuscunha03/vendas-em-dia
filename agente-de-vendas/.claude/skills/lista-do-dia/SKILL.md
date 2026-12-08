---
name: lista-do-dia
description: Monta a lista de quem contatar hoje, numerada, com o porquê de cada contato, em uma tela. Antes, confere se os pedidos do Bling estão atualizados e, se não estiverem, faz a atualização. Use quando a pessoa disser "quem eu contato hoje", "lista do dia", "lista de hoje", "monta a lista", "quem está parado", "quais clientes pararam de comprar", "por que a loja X está na lista", "tem mais alguém para chamar", "mostra os outros da lista", ou quando escolher "Lista de contatos" no bom-dia.
---

# Lista do dia

Objetivo: em uma tela, o vendedor vê quem contatar hoje, em ordem, e por quê.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. Os caminhos padrão estão no CLAUDE.md: base em `base/base-de-acompanhamento.xlsx`, pedidos em `dados/pedidos/`.

## Regras que não mudam

- A lista, a ordem, os dias sem pedido e todas as contagens vêm do script. Não reordene, não some e não conte nada de cabeça.
- Não envie mensagem e não grave nada nesta skill. O arquivo da lista em `saidas/` é saída de script, não é registro.
- Nunca mostre CPF nem CNPJ. O nome do cliente é o que o script devolve. No modo protegido, o script devolve o código (C0042): mostre o código e diga que os nomes estão no painel. Não tente descobrir o nome.
- Não diga que o cliente vai comprar nem que a lista aumenta as vendas.
- A resposta cabe em uma tela.

## Passo a passo

### 1. Descubra que dia é hoje
Rode `python3 scripts/resumo_periodo.py --agora` e guarde a data como HOJE (formato AAAA-MM-DD).

### 2. Confira se os pedidos estão atualizados
Rode `python3 scripts/pedidos_bling.py status --hoje HOJE --json` e leia o campo "situacao".
- "atualizado": siga para o passo 3.
- "desatualizado", "nunca_atualizado" ou "coleta_incompleta": diga em uma linha ("Vou atualizar os pedidos do Bling antes. Leva um instante.") e faça o procedimento da skill `atualizar-pedidos` (arquivo `.claude/skills/atualizar-pedidos/SKILL.md`). Depois volte para o passo 3.
- Se a atualização falhar (Bling fora do ar, conector desligado) e já existirem pedidos guardados: siga com o que há e avise em uma linha, com a data da última atualização que o script informou. Se não existir nenhum pedido guardado, pare e explique o que falta.
- Se a empresa não usa o Bling (ficha da empresa, seção 3), os pedidos vêm de um arquivo CSV. No modo simples o arquivo fica em `dados/pedidos/`: pule este passo e avise a data do arquivo, se souber. No modo protegido a importação é feita pela skill `atualizar-pedidos`.

### 3. Rode a lista
`python3 scripts/lista_diaria.py --pedidos dados/pedidos/ --base base/base-de-acompanhamento.xlsx --hoje HOJE --saida saidas/lista-do-dia-HOJE.json`
- Só se o módulo de propostas estiver ligado na ficha da empresa (seção 11) e houver arquivo de propostas em `dados/propostas/`: acrescente `--propostas dados/propostas/`.
- Se o script der erro, repita a explicação dele em linguagem simples e diga o que fazer ("A planilha está aberta no Excel? Feche e me avise.").

### 4. Leia o resultado
Leia `saidas/lista-do-dia-HOJE.json`. Você vai usar:
- "lista": cada item tem ordem, cliente, motivo, frase (o porquê, já escrito pelo script), contatos_seguidos_sem_resposta e atingiu_limite_sem_resposta;
- "resumo": quantos na lista por motivo, quantos ficaram de fora pelo limite do dia e, em "nao_entraram", quantos ficaram de fora por cada regra, inclusive pelo recorte;
- "avisos": repasse os que afetam a confiança (página de pedidos faltando, linha da planilha com problema).

### 5. Mostre em uma tela
- Até 10 nomes cabem na tela. Se a lista tiver mais, mostre os 8 primeiros e ofereça o resto ("Quer ver os outros 7?").
- O porquê de cada nome é a frase do script, encurtada sem mudar o sentido nem os números. Tire o que não ajuda a decidir.
- Sugira o modelo de mensagem pelo motivo e pelo roteiro da ficha: cliente parado é L1 (lojistas) ou C4 (consumidor); proposta em aberto é L5; retorno combinado não tem modelo fixo, vale o que foi combinado.
- Se "atingiu_limite_sem_resposta" for verdadeiro, acrescente ao porquê: "já são N contatos sem resposta; vale decidir se encerra".
- Linha de resumo no fim: quantos ficaram de fora pelo limite do dia e quantos pelo recorte, com a regra do recorte em poucas palavras.

## Formato exato da resposta

```
LISTA DE HOJE, <DD/MM>: <N> contatos (<quantos por motivo>)

1. <cliente>: <motivo>. <porquê em uma linha>. Modelo: <L1, L5, C4 ou "o combinado">
2. ...
...

Ficaram para os próximos dias: <N> pelo limite de <N> por dia.
Fora pelo recorte: <N> clientes parados com menos de <N> pedidos em 12 meses que não são empresa.
<Atenção: aviso, se houver, em uma linha>

No modo protegido: <cliente> é o código (C0042), e a linha antes do próximo passo é "Os nomes e os telefones estão no painel, com a sua senha."

Próximo passo:
1. Escrever as mensagens dos <3 ou 5> primeiros
2. Ver os outros <N>
3. Registrar respostas que chegaram
```

## Casos especiais

- Lista vazia: diga "Ninguém para contatar hoje pelas regras atuais." e mostre, em uma linha, por que (quantos contatados há pouco tempo, quantos fora pelo recorte). Ofereça registrar respostas pendentes.
- "Por que a loja X está na lista?": responda com a frase do script para esse cliente e a regra da aba Config que se aplicou. Não rode tudo de novo.
- "Por que a loja Y não está?": no modo protegido, ache o código com `python3 scripts/buscar_cliente.py procurar --nome "<trecho>"` e use o código no lugar do nome. Procure o cliente com `python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --cliente "<nome ou código>" --pedidos dados/pedidos/` e explique pela regra (comprou há pouco, foi contatado há pouco, retorno marcado para outra data, não contatar, etapa encerrada, recorte). Se não der para saber, diga "não sei" e onde procurou.
- "Tira a loja Y de hoje": tire da tela e pergunte se houve contato para registrar. Sem registro, ela volta amanhã, e você avisa isso.
- "Quero só empresas" ou "só pessoa física": rode de novo com `--tipo-pessoa J` ou `--tipo-pessoa F`.
- "Hoje só dá para 5": rode de novo com `--max-contatos 5`.
- Pedido para mudar a regra de vez (dias de parado, recorte, tamanho da lista): você não altera a aba Config. Diga que a mudança é feita pela Lumina com o dono e ofereça a troca só nesta rodada, quando existir opção para isso.
- Segunda vez no mesmo dia: se já existe `saidas/lista-do-dia-HOJE.json` e nada foi registrado desde então, mostre a mesma lista. Se houve registro, rode de novo: quem já foi contatado sai sozinho.
