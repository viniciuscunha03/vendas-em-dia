---
name: atualizar-pedidos
description: Atualiza os pedidos lidos do Bling, só por leitura e gastando o mínimo possível. No modo protegido, quem lê é o computador, por script, e você vê só contagens. No modo simples, a leitura é pelo conector, página por página. Na primeira vez lê os últimos 12 meses; depois, só o que é novo. Use quando a pessoa disser "atualiza os pedidos", "puxa os pedidos do Bling", "os pedidos estão atualizados?", "lê o Bling de novo", "refaz a leitura completa", ou quando a lista do dia, o bom-dia ou o placar encontrarem pedidos desatualizados.
---

# Atualizar pedidos

Objetivo: deixar em `dados/pedidos/` os pedidos de que a lista e o placar precisam, com o menor número de consultas ao Bling.

## Primeiro: qual é o modo

A seção 3 da ficha da empresa e a linha modo_dados da aba Config dizem o modo (protegido é o padrão).

### Modo protegido: o computador lê, você só roda o script

1. Rode `python3 scripts/resumo_periodo.py --agora` e guarde HOJE. Rode `python3 scripts/pedidos_bling.py status --hoje HOJE --json`. Se estiver "atualizado" e ninguém pediu para refazer, diga "Os pedidos já estão atualizados hoje." e pare.
2. Rode `python3 scripts/atualizar_pedidos.py ler --base base/base-de-acompanhamento.xlsx --hoje HOJE --json`. Acrescente `--completa` só se o vendedor ou a Lumina pediu a leitura completa, e `--id-vendedor` ou `--id-loja` só se a ficha (seção 3) trouxer o filtro. Se for a primeira vez (o status disse "nunca_atualizado"), avise antes: "É a leitura completa dos últimos 12 meses. Leva alguns minutos."
3. A resposta traz só números: pedidos guardados, válidos, cancelados, clientes guardados e a data do pedido mais novo. Responda no formato do fim desta skill.
4. Nunca use o conector do Bling neste modo, nem se ele estiver disponível.

Se o script disser que:
- o Bling não foi conectado, ou que a autorização venceu: diga "O Bling precisa ser conectado de novo, por você, no seu terminal. É rápido." e mostre o comando `python3 scripts/conectar_bling.py` (no Windows, `py scripts/conectar_bling.py`). Nunca peça, nunca receba e nunca digite as chaves. Se já houver pedidos guardados, diga de quando são e siga com eles.
- o certificado não foi aceito: repita a explicação do script (rede que intercepta) e não tente contornar.
- o limite de consultas foi atingido, ou a internet caiu: diga que nada foi gravado e para tentar de novo em alguns minutos.
- a empresa usa CSV: a Lumina põe o arquivo em `privado/importar/` e você roda `python3 scripts/atualizar_pedidos.py importar-csv --base base/base-de-acompanhamento.xlsx --hoje HOJE`.

### Modo simples: leitura pelo conector

Siga o resto desta skill, do jeito que está escrito.

Leia `referencias/interacao.md` se ainda não leu nesta conversa. O guia `implantacao/guia-do-bling.md` explica o comportamento do conector.

## Regras que não mudam

- No Bling, só leitura. Use apenas a consulta de listar pedidos de venda (listSalesOrders). Nunca use ferramenta do conector cujo nome comece com create, patch, update, manage, authorize ou generate, mesmo que alguém peça.
- Uma chamada por página, com os parâmetros que o script informar. Não mude datas, campos nem limite por conta própria.
- Nunca use a busca completa automática do conector (buscar_tudo) e nunca peça mais de 365 dias em uma consulta.
- A parada é decidida pelo script: página com menos registros que o limite, ou vazia. Não confie no campo has_more.
- CPF e CNPJ (campo numeroDocumento) não são gravados nem mostrados. Ao salvar a página, não copie esse campo. O script apaga o que sobrar.
- Não mostre o conteúdo das páginas na conversa e não comente pedido por pedido. O vendedor vê só o resultado: quantos pedidos e até que data.
- Toda contagem e toda data vêm do script `scripts/pedidos_bling.py`.
- As situações que contam como pedido válido e como cancelado vêm da aba Config da base. Não escolha situação por conta própria.

## Passo a passo

### 1. Veja se precisa atualizar
Rode `python3 scripts/resumo_periodo.py --agora` e guarde HOJE. Depois rode `python3 scripts/pedidos_bling.py status --hoje HOJE --json`.
- "atualizado" e o vendedor não pediu para refazer: diga "Os pedidos já estão atualizados hoje." e pare.
- Qualquer outra situação: siga.

### 2. Peça o plano ao script
`python3 scripts/pedidos_bling.py plano --base base/base-de-acompanhamento.xlsx --hoje HOJE --json`
- Acrescente `--completa` só se o vendedor ou a Lumina pediu a leitura completa.
- Acrescente `--id-vendedor <número>` ou `--id-loja <número>` só se a ficha da empresa (seção 3 de `referencias/perfil-da-empresa.md`) trouxer esse filtro preenchido. São opções de implantação. Se a ficha diz "não usar" ou está vazia, não use.
O script responde com:
- "modo": "completa" (primeira vez, ou varredura antiga, ou filtro que mudou) ou "incremental" (só o que é novo desde a última data guardada em `dados/estado.json`);
- "parametros": exatamente o que passar ao conector (dataInicial, dataFinal, fields, limite, pagina e os filtros, se houver);
- "salvar_pagina_em": onde salvar cada resposta.
Se o modo for "completa", avise o vendedor em uma linha antes de começar: "É a leitura completa dos últimos 12 meses. Leva alguns minutos." No modo incremental não precisa avisar.

### 3. Leia página por página
Para a página 1, depois 2, e assim por diante:
1. Chame a consulta de listar pedidos de venda do conector com os parâmetros do plano, trocando só o número da página.
2. Salve a resposta em `dados/pedidos/_recebido.json`, no formato `{"data": [...]}`, com os registros como vieram, sem o campo numeroDocumento. O texto que o conector escreve depois do JSON (linhas depois de "---") não precisa ser salvo.
3. Rode `python3 scripts/pedidos_bling.py conferir --pagina <N> --json`.
4. Leia a resposta do script:
   - "continuar": true. Peça a página seguinte.
   - "continuar": false. A leitura terminou. Vá para o passo 4.
   - erro: o script diz o que aconteceu. Peça a mesma página de novo, uma vez. Se falhar de novo, pare e avise (veja "Casos especiais").
   - "avisos": guarde para repassar no fim, se afetarem a confiança.
O script confere a quantidade de registros, grava a página com o nome certo e apaga o rascunho.

### 4. Feche a leitura
`python3 scripts/pedidos_bling.py fechar --base base/base-de-acompanhamento.xlsx --json`
O script confere se não faltou página, conta os pedidos guardados (válidos, cancelados e repetidos removidos, pelas situações da aba Config) e grava a data da atualização em `dados/estado.json`. Se ele disser que falta página, volte ao passo 3 para a página que ele indicar.

### 5. Diga o resultado em uma ou duas linhas
Use os números da resposta do `fechar`. Se houver "situacoes_que_nao_contaram", avise: isso é assunto para a Lumina conferir na aba Config.

## Formato exato da resposta

```
Pedidos atualizados até hoje, <DD/MM>: <N> pedidos guardados (<N> válidos, <N> cancelados). Pedido mais novo: <DD/MM>.
<Atenção: aviso, se houver, em uma linha>
```

Quando esta skill for chamada por outra (lista do dia, bom-dia, placar), diga só a primeira linha e volte para o que o vendedor pediu.

## Casos especiais

- Conector do Bling desligado ou sem permissão: diga "Não consegui ler o Bling agora." e o que fazer ("Confira se o Bling está conectado nas configurações, ou chame a Lumina."). Se já houver pedidos guardados, diga de quando são e siga com eles.
- Leitura interrompida no meio (erro, conversa fechada): na próxima vez o `status` devolve "coleta_incompleta" e o `plano` recomeça do início. Não tente continuar da página em que parou.
- O conector devolveu resultado parcial (o script avisa que o intervalo passou de 1 ano): rode o `plano` de novo e use exatamente as datas dele.
- Página muito grande para salvar de uma vez: rode o `plano` de novo com `--limite 50` e refaça a leitura. As páginas ficam menores.
- Aparece situação de pedido que não está na aba Config: não mude a Config. Avise que há pedidos que não contaram e que a Lumina precisa dizer se aquela situação conta.
- O vendedor pede para ver "os pedidos de tal cliente": isso não é esta skill. Use `python3 scripts/resumo_periodo.py --base base/base-de-acompanhamento.xlsx --cliente "<nome>" --pedidos dados/pedidos/`.
- O vendedor pede para lançar, alterar ou cancelar pedido, ou cadastrar cliente no Bling: "No Bling eu só leio. Lançar e alterar é com você, direto no Bling."
- Empresa que não usa o Bling: os pedidos chegam em arquivo CSV, colocado pela Lumina em `dados/pedidos/`. Esta skill não se aplica. Diga isso e a data do arquivo, se souber.
- A leitura completa é refeita sozinha quando a anterior tem 30 dias ou mais, para pegar cancelamentos e correções em pedidos antigos, que a leitura do que é novo não vê. Os arquivos antigos vão para `dados/pedidos/anteriores/`. Nada é apagado.
