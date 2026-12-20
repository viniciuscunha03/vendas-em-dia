# Conectar o Google na conta de teste (passo a passo para o Vini)

Conta de teste: boletobom.boletopago@gmail.com (Gmail comum). Quem faz tudo isto é o Vini, no computador dele. Nenhum agente vê senha, código ou chave. Nada disto entra no repositório: o resultado fica só em `agente-de-vendas/painel-do-vendedor/privado/google-credenciais.json`, que o Git ignora.

O que o painel vai poder fazer depois: ver os eventos da agenda principal, criar e remarcar evento quando você clicar em Salvar (sem convidar o cliente, a menos que você marque) e enviar e-mail quando você clicar em Enviar (com alguns segundos para Desfazer). O painel não lê os seus e-mails.

Tempo: uns 15 minutos na primeira vez. Depois, 1 minuto a cada 7 dias (app em modo de teste vence em 7 dias).

## Parte 1. Criar o projeto no Google (uma vez só)

Os nomes dos botões abaixo podem estar um pouco diferentes na tela do Google (a confirmar na hora).

1. Entre em console.cloud.google.com com a conta de teste.
2. Crie um projeto novo. Nome sugerido: "Vendas em Dia teste".
3. Em "APIs e serviços", ative duas: **Google Calendar API** e **Gmail API**.
4. Em "Google Auth Platform" (ou "Tela de consentimento OAuth"):
   - Público: **Externo**. Status: **Em teste**.
   - Nome do app: "Vendas em Dia teste". E-mail de suporte: a conta de teste.
   - Usuários de teste: acrescente boletobom.boletopago@gmail.com.
   - Escopos (Acesso a dados): acrescente só estes dois:
     - `https://www.googleapis.com/auth/calendar.events.owned`
     - `https://www.googleapis.com/auth/gmail.send`
   - Anote se o console chama algum deles de "sensível" ou "restrito" e me diga (a confirmar: `calendar.events.owned`).
5. Em "Clientes" (ou "Credenciais"), crie um cliente OAuth do tipo **App para computador** (Desktop). O Google mostra o Client Id e o Client Secret. Não copie para lugar nenhum: deixe a janela aberta para a Parte 2.

## Parte 2. Autorizar no seu computador

1. No terminal, dentro da pasta `painel`, rode: `python3 ferramentas/conectar_google.py`
2. Ele pede o Client Id e o Client Secret. Cole cada um; nada aparece na tela.
3. O navegador abre a página do Google. Entre com a conta de teste.
4. O Google avisa que o app não foi verificado. É esperado (o app é seu e está em teste): clique em "Continuar".
5. Marque as duas permissões (agenda e envio de e-mail) e confirme.
6. A página diz "Pronto". Volte ao terminal: ele diz "Pronto. Google conectado."

## Parte 3. Ligar no painel

1. Em `agente-de-vendas/painel-do-vendedor/config/conectores.json`, troque `"agenda": "simulado_google_agenda"` por `"agenda": "google_agenda"`. Para o e-mail, troque `"email": "simulado_gmail"` por `"email": "gmail"`.
2. Abra o painel. Teste nesta ordem, só com dados de teste:
   - a agenda mostra os eventos da conta de teste;
   - marque um retorno de teste e veja no Google Agenda; remarque; clique em Desfazer;
   - envie um e-mail para a própria conta de teste e confira na pasta Enviados; teste também o Desfazer antes de sair.
3. Para voltar ao simulado, desfaça a troca do passo 1.

## A cada 7 dias

Quando o painel avisar que a autorização do Google venceu, rode de novo `python3 ferramentas/conectar_google.py` (Parte 2). É regra do Google para app em teste.

## Desligar

- Neste computador: `python3 ferramentas/conectar_google.py --desconectar`.
- No Google: myaccount.google.com, Segurança, apps com acesso à conta, retire "Vendas em Dia teste".

## O que está confirmado e o que falta confirmar

Confirmado na documentação oficial (consultada em 08/12/2026):
- Endereço de autorização `https://accounts.google.com/o/oauth2/v2/auth`, endereço do token `https://oauth2.googleapis.com/token`, PKCE com `S256`, retorno em `http://127.0.0.1:porta`, Client Secret opcional na troca e na renovação ([Google, OAuth para apps de computador](https://developers.google.com/identity/protocols/oauth2/native-app)).
- `sendUpdates` aceita `all`, `externalOnly` e `none` ao apagar evento ([Google, biblioteca Python da Calendar API](https://developers.google.com/resources/api-libraries/documentation/calendar/v3/python/latest/calendar_v3.events.html)).
- No envio, o campo `raw` é a mensagem inteira em RFC 2822 codificada em base64url, e `threadId` põe a mensagem numa conversa existente; para isso os cabeçalhos `References` e `In-Reply-To` precisam seguir a RFC 2822 e o assunto precisa bater ([Google, recurso users.messages](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages)).
- Autorização de app Externo em teste vence em 7 dias ([Google, público do app](https://support.google.com/cloud/answer/15549945)), como já estava em `conexoes.md`.

A confirmar no primeiro uso real:
- Endereço base da Calendar API (`https://www.googleapis.com/calendar/v3`) e da Gmail API (`https://gmail.googleapis.com/gmail/v1`), o caminho `users/me/messages/send` e os parâmetros `timeMin`, `timeMax`, `singleEvents`, `orderBy`, `maxResults` (máximo) e `pageToken` da listagem; `sendUpdates` ao criar e ao mudar evento. As páginas de referência não abriram nesta rodada.
- Se o Google devolve a autorização de longo prazo (refresh token) sem pedir `access_type=offline`. Se a Parte 2 disser "não devolveu a autorização de longo prazo", é isto.
- Se `calendar.events.owned` mostra os convites recebidos na agenda principal.
- Resposta em conversa existente: hoje o envio usa só o `threadId`, sem `In-Reply-To` e `References` (o painel ainda não lê o e-mail original). Pode chegar como conversa nova na caixa do cliente.
- Nomes exatos dos botões no console do Google.
