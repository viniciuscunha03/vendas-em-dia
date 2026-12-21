# Conexões do Vendas em Dia

Para a Lumina e para quem constrói o painel. Racional de cada adaptador real da camada `conectores/`: Bling, Google Agenda, Gmail, WhatsApp Business e HubSpot. Pesquisa feita em 07/12/2026 nas páginas oficiais listadas em "Fontes". O que não foi confirmado em fonte oficial está marcado "a confirmar". Contexto: `implantacao/lgpd-e-seguranca.md`, `guia-do-bling.md`, `formato-de-pedidos.md`, `como-ligar-uma-fonte-nova.md` e `scripts/fontes/bling_api.py`.

## 1. Quadro geral

| Sistema | Lê | Grava | Autorização | Custo de uso | Risco principal | Fase |
|---|---|---|---|---|---|---|
| Bling (pedidos) | Pedidos de venda, contato do pedido | Nada | OAuth 2.0, aplicativo da conta da empresa | Sem custo de API; limite 3/s e 120.000/dia | CPF/CNPJ vem junto com o contato | Já existe (bling_api) |
| Google Agenda | Eventos do dia e da semana | Evento de retorno ou reunião, por clique | OAuth 2.0 aplicativo de computador, projeto Google da empresa | Sem custo de API | Participantes e títulos com nomes de clientes | 1 (logo após o painel) |
| Gmail | Cabeçalhos das conversas com clientes; corpo só a pedido | Envio de e-mail aprovado pelo vendedor | OAuth 2.0, mesmo projeto Google | Sem custo de API | Escopo de leitura é "restrito" no Google | 1 |
| WhatsApp Business (aplicativo) | Nada | Nada pela API: o painel abre a conversa com texto pronto e o vendedor envia | Nenhuma | Zero | Número do cliente errado ou texto enviado a quem pediu para não ser contatado | 3 |
| WhatsApp (plataforma, Cloud API) | Mensagens recebidas | Mensagens e modelos | Conta Meta + parceiro | Por mensagem entregue, desde 01/10/2026 inclusive a de atendimento | Custo e regras de modelo | Futuro, só se decidido |
| HubSpot | Contatos, empresas, negócios, atividades | Os mesmos, por clique | Chave de serviço (Service Key) da conta | Gratuito com limites duros; Starter pago | Plano gratuito pequeno demais; dados pessoais saem do computador | 4 (por último) |

Pós-reunião (fase 2) não é conexão nova: usa Agenda, Gmail e o registro próprio.

## 2. Desenho da camada de conectores

- `conectores/interfaces.py`: uma interface por tipo (`Pedidos`, `Agenda`, `Email`, `Mensageria`, `CrmExterno`), com métodos pequenos, por exemplo `Agenda.eventos(inicio, fim)` e `Agenda.criar_evento(rascunho)`. Cada método devolve o formato interno do painel, nunca a resposta crua do sistema.
- `conectores/simulados/`: um adaptador por tipo, com dados de mentira, usado em teste, demonstração e enquanto a conexão real não existe.
- `conectores/reais/`: `bling_api`, `google_agenda`, `gmail`, `whatsapp_app`, `hubspot`. Só biblioteca padrão do Python, HTTPS com verificação de certificado sempre ligada, sem seguir redirecionamento, como o `bling_api.py` atual.
- Configuração de qual está ativo: um arquivo `config/conectores.json` com `{"pedidos": "bling_api", "agenda": "simulado", "email": "simulado", "mensageria": "whatsapp_app", "crm_externo": "desligado"}`. O painel pede o adaptador ao registro (`conectores.obter("agenda")`) e não sabe qual é. Trocar o simulado pelo real é trocar uma palavra nesse arquivo; o painel não muda.
- Credenciais: `privado/<sistema>-credenciais.json` (0600, pasta 0700), gravadas por `conectar_<sistema>.py`, que a própria pessoa roda no terminal. O agente de IA não lê `privado/` (trava do `.claude/settings.json`) e não roda os scripts de conectar.
- Toda gravação externa passa por um único ponto, `conectores/gravar.py`, que exige o recibo de clique (ver regra 1) e escreve o registro de gravações (regra 3).

## 3. Regras que valem para todas as conexões

1. **Só clique do vendedor grava ou envia.** O agente prepara rascunhos; o painel mostra o rascunho completo; o botão "Confirmar" gera um recibo de uso único (id do rascunho, hora, usuário do computador) que o adaptador exige para gravar. Nada roda em agenda, gatilho ou laço. Lote (por exemplo "enviar 12 contatos ao HubSpot") é um clique sobre uma lista que o vendedor viu.
2. **Credenciais só no computador, digitadas pela pessoa.** Nunca em `dados/`, `saidas/`, conversa com o agente, e-mail ou mensagem. A Lumina não guarda cópia.
3. **Registro de cada gravação externa** em `dados/registro-gravacoes.jsonl`: quando, usuário do computador, sistema, operação (criar, alterar, enviar, excluir), código interno do cliente (C0042), id no sistema externo, resultado. Sem nome, telefone, e-mail ou texto da mensagem, para servir nos dois modos.
4. **Cada conexão pode ser desligada** no `config/conectores.json` (valor `desligado`) e revogada no próprio sistema (seção de cada um). Desligar não apaga dados locais.
5. **Falha não derruba o painel.** Erro de rede, credencial vencida, limite de requisições ou sistema fora do ar viram um aviso simples no bloco daquela conexão ("Agenda sem atualizar desde 09:12. Conecte de novo no terminal"). O resto do painel segue com o que já tem em disco. Gravação que falhou fica como rascunho pendente, nunca é repetida sozinha em laço.
6. **Ritmo e repetição:** respeitar o limite de cada sistema, esperar o tempo pedido em 429 e desistir depois de poucas tentativas, como já faz o `bling_api.py`.

Nota de LGPD para o documento todo: **este texto não é parecer jurídico**; os pontos de LGPD aqui são para o advogado revisar junto com `lgpd-e-seguranca.md`.

## 4. Bling (pedidos)

**Para que serve:** saber quem comprou, quando e quanto, para a lista do dia e o placar.

| Lê | Grava | Quem dispara |
|---|---|---|
| Listagem de pedidos de venda (`/pedidos/vendas`); contato do pedido (telefone, e-mail, cidade) | Nada | A leitura é pedida pelo vendedor ou pela rotina do dia; não há gravação |

**Autorização (já confirmado em `guia-do-bling.md`):** OAuth 2.0 só com código de autorização; código trocado em até 30 segundos; Client Id e Secret no cabeçalho Basic; refresh token de 30 dias; limites de 3 requisições por segundo e 120.000 por dia, com bloqueio por excesso de erro ([Bling, Aplicativos](https://developer.bling.com.br/aplicativos); [Bling, Limites](https://developer.bling.com.br/limites)). Credenciais em `privado/bling-credenciais.json`, digitadas pela pessoa no `conectar_bling.py`. Se ninguém ler por mais de 30 dias, conectar de novo.

**Ainda a confirmar (lista do guia):** endereços exatos de autorizar e de token, aceitação de `http://localhost:8765/bling` como redirecionamento, cabeçalho `enable-jwt`, vida do token de acesso, nomes dos escopos e se há escopo só de leitura, nomes dos campos do contato, se o refresh token muda a cada renovação.

**Ligação do pedido com o contato do registro próprio:**

| Situação | Regra |
|---|---|
| Pedido com `contato.id` do Bling | Chave de ligação é o id do contato no Bling. `privado/pessoas.json` guarda `id_bling -> C0042`; o registro próprio guarda só o C0042 (modo protegido) ou também o id do Bling (modo simples). |
| Contato criado no painel antes de comprar (prospecto) | Nasce com código C0042 e sem id do Bling. Quando chega um pedido de contato novo, o painel sugere a ligação por telefone ou e-mail iguais (comparação feita no computador, em `privado/`) e o vendedor confirma. Sem confirmação, vira contato novo. |
| Pedido sem id de contato | Cai na regra já existente: reconhecido pelo nome (`formato-de-pedidos.md`). O painel mostra como "ligação fraca" para o vendedor conferir. |
| Contato sem documento (sem CPF/CNPJ) | Não muda nada: o documento nunca é chave. Não é lido nem gravado (`registro()` não tem campo para ele). |
| Mesmo cliente com dois ids no Bling (cadastro duplicado) | O painel não junta sozinho. Sugere "parece o mesmo" por telefone ou e-mail; o vendedor confirma e o painel passa a apontar os dois ids para o mesmo C0042. |

**O que passa pela IA:** protegido: contagens, datas, valores e o código C0042. Simples: cada página de pedidos, com nome e documento (pendência A11 do guia).

**LGPD:** o CPF/CNPJ chega ao computador a cada leitura de contato e não é gravado; no modo simples passa pelo modelo. Ligação sugerida por telefone ou e-mail pode errar e juntar duas pessoas: sempre com confirmação.

**Primeira conexão real:** os testes da seção "A confirmar" do guia, mais: criar um prospecto no painel, lançar pedido de teste no Bling para o mesmo telefone e conferir a sugestão de ligação.

## 5. Google Agenda

**Para que serve:** mostrar as reuniões do dia no painel e marcar o retorno combinado sem sair dele.

| Lê | Grava | Quem dispara |
|---|---|---|
| Eventos dos próximos dias: início, fim, título, local, participantes, link de vídeo | Criar evento de retorno ou reunião com o cliente; alterar horário de evento criado pelo painel | Vendedor, no botão "Marcar na agenda" do rascunho |

**Autorização:**

- Tipo: OAuth 2.0 para aplicativo de computador. O Google trata aplicativo de computador como cliente público: diz que "Desktop apps are public clients and cannot keep secrets confidential", manda usar PKCE sempre e indica o endereço de retorno local `http://127.0.0.1:porta`; o método de copiar e colar (OOB) não é mais aceito ([Google, OAuth para apps instalados](https://developers.google.com/identity/protocols/oauth2/native-app)). O painel já roda em 127.0.0.1: o `conectar_google.py` abre uma porta livre só durante a conexão.
- Escopos possíveis ([Google, escopos da Calendar API](https://developers.google.com/workspace/calendar/api/auth)):

| Necessidade | Escopo | Comentário |
|---|---|---|
| Só ler | `calendar.events.readonly` | Ver eventos de todas as agendas |
| Ler e escrever (recomendado para testar) | `calendar.events.owned` | Ver, criar, mudar e apagar eventos só nas agendas que a pessoa possui. Mais estreito que `calendar.events` |
| Ler e escrever em todas | `calendar.events` | Usar só se o `owned` não servir |
| Evitar | `calendar` | Inclui compartilhar e apagar agendas |

- Classificação: a página da Calendar API não diz qual escopo é sensível. O guia de verificação do Google dá "reading events stored in Google Calendar" como exemplo de escopo sensível ([Google, verificação de escopo sensível](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification)). Tratar todos os de eventos como sensíveis; a classificação exata de `calendar.events.owned` aparece no console ao adicionar o escopo (a confirmar).
- Credenciais: `privado/google-credenciais.json` (Client Id do projeto, refresh token), um arquivo para Agenda e Gmail, gravado pela pessoa no terminal.
- Validade: em projeto Externo em modo de teste, a autorização e o refresh token vencem em 7 dias ([Google, público do app](https://support.google.com/cloud/answer/15549945); [Google, OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)). Fora disso, o refresh token cai se não for usado por seis meses, se for revogado, por política do administrador, e há limite de 100 refresh tokens por conta por cliente OAuth, com o mais antigo invalidado sem aviso (mesma página).

**Workspace ou Gmail comum (vale para Agenda e Gmail):**

| | Empresa com Google Workspace | Conta Gmail comum (@gmail.com) |
|---|---|---|
| Onde fica o projeto | Projeto Google Cloud da organização da empresa, criado pela empresa | Projeto na conta Google da empresa ou do vendedor |
| Tipo de público | Interno: só membros da organização ([Google, público do app](https://support.google.com/cloud/answer/15549945)) | Externo (não existe Interno sem organização) |
| Verificação | Não precisa: app interno não tem tela de "app não verificado" nem limite de 100 usuários ([Google, quando não precisa verificar](https://support.google.com/cloud/answer/13464323?hl=en)) | Em teste: vence em 7 dias. Publicado sem verificar: vale a exceção de uso limitado, com menos de 100 usuários e a tela de aviso que a pessoa precisa aceitar (mesma página). Se só uma pessoa usa, o Google cita o "Personal mode" (mesma página; disponibilidade a confirmar) |
| Recomendação | Caminho preferido | Publicar como uso limitado (sem verificar), um projeto por empresa. Não deixar em modo de teste |

Um projeto Google por empresa cliente, na conta da empresa, como no Bling. Não usar um projeto da Lumina para várias empresas: somaria usuários, exigiria verificação e faria a Lumina responder pelo app.

**Limites e custos:** a API não cobra. Cotas da Calendar API: a confirmar no console do projeto. Uso do painel é baixo (uma leitura ao abrir e a cada atualização pedida).

**O que passa pela IA:**

| | Modo protegido | Modo simples |
|---|---|---|
| Horário, duração | Passa | Passa |
| Participantes | Cliente conhecido vira código (C0042); desconhecido vira "externo" | Nomes e e-mails |
| Título e local | Passam (como já diz `lgpd-e-seguranca.md`, seção 3) | Passam |
| Descrição do evento | Não passa | Passa só a pedido do vendedor |

Proposta para o protegido: o rascunho de evento que o agente prepara usa `{nome}`; o painel troca pelo nome no computador na hora de gravar.

**LGPD:** título e local podem ter nome e endereço do cliente. Evento criado pelo painel convida o cliente por e-mail se ele for posto como participante: o rascunho deixa o cliente fora dos participantes por padrão e o vendedor marca se quiser enviar convite.

**Adaptador real (08/12):** `conectores/google_agenda.py` e `conectores/gmail.py` (só envio), testados contra servidor falso local (`testes/test_google_real.py`). Passo a passo da conta de teste: `docs/conectar-google-teste.md`.

**Primeira conexão real:** confirmar que `calendar.events.owned` lê convites recebidos na agenda principal e cria evento nela; ver a classificação dos escopos no console; criar evento de teste, alterar e apagar; desconectar em myaccount.google.com e ver o aviso no painel.

## 6. Gmail

**Para que serve:** ver no painel quem respondeu e enviar o e-mail que o vendedor aprovou, sem copiar e colar.

| Lê | Grava | Quem dispara |
|---|---|---|
| Fase 1: nada. Fase 1b: remetente, destinatário, assunto e data das mensagens com clientes do registro | Envio de e-mail (para, assunto, corpo) | Vendedor, no botão "Enviar" do rascunho já preenchido |
| Corpo de uma mensagem | Nada | Só quando o vendedor abre aquela mensagem no painel |

**Escopos e classificação** ([Google, escopos da Gmail API](https://developers.google.com/workspace/gmail/api/auth/scopes)):

| Escopo | O que permite | Classe |
|---|---|---|
| `gmail.send` | Só enviar | Sensível |
| `gmail.metadata` | Cabeçalhos e marcadores, sem corpo | Restrito |
| `gmail.readonly` | Ler mensagens e configurações | Restrito |
| `gmail.compose` | Rascunhos e envio | Restrito |
| `gmail.modify` | Ler, escrever, enviar, sem apagar de vez | Restrito |
| `mail.google.com` | Tudo, inclusive apagar de vez | Restrito |

Achado: **toda leitura de e-mail é escopo restrito**, inclusive só cabeçalhos. A redução útil é: começar só com `gmail.send` (sensível) e acrescentar leitura depois. Entre as leituras, `gmail.metadata` não muda a classe mas entrega menos dado (sem corpo). Se o painel precisar de busca por remetente com `gmail.metadata`, testar (há relato de que a busca por consulta não funciona com esse escopo: a confirmar). Para app de produto público, escopo restrito exige verificação e avaliação de segurança anual por avaliador aprovado quando o dado é guardado ou transmitido por servidores ([Google, verificação de escopo restrito](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification); [Google, avaliação de segurança](https://support.google.com/cloud/answer/13465431?hl=en)). Com um projeto por empresa (Interno no Workspace, ou uso limitado no Gmail comum) a verificação não se aplica (seção 5), mas a Política de Dados do Usuário das APIs do Google vale para todo app, verificado ou não ([Google, quando não precisa verificar](https://support.google.com/cloud/answer/13464323?hl=en)).

**Autorização:** a mesma do Google Agenda (seção 5), no mesmo projeto e no mesmo `privado/google-credenciais.json`. A senha da conta trocada invalida o refresh token com escopo do Gmail ([Google, OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)).

**Limites e custos:** sem custo. Cota de 1.200.000 unidades por minuto por projeto e 6.000 por minuto por usuário, com erro 403 ao estourar ([Google, cotas da Gmail API](https://developers.google.com/workspace/gmail/api/reference/quota)). Custo em unidades de cada chamada e limite diário de envio da conta: a confirmar.

**O que passa pela IA:**

| | Modo protegido | Modo simples |
|---|---|---|
| Quem respondeu | Código do cliente e data ("C0042 respondeu há 2 dias") | Nome, assunto, data |
| Assunto | Não passa | Passa |
| Corpo recebido | Não passa. Módulo "ler conteúdo de e-mail" desligado, como reuniões | Passa só quando o vendedor pede o resumo daquela mensagem |
| E-mail a enviar | Agente redige com `{nome}`; o painel põe nome e endereço no computador | Redigido já com nome |

**LGPD e política do Google:** e-mail tem dado de terceiros e às vezes dado sensível. Mandar conteúdo do Gmail ao modelo de IA é transferência a terceiro que precisa caber na Política de Dados do Usuário e no "Limited Use" do Google; o próprio Google mantém pergunta específica sobre uso de dados do Google em IA generativa ([Google, perguntas frequentes da verificação](https://support.google.com/cloud/answer/13463817)). Advogado e Lumina devem ler antes de ligar leitura de conteúdo no modo simples (a confirmar). Envio por clique evita o pior risco (mensagem errada em massa), e o registro de gravações guarda que houve envio, não o texto.

**Primeira conexão real:** conectar só com `gmail.send`; enviar e-mail de teste para endereço da própria empresa; conferir na pasta Enviados; depois testar `gmail.metadata` com busca por remetente; revogar e ver o aviso no painel.

## 7. WhatsApp Business

**Para que serve:** abrir a conversa certa com a mensagem já escrita, para o vendedor só revisar e apertar enviar.

**Aplicativo e plataforma não são a mesma coisa:**

| | Aplicativo WhatsApp Business | Plataforma (Cloud API) |
|---|---|---|
| Quem envia | O vendedor, no celular ou no computador | Um programa, pela API |
| Custo | Mensagens enviadas pelo aplicativo continuam gratuitas ([Meta, usuários do aplicativo](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)) | Por mensagem entregue ([Meta, preços](https://developers.facebook.com/docs/whatsapp/pricing)) |
| Regras | As do aplicativo | Janela de 24 horas e modelos aprovados |
| O painel consegue | Abrir conversa com texto pronto | Enviar e receber, com configuração de conta Meta e webhook |

**O que o painel faz com o aplicativo (adaptador `whatsapp_app`):**

| Lê | Grava | Quem dispara |
|---|---|---|
| Nada | Nada pela API. Abre `https://wa.me/<numero>?text=<texto codificado>` e o vendedor envia no WhatsApp | Vendedor, no botão "Abrir no WhatsApp"; o envio de fato é um segundo toque dele no aplicativo |

Formato oficial: número completo em formato internacional, sem zeros, parênteses ou traços, e texto codificado para URL em `https://wa.me/whatsappphonenumber?text=urlencodedtext` ([WhatsApp, clique para conversar](https://faq.whatsapp.com/5913398998672934/)). Para o Brasil: `55` + DDD + número, só dígitos. O painel não sabe se a mensagem foi enviada: depois de abrir, pergunta "Enviou?" e só então registra o contato no registro próprio. Não usar bibliotecas não oficiais que automatizam o WhatsApp (risco de bloqueio do número; regra exata dos termos a confirmar).

**Autorização:** nenhuma. Nenhuma credencial do WhatsApp fica no computador.

**Regras da plataforma, caso se migre um dia:**

- Janela de atendimento: abre quando o cliente manda mensagem ou liga e reinicia a cada nova mensagem dele; fechada, só modelos pré-aprovados ([Meta, enviar mensagens](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages)).
- Cobrança por mensagem entregue desde 01/07/2025, por categoria (marketing, utilidade, autenticação, atendimento) e país ([Meta, preços](https://developers.facebook.com/docs/whatsapp/pricing)).
- **Mudança de 01/10/2026:** a Meta voltou a cobrar as mensagens de atendimento (gratuitas desde 01/11/2024) e as de utilidade enviadas dentro da janela aberta. Cada número tem 1.000 mensagens de atendimento entregues grátis por mês, sem acúmulo. Quem não tinha forma de pagamento até 30/09/2026 deixa de ter essas mensagens entregues (mesma página).
- Brasil: cobrança em reais liberada desde 16/07/2026, faturada pela Facebook Brasil; contas devem migrar para BRL até 30/06/2027 (mesma página). Valor por mensagem em reais: a confirmar na tabela de preços.
- Coexistência (aplicativo e API no mesmo número) existe e é oficial, mas: a entrada é feita por um Parceiro de Soluções ou Provedor de Tecnologia, com cadastro incorporado; exige aplicativo 2.24.17 ou mais novo; vazão fixa de 20 mensagens por segundo; listas de transmissão ficam só leitura; mensagens temporárias, de visualização única e localização em tempo real são desligadas nas conversas individuais; aparelhos vinculados são desconectados (Windows não volta); sincroniza até 180 dias de histórico, uma vez só, em até 24 horas; e a janela de 24 horas só conta mensagens da API ([Meta, usuários do aplicativo](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)). Sem coexistência, levar o número para a API apaga o histórico e tira o número do aplicativo ([Meta, migrar número](https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/migrate-existing-whatsapp-number-to-a-business-account)).

**Quando migrar para a plataforma (recomendação):** só se a empresa precisar de uma destas: mais de um vendedor atendendo o mesmo número com histórico no painel; receber as respostas no painel sem o vendedor olhar o celular; volume de envios que o vendedor não consegue fazer um a um. Para retomar clientes parados com mensagem pessoal, o link resolve, sem custo e sem regra de modelo. Se migrar, via parceiro com coexistência, depois de calcular o custo mensal com a tabela em reais.

**O que passa pela IA:** protegido: o agente redige com `{nome}` e não vê o número; o painel monta o link no computador. Simples: o agente vê nome; o número continua sendo posto pelo painel.

**LGPD:** respeitar `nao_contatar` e o intervalo mínimo antes de mostrar o botão; número errado manda dado a estranho (conferir número com o vendedor na primeira vez de cada cliente); o histórico da conversa fica no WhatsApp, fora do painel.

**Primeira conexão real:** testar o link no celular do vendedor e no WhatsApp do computador (Windows, Mac e navegador); acentos, quebra de linha e `&` no texto; número com e sem nono dígito; o "Enviou?" registrando o contato.

## 8. HubSpot

**Para que serve:** quando a empresa quiser, espelhar no HubSpot o registro de clientes, negócios e atividades que o painel já mantém.

| Lê | Grava | Quem dispara |
|---|---|---|
| Contatos, empresas, negócios, atividades, funil e etapas, donos (usuários) | Criar e alterar contato, empresa, negócio e atividade; associar; arquivar | Vendedor (ou o dono), no botão "Enviar ao HubSpot" sobre uma lista que ele viu |

**Achado: aplicativo privado antigo acabou para contas novas.** A HubSpot desligou a criação de aplicativos privados antigos em 28/09/2026 para contas criadas a partir dessa data e em 26/10/2026 para as anteriores; os existentes continuam funcionando; o substituto indicado é a chave de serviço (Service Key), em Configurações, Integrações, Service Keys ([HubSpot, fim da criação de apps privados](https://developers.hubspot.com/changelog/legacy-private-app-creation-sunset)).

**Autorização (Service Key):**

- Criada por superadministrador ou usuário com permissão de ferramentas de desenvolvedor; usada como token Bearer; sem rotação automática por padrão, com opção de 3, 6 ou 12 meses; rotação manual expira a antiga em 7 dias; recomendação de girar a cada seis meses; não serve para webhooks ([HubSpot, chaves de serviço](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys)). Entrou em beta público em 02/2026 ([HubSpot, changelog](https://developers.hubspot.com/changelog/service-keys)); disponibilidade no plano gratuito a confirmar.
- Quem cria: o dono da conta HubSpot da empresa. Quem digita no computador: a mesma pessoa, no `conectar_hubspot.py`, em `privado/hubspot-credenciais.json`.
- Escopos mínimos ([HubSpot, escopos](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/scopes)): `crm.objects.contacts.read`, `crm.objects.contacts.write`, `crm.objects.companies.read`, `crm.objects.companies.write`, `crm.objects.deals.read`, `crm.objects.deals.write`, `crm.objects.owners.read`. Criar anotação exige `crm.objects.contacts.write` e ler exige `crm.objects.contacts.read` ([HubSpot, criar nota](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/create-note.md); [HubSpot, ler notas](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/get-notes.md)). Escopo para ler funis de negócio: a confirmar (a página de escopos só cita funil de pedidos).

**Limites e custos:**

- Requisições, apps privados e chaves de serviço, plano gratuito e Starter: 100 por 10 segundos por app e 250.000 por dia por conta; a busca (Search API) tem limite próprio ([HubSpot, limites](https://developers.hubspot.com/docs/developer-tooling/platform/usage-guidelines)).
- Plano gratuito: até 2 usuários e 1.000 contatos, sem prazo ([HubSpot, preços](https://www.hubspot.com/pricing/crm)). A mesma página mostrou, em versões diferentes, limite de 1.000 e de 1 milhão de registros nos outros objetos: a confirmar. Funis: zero funis personalizados no gratuito, só o funil padrão de negócios, com sete etapas ([HubSpot, funis](https://knowledge.hubspot.com/object-settings/set-up-and-customize-pipelines)).
- Starter: US$ 20 por usuário por mês, com desconto para cliente novo, até 15 funis ([HubSpot, preços](https://www.hubspot.com/pricing/crm)).
- A API usa versões por data (`/crm/objects/2026-09/...`) e, a partir da versão 2026-09, aplica nas gravações as regras de validação de propriedades configuradas pelo administrador ([HubSpot, associações](https://developers.hubspot.com/docs/api-reference/2026-03/crm/associations/overview.md)). Gravação pode ser recusada por regra da conta: tratar como erro simples.

**Mapeamento campo a campo** (nomes internos HubSpot confirmados nas guias de [contatos](https://developers.hubspot.com/docs/api-reference/latest/crm/objects/contacts/guide), [negócios](https://developers.hubspot.com/docs/api-reference/latest/crm/objects/deals/guide), [notas](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/guide) e [reuniões](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/meetings/guide); os demais marcados):

| Registro próprio | HubSpot | Observação |
|---|---|---|
| Contato.codigo (C0042) | propriedade personalizada `vendas_em_dia_codigo` (texto único) | Chave de ida e volta. Criar na primeira conexão (a confirmar se o gratuito permite) |
| Contato.id_hubspot | `hs_object_id` (id do registro) | Guardado no registro próprio depois da primeira criação |
| Contato.nome | `firstname` + `lastname` | O painel guarda nome inteiro; divide no primeiro espaço, vendedor confere |
| Contato.email | `email` | Identificador principal contra duplicado no HubSpot |
| Contato.telefone | `phone` (ou `mobilephone`, a confirmar) | Formato +55 |
| Contato.cidade | `city` (a confirmar) | |
| Contato.tipo_pessoa | propriedade personalizada | Opcional |
| Contato.documento | não existe | Nunca enviado |
| Contato.etapa (Ativo, Parado, Em retomada...) | propriedade personalizada `vendas_em_dia_etapa` (lista) | Não usar `lifecyclestage` para isto; etapas do roteiro não são ciclo de vida |
| Contato.nao_contatar | propriedade personalizada | Obrigatória se houver sincronização |
| Contato.proximo_contato | tarefa (`tasks`) com data | Nomes das propriedades de tarefa: a confirmar |
| Contato.dono | `hubspot_owner_id` | Mapa vendedor -> owner lido na primeira conexão |
| Empresa.nome | `name` (a confirmar) | Associação contato-empresa padrão: tipo 279 ([HubSpot, associações](https://developers.hubspot.com/docs/api-reference/latest/crm/associations/overview)) |
| Empresa.site | `domain` (a confirmar) | |
| Negócio.titulo | `dealname` | Obrigatório |
| Negócio.etapa | `dealstage` | Id interno da etapa, lido do funil na primeira conexão |
| Negócio.funil | `pipeline` | No gratuito, só o padrão |
| Negócio.valor | `amount` | |
| Negócio.data_prevista | `closedate` | |
| Negócio.pedido_bling | propriedade personalizada | Só referência; o pedido continua no Bling |
| Atividade anotação | nota: `hs_note_body`, `hs_timestamp` (obrigatório) | Associada ao contato |
| Atividade reunião | reunião: `hs_meeting_title`, `hs_meeting_body`, `hs_meeting_start_time`, `hs_meeting_end_time`, `hs_meeting_outcome`, `hs_timestamp` | Resultado: scheduled, completed, rescheduled, no show, canceled |
| Atividade ligação | chamada: `hs_call_body`, `hs_call_direction`, `hs_call_status` | a confirmar |
| Atividade e-mail | e-mail registrado: `hs_email_subject`, `hs_email_text`, `hs_email_direction` | a confirmar; não envia, só registra |
| Atividade WhatsApp | nota ou objeto de comunicação | a confirmar; padrão: nota "Mensagem por WhatsApp" sem o texto |
| Atividade tarefa | tarefa: `hs_task_subject`, `hs_task_status`, `hs_timestamp` | a confirmar |
| Pós-reunião (resumo) | corpo da reunião | Só o resumo confirmado pelo vendedor, nunca a transcrição |

Etapas do negócio: o funil padrão tem Appointment scheduled, Qualified to buy, Presentation scheduled, Decision maker bought-in, Contract sent, Closed won e Closed lost ([HubSpot, funis](https://knowledge.hubspot.com/object-settings/set-up-and-customize-pipelines)). O mapa entre essas etapas (ou as renomeadas pela empresa) e "Proposta enviada", "Ativo", "Encerrado" fica no `config/conectores.json` e é decidido com o dono.

**Regra de sincronização:**

| Dado | Fonte de verdade | Ida (painel -> HubSpot) | Volta (HubSpot -> painel) |
|---|---|---|---|
| Pedidos | Bling | Não vai (no máximo, referência no negócio) | Não volta |
| Nome, telefone, e-mail de quem já comprou | Bling, depois registro próprio | Vai por clique | Mudança feita no HubSpot vira sugestão |
| Prospecto (sem compra) | Registro próprio | Vai por clique | Sugestão |
| Etapa, próximo contato, combinados, nao_contatar | Registro próprio | Vai por clique | Não volta; divergência só aparece como aviso |
| Negócio (valor, etapa) | Registro próprio enquanto o HubSpot for espelho | Vai por clique | Sugestão |
| Atividades | Registro próprio | Vai uma vez; não é reescrita | Atividade criada por outro usuário no HubSpot aparece como leitura |

- Conflito: comparação campo a campo com a data da última alteração de cada lado. O painel nunca sobrescreve sozinho: mostra "no painel X, no HubSpot Y" e o vendedor escolhe.
- Primeira carga: (1) ler contatos existentes no HubSpot; (2) casar por `vendas_em_dia_codigo`, depois e-mail, depois telefone, e sugerir por nome e cidade; (3) relatório "vai criar N, atualizar M, sem par K", sem gravar nada; (4) o dono confirma; (5) envio em lotes no ritmo do limite, com registro de gravações. Conferir antes se o número de contatos cabe no limite do plano.
- Exclusão: pedido de exclusão do titular é feito no painel (`apagar_dados.py`), que lista também o id no HubSpot e oferece "excluir também no HubSpot" (clique). Registro arquivado ou excluído no HubSpot não apaga nada no painel: vira aviso. Prazo de lixeira e exclusão definitiva no HubSpot: a confirmar.
- Quando o HubSpot virar a fonte de verdade (empresa crescer), inverter a tabela num só momento combinado, nunca campo a campo.

**O que passa pela IA:** nos dois modos, o envio ao HubSpot é feito pelo computador, com a credencial em `privado/`, e o agente não vê a resposta crua. Protegido: o agente vê contagens e códigos ("3 contatos com divergência: C0042, C0107, C0311"). Simples: também nomes. O conector do HubSpot dentro do Claude, se existir na instalação, fica negado no `.claude/settings.json`, como o do Bling no modo protegido.

**LGPD:** ligar o HubSpot leva nome, telefone, e-mail e histórico para fora do computador, inclusive no modo protegido: é novo operador, com transferência internacional a avaliar (art. 33, ver `lgpd-e-seguranca.md`). Só enviar o necessário; texto livre (combinados, objeções) só com decisão do dono; nunca documento nem transcrição.

**Primeira conexão real:** conta de teste; criar a chave com os escopos acima; ler funil e donos; criar as propriedades personalizadas; primeira carga em modo relatório; enviar 3 contatos, 1 negócio e 1 anotação; mudar um campo no HubSpot e ver a sugestão no painel; girar a chave e ver o aviso.

## 9. Decisões para o dono do produto

1. Google: exigir Workspace dos clientes que querem Gmail e Agenda, ou aceitar Gmail comum com app "não verificado" de uso limitado (tela de aviso na conexão).
2. Gmail fase 1 só com envio (`gmail.send`), deixando leitura para depois; e se a leitura será `gmail.metadata` (só cabeçalhos) ou `gmail.readonly`.
3. Agenda: `calendar.events.owned` como padrão.
4. Se o conteúdo de e-mail pode ir ao modelo de IA no modo simples, depois da leitura da política do Google e do advogado.
5. WhatsApp: ficar no link do aplicativo; critérios para um dia migrar para a plataforma, sabendo que desde 01/10/2026 até a mensagem de atendimento é cobrada acima de 1.000 por mês.
6. HubSpot: aceitar que o gratuito serve só para empresa com até 1.000 contatos e 2 usuários, ou indicar Starter; criar via Service Key.
7. HubSpot: quais propriedades personalizadas criar e se combinados e objeções vão para lá.
8. Mapa de etapas do roteiro para etapas do funil do HubSpot, por empresa.
9. Onde fica o registro de gravações e por quanto tempo é guardado.
10. Se a sugestão de ligação Bling por telefone ou e-mail pode ser feita automaticamente com confirmação, ou só manual.

## 10. Testes da primeira conexão real

| Sistema | Testes |
|---|---|
| Bling | Lista "a confirmar" do guia; total de um mês igual ao Bling; prospecto ligado ao primeiro pedido com confirmação |
| Google (os dois) | Projeto Interno (Workspace) e Externo publicado (Gmail comum) conectando por 127.0.0.1 com PKCE; reconectar depois de 8 dias sem pedir nova autorização; revogar e ver aviso; classificação dos escopos no console |
| Google Agenda | `calendar.events.owned` lê convites e cria evento; evento sem convidar o cliente por padrão; título com `{nome}` trocado só no computador |
| Gmail | Envio com `gmail.send`; busca com `gmail.metadata`; nada de assunto ou corpo na saída do agente no modo protegido (teste de privacidade com canários) |
| WhatsApp | Link em celular, Windows, Mac e navegador; acentos e quebras; nono dígito; `nao_contatar` esconde o botão; "Enviou?" registra |
| HubSpot | Service Key no plano da empresa; escopos suficientes para notas, reuniões e funis; propriedades personalizadas; primeira carga em relatório; conflito vira sugestão; limite 429 tratado; rotação da chave |
| Todos | Desligar no `config/conectores.json` e o painel seguir; queda de rede com aviso simples; registro de gravações sem dado pessoal |

## 11. Transcrições

Não é conexão nova: a transcrição chega por arquivo escolhido, texto colado ou pela pasta `privado/reunioes-entrada/`, e fica só no computador, dentro de `privado/` (no registro `privado/painel.db` e, quando veio da pasta, em `privado/reunioes-processadas/`). Só entra com a confirmação "Os participantes concordaram com a gravação". "Apagar transcrição" apaga de vez, inclusive do diário do Desfazer e das páginas livres do banco.

**O que passa pela IA:** para analisar, o texto da transcrição é lido pelo assistente de IA. Antes, o painel tira o nome, o telefone e o e-mail do cliente que reconhecer (modo protegido, o padrão); apelido, endereço e outros nomes da conversa passam. Só quando a vendedora toca em Analisar, e o painel avisa isso na tela da reunião e em Conexões. No modo `arquivo`, o pedido e a cópia da transcrição ficam em `sugestoes/pedidos/` e `reunioes/analise/` até a resposta, e aí saem do disco; o formato está em `sugestoes/LEIA-ME.md`. LGPD (para o advogado revisar): gravação e transcrição pedem o consentimento de quem participou; a confirmação fica guardada com a transcrição.

## Fontes

Abertas em 07/12/2026.

- Bling: [Aplicativos](https://developer.bling.com.br/aplicativos), [Limites](https://developer.bling.com.br/limites) (via `guia-do-bling.md`).
- Google: [Escopos da Gmail API](https://developers.google.com/workspace/gmail/api/auth/scopes); [Escopos da Calendar API](https://developers.google.com/workspace/calendar/api/auth); [OAuth 2.0](https://developers.google.com/identity/protocols/oauth2); [OAuth para apps instalados](https://developers.google.com/identity/protocols/oauth2/native-app); [Público do app](https://support.google.com/cloud/answer/15549945); [Quando não precisa verificar](https://support.google.com/cloud/answer/13464323?hl=en); [Verificação de escopo sensível](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification); [Verificação de escopo restrito](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification); [Avaliação de segurança](https://support.google.com/cloud/answer/13465431?hl=en); [Perguntas frequentes da verificação](https://support.google.com/cloud/answer/13463817); [Cotas da Gmail API](https://developers.google.com/workspace/gmail/api/reference/quota).
- WhatsApp e Meta: [Clique para conversar](https://faq.whatsapp.com/5913398998672934/); [Preços da plataforma](https://developers.facebook.com/docs/whatsapp/pricing); [Enviar mensagens](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages); [Usuários do aplicativo na plataforma (coexistência)](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users); [Migrar número](https://developers.facebook.com/documentation/business-messaging/whatsapp/solution-providers/migrate-existing-whatsapp-number-to-a-business-account).
- HubSpot: [Fim da criação de apps privados](https://developers.hubspot.com/changelog/legacy-private-app-creation-sunset); [Chaves de serviço](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys); [Changelog das chaves de serviço](https://developers.hubspot.com/changelog/service-keys); [Escopos](https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/scopes); [Limites](https://developers.hubspot.com/docs/developer-tooling/platform/usage-guidelines); [Contatos](https://developers.hubspot.com/docs/api-reference/latest/crm/objects/contacts/guide); [Negócios](https://developers.hubspot.com/docs/api-reference/latest/crm/objects/deals/guide); [Notas](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/guide); [Criar nota](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/create-note.md); [Ler notas](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/notes/get-notes.md); [Reuniões](https://developers.hubspot.com/docs/api-reference/latest/crm/activities/meetings/guide); [Funis (API)](https://developers.hubspot.com/docs/api-reference/latest/crm/pipelines/guide); [Associações](https://developers.hubspot.com/docs/api-reference/latest/crm/associations/overview); [Funis (base de conhecimento)](https://knowledge.hubspot.com/object-settings/set-up-and-customize-pipelines); [Preços do CRM](https://www.hubspot.com/pricing/crm).
