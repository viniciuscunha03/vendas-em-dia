# Vendas em Dia: painel do vendedor (protótipo)

Um painel só para o dia da vendedora: Hoje, Caixa de entrada, Agenda, Reuniões (transcrição, leitura, análise e combinados), Clientes, Funil, Registrar reunião, Números do mês e Conexões. Funciona com conectores simulados e dados fictícios (Serra Clara, vendedora Bia, segunda, 7 de dezembro de 2026). Protótipo em teste, acompanhado pela Lumina.

## Abrir a demonstração (sem instalar nada)

Dois cliques em `demo/painel-demo.html`. Abre no navegador, sem servidor e sem internet. Não pede senha (é só demonstração, com dados fictícios). O que você fizer fica guardado no navegador; "Recomeçar" (no menu, ou na lateral do computador) volta ao início.

## Reuniões e combinados

Na reunião passada (pelo Hoje, pela Agenda ou por Reuniões): **Adicionar transcrição** (arquivo vtt, srt, txt, md ou docx; texto colado; ou um arquivo da pasta do computador, `privado/reunioes-entrada/`, onde a ferramenta de reunião deve salvar; a folha mostra o caminho inteiro, com Copiar o caminho), sempre com a confirmação "Os participantes concordaram com a gravação". **Analisar** pede a sugestão ao assistente (o texto passa por ele; a tela avisa). Na revisão, cada item tem "Ver na conversa", e a leitura marca os trechos que geraram itens. Cada combinado tem o quê, quem (Nós ou Cliente), até quando e o tipo: tarefa, tarefa com tempo na agenda, próxima reunião ou aguardando o cliente. **Confirmar tudo** cria de uma vez as tarefas, os eventos e as cobranças, com Desfazer. Depois eles aparecem no Hoje, na Agenda, na ficha (seção Combinados), no Funil e na própria reunião; marcar cumprido em qualquer lugar vale para todos. Na demonstração, "Relógio" (lateral ou Mais) avança os dias para ver a cobrança. Conversa que não está na agenda: em Reuniões, **Registrar conversa da pasta**, escolha o arquivo e o cliente (o painel sugere pelo nome do arquivo e por quem fala); a reunião entra com a data da conversa. Ao escolher um arquivo, o painel avisa se a conversa parece ser de outra reunião ou de outro cliente (data diferente, ou o cliente não fala e o nome da loja não aparece), com "Escolher outro arquivo" e "Usar mesmo assim".

## Rodar o aplicativo

Precisa de Python 3.9 ou mais novo. Nada para instalar.

```
python3 app.py
```

Abre o navegador em `http://127.0.0.1:8765`. Na primeira vez, pede para criar a senha. O registro fica em `privado/painel.db` (o da versão antiga, em `dados/`, muda de lugar sozinho). Para recomeçar do zero com os dados fictícios, feche o painel e apague esse arquivo.

Testes: `python3 -m unittest discover -s testes -t .` (servidor e registro) e `python3 testes/navegador.py` (dia inteiro no Chromium). Todos os testes de navegador de uma vez, em uns 4 minutos: `python3 testes/navegador_todos.py` (rodar antes de entregar mudança de tela). Contraste no tema escuro e no claro, em todas as telas: `python3 testes/navegador_tema_escuro.py` (rodar ao mudar cor ou estilo). Capturas: `python3 ferramentas/capturas.py`. Depois de mudar `web/js/` ou o backend da demonstração: `python3 ferramentas/gerar_demo.py`.

## Mapa das pastas

| Pasta ou arquivo | O que é |
|---|---|
| `app.py` | Abre o painel (servidor só em 127.0.0.1 e navegador) |
| `servidor/` | Registro em SQLite com Desfazer (`registro.py`), regras e telas (`nucleo.py`), reuniões e combinados (`reunioes.py`), leitura de transcrições (`transcricao.py`), rotas (`api.py`), senha, sessão e CSRF (`seguranca.py`), servidor local (`http_local.py`) |
| `conectores/` | Uma interface por tipo (pedidos, agenda, email, mensageria, crm_externo), o adaptador simulado de cada sistema e o real ainda vazio |
| `config/conectores.json` | Escolhe o adaptador ativo de cada conexão (simulado, real ou desligado) |
| `sugestoes/` | Sugestões do assistente: simuladas, ou lidas de `sugestoes/entrada/` (gravadas pelo agente do Claude Code). Pedidos de análise de reunião em `sugestoes/pedidos/`. Formato em `sugestoes/LEIA-ME.md` |
| `reunioes/` | `entrada/`: transcrições que as ferramentas de reunião salvam (começa com as duas fictícias); `analise/`: cópia enviada ao assistente no modo arquivo |
| `web/` | Interface: `index.html`, `estilo.css`, `js/` (montado em `app.js`) e `demo/backend-demo.js` (o backend da demonstração) |
| `demo/painel-demo.html` | A demonstração em um arquivo só |
| `dados/` | `ficticios.json` (dados de mentira) e a base que simula o CRM |
| `privado/` | O que identifica o cliente: o registro (`painel.db`) e as transcrições já ligadas a uma reunião (`reunioes-processadas/`). E, no futuro, as credenciais. O que a trava do agente de vendas cobre está em `privado/LEIA-ME.md` |
| `docs/conexoes.md` | Racional completo das conexões |
| `testes/` | Testes automáticos e o roteiro no navegador |
| `ferramentas/` | Gera dados fictícios, monta a interface, gera a demonstração e as capturas |
| `capturas/` | Cada tela em 390 e 1280 px, claro e escuro |
| `progresso.md` | O que já foi feito, etapa por etapa |
