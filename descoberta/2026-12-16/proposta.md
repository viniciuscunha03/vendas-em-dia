# Proposta da descoberta de 16/12/2026: Envio de Proposta

Nada aqui entra na lista sem o seu sim. Nenhum código mudou.

## O que a descoberta achou

O painel lembra a Bia de enviar e de cobrar propostas, mas ela não consegue montar a proposta nele, e ele não sabe o que foi enviado. Nota dela para propostas: 2 de 5, a mais baixa do dia.

Dois casos do dia fictício (07/12) mostram o custo:
- **Bistrô do Vale, R$ 3.120,00:** o cliente já respondeu pedindo a metade, mas a ficha diz "Cobrar resposta", e isso volta ao Hoje em 09/12 mesmo depois de a Bia responder.
- **Boa Mesa, R$ 5.400,00, enviada há 24 dias:** está fora do Funil e do alerta de 7 dias. O alerta só olha os negócios do Funil, e o painel não tem como criar um.

## O que construir, em ordem

| # | O que | Problema que resolve | Evidência | Esforço |
|---|---|---|---|---|
| 1 | **Montar a proposta na ficha:** itens, quantidade, preço, frete, total, data de chegada, pagamento e validade, com rascunho guardado. Preço vem de uma tabela fictícia com data. A Bia lê tudo e envia por e-mail ou abre no WhatsApp. Nada sai sem o sim dela | E-mail em branco, preço no chute, conta fora do painel | Serrano, Bela Casa e Júlia em `usuaria-de-teste.md` | Grande, em 3 etapas |
| 2 | **Enviou, o painel sabe:** a proposta entra no Funil com o valor certo, o "Enviar a proposta" some e o próximo contato fica marcado. Quem já respondeu nunca aparece como "cobrar" | Depois do envio, a ficha ainda mandava enviar | Serrano e Bistrô; hoje negócio só nasce da carga inicial | Médio |
| 3 | **Acompanhamento com limite:** lembra antes de a proposta vencer ou aos 7 dias sem resposta, o que vier primeiro. Cada contato traz um motivo novo. No máximo 3 sem resposta; aí pergunta se encerra | Cobrança repetida, sem conta de quantas já foram | O limite de 3 existe no agente de vendas, o painel não usa; em `clientes.md`, a Marta aceita 2 e o Rafael, 1 | Médio |
| 4 | **Propostas em aberto numa lista só:** o que, quanto, quando, quem decide, quantos contatos, há quantos dias | Não há onde ver todas | Buscar "proposta" trouxe só um e-mail | Médio |
| 5 | **Quantidade pelo giro:** ao montar, mostra quanto o cliente gira por mês e, se passar muito, oferece uma opção menor ou entrega dividida. Só avisa, nunca muda o número | A Aurora pediu 1.000 caixas e gira 100 por mês | Documento do produto, seção 8, itens 5 e 18; `clientes.md` | Pequeno |
| 6 | **Aceita ou recusada, com motivo em um toque e valor final.** Aceita: lembra a Bia de lançar o pedido no Bling, à mão | Só existem "Ativo" e "Encerrado" | Bistrô e Bela Casa | Pequeno |
| 7 | **Mensagem pronta que lê a história:** não diz "faz um tempo que a gente não se fala" a quem falou ontem ou tem reclamação aberta | A frase saiu para Marta, Renata, Wagner e Luiz | O texto é fixo no painel | Médio |
| 8 | **Preço e estoque vindos do Bling, só leitura,** no lugar da tabela fictícia | Preço desatualizado; prometer sem ter em estoque | `bling.md`: a confirmar na documentação oficial, que não abriu | Grande; depende da tarefa 1 e da conta de teste |

## Como fica o envio

1. Na ficha, **Montar proposta** já traz os itens que o cliente compra. Problema aberto aparece no alto: resolver vem antes de vender.
2. A Bia ajusta. Item sem preço na tabela trava o envio: o painel não inventa preço. Se o total fica abaixo do pedido mínimo da empresa, avisa.
3. Antes do sim, a tela mostra para quem vai e quem decide (na Boa Mesa, a sócia Cecília, não o Wagner).
4. Ela lê o texto inteiro e confirma. Meta: até 8 toques, contra 13 hoje.

## Cuidados que entram na construção

- **Só conta como enviada se saiu mesmo:** o e-mail, depois dos segundos de espera e sem falha; o WhatsApp, quando a Bia toca em Mandei.
- **Dois toques não mandam duas vezes.**
- **Desfazer** volta tudo junto: Funil, próximo passo e contagem. Depois que saiu, a saída é "Corrigir proposta", e a versão nova anula a anterior.
- **Proposta vencida** não é cobrada nem aceita sem rever o preço.
- **Quem pediu para não ser chamado** não recebe proposta nem aparece para cobrar. Hoje ainda pode aparecer: defeito 1 em `defeitos-de-hoje.md`.
- **Contas em centavos**, com item, unidade e total conferidos. No WhatsApp o texto cabe em 1.500 letras.
- **Privacidade:** sem CPF nem CNPJ; o motivo da recusa passa pelo filtro de dado sensível; a proposta entra no pedido de exclusão do cliente. Por quanto tempo guardar: conferir com o advogado.

## O que recomendamos não fazer

- Enviar ou cobrar sozinho; sugerir desconto; emitir pedido, nota ou boleto no Bling; arquivo em PDF agora.

## Para o Vini (só o que é crítico)

O Bling já monta, envia e mostra quando o cliente abriu a proposta. Em troca, a Bia sairia do painel, e não confirmamos se o painel consegue ler isso de volta (`bling.md`). Até você responder sobre desconto, vale: sem desconto.

1. Entram na lista os 8 itens do Envio de Proposta? Opções: A todos ou B só os itens 1 a 6. Recomendamos: A, porque o 7 evita vergonha e o 8 fica por último.
2. Onde a Bia monta a proposta? Opções: A no painel ou B no Bling. Recomendamos: A, porque o painel junta giro, história e acompanhamento.
3. A Bia pode dar desconto na proposta? Opções: A até um teto do dono ou B nunca. Recomendamos: A, porque acima do teto o dono decide.
