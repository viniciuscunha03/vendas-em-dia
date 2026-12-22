# Sala de comando

Painel do Vini para acompanhar os agentes. É uma página publicada no claude.ai que lê este repositório ao vivo pela conexão do GitHub do Vini.

- Link do Vini: https://claude.ai/artifact/DJgvfeoHWcU48xwAWnjZyb
- Código: `sala-de-comando/index.html` (um arquivo só). A `maquete.html` é a primeira versão, com dados fictícios, e fica só como histórico.
- Quem muda: a **sessão de construção** (skill `design-usabilidade`). Quem testa e sugere: **revisor**.
- Caixa **Gerente** (botão no canto, desde 11/12): responde na hora lendo `.claude/skills/gerente/SKILL.md`, `GERENTE.md`, `ESTADO.md`, a lista e o diário de hoje; propõe ações (chamar sessão sob demanda `trig_01PvrZfSt5dgyRoZF4Cahpuh`, pausar ou religar as sessões, aprovar, devolver, ordem, recado) que só acontecem com o clique do Vini em Confirmar, e cada uma grava um recado de registro para a sessão. Desde 11/12, 16h42. Teste: `python3 sala-de-comando/testes/teste_gerente.py`.

## Dois sistemas (desde 18/12, pedido do Vini às 13h33)

- O seletor no topo troca entre Vendas em Dia e Financeiro em Dia. A escolha fica no navegador (`sala-projeto`), e a página relê tudo do repositório do sistema escolhido (`PROJETOS` no código).
- Recados novos levam o campo `projeto` ("vendas" ou "financeiro"); recado sem o campo é do Vendas em Dia. Cada sistema só vê os seus.
- Sessões agendadas: cada sistema mostra só as que começam com o nome dele.
- Teste: `python3 sala-de-comando/testes/teste_projetos.py` (lê o repositório do Financeiro em `../financeiro-em-dia` se existir).

## Como mudar

1. Mude `sala-de-comando/index.html` no ramo `homologacao`.
2. Rode `python3 sala-de-comando/testes/teste_sala.py`, `python3 sala-de-comando/testes/teste_projetos.py`, `python3 sala-de-comando/testes/teste_gerente.py` e `python3 sala-de-comando/testes/medir_velocidade.py` (mede o tempo de abrir com os arquivos reais e falha se, sem commit novo, a Sala baixar arquivos a cada minuto). Ele abre a página com GitHub e tarefas agendadas falsos, no tamanho de computador e de celular, e falha se houver erro de script. Olhe as capturas em `/tmp/sala-*.png`.
3. Publique o arquivo como `index.html` no artefato de slug `63a5e9af-dc89-4576-9a8a-0f58c4b3eb12`, com a ferramenta de publicar artefato a partir de arquivo e a versão atual dele como base. Se a sessão não tiver essa ferramenta, registre no diário que a Sala publicada ficou desatualizada.
4. Antes de publicar, confira que a versão publicada é a mesma do repositório (alguém pode ter publicado direto). Se não for, traga a publicada para o repositório primeiro e refaça a mudança em cima dela.

## O que a página pode usar (declarado no artefato)

- GitHub: `get_file_contents`, `list_pull_requests`, `list_commits` e, desde 22/12 (o Vini disse sim em 21/12), `get_commit`, que lê os arquivos de cada commit dos últimos 7 dias, uma vez por commit, para a Gestão marcar "a conferir" a tela cujo arquivo mudou (tarefa 4, etapa 23). Lê até 150 commits da semana, página por página; passando disso, a Gestão avisa. Limite: mudança de tela feita só no servidor ou na demonstração (sem arquivo `web/js/NN-*.js`) não marca tela nenhuma; aí vale só o campo tela do registro. Só leitura; a conexão do GitHub não deixa gravar.
- `db`: armazenamento da própria Sala. Recados e decisões do Vini ficam na coleção `recados` (campos `quando`, `para`, `texto`, `estado`; estado começa "a ler").
- Claude Code Remote: `list_triggers` (só ler as rodadas).
- `sample`: a pergunta rápida da Conversa consulta o Claude.

Usar uma ferramenta nova exige mudar essa declaração antes de publicar. Isso é decisão do Vini: peça no diário.

## Regras da Sala

- Mostrar só o que é verdade nos dados. Nada de botão que finge fazer algo.
- O Vini quer um painel funcional: status claro de cada agente, quanto falta em cada rodada, o que espera por ele. Pouco texto.
- A Sala não grava no repositório. Recados e decisões só são gravados no armazenamento da Sala, e sempre por um clique do Vini.

## Como a Sala lê o repositório (desde 11/12, pedido do Vini às 13h19)

- A cada minuto pergunta só o último commit do `homologacao`, as tarefas agendadas e os recados. Se o commit não mudou, não baixa nenhum arquivo.
- Quando precisa baixar, lê tudo numa leva só, em paralelo: lista, registro, conversas, CLAUDE.md, diário e recados de hoje e de ontem, pedidos abertos.
- Primeiro vem o diário de hoje e de ontem (a tela já aparece); numa segunda leva, os outros dias da semana e as propostas, que a Gestão e as perguntas usam. Cenários só no botão "Cenários".
- A última leitura fica guardada no navegador do Vini e aparece na hora ao abrir ("Mostrando o que li às HH:MM"), enquanto a nova chega. O botão Atualizar sempre lê tudo de novo.
