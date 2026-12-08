# Sala de comando

Painel do Vini para acompanhar os agentes. É uma página publicada no claude.ai que lê este repositório ao vivo pela conexão do GitHub do Vini.

- Link do Vini: https://claude.ai/artifact/DJgvfeoHWcU48xwAWnjZyb
- Código: `sala-de-comando/index.html` (um arquivo só). A `maquete.html` é a primeira versão, com dados fictícios, e fica só como histórico.
- Dono das melhorias: **designer**. Quem testa e sugere: **supervisor-sala**.

## Como mudar

1. Mude `sala-de-comando/index.html` no ramo `homologacao`.
2. Rode `python3 sala-de-comando/testes/teste_sala.py`. Ele abre a página com GitHub e tarefas agendadas falsos, no tamanho de computador e de celular, e falha se houver erro de script. Olhe as capturas em `/tmp/sala-*.png`.
3. Publique o arquivo como `index.html` no artefato de slug `63a5e9af-dc89-4576-9a8a-0f58c4b3eb12`, com a ferramenta de publicar artefato a partir de arquivo e a versão atual dele como base. Se a sessão não tiver essa ferramenta, registre no diário que a Sala publicada ficou desatualizada.
4. Antes de publicar, confira que a versão publicada é a mesma do repositório (alguém pode ter publicado direto). Se não for, traga a publicada para o repositório primeiro e refaça a mudança em cima dela.

## O que a página pode usar (declarado no artefato)

- GitHub: `get_file_contents`, `list_pull_requests`, `list_commits` e `create_or_update_file` (só para gravar recados em `recados/`).
- Claude Code Remote: `list_triggers` (só ler as rodadas).
- `sample`: a pergunta rápida da Conversa consulta o Claude.

Usar uma ferramenta nova exige mudar essa declaração antes de publicar. Isso é decisão do Vini: peça no diário.

## Regras da Sala

- Mostrar só o que é verdade nos dados. Nada de botão que finge fazer algo.
- O Vini quer um painel funcional: status claro de cada agente, quanto falta em cada rodada, o que espera por ele. Pouco texto.
- Nunca gravar no repositório nada além de recados, e sempre com a ação do Vini.
