# privado/

Aqui ficam o registro do painel (`painel.db`), com os nomes e contatos dos clientes, e as transcrições já ligadas a uma reunião (`reunioes-processadas/`). Fora daqui, só a conversa que ainda está em `reunioes/entrada/`, como a ferramenta de reunião salvou, até ser ligada a uma reunião. Aqui também ficarão as credenciais das conexões reais (Bling, Google, HubSpot), quando elas existirem: hoje não há nenhuma.

A trava do agente de vendas (`.claude/settings.json`) nega a leitura de toda pasta `privado/` que esteja dentro da pasta onde ele roda. Desde 20/12 o painel mora dentro do agente (`agente-de-vendas/painel-do-vendedor/`), e a trava cobre esta pasta. Limite conhecido: a conversa crua que ainda está em `reunioes/entrada/` fica dentro da pasta do agente e fora da trava; o agente é instruído a não ler essa pasta (`agente-de-vendas/CLAUDE.md`), e levar a entrada para dentro de `privado/` é o próximo passo da tarefa 1. Quem já usava o painel antes de 20/12: mova o conteúdo da pasta antiga `painel/privado/` para esta pasta antes de abrir o painel, senão ele abre vazio. E ela não alcança um programa em Python que abra o arquivo por conta própria ([documentação](https://code.claude.com/docs/en/permissions)). Para analisar uma reunião, o painel escreve fora daqui uma cópia da conversa sem o nome, o telefone e o e-mail do cliente que reconhecer (`servidor/protegido.py`), e apaga a cópia quando a resposta chega.

- Quem grava aqui é a própria pessoa, no terminal dela. O assistente de IA nunca lê esta pasta.
- Permissão da pasta 0700 e dos arquivos 0600.
- Nada daqui vai para a demonstração, para as capturas ou para o navegador.
- O passo a passo de cada conexão está em `docs/conexoes.md`.
