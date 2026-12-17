# privado/

O único lugar do painel que guarda o que identifica um cliente: o registro (`painel.db`) e as transcrições já ligadas a uma reunião (`reunioes-processadas/`). Aqui também ficarão as credenciais das conexões reais (Bling, Google, HubSpot), quando elas existirem: hoje não há nenhuma.

O agente de vendas não lê esta pasta: o `.claude/settings.json` dele nega qualquer `privado/`. Para analisar uma reunião, o painel escreve fora daqui uma cópia da conversa sem o nome, o telefone e o e-mail do cliente (`servidor/protegido.py`).

- Quem grava aqui é a própria pessoa, no terminal dela. O assistente de IA nunca lê esta pasta.
- Permissão da pasta 0700 e dos arquivos 0600.
- Nada daqui vai para a demonstração, para as capturas ou para o navegador.
- O passo a passo de cada conexão está em `docs/conexoes.md`.
