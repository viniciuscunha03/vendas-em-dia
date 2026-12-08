# LGPD e segurança no Vendas em Dia

> **ESTE DOCUMENTO NÃO É PARECER JURÍDICO.** Foi escrito pela equipe que montou o produto, para organizar o assunto. Ele precisa ser revisado por advogado antes de servir de base para contrato, política de privacidade ou qualquer decisão. As citações de lei foram conferidas nas fontes oficiais indicadas, na data de 03/12/2026, mas a interpretação delas é tarefa do advogado.

Para a Lumina e para o dono da empresa cliente. Diz que dado vai para onde em cada modo, quem provavelmente faz o quê, o que ainda passa pelo modelo de IA, o que foi feito para proteger, o que o contrato precisa tratar e o que fazer num incidente.

## 1. Mapa de dados

"Dado de cliente" aqui é dado das pessoas e empresas que compram da empresa cliente: nome, telefone, e-mail, cidade, documento (CPF ou CNPJ), pedidos e o que foi conversado.

| Dado | Modo protegido (padrão) | Modo simples |
|---|---|---|
| Nome, telefone, e-mail, cidade | Lidos do Bling pelo computador. Ficam só em `privado/pessoas.json`. Aparecem só no painel cifrado, aberto com senha | Lidos pelo agente, pelo conector. Ficam nas páginas de pedidos, na base, nas fichas e no painel sem senha |
| CPF ou CNPJ | Vêm junto com o contato na resposta do Bling, ficam só na memória do computador durante a leitura e não são gravados em lugar nenhum | Passam pelo modelo de IA a cada leitura. Não são gravados: o agente é instruído a não copiar e o script apaga o que sobrar |
| Pedidos (data, valor, situação) | Em `dados/pedidos/`, com o código do cliente (C0042) | Em `dados/pedidos/`, com o código do Bling e o nome |
| Contatos registrados, etapas, combinados | Na base e nas fichas, só com o código | Na base e nas fichas, com o nome |
| O que o vendedor digita na conversa | Passa pelo modelo de IA | Passa pelo modelo de IA |
| Transcrições de reunião (módulo de reuniões) | Desligado por padrão. Se ligado, o texto inteiro passa pelo modelo de IA | Passa pelo modelo de IA |
| Agenda do vendedor (módulo de agenda) | Títulos e participantes passam pelo modelo de IA | Idem |
| Mensagens redigidas | Redigidas com o marcador {nome}. O nome é posto pelo painel, no computador | Redigidas já com o nome |
| Credenciais do Bling | Em `privado/bling-credenciais.json`, digitadas pela própria pessoa no terminal | No conector, configurado no Claude |
| Senha do painel | Não é guardada. Em `privado/painel-chave.json` fica a chave do painel, embrulhada pela senha, e a chave de conteúdo | Não há |

Onde cada coisa é processada:

| Lugar | O que vê |
|---|---|
| Computador da empresa | Tudo |
| Modelo de IA (fornecedor do Claude) | No modo protegido: códigos, datas, valores, contagens, o que o vendedor digita, agenda e, se ligado, reuniões. No modo simples: também nome e documento de cada cliente lido |
| Bling (fornecedor do ERP) | Os dados que a empresa já guarda lá. O Vendas em Dia só lê |
| Lumina | Só o que vê no computador do cliente nas visitas de implantação e acompanhamento. Não leva cópia |

## 2. Papéis prováveis

A definição vem da LGPD: controlador é a quem competem as decisões sobre o tratamento, e operador é quem realiza o tratamento em nome do controlador (Lei nº 13.709/2018, art. 5º, incisos VI e VII, [texto no Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)). O operador trata segundo as instruções do controlador (art. 39 da mesma lei).

Leitura provável, a confirmar pelo advogado:

- Empresa cliente: controladora dos dados dos clientes dela. Decide para que usa os dados (retomar contato com quem comprou) e contrata as ferramentas.
- Lumina: operadora, quando configura, implanta e acompanha o sistema no computador da empresa, seguindo as instruções da empresa. Se a Lumina acessar ou guardar dados por conta própria, o papel pode mudar.
- Fornecedor de IA (Anthropic, pelo plano contratado pela empresa): recebe o que passa pelo modelo. O enquadramento depende do contrato e dos termos do plano contratado pela empresa.
- Fornecedor do ERP (Bling): já trata os dados da empresa, pelo contrato próprio entre os dois.

## 3. O que continua passando pelo modelo de IA no modo protegido

Com honestidade, o modo protegido reduz, mas não zera:

1. O que o vendedor digita: se ele escrever "a Dona Maria da Padaria Sol respondeu que volta em janeiro", isso passa pelo modelo. O agente é instruído a registrar só pelo código e a busca de cliente devolve só o código, mas o texto digitado já passou.
2. Transcrições de reunião, se o módulo for ligado: o texto inteiro passa. Por isso vem desligado no modo protegido.
3. Agenda: títulos de eventos, nomes de participantes e locais passam, quando o módulo de agenda está ligado.
4. Texto livre que o vendedor dita para a ficha ou para os aprendizados (combinados, objeções). Os scripts barram CPF, CNPJ e uma lista de assuntos sensíveis, mas não barram um nome escrito no meio do texto.
5. Dados da própria empresa cliente (nome da empresa, condições comerciais, tom de voz).
6. Se alguém aprovar, num pedido de permissão do Claude Code, um comando fora da lista liberada, um programa poderia ler a pasta privado e mostrar o conteúdo. As travas reduzem, mas dependem de a pessoa não aprovar comando estranho.

## 4. Medidas técnicas adotadas

- Separação: no modo protegido, nome, telefone, e-mail e cidade ficam só em `privado/`. O resto do projeto usa o código do cliente. Testes com dados de mentira ("canários") conferem que nenhum desses dados aparece na saída dos scripts, em `dados/`, em `saidas/`, na base ou nas fichas (`testes/test_privacidade.py`).
- Documento (CPF ou CNPJ): não tem campo no formato interno e não é gravado em lugar nenhum. Os scripts de gravação recusam texto com formato de CPF ou CNPJ.
- Leitura do Bling pelo computador, por HTTPS com verificação de certificado sempre ligada, só biblioteca padrão do Python, sem redirecionamento, só leitura.
- Credenciais e senha: digitadas só pela pessoa, no terminal dela, com a digitação escondida. Os scripts recusam rodar sem um terminal de verdade. O agente é instruído a nunca pedir, ler, mostrar ou digitar credencial.
- Painel cifrado: AES-GCM de 256 bits, chave tirada da senha com PBKDF2-SHA256 de 600.000 iterações e sal aleatório. O arquivo do painel tem só o texto cifrado e a tela de senha. Nenhuma cópia em texto claro vai para o disco. Senha errada não mostra nada.
- Travas do Claude Code (`.claude/settings.json`): nega ao agente ler e editar `privado/`, editar os scripts e testes de proteção, rodar os scripts de credencial, senha e exclusão, e rodar Python solto. Limites descritos no guia do Bling, seção "Permissões do projeto".
- Permissão de arquivo: `privado/` com 0700 e arquivos com 0600 (Mac e Linux).
- Criptografia de disco: exigida no checklist (BitLocker ou FileVault). O produto não tem cofre próprio.
- Exclusão: `apagar_dados.py` para pedido de exclusão de um cliente e para encerramento, sempre com confirmação digitada pela pessoa. Deixa uma marca sem nome (HMAC com sal) para o cliente excluído não voltar na próxima leitura.

O que não foi testado: Windows e Mac de verdade (só Linux), o Bling real, o Safari, o Firefox e o celular abrindo o painel, e o agente seguindo as instruções em conversa real.

## 5. O que o contrato entre Lumina e cliente precisa tratar

1. Papéis: a empresa como controladora e a Lumina como operadora, com as instruções da empresa por escrito (para que, que dados, por quanto tempo).
2. Modo de dados escolhido (protegido ou simples) e, no simples, a ciência por escrito de que nome e documento passam pelo modelo de IA.
3. Módulo de reuniões e de agenda: ligado ou não, e a ciência de que o conteúdo passa pelo modelo.
4. Plano de IA: contratado e pago pela empresa, em nome dela. Quem lê os termos do fornecedor e decide se servem é a empresa, com o advogado.
5. Acesso da Lumina: só nas visitas, no computador da empresa, sem levar cópia. Como isso é registrado.
6. Segurança no computador da empresa: criptografia de disco ligada, usuário com senha, projeto fora de pasta sincronizada, quem tem acesso ao computador.
7. Prazo de guarda dos dados e das transcrições, e o que acontece no fim do contrato (encerramento com `apagar_dados.py` e relatório).
8. Como a empresa atende pedido de um cliente dela (acesso, correção, exclusão) e o prazo.
9. Incidente: quem avisa quem, em quanto tempo, e quem comunica a autoridade e os titulares.
10. Subcontratados da Lumina, se houver.
11. Transferência internacional (ver item 7).

## 6. Procedimento em caso de incidente

Incidente aqui é, por exemplo: computador perdido ou roubado sem criptografia de disco, pasta `privado/` copiada para fora, painel aberto por quem não devia, senha vazada, credencial do Bling exposta, ou dado de cliente que apareceu onde não devia.

1. Conter: trocar a senha do painel (`painel_senha.py`), revogar o aplicativo no Bling (Central de Extensões, Área do Integrador, aplicativo, Revogar usuários) e conectar de novo, trocar a senha do computador e da conta de IA, se for o caso.
2. Registrar: o que aconteceu, quando, quem percebeu, que dados e quantos clientes (o `privado.py situacao` dá a contagem sem mostrar nomes), e o que foi feito.
3. Avisar a empresa cliente na hora, se quem percebeu foi a Lumina.
4. A empresa, como controladora, avalia com o advogado se o incidente pode trazer risco ou dano relevante aos titulares. A LGPD manda o controlador comunicar à autoridade nacional e ao titular o incidente que possa acarretar risco ou dano relevante (art. 48, [texto no Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)). A ANPD informa que essa comunicação deve ser feita em três dias úteis, conforme a Resolução CD/ANPD nº 15/2024 ([página da ANPD](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis)).
5. Depois: levar o caso para `implantacao/pendencias.md`, para o produto aprender.

## 7. Pontos para o advogado revisar

1. Enquadramento de cada parte (empresa, Lumina, fornecedor de IA, Bling), inclusive se a Lumina vira controladora em alguma situação.
2. Base legal para usar o histórico de compras para retomar contato com clientes, e para pessoa física e pessoa jurídica (nome de empresa individual pode identificar pessoa).
3. Transferência internacional: o que passa pelo modelo de IA pode ser processado fora do Brasil. A LGPD só permite transferência internacional nos casos do art. 33 ([texto no Planalto](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)), e a ANPD regulamentou o assunto, com cláusulas-padrão contratuais, na Resolução CD/ANPD nº 19/2024 ([página da ANPD](https://www.gov.br/anpd/pt-br/acesso-a-informacao/institucional/atos-normativos/regulamentacoes_anpd/resolucao-cd-anpd-no-19-de-23-de-agosto-de-2024)). Avaliar os termos do plano de IA contratado, inclusive no modo protegido (o que o vendedor digita ainda passa).
4. Se o modo simples pode ser oferecido, e com que aviso, já que o documento passa pelo modelo a cada leitura.
5. Gravação de reuniões: texto do aviso, consentimento, prazo de guarda e quem apaga.
6. Prazo de guarda dos dados na pasta da empresa e o que a LGPD diz sobre eliminação ao fim do tratamento (art. 16) e sobre o pedido de eliminação do titular (art. 18, inciso VI), mesmo texto no Planalto.
7. Se a marca sem nome do cliente excluído (para ele não voltar na leitura) é aceitável, e por quanto tempo.
8. Registro das operações de tratamento (art. 37) e se a empresa cliente precisa de encarregado.
9. Regras da ANPD para agente de tratamento de pequeno porte, que podem valer para muitas empresas clientes.
10. Texto que a empresa deve ter na política de privacidade para os clientes dela.
11. Responsabilidade em caso de incidente no computador da empresa, que a Lumina não controla.
