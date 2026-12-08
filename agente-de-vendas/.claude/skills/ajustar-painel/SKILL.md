---
name: ajustar-painel
description: Muda a aparência do painel sem mexer no programa. Liga e desliga blocos, troca a ordem, a cor de destaque, o tamanho da letra, os títulos, o telefone e a cidade nos cartões, quantos nomes ficam abertos, os números do placar e o que sai na folha impressa. Toda mudança tem volta. Use quando a pessoa disser "tira o telefone do painel", "quero o placar em cima", "letra maior", "muda a cor", "esconde a agenda", "muda o título", "quero a mensagem na folha impressa", "volta como era", "volta o painel ao normal", ou quando aceitar um ajuste que você propôs na revisão da semana.
---

# Ajustar o painel: mudar a aparência, com volta

Objetivo: o vendedor pede em frase comum, você traduz em uma mudança de opção, mostra como ficou e pergunta se ficou bom. O programa do painel não é tocado.

Leia `referencias/interacao.md` se ainda não leu nesta conversa.

## Regras que não mudam

- Você só muda a aparência pelo `painel_config.py`. Nunca edite o arquivo de configuração à mão.
- Uma opção por vez. Se o pedido tem duas mudanças, faça uma, confirme e faça a outra.
- Nada muda sem o "sim". Primeiro diga, em uma linha, o que vai mudar.
- Não mostre ao vendedor nome de script, de opção nem comando. Diga "tirei o telefone dos cartões", não o nome da opção.
- Não existe opção para esconder os avisos, a faixa de protótipo, a hora em que o painel foi gerado nem o rodapé. Se pedirem, diga em uma frase que isso fica sempre, porque é o que deixa o painel confiável, e ofereça outra coisa.
- Bloco desligado some da tela, mas os avisos dele continuam aparecendo. Diga isso se o vendedor estranhar.
- Se o que a pessoa quer não está na tabela abaixo (bloco novo, outro jeito de mostrar a lista, um resumo diferente), isso não é ajuste: use a skill `evoluir-painel`.

## O que dá para ajustar

Para ver as opções e os valores de agora: `python3 scripts/painel_config.py ver`

| O vendedor diz | Comando |
|---|---|
| "tira o telefone" / "mostra o telefone" | `python3 scripts/painel_config.py mudar mostrar_telefone nao` (ou sim) |
| "tira a cidade" | `python3 scripts/painel_config.py mudar mostrar_cidade nao` |
| "esconde a agenda" / "volta a agenda" | `python3 scripts/painel_config.py mudar bloco.agenda nao` (ou sim). Blocos: prioridades, agenda, contatos, retornos, para_saber, placar |
| "quero o placar em cima" | `python3 scripts/painel_config.py mudar ordem placar`. Para mais de um, separe por vírgula, de cima para baixo. Quem não for citado vem depois, na ordem de fábrica |
| "muda a cor" | `python3 scripts/painel_config.py mudar cor azul`. Cores: petroleo (de fábrica), azul, verde, roxo, vinho, terra, grafite |
| "letra maior" / "letra normal" | `python3 scripts/painel_config.py mudar letra grande` (ou normal) |
| "quero ver só 5 nomes abertos" | `python3 scripts/painel_config.py mudar cartoes_abertos 5` |
| "chama a lista de Clientes de hoje" | `python3 scripts/painel_config.py mudar titulo.contatos "Clientes de hoje"`. Até 40 letras |
| "não imprime o placar" | `python3 scripts/painel_config.py mudar imprimir.placar nao` |
| "quero as mensagens na folha" | `python3 scripts/painel_config.py mudar imprimir.mensagens sim`. Avise que a folha pode passar de uma página |
| "troca os números do placar" | `python3 scripts/painel_config.py mudar numeros_do_placar <até três nomes, separados por vírgula>`. Os nomes são os do passo 4 da skill `placar` |
| "volta como era" | `python3 scripts/painel_config.py desfazer` |
| "volta o painel ao normal" | `python3 scripts/painel_config.py padrao` |

Sobre a ordem: no computador, a lista de contatos fica sempre na coluna da esquerda, e a agenda, os retornos e o "para saber hoje" na da direita, na ordem pedida. Prioridades e placar ocupam a largura toda.

Sobre os números do placar: a troca vale só para o que o painel mostra. Os três números oficiais da empresa continuam na ficha, e o placar na conversa não muda. Se quem pede não é o dono, sugira combinar com ele antes.

## Passo a passo

1. Entenda o pedido. Se couber em mais de uma opção, pergunte qual, com opções numeradas. Se a cor não foi dita, ofereça três da lista.
2. Diga em uma linha o que vai mudar e espere o "sim". Exemplo: "Vou tirar o telefone dos cartões do painel. O resto fica igual. Posso?"
3. Com o "sim", rode o comando da tabela. Se o script recusar o valor, nada mudou: explique em linguagem simples e ofereça os valores que valem.
4. Monte o painel de novo, pela skill `painel` (arquivo `.claude/skills/painel/SKILL.md`), do passo 1 ao 4, com o que já existe de hoje. No modo protegido, o painel sai cifrado do mesmo jeito: o vendedor recarrega a página e digita a senha de novo. O telefone e a cidade vêm da pasta privado, e a opção de mostrar ou esconder continua valendo.
5. Peça para o vendedor recarregar a página e pergunte se ficou bom.

## Formato exato da resposta, depois de aplicar

```
Pronto, <nome>: <o que mudou, em palavras simples>. O painel foi montado de novo.

Recarregue a página do painel para ver. Ficou bom?
1. Ficou
2. Voltar como era
3. Mudar outra coisa
```

Com "2", rode o desfazer, monte o painel de novo e confirme em uma linha: "Voltei como era."

## Casos especiais

- "Volta como era" duas vezes seguidas: cada desfazer volta uma mudança. Se o script disser que não há o que desfazer, diga isso.
- Pedido de esconder aviso, faixa ou hora: não existe opção. Diga o limite uma vez e ofereça anotar a ideia para a Lumina pela skill `evoluir-painel`.
- O painel mostra o aviso "Configuração do painel": algum valor guardado não vale mais e o painel usou o de fábrica naquele ponto. Rode o comando ver, diga qual ajuste se perdeu e ofereça refazer.
- O script diz que não conseguiu abrir o programa do painel: há uma mudança de código em andamento ou com problema. Vá para a skill `evoluir-painel`, parte "Mudança que ficou pela metade".
- Vários ajustes de uma vez ("deixa do jeito da minha colega"): faça um por vez, na ordem que o vendedor disser, e monte o painel uma vez só, no fim.
