# Sugestões do agente

Com `"sugestoes": "arquivo"` em `config/conectores.json`, o painel lê aqui os arquivos `.json` que o agente do Claude Code grava: sugestões avulsas e as respostas aos pedidos de análise de reunião (que ficam em `sugestoes/pedidos/`).

O formato de tudo, inclusive o trecho de origem de cada item, está em `sugestoes/LEIA-ME.md`. O painel só lê. Nada é gravado no registro sem a confirmação do vendedor. Arquivo fora do formato, com mais de 64 KB ou com CPF ou CNPJ é ignorado.
