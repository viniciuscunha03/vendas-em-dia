# Revisão independente: Vendas em Dia

Data: 03/12/2026. Pasta revisada: `/home/claude/projeto/vendas-em-dia/`. Fonte de escopo: blueprint v2 de 01/12/2026, lido inteiro.

## Veredito

**Pronto com ressalvas.** Os scripts estão corretos nas contas e firmes nos erros. O piloto pode começar com a Lumina presente, desde que as duas pendências altas (configuração de permissões e fidelidade da cópia das páginas do Bling) sejam tratadas na primeira implantação.

## Resumo em números

- Achados: 30. Altos: 5 (3 corrigidos, 2 pendentes). Médios: 11 (7 corrigidos, 4 pendentes). Baixos: 14 (8 corrigidos, 6 pendentes).
- Suíte: 115 testes passando antes da revisão. 130 passando depois (15 testes novos em `testes/test_revisao.py`). Ensaio `testes/ensaio.py`: tudo rodou, antes e depois.
- Testes adversariais: 142 comandos em cópias em `/tmp`. Nenhum rastro de erro do Python. 63 recusas: 61 com mensagem em português e 2 com a mensagem padrão do Python em inglês, para opção inválida (item 25).
- Conferência manual: 11 números comparados, 11 iguais.

## Achados

| Nº | Gravidade | Arquivo | O que é | Situação |
|---|---|---|---|---|
| 1 | alta | pacote (falta o arquivo de permissões do Claude Code) | O pacote não traz configuração de permissões. O bloqueio das ferramentas de escrita do Bling existe só como instrução (CLAUDE.md e skills). Além disso, sem lista de comandos liberados, o vendedor leigo recebe do Claude Code um pedido técnico de aprovação a cada script e a cada gravação, com o comando na tela, o que contraria a regra de nunca mostrar comando. O nome do servidor do Bling muda por instalação (pendência B2), então o arquivo precisa ser montado e testado na primeira implantação. | pendente |
| 2 | alta | .claude/skills/atualizar-pedidos/SKILL.md | Na leitura do Bling o agente recebe cada página e precisa reescrever até 100 pedidos no rascunho `_recebido.json`. O script confere quantidade, datas e campos, mas não tem como detectar valor, data ou cliente trocado na cópia. Custo e fidelidade dessa cópia nunca foram medidos (a pendência B1 fala só do custo). Um erro aqui contamina lista e placar sem aviso. | pendente |
| 3 | alta | testes/test_vendas.py | Um teste trazia id e número de pedido iguais ao primeiro registro da amostra de construção (`/home/claude/build/testes/pedidos-amostra.json`), que tem aparência de conta real do Bling. Troquei por valores de mentira. A amostra não está no pacote, mas a pasta de construção não deve ser entregue a cliente. | corrigido |
| 4 | alta | scripts/registrar_contato.py, scripts/conhecimento.py, scripts/vendas_core.py | Os scripts de gravação aceitavam CPF e CNPJ em texto ditado (resposta, próximo passo, anotação, aprendizado) e até no lugar do código do cliente. Agora recusam CPF e CNPJ com pontuação, CNPJ só com números e número precedido da palavra CPF ou CNPJ, sem opção de liberar. Resto: CPF de 11 dígitos sem pontuação e sem a palavra CPF não é barrado, porque se confunde com telefone. | corrigido |
| 5 | alta | scripts/resumo_periodo.py, scripts/lista_diaria.py | Cliente marcado como não contatar aparecia como retorno de hoje ou vencido no resumo do dia e da semana (usado no bom-dia, no fechar-o-dia e na semana). Na lista, a marcação feita só pelo nome era ignorada em silêncio quando o nome se repetia em dois códigos. Agora o resumo tira esses clientes e conta quantos tirou, e a marcação por nome vale para todos os códigos com aquele nome. | corrigido |
| 6 | média | scripts/vendas_core.py | Pedido repetido entre arquivos: valia a leitura mais antiga. Um pedido cancelado depois da varredura completa continuava válido mesmo reaparecendo como cancelado na leitura do que é novo. Agora vale a leitura mais nova. | corrigido |
| 7 | média | scripts/vendas_core.py, scripts/pedidos_bling.py | Rascunho `_recebido.json` deixado na pasta (página recusada ou conversa interrompida) era lido como página de pedidos, derrubava lista e placar e ficava no disco com CPF ou CNPJ. Agora arquivo iniciado por `_` é ignorado na leitura e no status, e a página recusada apaga o rascunho. | corrigido |
| 8 | média | referencias/rotina-diaria.md | As regras da lista contradiziam o script e as skills: citava novos contatos sem resposta como primeiro grupo, dizia que o projeto de entrada traz só parados e falava em lista de exceções do perfil. Alinhei ao que o script faz: retornos combinados, propostas, parados, e não contatar pela aba Clientes. | corrigido |
| 9 | média | scripts/lista_diaria.py (escopo do blueprint) | O projeto de 30 dias do blueprint cobre novos contatos. A lista não tem regra própria para eles: um novo contato só aparece se foi registrado na base com data de próximo contato, e entra como retorno combinado. Falta decidir a regra ou tirar a promessa. | pendente |
| 10 | média | referencias/perfil-da-empresa.md | O campo de clientes que não entram na lista era texto livre que nenhum script lê. Um dono poderia escrever nomes ali e eles continuariam na lista. Acrescentei que só vale a marcação nao_contatar = sim na aba Clientes. | corrigido |
| 11 | média | .claude/skills/pos-reuniao/SKILL.md | O registro da reunião na base levava o modelo L6 ou C5 no campo mensagem antes de a mensagem de acompanhamento ser enviada. Era registrar um fato que ainda não aconteceu. Tirei a opção desse comando. O envio é registrado depois, com o enviei. | corrigido |
| 12 | média | .claude/agents/leitor-de-reunioes.md | O texto limpo da transcrição era gravado em `/tmp`, fora da pasta da empresa (contra a regra de dados do CLAUDE.md) e em caminho que não existe no Windows. Passou para `saidas/reuniao-limpa.txt`. Resto: essa cópia fica em `saidas/` até a próxima leitura. Quem apaga faz parte da pendência A10. | corrigido |
| 13 | média | .claude/skills/semana/SKILL.md | O comando do placar não tinha `--saida`. O script gravava `placar-AAAA-MM.json` na raiz do projeto. Acrescentei o caminho em `saidas/`. | corrigido |
| 14 | média | skills ajuda, preparar-reuniao, pos-reuniao, semana, mensagem | Modelos de resposta maiores que o limite de 25 linhas do guia de interação: ajuda 36 linhas, preparar-reuniao 31, pos-reuniao 28, semana 28, e cinco mensagens de uma vez dão cerca de 32. Falta decidir se o limite sobe ou se os modelos encolhem. | pendente |
| 15 | média | scripts/pedidos_bling.py (conferir) | A página inteira é recusada se um único pedido vier sem código de cliente. Se a conta real tiver pedido assim, a leitura nunca fecha. Não mudei porque depende de ver dado real. | pendente |
| 16 | média | todos os comandos (`python3`) e fuso horário | Em Windows o comando `python3` pode não existir e a base de fusos (tzdata) não vem instalada. Sem ela, os scripts usam o horário fixo de Brasília e a agenda lê eventos de outros fusos como Brasília, com aviso. Simulei a falta da base de fusos aqui. O computador real precisa ser conferido no passo 1 do checklist. | pendente |
| 17 | baixa | .claude/skills/bom-dia/SKILL.md | Não havia caso para o primeiro uso, sem pedidos lidos, e o comando do para saber hoje quebrava quando não havia cliente com reunião. Acrescentei o caso e a instrução de tirar a opção. | corrigido |
| 18 | baixa | scripts/registrar_contato.py | O aviso de cliente marcado como não contatar só reconhecia a palavra sim. A lista aceita também s, x e trata valor estranho como sim. Igualei. | corrigido |
| 19 | baixa | scripts/placar.py | O placar de mês que ainda não terminou saía sem aviso. Agora sai com aviso de números parciais. | corrigido |
| 20 | baixa | scripts/conhecimento.py | Linha de ficha editada à mão com data impossível derrubava a consulta de pendências de todos os clientes. Agora a linha é ignorada. | corrigido |
| 21 | baixa | CLAUDE.md | A tabela dizia que só o script grava em `dados/pedidos/`, mas a skill manda o agente gravar o rascunho da página ali. Ajustei a linha. | corrigido |
| 22 | baixa | scripts/lista_diaria.py | Concordância nos avisos de data futura (1 pedido não entraram). Corrigida. | corrigido |
| 23 | baixa | implantacao/ensaio.md | Número de testes atualizado de 115 para 130. | corrigido |
| 24 | baixa | pacote | Pastas `__pycache__` dentro do pacote, com caminho da máquina de construção. Removidas. Voltam a aparecer a cada rodada de teste: apagar antes de copiar para o cliente. | corrigido |
| 25 | baixa | scripts (saídas) | Mensagens de argumento inválido do Python saem em inglês (invalid choice, expected one argument). Concordância ruim em contagens (1 clientes, 1 cancelados, 1 linhas). Erros citam nome de script. O agente traduz, mas o texto bruto não serve para o vendedor. | pendente |
| 26 | baixa | scripts/transcricao.py | Falante com aspas no nome não é reconhecido. Arquivo binário com extensão txt é lido como texto. A orientação para transcrição média (pode ler direto) diverge da skill (não leia na conversa). | pendente |
| 27 | baixa | scripts/pedidos_bling.py | Varredura completa interrompida deixa páginas novas e antigas misturadas até ser refeita. A lista segue com aviso, mas pode faltar pedido antigo. | pendente |
| 28 | baixa | .claude/agents/*.md | Os subagentes não gravam nada só por instrução: os dois têm a ferramenta Bash. | pendente |
| 29 | baixa | referencias/interacao.md (diálogo 2) | O agente afirma que a cliente concordou em gravar antes de perguntar se pode ler o arquivo. | pendente |
| 30 | baixa | .claude/skills/placar/SKILL.md | O formato pede a data da partida em DD/MM/AAAA, mas o arquivo de partida gerado pelo checklist guarda só o mês. A data está na seção 9 da ficha. | pendente |

### Arquivos alterados por mim

- Scripts: `vendas_core.py`, `lista_diaria.py`, `registrar_contato.py`, `pedidos_bling.py`, `conhecimento.py`, `resumo_periodo.py`, `placar.py`.
- Testes: `testes/test_revisao.py` (novo), `testes/test_vendas.py` (id de mentira), `testes/test_coerencia.py` (caminho novo permitido).
- Instruções: `CLAUDE.md`, skills `bom-dia`, `pos-reuniao` e `semana`, subagente `leitor-de-reunioes`, `referencias/rotina-diaria.md`, `referencias/perfil-da-empresa.md`, `implantacao/ensaio.md`.
- Não mexi em `implantacao/pendencias.md`. Os itens pendentes desta revisão ainda precisam entrar lá.

### O que conferi e não achei defeito

- Limites: nenhuma skill manda enviar mensagem, agendar disparo, rodar sozinho ou prometer venda. Toda gravação na base, nas fichas, nos aprendizados e na agenda passa por mostrar e esperar o sim. A única gravação sem sim é o controle do para saber hoje, como aprovado.
- Bling: as instruções usam só listar pedidos e, a pedido, ver um pedido. O guia de implantação usa duas consultas de leitura para mapear situações. Nenhuma instrução usa ferramenta de escrita. Os parâmetros que o script entrega (dataInicial, dataFinal, fields, limite, pagina, idVendedor, idLoja) existem com esses nomes no conector real, cujo esquema eu li sem fazer nenhuma chamada.
- Opções de script: todas as opções citadas nas skills, nos subagentes e nas referências existem na ajuda dos scripts.
- Números entre arquivos: 60 dias de parado e de ativo, 15 dias de intervalo, 15 contatos por dia, 3 tentativas, 7 dias de proposta, 11 skills, 2 subagentes, 6 referências e 9 scripts batem em todos os arquivos.
- Dados reais: fora o item 3, o pacote só tem nomes fictícios (Serra Clara, Empório Aurora, Cliente 001 a 120), telefones com DDD 00, endereços exemplo.invalid e documentos de mentira nos testes. Nenhum arquivo traz instrução estranha ao produto, chamada de rede ou credencial.

## Testes adversariais

Feitos em cópias em `/tmp/rev/`, com um script auxiliar meu que monta a base e as páginas e procura rastro de erro e número de documento em toda saída.

| Caso | Resultado |
|---|---|
| Base vazia e nenhum pedido baixado | Status diz que os pedidos ainda não foram lidos. Lista e placar com pedidos param com: a pasta não tem arquivos de pedidos. Resumo do dia, pendências e para saber hoje devolvem zeros e listas vazias. Placar sem pedidos sai com não medido e o motivo. |
| Pasta de pedidos vazia | Mesma mensagem clara em lista, placar e histórico de cliente. |
| Página JSON corrompida | Mensagem com o nome do arquivo e a linha do problema. Rascunho corrompido: antes da correção ficava na pasta e quebrava a lista. Depois, é apagado e ignorado. |
| Página com tipos errados (data como número, total como lista, item que não é pedido, sem data) | Recusa com a posição do item. Total vazio é lido como R$ 0,00 com aviso. |
| Arquivo de controle corrompido | Mensagem pedindo para chamar a Lumina e dizendo como recomeçar. |
| Base que não é planilha, base ausente, aba faltando, Config com texto | Quatro mensagens claras, cada uma dizendo o que corrigir. |
| Contato com nao_contatar | Fora da lista mesmo com retorno para hoje. O registro avisa. Depois das correções: também fora do resumo do dia e fora da lista quando marcado só pelo nome com nome repetido. |
| Retorno combinado para hoje | Primeiro da lista, com a frase retorno combinado para hoje, e ignora o intervalo mínimo. |
| Data de contato no futuro | O registro recusa: registre só contatos já feitos. Linha futura digitada na planilha é desconsiderada com aviso. Pedido com data futura também. |
| Mês sem nenhum pedido | Zeros e não medido com motivo, mais o aviso de que não há pedido válido no mês. Mês inválido e mês em curso tratados. |
| Transcrição vazia | O arquivo está vazio. Legenda sem falas, áudio e arquivo inexistente também têm mensagem própria. |
| Transcrição com 21.450 palavras | Classificada como longa, com a orientação de passar ao leitor de reuniões. O texto limpo foi gravado inteiro em arquivo. |
| Agenda com outros fusos | UTC e Manaus convertidos para 10:00 de Brasília. Lisboa 02:00 do dia 4 aparece às 23:00 do dia 3. Fuso do Outlook reconhecido. Fuso desconhecido lido como Brasília com aviso. Cancelado fica de fora com contagem. Semanal aparece no dia certo. Arquivo que não é agenda e horário inválido têm mensagem. |
| Nome com acento e aspas | Empório "São João" & Cia D'Ávila passa inteiro por lista, registro, histórico, ficha e busca. Na ficha a barra vertical vira barra comum e o nome do arquivo é limpo. Tentativa de caminho com ../ no nome ou no código não sai da pasta. |
| Leitura incremental, página vazia, coleta interrompida, loja zero, limite 500 | Todos tratados. Achou o defeito do pedido cancelado depois (item 6). |
| Ficha de cliente: opinião do agente, dado sensível, prazo impossível, código inexistente, resolver duas vezes | Todos recusados com mensagem. A opção agente não existe. |
| CPF e CNPJ em toda saída | Nenhuma saída de lista, placar, resumo, estado ou página conferida trouxe documento. Os scripts de gravação aceitavam documento ditado (item 4), agora recusam. |

## Conferência manual dos números

Caso montado por mim: 4 clientes, 11 pedidos (9 válidos, 1 cancelado, 1 em situação fora da Config), 3 contatos. Hoje: 03/12/2026. Placar: novembro de 2026. As contas da coluna do meio foram feitas em Python, em script separado, sem importar nada do projeto.

Pedidos: Loja A (201, empresa) em 10/03, 15/06 e 20/09. Cliente B (202, pessoa física) em 01/08, 05/09 e 18/11. Cliente C (203, pessoa física) em 01/07 e um cancelado em 20/11. Loja D (204, empresa) em 10/10, 28/11 e um em situação 21 em 30/11. Contatos: A em 10/11 sem resposta, B em 05/11 com resposta, D em 25/11 com resposta e retorno para 02/12.

| Número | Minha conta | Saída do script |
|---|---|---|
| Lista, 1º: Loja D, retorno vencido | 1 dia de atraso, 5 dias sem pedido, 2 compras, R$ 2.200,00 na janela | igual |
| Lista, 2º: Loja A, cliente parado | 74 dias sem pedido, 3 compras, R$ 1.800,50 na janela, 1 contato sem resposta | igual |
| Fora pelo recorte | 1 (Cliente C: 1 compra, pessoa física, 155 dias) | 1 |
| Cliente B fora da lista | 15 dias sem pedido, não está parado | não aparece |
| Clientes ativos em 30/11 | 2 (B e D) | 2 |
| Clientes que compraram em novembro | 2 (B e D) | 2 |
| Frequência: pedidos por cliente ativo em 12 meses | 5 dividido por 2 = 2,5 | 2,5 |
| Intervalo mediano entre pedidos | mediana de 35, 49 e 74 = 49 dias | 49 |
| Clientes reativados | 1 (B: 61 dias sem pedido no contato, pedido 13 dias depois) | 1, com os mesmos 61 e 13 |
| Contatos no mês e taxa de resposta | 3 contatos, 2 de 3 = 66,7% | 3 e 66,7% |
| Recompra | 3 de 4 = 75% | 75% |

Leitura dos pedidos: 11 lidos, 9 válidos, 1 cancelado, 1 que não contou por situação fora da Config, com aviso. Tudo bateu.

## Primeiro dia em uma empresa nova

Li as skills como o agente, com a base vazia, nenhum pedido baixado e a ficha ainda com PREENCHER.

1. Bom dia. A ficha sem nome faz o agente perguntar como chamar a pessoa. Sem a seção 11 preenchida, só lista, mensagens, registro e placar ficam ligados, e a resposta sai sem agenda, sem fichas e sem para saber hoje. O status dos pedidos diz que nunca foram lidos. A skill não tinha esse caso e eu acrescentei: o vendedor vê a saudação, uma linha de atenção e a opção de ler os pedidos do Bling.
2. Quem eu contato hoje. A skill manda atualizar os pedidos antes. O plano pede a varredura de 12 meses e avisa que leva alguns minutos. Com o Bling desconectado, o vendedor vê: não consegui ler o Bling agora, e o que fazer.
3. Registro e placar funcionam com a base vazia. O placar sem medição de partida sai sem comparação e diz isso.
4. O que o vendedor veria e o pacote não controla: os pedidos de aprovação de comando do Claude Code (item 1) e a demora e o custo da primeira varredura (item 2). O checklist já manda fazer a primeira leitura com a Lumina presente. O vendedor não deveria passar por isso sozinho.

## Riscos que só um teste com vendedor real resolve

- O agente segue as skills como estão escritas? Nenhuma conversa foi rodada com um modelo nesta revisão. Li as instruções e testei os scripts.
- Cópia das páginas do Bling pelo agente: custo no plano, tempo e fidelidade dos valores copiados (item 2). Sugestão de medida no piloto: comparar a soma dos totais de uma página com o Bling.
- Pedidos de aprovação de comando e bloqueio real das ferramentas de escrita do Bling na configuração (item 1).
- Computador do cliente: comando `python3` no Windows, base de fusos, planilha aberta no Excel na hora de gravar, acentos no terminal.
- Conta real do Bling: pedido sem cliente (item 15), situações de cada conta, intervalo de 365 dias, filtros por vendedor e por loja.
- As respostas cabem em uma tela no aplicativo usado pelo vendedor? Quatro modelos passam de 25 linhas (item 14).
- O vendedor mantém o registro diário? Sem registro, a lista repete nomes e reativados e taxa de resposta ficam baixos.
- O vendedor marca nao_contatar na planilha quando o cliente pede? O agente só orienta. Enquanto ele não marca, a proteção é a etapa Encerrado.
- Consentimento de gravação e guarda das transcrições, inclusive a cópia limpa em `saidas/` (pendência A10).
- Conector de agenda e criação de evento com confirmação um por um: não testados.
- Transcrições reais (Meet, Teams, Zoom, celular) e leitura de arquivos do Word sem a biblioteca python-docx.
- Tempo real da rotina e das horas de implantação, que o blueprint trata como premissa.

## O que não consegui verificar

- Chamada real ao Bling: não fiz nenhuma. Li só o esquema da consulta de pedidos para conferir os nomes dos parâmetros.
- Comportamento do agente em conversa, disparo das skills pela descrição e uso dos subagentes.
- Windows e macOS, Excel aberto, conector de agenda, conector de Drive.
- Se a amostra em `/home/claude/build/testes/pedidos-amostra.json` é mesmo de conta real. Tratei como se fosse.
