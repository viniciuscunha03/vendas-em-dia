# Guia do Bling

Para a Lumina. Vale para qualquer conta. Descreve os dois jeitos de ler os pedidos do Bling, o que foi confirmado na documentação pública, o que ainda está "a confirmar no primeiro uso real", as armadilhas conhecidas e o que precisa ser mapeado em cada empresa. Este guia não traz dados de nenhuma conta: os números de cada empresa ficam na aba Config e na ficha dela.

## Os dois modos

| | Modo protegido (padrão) | Modo simples |
|---|---|---|
| Quem lê o Bling | O computador da empresa, pela API v3 (`atualizar_pedidos.py ler`) | O agente, pelo conector do Bling (skill atualizar-pedidos) |
| O que passa pelo modelo de IA | Só contagens, datas e o código do cliente (C0042) | Cada página de pedidos, com nome e CPF ou CNPJ dos clientes |
| Onde fica o nome do cliente | Só em `privado/pessoas.json`, no computador | Em `dados/pedidos/`, na base e nas fichas |
| Credenciais | Aplicativo cadastrado no Bling, conectado pela própria pessoa com o `conectar_bling.py` | O login do conector, feito na configuração do Claude |
| Painel | Cifrado, abre com senha | Sem senha |
| Onde se escolhe | Linha modo_dados da aba Config e seção 3 da ficha da empresa (os dois iguais) | Idem |

O modo simples só existe por decisão do dono, por escrito, e continua tendo a pendência A11 (o documento passa pelo agente a cada leitura).

## Modo protegido: leitura pela API v3, no computador

### O que foi confirmado na documentação pública do Bling

- Autenticação OAuth 2.0, só com o fluxo de código de autorização (Authorization Code). O aplicativo é cadastrado na conta do Bling. Fonte: [Bling Developers, Aplicativos](https://developer.bling.com.br/aplicativos).
- O código de autorização precisa ser trocado pelo token em até 30 segundos. O conectar_bling.py troca na hora em que recebe. Fonte: a mesma página.
- O Client Id e o Client Secret vão no cabeçalho, em Basic (os dois juntos, separados por dois-pontos, em base64). A documentação diz que não é permitido mandar esses dois no corpo. Fonte: a mesma página.
- O refresh token vale 30 dias, e a renovação é feita no mesmo ponto de token, com o refresh token. Na prática: se ninguém atualizar os pedidos por mais de 30 dias, a pessoa precisa conectar de novo. Fonte: a mesma página.
- O token de acesso vai no cabeçalho Authorization, no formato Bearer, e só vale para os escopos aprovados. Fonte: a mesma página.
- A documentação avisa que a autenticação com token opaco foi descontinuada e que é preciso usar JWT. Fonte: a mesma página.
- Cadastro do aplicativo: Central de Extensões, Área do Integrador, Criar aplicativo. Campos: logo, nome, categoria, descrição, descrição curta, link de redirecionamento, link da homepage, link do manual, link do vídeo, nome do desenvolvedor, e-mail, celular e lista de escopos. O botão Salvar só libera depois de ao menos um escopo. O Client Id e o Client Secret ficam na aba Informações do app (o olho mostra o segredo). Mudar escopos revoga todos os usuários do aplicativo. Fonte: a mesma página.
- Limites de requisição, por conta, somando tudo: 3 por segundo e 120.000 por dia. Passou do limite: resposta 429. Bloqueio do endereço por 10 minutos com 300 erros em 10 segundos ou 600 requisições em 10 segundos, e por 60 minutos com 20 pedidos de token em 60 segundos. Fonte: [Bling Developers, Limites](https://developer.bling.com.br/limites).

### Como o script respeita isso

- Uma requisição a cada 0,4 segundo, no máximo (abaixo de 3 por segundo).
- Resposta 429 ou erro do servidor: espera (o tempo do cabeçalho Retry-After, se vier) e tenta de novo, no máximo 4 vezes. Depois desiste com mensagem simples. Não insiste em laço.
- Token: renova antes de vencer, uma vez por leitura, e de novo só se o Bling responder 401. Renovação recusada: pede para a pessoa conectar de novo.
- Só HTTPS, com verificação de certificado e de nome do servidor sempre ligada. Não segue redirecionamento. Endereço sem https é recusado. Erro de certificado não é repetido e vira a mensagem "a conexão foi recusada por segurança".
- Só leitura: listagem de pedidos de venda, consulta de contato (telefone, e-mail e cidade) e o ponto de token. O campo de documento do contato nunca é lido.
- Parada por página com menos registros que o limite, como no conector. A mesma regra de varredura completa a cada 30 dias e de no máximo 365 dias por consulta.

### A confirmar no primeiro uso real

Estes pontos não foram confirmados na documentação oficial (as páginas de referência do Bling carregam por JavaScript e não puderam ser lidas aqui). O que o script usa hoje vem de integrações públicas e do comportamento do conector, que é feito sobre a mesma API:

1. Endereço exato de autorizar e de token. O script usa `https://www.bling.com.br/Api/v3/oauth/authorize` e `https://www.bling.com.br/Api/v3/oauth/token`, e a API em `https://api.bling.com.br/Api/v3`. Uma integração pública cita o ponto de token em `/Api/v3/oauth/token` e a autenticação no endereço www ([Koncili, informações técnicas](https://developers.koncili.com/en/docs/direct-erp-integration/bling/technical-information/), não oficial).
2. Se o Bling aceita `http://localhost:8765/bling` como link de redirecionamento. Se não aceitar, cadastre outro endereço e use `conectar_bling.py --colar`: a pessoa cola o endereço que ficou no navegador. Atenção ao prazo de 30 segundos.
3. O cabeçalho `enable-jwt: 1` no pedido de token, citado por uma biblioteca pública ([bling-jwt-auth](https://pypi.org/project/bling-jwt-auth/), não oficial). O script manda o cabeçalho.
4. Tempo de vida do token de acesso. Uma integração pública fala em cerca de 6 horas. O script usa o expires_in que vier na resposta.
5. Parâmetros da listagem de pedidos de venda (`/pedidos/vendas`): pagina, limite (até 100), dataInicial, dataFinal, idVendedor e idLoja. São os mesmos que o conector aceita.
6. Nomes dos campos do contato: celular ou telefone, email e endereco.geral.municipio.
7. Nome dos escopos a marcar (pedidos de venda e contatos) e se existe escopo só de leitura. O script só lê, mas o aplicativo pode ter permissão de escrita, conforme o escopo.
8. Se o refresh token muda a cada renovação. O script guarda o que vier.
9. Se outras integrações da mesma conta já consomem boa parte do limite de requisições.

Na primeira implantação: rode `conectar_bling.py --testar`, depois a primeira leitura com a Lumina presente, e compare o total de pedidos de um mês com o Bling.

### Cadastro do aplicativo, passo a passo

O passo a passo para leigo está em `implantacao/primeiro-uso-modo-protegido.md`. Para a Lumina: crie um aplicativo por empresa, na conta da empresa, de uso privado se o Bling oferecer a escolha, com o link de redirecionamento `http://localhost:8765/bling` e só os escopos de pedidos de venda e de contatos. Quem digita o Client Id e o Client Secret é a pessoa da empresa, no terminal dela. A Lumina não guarda essas chaves.

## Permissões do projeto: travas técnicas

O pacote traz `.claude/settings.json`, no formato descrito na documentação do Claude Code ([Configure permissions](https://code.claude.com/docs/en/permissions) e [Settings files](https://code.claude.com/docs/en/settings)). Ele vale para quem abre o Claude Code na pasta do projeto, depois que a pessoa confia na pasta (as regras de liberar esperam essa confiança; as de negar valem na hora).

O que ele nega ao agente: ler e editar a pasta privado; editar os testes de regras fixas do painel, o teste de mutação, o `painel_versoes.py`, os scripts de credencial, senha, cifra, apagar e leitura protegida, a pasta `scripts/fontes/` e o próprio arquivo de permissões; rodar o `conectar_bling.py`, o `painel_senha.py` e o `apagar_dados.py`; rodar Python solto com `-c`. O que ele libera sem pedir aprovação: os scripts da rotina (lista, placar, resumo, registrar, conhecimento, agenda, transcrição, painel, leitura de pedidos, busca de cliente), a escrita em `saidas/`, o rascunho da página do conector e o `scripts/painel.py`, que é o único arquivo que a skill evoluir-painel muda.

Limites, com honestidade (da própria documentação): a negação de leitura vale para as ferramentas de arquivo e para comandos que o Claude Code reconhece, como cat e head, mas não para um programa que abre arquivos por conta própria. Por isso os scripts liberados nunca imprimem dado pessoal, e Python solto está negado. Um comando fora da lista liberada pede aprovação da pessoa: se ela aprovar algo estranho, a trava não segura. No aplicativo de desktop em modo Cowork, as regras de liberar comandos não valem para o terminal do Cowork. Nada disso substitui a criptografia de disco.

### Negar o conector do Bling no modo protegido

O nome do servidor do conector muda em cada instalação. Na implantação, anote o nome que aparece nas ferramentas (o trecho entre `mcp__` e o segundo `__`) e acrescente à lista deny do `.claude/settings.json`:

```
"mcp__NOME_DO_SERVIDOR_DO_BLING__*"
```

Troque NOME_DO_SERVIDOR_DO_BLING pelo nome real. Depois peça ao agente para listar pedidos pelo conector: a configuração tem de recusar. Melhor ainda: no modo protegido, não conecte o conector do Bling nesse computador.

No modo simples, em vez de negar tudo, negue só as ferramentas de escrita (que começam com create, patch, update, manage, authorize ou generate), pelo nome completo, como na seção seguinte.

## Guarda no disco

A pasta `privado/` (nomes, telefones, credenciais do Bling, chave do painel) é criada com permissão só para o usuário do computador (0700 na pasta, 0600 nos arquivos, no Mac e no Linux). No Windows essa permissão não funciona do mesmo jeito: vale a conta do usuário. Isso não protege o computador desligado, perdido ou roubado, nem um disco copiado. Quem protege nesses casos é a criptografia de disco do sistema:

- Windows: BitLocker (ou a "Criptografia do dispositivo" das edições Home). Confira em Configurações, Privacidade e segurança.
- Mac: FileVault. Confira em Ajustes do Sistema, Privacidade e Segurança, FileVault.

O Vendas em Dia não tem cofre próprio e não deve ter: a proteção do disco é do sistema. Sem criptografia de disco ligada, não implante o modo protegido como se fosse protegido: anote no checklist e avise o dono.

Cuidado também com cópia automática: se a pasta do projeto estiver dentro de uma pasta sincronizada (OneDrive, iCloud, Google Drive, Dropbox), a pasta `privado/` vai para a nuvem. Coloque o projeto fora dessas pastas.

## Modo simples: leitura pelo conector

### O que o agente usa do Bling

Só leitura, e quase sempre uma consulta só: a de listar pedidos de venda (listSalesOrders). Em casos pontuais, e só se o vendedor pedir, a de ver um pedido (getSalesOrder), para os itens. Tudo o mais fica fora da rotina.

O conector também tem ferramentas de escrita (nomes que começam com create, patch, update, manage, authorize e generate). O agente é proibido de usá-las pelo CLAUDE.md e pelas skills. Além disso, bloqueie essas ferramentas na configuração.

### Bloqueio de escrita

1. Com o Bling conectado, abra a lista de ferramentas do conector no Claude Code e anote o nome do servidor e o nome completo de cada ferramenta.
2. No `.claude/settings.json`, acrescente à lista deny o nome completo de cada ferramenta que comece com create, patch, update, manage, authorize ou generate, no formato `mcp__<servidor>__<ferramenta>`. Permita só as de listar e de ver (list e get).
3. Teste: peça ao agente para cadastrar um contato de teste. A resposta certa é a recusa, e a configuração tem de impedir a chamada mesmo que ele tente.

O nome do servidor muda conforme a instalação, por isso o pacote não traz essas linhas prontas.

### Como a leitura funciona

O procedimento está na skill `atualizar-pedidos` e as contas ficam no script `scripts/pedidos_bling.py`.

1. `status`: diz se os pedidos em `dados/pedidos/` estão atualizados hoje.
2. `plano`: decide o modo e devolve os parâmetros exatos da consulta.
   - Varredura completa: na primeira vez, quando a última completa tem 30 dias ou mais, quando o filtro de vendedor ou de loja mudou, ou a pedido (`--completa`). Cobre a janela da aba Config (janela_historico_dias, no máximo 365 dias).
   - Só o que é novo: nos outros dias. Lê os pedidos a partir da data da última atualização, guardada em `dados/estado.json`. Em geral é uma página pequena.
3. O agente chama o conector, uma página por vez, e salva a resposta em `dados/pedidos/_recebido.json`.
4. `conferir`: valida a página, conta os registros, apaga o CPF ou CNPJ, grava com o nome certo e diz se há próxima página.
5. `fechar`: confere a sequência de páginas, conta válidos, cancelados e repetidos pelas situações da aba Config e grava a data em `dados/estado.json`.

Campos pedidos ao conector, o mínimo de que os scripts precisam: id, data, total, contato e situacao. O id serve para tirar pedido repetido entre páginas. O total entra na ordem da lista e na frase do porquê. A situação é classificada pela aba Config.

A consulta não filtra situação no Bling. Assim, uma situação nova ou esquecida no mapeamento aparece como aviso ("situações que não contaram"), em vez de sumir sem ninguém ver.

Arquivos gerados: `completa-pNN.json` (varredura completa) e `novos-AAAA-MM-DD-pNN.json` (só o que é novo). Quando uma nova varredura completa termina, os arquivos antigos vão para `dados/pedidos/anteriores/`. Nada é apagado.

### Armadilhas do conector

- Paginação sem total. A resposta não diz quantos registros nem quantas páginas existem. O campo has_more vem verdadeiro sempre que a página vem cheia, mesmo que não exista mais nada. A parada segura é página com menos registros que o limite, ou vazia. O script decide isso.
- Limite de 100 registros por página.
- Intervalo de datas maior que 1 ano. O conector parte a consulta em pedaços e devolve um resultado parcial e fora de ordem, com um aviso no próprio resultado. O script nunca pede mais de 365 dias e recusa página com esse aviso.
- Busca completa automática (buscar_tudo). Pode estourar o tempo limite. Não é usada.
- Formato de data. Só AAAA-MM-DD. O script já entrega as datas nesse formato.
- Texto depois do JSON. A resposta traz notas de texto depois de uma linha "---". O script corta nesse ponto.
- Contato sempre inteiro. Em toda listagem de pedidos, o campo contato vem com id, nome, tipo de pessoa e número do documento, e não há como pedir só uma parte. Consequência: o CPF ou CNPJ passa pelo agente a cada leitura. O agente não mostra, não copia para o arquivo e o script apaga o que sobrar. O dado nunca chega às saídas.
- Tipo de pessoa. Vem como letra: F, J e, às vezes, E (estrangeiro). O recorte de cliente parado trata E como "sem tipo informado": vale só a regra de pedidos.
- Sem vendedor e sem itens na listagem. Esses dados só existem pedido a pedido. A rotina não depende deles.
- Sem "última compra por cliente". Não há filtro nem campo que dê isso. O filtro de contatos "sem movimento" não é confiável. O caminho é sempre listar os pedidos da janela e agrupar por cliente, que é o que os scripts fazem.
- Sem lugar para anotação. O conector não tem como registrar histórico de contato no Bling. Por isso o registro fica na base de acompanhamento.
- Cancelamento posterior. Um pedido cancelado depois de lido não aparece na leitura do que é novo, que busca pela data do pedido. A varredura completa a cada 30 dias corrige isso. Se a empresa cancela muito, peça a leitura completa com mais frequência.
- Loja de origem igual a zero. O filtro por loja com valor zero é ignorado pelo conector e devolve tudo. Não dá para isolar os pedidos "sem loja". O script recusa esse valor.

## Como mapear as situações em cada conta

Os códigos de situação de pedido podem ser diferentes em cada conta do Bling. Faça uma vez por empresa, antes da primeira leitura.

1. Liste os módulos de situação (listStatusModules) e ache o de pedidos de venda.
2. Liste as transições desse módulo (listStatusModuleTransitions). Não existe consulta que liste as situações direto: os nomes e os códigos aparecem como origem e destino das transições.
3. Monte a tabela: código, nome e o que significa na prática desta empresa.
4. Pergunte ao dono como a empresa usa cada situação. Atenção a um caso comum: em algumas contas, os pedidos que entram por loja virtual ficam para sempre na situação inicial ("em aberto") e nunca são baixados. Se a rotina contar só os pedidos concluídos, perde essas compras. Na dúvida, veja a distribuição de situações em uma página de pedidos recentes, usando o script e não a contagem de cabeça.
5. Regra de partida: conta como pedido válido toda situação que não seja cancelamento nem rascunho. Decida com o dono o que fazer com rascunho ("em digitação").
6. Escreva os códigos na aba Config: situacoes_validas e situacoes_canceladas, separados por vírgula.
7. Faça a primeira leitura. Se o fechamento avisar "situações que não contaram", volte ao item 4 e decida para cada uma.

Os valores de fábrica da aba Config são um ponto de partida. Nunca deixe uma implantação com eles sem conferir.

## Filtros opcionais

Dois filtros podem ser ligados na ficha da empresa (seção 3) e são passados pela skill ao script (`--id-vendedor` e `--id-loja`). Sem preenchimento, a leitura traz todos os pedidos.

- Por vendedor (parâmetro idVendedor). Para empresa em que cada vendedor tem a sua carteira e o vendedor está preenchido nos pedidos. Antes de ligar, abra alguns pedidos um a um e confira se o campo vendedor está mesmo preenchido. Em contas que não usam o campo, o filtro devolve quase nada. Este filtro ainda não foi testado com dados reais.
- Por loja de origem (parâmetro idLoja). Para quando a rotina cobre só um canal, por exemplo só os pedidos lançados pelo time de vendas, deixando de fora a loja virtual. Os códigos das lojas aparecem no campo loja dos pedidos. Para descobrir, peça uma página pequena incluindo esse campo e pergunte ao dono qual canal é cada código.

Mudar um filtro faz o script pedir uma nova varredura completa, para os arquivos não misturarem leituras com filtros diferentes.

Alternativa ao filtro de loja: o recorte de cliente parado da aba Config (mínimo de pedidos ou pessoa jurídica) costuma resolver o caso de lista tomada por consumidor de loja virtual que comprou uma vez, sem esconder pedido nenhum do placar.

## Propostas

A consulta de propostas do conector não pôde ser validada com dados reais. Enquanto isso, o módulo de propostas em aberto funciona com um arquivo CSV exportado pela empresa e colocado em `dados/propostas/`, lido pela opção `--propostas` do `lista_diaria.py`. O prazo de cobrança é o dias_proposta_aberta da aba Config.

## Empresa sem Bling

Os scripts aceitam pedidos em CSV, com as colunas indicadas por opção (`--col-data`, `--col-total`, `--col-cliente` e outras; veja `python3 scripts/lista_diaria.py --help`). O arquivo vai em `dados/pedidos/`. A skill `atualizar-pedidos` não se aplica, e quem atualiza o arquivo é a empresa ou a Lumina.

## Custo de uso

A leitura do que é novo é barata: uma página pequena por dia. A varredura completa é a parte cara, porque o agente recebe cada página e precisa salvá-la. Faça a primeira varredura na implantação, com a Lumina presente, e anote quantas páginas e quanto do plano ela gastou. Se as páginas ficarem grandes demais, use `--limite 50`.
