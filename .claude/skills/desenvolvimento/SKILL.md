---
name: desenvolvimento
description: Padrão de programação da fábrica de sistemas da Lumina. Use sempre que for escrever ou mudar código, testes ou a estrutura de um projeto.
---
# Desenvolvimento

O objetivo é código que outra pessoa (ou outra sessão) entende e muda sem medo. Simples vence esperto.

## Antes de escrever

- Leia o código que vai mexer e o teste dele. Reaproveite o que existe; não crie um segundo jeito de fazer a mesma coisa.
- Uma regra de negócio mora num lugar só. Se servidor e demonstração precisam dela, as duas usam o mesmo ajudante ou têm um teste que prova que dão o mesmo resultado.
- Você é dono do código: se achar um problema perto do que está mexendo e ele for pequeno, corrija; se for grande, anote na lista.

## Testes

- Toda mudança de comportamento tem um teste que **falha sem a mudança**. Confira isso de verdade: desfaça a mudança, rode, veja falhar, refaça.
- Rode todos os testes da pasta antes de entregar. Teste falhando não vai para o revisor.
- Teste de tela: confira no navegador em 1280 px e em 390 px.
- Nunca afrouxe um teste para ele passar. Testes de regras fixas (lista no CLAUDE.md) não mudam.
- Teste que falha às vezes é defeito: ache a causa, não aumente o tempo de espera.

## Escrever

- Nomes que dizem o que a coisa é, em português, como o resto do projeto.
- Funções curtas, com uma responsabilidade. Comentário só para o porquê, nunca para o quê.
- Sem código morto, sem `print` de depuração, sem trecho comentado esquecido.
- Datas e horas: sempre fuso de Brasília explícito. Dinheiro: centavos inteiros ou `Decimal`, nunca ponto flutuante. Contas sempre em Python.
- Erro não some em silêncio: trate, ou deixe aparecer com mensagem clara.

## Entregar

- Pedaços pequenos: uma mudança que dá para revisar em 10 minutos.
- Commit em português dizendo o que mudou para quem usa, não como foi feito.
- Não invente fato sobre API externa: confira na documentação oficial e cite o link; o que não confirmar, marque "a confirmar".

## Pensando no produto real

O protótipo roda com Python puro, HTML, CSS e JavaScript simples e dados em arquivos. Quando um sistema da fábrica for para cliente de verdade, o padrão é **Django com PostgreSQL** (login, permissões e proteções prontas). Por isso, desde já: regra de negócio separada da leitura de arquivos e da tela, para que trocar arquivos por banco seja trocar só a camada de dados.
