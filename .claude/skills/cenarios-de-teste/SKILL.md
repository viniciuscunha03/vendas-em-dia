---
name: cenarios-de-teste
description: Como a fábrica de sistemas da Lumina cria dados e situações fictícias para testar um sistema (base de clientes, conversas, reuniões, mensagens) e o gabarito do que o sistema deveria fazer. Use quando precisar de dado de teste novo ou de um cenário para testar uma funcionalidade.
---
# Cenários de teste

Testar com dado vazio esconde problema. A fábrica testa com dados fictícios ricos, coerentes entre si e com armadilhas de propósito.

## Regras

- Só dados inventados: telefone `(00) 90000-xxxx`, e-mail `.example`, nada de CPF, CNPJ ou pessoa real.
- Coerência: datas, valores e pessoas batem entre todos os arquivos (base, histórico, pedidos, conversas). Confira com um script em Python antes de entregar.
- Variedade de propósito: cliente fiel, sumido, novo, com reclamação, com proposta parada, que pediu para não ser chamado.

## Bases

Uma linha por registro, ligadas por um identificador (no Vendas em Dia: `agente-de-vendas/painel-do-vendedor/dados/crm/`, explicado no LEIA-ME de lá). Cada base nova tem um LEIA-ME dizendo os campos e o que cada um quer dizer.

## Conversas e reuniões

- Escreva como as pessoas falam: frases pela metade, assunto que vai e volta, gente interrompendo, combinado vago ("vamos ver isso semana que vem"). Pelo menos uma conversa de cada lote é bagunçada de propósito.
- Misture negócio e vida: aniversário, filhos, viagem, data da loja.
- Reunião gravada começa com o consentimento de gravação.
- Armadilhas marcadas no fim: um dado sensível (deve ser descartado), um combinado dito de passagem, um pedido fora do padrão.

## Gabarito

Todo cenário tem um gabarito (no Vendas em Dia, `cenarios/gabaritos/`) com: o que deve ir para a ficha; o que é pessoal e entra como "a confirmar"; tarefas e retornos com data; o que **não** pode aparecer; e o que fazer quando o combinado é vago (perguntar, nunca inventar data). O usuário de teste compara o resultado do sistema com o gabarito: acertou, errou, faltou, inventou.

## Voz do cliente

Para reagir ao atendimento, escreva em primeira pessoa como o cliente se sentiu. Os perfis do projeto ficam em `produto/` (no Vendas em Dia: a Marta, lojista, e o Rafael, consumidor, em `produto/clientes-ficticios.md`). O cliente coopera quando é bem tratado, esfria com demora ou mensagem genérica, e volta quando o erro é reconhecido.
