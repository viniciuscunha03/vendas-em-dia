# Progresso da construção do painel

Cada etapa concluída fica anotada aqui, para que uma interrupção não perca o trabalho.

- [x] 1. Registro e servidor (registro SQLite com diário do Desfazer, conectores, sugestões, API, senha, sessão, CSRF)
- [x] 2. Telas Hoje, Clientes e Funil
- [x] 3. Caixa de entrada e Agenda
- [x] 4. Pós-reunião
- [x] 5. Números e Conexões
- [x] 6. Demonstração (ferramentas/gerar_demo.py gera demo/painel-demo.html; backend em web/demo/backend-demo.js)
- [x] 7. Testes e capturas (45 testes unitários, roteiro no Chromium em demo e app, 390 e 1280; 68 capturas revisadas)

## Notas
- Decisão de arquitetura: uma interface só (web/), usada pelo aplicativo e pela demonstração. O aplicativo fala com o servidor Python; a demonstração fala com um backend em JavaScript dentro do navegador, com as mesmas rotas e o mesmo formato de resposta.
- Dados fictícios: ferramentas/gerar_ficticios.py grava dados/ficticios.json; os dois backends partem dele.
- Testes unitários: 45 passando (segurança, registro, pós-reunião, Hoje, adaptadores, dados hostis, sem rede, paridade Python x JavaScript).
- Concluído: roteiro no Chromium, capturas revisadas e corrigidas (semana no computador, rótulos curtos na caixa, plural nos números, endereço do WhatsApp recolhido, lateral), LEIA-ME.

## Revisão de design (v2, 07/12/2026)
- [x] 1. Skill de design carregada; capturas originais revisadas (390 e 1280, claro e escuro).
- [x] 2. Crítica escrita em `critica-de-design.md` (geral, oito telas e tema escuro, por ordem de impacto, cada item com a correção).
- [x] 3. Sistema visual consolidado nas variáveis do topo de `web/estilo.css` (5 tamanhos, 3 pesos, espaço em 4, um raio, uma sombra, superfícies papel, faixa e elevado, cor de ação separada da cor de destaque, tema escuro recalculado, contraste medido). Documentado em `web/css/LEIA-ME-design.md`. Regras de passar o mouse só em aparelho com ponteiro.
- [x] 4. Telas: Hoje (Agora como única superfície elevada, saída e entrada animadas na baixa, avisos numa linha, ficha recolhível, horas leves, compromisso fixo com ícone), Registrar reunião (cartão de revisão, edição no próprio campo, Confirmar tudo dominante, confirmar só este dentro da edição, origem em uma linha, edições preservadas ao confirmar um campo), Caixa (primeira conversa aberta no computador, segue para a próxima depois de enviar, controle segmentado, grupo do celular não muda sozinho), Ficha, Funil, Agenda, Números, Conexões. Estados: carregando depois de 200 ms, erro com Tentar de novo, vazios no mesmo padrão.
- [x] 5. Capturas novas revisadas uma a uma; `antes-e-depois.html` montado; demonstração regenerada.
- [x] 6. 45 testes unitários e roteiro no Chromium passando. Roteiro ganhou duas verificações: responder a próxima conversa da fila (computador sem abrir a conversa) e corrigir um campo da sugestão sem gravar antes do Confirmar, conferindo que a correção chega à ficha. Toques por tarefa iguais ou menores.

## Reuniões e combinados (07/12/2026)
- [x] 0. Início: 45 testes unitários e roteiro no Chromium passando na versão aprovada.
- [x] 1. Dados fictícios: transcrições da Aurora (vtt, 14 min) e do Mercado Sol (txt, 12 min, reunião nova em 04/12), em `ferramentas/transcricoes_ficticias.py`, com a análise simulada e o trecho de origem de cada item. Vão para `reunioes/entrada/` quando o registro começa do zero.
- [x] 2. Backend: `servidor/transcricao.py` (lógica de `scripts/transcricao.py`, docx sem biblioteca, CPF e CNPJ omitidos), `servidor/reunioes.py` (lista, estados, consentimento, pasta, apagar de vez com `secure_delete` e limpeza do diário, leitura, pedido de análise, combinados, cobrança, convite, relógio da demonstração), tabelas `transcricoes`, `analises`, `combinados`, colunas `eventos.tipo` e `eventos.convite` (migração automática). Adaptadores de sugestões com `pedir_analise`, `respostas`, `cancelar_pedido`. Formato em `sugestoes/LEIA-ME.md`.
- [x] 3. Mesma lógica no backend da demonstração (inclusive docx descompactado no navegador); paridade Python x JavaScript no roteiro ampliado.
- [x] 4. Telas: Reuniões (lista e reunião), Adicionar transcrição (arquivo, colar, pasta, consentimento), Leitura (busca, marcados, ligação de mão dupla), Registrar reunião com combinados estruturados e Ver na conversa, resultado com convite, Combinados na ficha e no preparo, próximo passo no Funil, cobrança no Hoje, relógio da demonstração.
- [x] 5. Privacidade: aviso em Analisar e Analisando, Conexões (Assistente de IA), seção 11 "Transcrições" em `docs/conexoes.md`.
- [x] 6. Testes: 70 unitários (25 novos em `testes/test_reunioes.py`, exemplos em `testes/exemplos/`); roteiro no Chromium com o fluxo inteiro, demo e app, 390 e 1280, zero erro e nada de rede para fora. Da reunião passada até tudo criado: 9 toques.
- [x] 7. Capturas novas (20 telas x 4) olhadas e corrigidas (rolagem lateral na edição, busca escondida atrás do topo, itens com Ver na conversa espremidos, texto da linha de combinado); `antes-e-depois.html` com a parte nova; demonstração regenerada.
- Decisões: só a rota de transcrição aceita corpo até 1,5 MB, e só depois de sessão e CSRF; a reunião combinada não vira tarefa (é evento); a cobrança é "hoje" com selo de atraso; tags HTML da transcrição somem na leitura (como no script original).
