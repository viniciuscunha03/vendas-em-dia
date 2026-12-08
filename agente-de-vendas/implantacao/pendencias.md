# Pendências

Lista única do que depende de decisão do dono do produto ou de teste com cliente real. Cada item diz o que foi adotado na montagem, para o produto funcionar enquanto a decisão não vem. O que já foi decidido e aplicado está no fim, só para registro.

## A. Decisões do dono do produto

| Nº | Tema | O que foi adotado | O que falta decidir |
|---|---|---|---|
| A1 | Prazo para cobrar proposta em aberto | A aba Config é a única fonte (dias_proposta_aberta). Valor de fábrica: 7 dias corridos. A ficha da empresa só aponta para a Config | Confirmar o valor de fábrica. Uma versão anterior da ficha sugeria 3 dias úteis. O script conta dias corridos e não conhece dia útil |
| A2 | Registro do "para saber hoje" sem confirmação | É a única exceção à regra do "sim": o agente anota qual item mostrou, para não repetir. Está escrito no CLAUDE.md | Confirmar a exceção |
| A3 | Recorte de cliente parado | Entra quem tem 2 ou mais pedidos válidos na janela, ou é pessoa jurídica (recorte_min_pedidos = 2, recorte_incluir_pj = sim). Sem tipo de pessoa, vale só a regra de pedidos. Estrangeiro é tratado como sem tipo | Confirmar os valores de fábrica depois de ver o recorte em duas ou três carteiras reais |
| A4 | Limite de tentativas sem resposta | tentativas_sem_resposta = 3 na Config. Ao chegar no limite, a lista avisa na frase do cliente. Ninguém é encerrado sozinho | Confirmar o número e se o cliente deveria sair da lista sozinho ao atingir o limite |
| A5 | Ativo e parado com a mesma régua | dias_cliente_ativo passou a ser igual a dias_parado (60). As duas chaves continuam separadas na Config | Confirmar. Medição de partida feita com a régua antiga de 90 dias precisa ser refeita |
| A6 | Registro pelo agente | O agente prepara, mostra e grava depois do "sim". O blueprint diz "não registra as respostas: a pessoa atualiza a base" | Ajustar o texto do blueprint ou restringir o produto |
| A7 | Transcrição como fonte e evento na agenda | A transcrição vale com consentimento e com o "sim" do vendedor, e a palavra dele prevalece. O evento de retorno é da agenda do vendedor e é confirmado um por um. O agente continua sem avisar nem lembrar | Confirmar que isso cabe no "não roda sozinho" do blueprint |
| A8 | Qual agenda | Conector de agenda, com Google Agenda como padrão. Sem conector, arquivo exportado em `agenda/agenda.ics`, que fica velho no dia seguinte | Escolher a agenda padrão do produto |
| A9 | Origem das transcrições | Independente de ferramenta: o vendedor salva o texto em `reunioes/entrada/`. O agente não grava nem ouve áudio | Escolher se o produto recomenda uma ferramenta |
| A10 | Consentimento e guarda (LGPD) | O agente procura o aviso e o "ok" na transcrição e, se não achar, pergunta uma vez. Sem consentimento, não usa e não apaga. Nenhuma transcrição é apagada pelo agente | Texto padrão de aviso, prazo de guarda e quem pode apagar. Pede orientação jurídica |
| A11 | CPF e CNPJ no caminho da leitura | Resolvido no modo protegido (versão 0.2): o computador lê o Bling pela API e o documento não passa pelo modelo nem é gravado. Continua valendo para o modo simples, em que o conector devolve o documento em toda listagem | Decidir se o modo simples continua sendo oferecido, e com que aviso (parte E) |
| A12 | Mais de um vendedor | O pacote serve um usuário, como o plano simples do blueprint. As fichas ficam na pasta do projeto | Definir pasta compartilhada e regra de uso para dois ou mais vendedores |
| A13 | Feriados | "Próximo dia útil" é de segunda a sexta. O calendário não conhece feriados | Decidir se entra uma lista de feriados |
| A14 | Números do placar sem medição | "Conversão" e "propostas enviadas" são citados como exemplos, mas o script não mede. O mais próximo é a taxa de resposta dos contatos novos | Definir a regra de contagem ou tirar da lista de sugestões |
| A15 | Leitura sem filtro de situação no Bling | A consulta traz todas as situações e a classificação é feita pela aba Config. Assim, situação esquecida vira aviso. Custa um pouco mais de uso por página | Confirmar. A alternativa é filtrar no Bling e perder o aviso |
| A16 | Nova varredura completa a cada 30 dias | Valor fixo no script. Serve para pegar cancelamentos e correções em pedidos antigos | Confirmar o intervalo, ou levar para a aba Config |
| A17 | Janela de 365 dias e o placar de 12 meses | O conector não aceita mais de 365 dias. Com a varredura feita depois do dia 1, faltam os primeiros dias do período de 12 meses do placar. No ensaio, a frequência de compra saiu um pouco menor por isso | Aceitar o limite, ou fazer uma segunda consulta para os dias que faltam |
| A18 | Módulo de propostas | Funciona com arquivo CSV em `dados/propostas/`. A consulta de propostas do conector não foi validada | Decidir se o módulo entra no projeto de 30 dias antes dessa validação |
| A19 | Dois lugares para o que foi combinado | A base responde "quando chamar" (data do próximo contato). A ficha responde "o que foi prometido" (quem deve o quê) | Ver com vendedores reais se isso confunde |
| A20 | Filtro de dado sensível | O script barra uma lista curta de palavras, e o vendedor pode liberar quando o assunto é do negócio. É rede de proteção, não garantia | Confirmar a lista de palavras |
| A21 | Como o vendedor abre o agente | O LEIA-ME diz "abra o Claude e a pasta do projeto", sem citar tela nem botão | Reescrever o passo a passo quando o aplicativo usado nos clientes estiver definido |
| A22 | Arquivos de apoio do painel sem o "sim" | A skill painel grava na pasta `saidas/` a agenda, o resumo do dia, as prioridades, o "para saber hoje" e as mensagens já mostradas na conversa, para o `painel.py` ler. Foram tratados como saída de trabalho, igual à lista do dia | Confirmar que isso cabe na regra do "sim". O CLAUDE.md só ganhou a linha da tabela de caminhos: a frase sobre saídas de trabalho e a tabela "Qual skill usar" não citam o painel |
| A23 | Telefone e cidade no cartão do painel | O cartão mostra o telefone e a cidade que vêm da aba Clientes, como texto, sem link de ligação nem de envio | Confirmar se o telefone deve aparecer na tela e na folha impressa |
| A24 | O que a folha impressa do painel leva | Cabe em uma folha A4: os 8 primeiros nomes, sem as mensagens redigidas e sem o resto da lista. Na tela, o resto da lista fica em "Ver os outros nomes" | Confirmar o corte de 8 nomes (opção `--mostrar` do `painel.py`) e se a mensagem deve sair no papel |
| A25 | Painel e CPF sem pontuação | O painel omite CPF e CNPJ com pontuação, CNPJ de 14 dígitos e, fora do campo telefone, número de 11 dígitos com dígitos verificadores de CPF. Um telefone de 11 dígitos escrito em campo de texto pode, raramente, ser omitido por engano, e o painel avisa quando omite | Confirmar a regra. Liga com o item 7 da parte D |
| A26 | O agente pode mudar o código do painel | De fábrica vem ligado, por ser protótipo (`evolucao_do_painel_pelo_agente`: sim, na ficha e na configuração). O agente só altera `scripts/painel.py`, pelo trilho da skill evoluir-painel, e nada vale sem o conferir aprovado e o "sim" do vendedor depois da prévia | Confirmar o padrão ligado para os pilotos e decidir o padrão quando o produto deixar de ser protótipo. Guia: `implantacao/evolucao-do-painel.md` |
| A27 | Quem pode pedir mudança no painel | Qualquer pessoa que conversa com o agente pode ajustar a aparência e pedir evolução. Não há distinção entre dono e vendedor | Decidir se alguma mudança pede o "sim" do dono: desligar bloco, trocar os números do placar no painel, mudar o código |
| A28 | Troca dos números do placar no painel | A opção `numeros_do_placar` troca só o que o painel mostra e vale mais que a ficha da empresa (seção 8). O placar na conversa não muda. A skill manda sugerir combinar com o dono | Confirmar se essa opção deve existir, ou se os três números ficam só na ficha |
| A29 | Cores do painel | Sete cores com nome (petroleo, azul, verde, roxo, vinho, terra, grafite), todas com contraste conferido por teste. Não há cor livre nem cor da marca do cliente | Confirmar a lista e os nomes. Cor da marca do cliente entraria pela Lumina, no modelo |
| A30 | Pergunta semanal sobre o painel | A revisão da semana termina com "O painel ajudou esta semana? O que você mudaria?", e o agente pode sugerir uma melhoria por semana. O agente não lembra de uma conversa para outra: se a revisão for feita duas vezes na semana, a pergunta pode se repetir | Confirmar a pergunta e a frequência. Decidir se vale guardar a data da última pergunta |
| A31 | Mudanças que os testes de fábrica reprovam | O conferir roda as regras fixas e também os testes do painel de fábrica. Uma mudança legítima que tire ou reordene blocos de fábrica é reprovada, e a ideia vai para a Lumina | Confirmar esse rigor, ou deixar só as regras fixas como barreira e os testes de fábrica como aviso |
| A32 | Ideias e alterações ficam na pasta do cliente | `painel/ideias.md` e `painel/alteracoes.md` só chegam à Lumina quando alguém abre a pasta do cliente | Definir a rotina de leitura (visita de acompanhamento) e quem decide o que vai para o modelo |

## B. Testes com cliente real

| Nº | O que testar | Por quê |
|---|---|---|
| B1 | Custo da varredura completa no plano de IA da empresa | O agente recebe cada página e precisa salvá-la. Nunca foi medido. Medir páginas, tempo e quanto do plano foi gasto. Testar o limite de 50 por página |
| B2 | Bloqueio das ferramentas de escrita do Bling na configuração | O nome do servidor muda em cada instalação, por isso o pacote não traz o arquivo pronto. Montar e testar o modelo na primeira implantação |
| B3 | Mapeamento de situações em cada conta | Os códigos mudam por conta. Em algumas, pedido de loja virtual nunca sai da situação inicial |
| B4 | Filtro por vendedor (idVendedor) | Não foi testado com dados reais. Só serve se o campo estiver preenchido nos pedidos |
| B5 | Filtro por loja de origem (idLoja) | Funciona com código real. O valor zero é ignorado pelo conector |
| B6 | Busca por data de alteração do pedido | O conector aceita o parâmetro, mas o efeito não foi confirmado. Se funcionar, a leitura diária pode pegar cancelamentos sem a varredura mensal |
| B7 | Limites de uso do conector e do Bling em leitura diária | Não medidos |
| B8 | Arquivo de controle no computador do cliente | A leitura do que é novo depende de `dados/estado.json` continuar na pasta entre uma conversa e outra |
| B9 | Quantas reuniões por dia cabem no plano | Os limites de 1.500 e 6.000 palavras, que decidem quando a transcrição vai para o subagente, são estimativa |
| B10 | Formatos reais de transcrição | Testar com Meet, Teams, Zoom e gravador de celular |
| B11 | Conector de agenda, inclusive criar evento com confirmação | Não testado em cliente |
| B12 | Tempo da rotina | Bom-dia 3 minutos, preparação 2, pós-reunião 5, fechamento 5, mais os 30 minutos de contatos. Nenhum tempo foi medido. O blueprint fala em 30 minutos por dia |
| B13 | Horas de implantação por cliente | O blueprint estima de 15 a 30 horas. Anotar no checklist |
| B14 | O vendedor usa as skills novas sem ajuda | lista-do-dia, mensagem, registrar, placar e atualizar-pedidos foram escritas na montagem e só passaram por ensaio com dados sintéticos |
| B15 | O vendedor acha e abre o painel | O painel é um arquivo na pasta `saidas/`. Ninguém testou se o vendedor acha o arquivo, se o aplicativo usado no cliente consegue abrir para ele e se o painel chega ao celular (o arquivo fica no computador da empresa) |
| B16 | Botão "Copiar" nos navegadores do cliente | Testado só em Chromium sem interface, com e sem permissão de área de transferência. Falta Chrome, Edge e Safari reais, e celular, com o arquivo aberto direto da pasta |
| B17 | O painel ajuda ou distrai | Ver com vendedor real se ele lê o painel, se entende que é só leitura e que não se atualiza sozinho, e se tenta registrar por ele. Ver também se a folha impressa é usada |
| B18 | Fontes do painel no Windows | O painel usa fontes do sistema, e a aparência muda de um computador para outro. As capturas foram feitas em Linux. Conferir no computador do cliente |
| B19 | O agente segue o trilho de evolução do painel em conversa real | Os scripts, as regras fixas e o teste de mutação foram testados. O agente seguindo a skill evoluir-painel com um vendedor, não: se ele respeita a ordem, se mexe só no `painel.py`, se para depois de duas tentativas e se explica a reprovação em linguagem simples |
| B20 | Qualidade das mudanças que o agente escreve | Nenhuma mudança de código feita por agente em cliente foi avaliada. Ler `painel/alteracoes.md` e as versões nas primeiras semanas de cada piloto |
| B21 | O vendedor entende o ajuste e a prévia | Ver se ele pede ajuste em frase comum, se acha o arquivo da prévia, se percebe que precisa recarregar a página e se usa o "volta como era" |
| B22 | Aparência dos ajustes no computador do cliente | As cores, a letra grande e as ordens diferentes foram vistas só em capturas a 1280 pontos, em Linux, tema claro. Falta celular, tema escuro e impressão com ordem ou blocos diferentes do padrão |
| B23 | Tempo do conferir no computador do cliente | Levou cerca de 10 segundos no ambiente de montagem. O limite é de 10 minutos. Medir em Windows |

## C. Já decidido e aplicado na montagem (registro)

1. Pasta única de referências: `referencias/`.
2. Base em `base/base-de-acompanhamento.xlsx`.
3. Canal "Reunião" na aba Config, usado na pós-reunião.
4. Uma definição só de ativo e parado (60 dias).
5. Prazo de proposta só na aba Config.
6. tentativas_sem_resposta na aba Config.
7. Opção `--hoje` no registro de contato e no placar.
8. Recorte de cliente parado, configurável.
9. Nome do cliente vindo de contato.nome. O documento nunca é lido nem gravado.
10. Exceção do "para saber hoje" escrita no CLAUDE.md.
11. Modelos L6 e C5 e campos de agenda, transcrições e horário de trabalho na ficha.
12. Filtros opcionais por vendedor e por loja.

## D. Pendentes da revisão independente (03/12/2026)

Detalhe em `implantacao/revisao-independente.md`.

1. Gravidade alta, em parte resolvida na versão 0.2. O pacote traz `.claude/settings.json` com as travas (pasta privado, testes e scripts protegidos, scripts da rotina liberados). Falta, em cada implantação, acrescentar a negação do conector do Bling com o nome real do servidor (checklist, passo 2) e testar num cliente.
2. Gravidade alta, só no modo simples (no protegido, quem grava a página é o script). Em atualizar-pedidos, o agente reescreve cada página de pedidos antes de o script conferir. O script confere quantidade e datas, mas não detecta valor ou cliente trocado na cópia. Custo e fidelidade nunca foram medidos: medir no piloto.
3. Gravidade média. Novos contatos do projeto de 30 dias não têm regra própria na lista. Decisão de produto.
4. Gravidade média. Quatro modelos de resposta passam de 25 linhas: ajuda, preparar-reuniao, pos-reuniao e semana.
5. Gravidade média. O comando conferir recusa a página inteira se um pedido vier sem código de cliente.
6. Gravidade média. No Windows, o comando python3 e a base de fusos podem faltar. Testar no computador do cliente.
7. CPF de 11 dígitos sem pontuação e sem a palavra CPF ainda passa pelo filtro, porque se confunde com telefone.
8. O trilho de evolução do painel agora tem bloqueio técnico parcial: o `.claude/settings.json` nega editar os testes de regras fixas, o de mutação, o `painel_versoes.py` e os scripts de proteção. Outros scripts ainda podem ser editados com aprovação da pessoa no pedido de permissão. A impressão digital dos arquivos protegidos sai no comando situacao, para a Lumina comparar com o modelo.
9. Não verificado: chamada real ao Bling pelo fluxo do projeto, o agente seguindo as skills em conversa, Windows, macOS, Excel aberto, conectores de agenda e Drive.

## E. Modo protegido (versão 0.2, 03/12/2026)

Construído e testado só com dados de mentira e com um servidor falso do Bling. Nada foi testado com conta real.

### Decisões tomadas na montagem, a confirmar pelo dono do produto

| Nº | Tema | O que foi adotado |
|---|---|---|
| E1 | Base antiga sem a linha modo_dados | Conta como modo simples, porque toda base anterior à versão 0.2 era do modo simples. Base nova sai protegida |
| E2 | Desenho da chave do painel | Chave de conteúdo de 256 bits guardada em `privado/`, com uma cópia embrulhada pela senha (PBKDF2-SHA256, 600.000 iterações). É o desenho mais simples que deixa o agente gerar o painel sem conhecer a senha. Quem lê `privado/` abre o painel sem senha, mas também já lê os nomes ali. A senha protege o arquivo do painel fora da pasta privado |
| E3 | Rótulo do cliente no painel | "Nome (C0042)", para o vendedor ligar o código que o agente fala ao nome |
| E4 | Telefone, e-mail e cidade | Buscados no cadastro de contatos do Bling, até 50 clientes novos por leitura (opção de linha de comando). Pede o escopo de contatos no aplicativo |
| E5 | Cliente excluído | Fica uma marca sem nome (HMAC com sal) para a leitura não trazer o cliente de volta. Prazo de guarda da marca a definir com advogado |
| E6 | Exclusão apaga linhas da base | A regra "linha gravada não é apagada" cede ao pedido de exclusão e ao encerramento |
| E7 | Prévia da evolução do painel | No modo protegido, sai cifrada com a mesma senha |
| E8 | Módulo de reuniões no modo protegido | Desligado por padrão na ficha, com aviso do que significa ligar |
| E9 | Comandos que só a pessoa roda | conectar_bling, painel_senha e apagar_dados recusam rodar sem um terminal de verdade, além de negados no arquivo de permissões |

### A confirmar no primeiro uso real (detalhe no guia do Bling)

| Nº | O que confirmar |
|---|---|
| E10 | Endereços de autorizar e de token, e o cabeçalho enable-jwt |
| E11 | Se o Bling aceita `http://localhost:8765/bling` como link de redirecionamento. Plano B: `conectar_bling.py --colar` |
| E12 | Parâmetros da listagem de pedidos pela API e nomes dos campos do contato |
| E13 | Nomes dos escopos e se há escopo só de leitura |
| E14 | Tempo de vida do token e renovação do refresh token na prática (30 dias sem uso pede nova conexão) |
| E15 | Total de pedidos de um mês pela API igual ao do Bling, conferido a mão |
| E16 | Telas do Bling para criar o aplicativo, para o guia de primeiro uso |

### Não testado

| Nº | O que testar | Por quê |
|---|---|---|
| E17 | Painel cifrado no Safari, no Firefox, no Edge e no celular | Só o Chromium sem interface foi testado, abrindo por file://. No celular o arquivo nem chega: fica no computador |
| E18 | Windows e Mac de verdade | Permissão 0700 e 0600 não vale igual no Windows. O comando python3 pode faltar no Windows (os comandos das skills usam python3) |
| E19 | Travas do `.claude/settings.json` no Claude Code do cliente | Conferir com `/permissions` depois de confiar na pasta. No aplicativo de desktop em modo Cowork, as regras de liberar comando não valem para o terminal do Cowork |
| E20 | O agente seguindo o modo protegido em conversa | Falar por código, usar {nome}, nunca pedir credencial. Só instrução e testes de script |
| E21 | Vendedor entendendo códigos e o painel com senha | Ver se a rotina fica pesada com códigos na conversa |
| E22 | Revisão jurídica | `implantacao/lgpd-e-seguranca.md`, inclusive transferência internacional e contrato |
| E23 | Nome digitado pelo vendedor | Passa pelo modelo. Medir quanto isso acontece no piloto e orientar |


## F. Tela Meu dia (versão 0.3, 04/12/2026)

Integração do protótipo aprovado (v3). Detalhe em `implantacao/meu-dia.md`. Testado só com dados de mentira, no Chromium sem interface.

### Decisões tomadas na integração, a confirmar pelo dono do produto

| Nº | Tema | O que foi adotado |
|---|---|---|
| F1 | Adiado para amanhã | Não vira registro na base: não houve contato, e uma linha sem contato contaria no placar como contato registrado. O cliente volta na lista dos próximos dias. A especificação pedia "proposta de data de próximo contato com sim": falta decidir se vale gravar e como não contar no placar |
| F2 | "Feito" na tela | Vale para "respondeu" e para "mandei". Na tradução do resumo, o agente pergunta uma vez quem respondeu. Continua aberto o quinto estado da especificação (seção 5) |
| F3 | Título do item que virou bloco próprio | A tela guarda só a referência do item, nos dois modos. Na v3 ela guardava o título, que no modo protegido é o nome do cliente |
| F4 | Política de segurança de conteúdo na tela | A tela proíbe qualquer conexão (default-src 'none'), além de não ter código de rede |
| F5 | Preparar e registrar a reunião | Criados para todo compromisso com hora da agenda, porque a agenda não diz se o compromisso é com cliente. Registrar só depois de reunião. O vendedor tira os que não servem com "Feito" ou "Amanhã" |
| F6 | Prioridades do bom-dia | Não viram bloco na tela: a prioridade de cada ação sai das regras da especificação (seção 4). As três prioridades continuam na conversa |
| F7 | Horário de trabalho da ficha | Texto livre na ficha. O agente passa o horário ao script. Sem horário, o plano usa 08:00 às 18:00 com almoço das 12:00 às 13:00 e mostra aviso |
| F8 | Impressão | A folha impressa da v3 esconde a faixa de protótipo. As regras fixas da tela conferem a faixa só na tela |
| F9 | Ajustes e evolução | A tela Meu dia não tem ajustes de aparência (salvo telefone e cidade) e não entra no trilho de evolução pelo agente. Pedido de mudança vira ideia para a Lumina |

### Não testado

| Nº | O que testar | Por quê |
|---|---|---|
| F10 | Safari, Firefox, Edge e celular de verdade | O roteiro rodou só no Chromium sem interface, por file://, a 390 pontos. O armazenamento por file:// muda de um navegador para outro |
| F11 | O agente seguindo as skills meu-dia, registrar e fechar-o-dia com o resumo colado | Só instrução e testes de script |
| F12 | Vendedor usando a tela por um dia inteiro | Ninguém usou com dados reais. Ver se arrasta, se reencaixa, se cola o resumo e se confia nos horários |
| F13 | Plano gerado de novo no meio do dia | Os itens já registrados entram como feitos, e a tela mantém as marcações dos itens que continuam. Não testado em uso real |
